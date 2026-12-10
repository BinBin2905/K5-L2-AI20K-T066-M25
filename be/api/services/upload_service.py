import asyncio
import json
import logging
import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Callable

from fastapi import UploadFile
from starlette.concurrency import run_in_threadpool

from api.core import (
    VALID_GT_EXTS,
    VALID_IMAGE_EXTS,
    ApiError,
    Settings,
    check_id,
    is_safe_rel_path,
    new_id,
    now_iso,
    safe_resolve,
)

MAX_FILES = 5000
MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024  # 2 GB


class UploadService:
    """Manages image and ground-truth uploads, pairing, replacement, and deletion."""

    def __init__(
        self,
        settings: Settings,
        logger: logging.Logger,
        jobs_using_cb: Callable[[str], list[str]] | None = None,
    ) -> None:
        self.settings = settings
        self.logger = logger
        self._jobs_using_cb = jobs_using_cb or (lambda _uid: [])

    def set_jobs_using_cb(self, cb: Callable[[str], list[str]]) -> None:
        self._jobs_using_cb = cb

    def _meta_path(self, upload_id: str) -> Path:
        return self.settings.uploads_meta_dir / f"{upload_id}.json"

    def upload_dir(self, upload_id: str) -> Path:
        return self.settings.uploads_dir / upload_id

    def get_meta(self, upload_id: str) -> dict:
        check_id(upload_id)
        mp = self._meta_path(upload_id)
        if not mp.exists():
            raise ApiError(404, "not_found", f"Không tìm thấy upload: {upload_id}")
        return json.loads(mp.read_text(encoding="utf-8"))

    def _save_meta(self, meta: dict) -> None:
        mp = self._meta_path(meta["upload_id"])
        mp.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    def _valid_exts(self, kind: str) -> set[str]:
        if kind == "images":
            return VALID_IMAGE_EXTS
        if kind == "gt":
            return VALID_GT_EXTS
        raise ApiError(422, "invalid_params", f"kind không hợp lệ: {kind}")

    def _dedup_target(self, target: Path) -> Path:
        if not target.exists():
            return target
        stem = target.stem
        suffix = target.suffix
        parent = target.parent
        idx = 1
        while True:
            candidate = parent / f"{stem}_{idx}{suffix}"
            if not candidate.exists():
                self.logger.warning("Trùng tên file %s, đổi thành %s", target.name, candidate.name)
                return candidate
            idx += 1

    def _extract_zip_sync(self, zip_path: Path, dest_dir: Path, valid_exts: set[str]) -> tuple[int, int, int]:
        num_files = 0
        total_bytes = 0
        skipped = 0
        dest_resolved = dest_dir.resolve()

        with zipfile.ZipFile(zip_path, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                rel = info.filename.replace("\\", "/")
                if not is_safe_rel_path(rel):
                    skipped += 1
                    continue
                ext = Path(rel).suffix.lower()
                if ext not in valid_exts:
                    skipped += 1
                    continue
                if info.file_size < 0 or total_bytes + info.file_size > MAX_TOTAL_BYTES:
                    raise ApiError(400, "upload_too_large", "Tổng dung lượng vượt quá giới hạn 2GB")
                if num_files + 1 > MAX_FILES:
                    raise ApiError(400, "too_many_files", f"Số lượng file vượt quá giới hạn {MAX_FILES}")

                target = (dest_resolved / rel).resolve()
                if not target.is_relative_to(dest_resolved):
                    skipped += 1
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                target = self._dedup_target(target)

                written = 0
                with zf.open(info, "r") as src, open(target, "wb") as dst:
                    while True:
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        written += len(chunk)
                        if total_bytes + written > MAX_TOTAL_BYTES:
                            raise ApiError(400, "upload_too_large", "Tổng dung lượng vượt quá giới hạn 2GB (zip bomb)")
                        dst.write(chunk)

                total_bytes += written
                num_files += 1

        return num_files, total_bytes, skipped

    def _save_individual_files_sync(
        self, temp_files: list[tuple[str, Path]], dest_dir: Path, valid_exts: set[str]
    ) -> tuple[int, int, int]:
        num_files = 0
        total_bytes = 0
        skipped = 0
        dest_resolved = dest_dir.resolve()

        for orig_name, tmp_path in temp_files:
            rel = orig_name.replace("\\", "/")
            if not is_safe_rel_path(rel):
                skipped += 1
                continue
            ext = Path(rel).suffix.lower()
            if ext not in valid_exts:
                skipped += 1
                continue
            size = tmp_path.stat().st_size
            if total_bytes + size > MAX_TOTAL_BYTES:
                raise ApiError(400, "upload_too_large", "Tổng dung lượng vượt quá giới hạn 2GB")
            if num_files + 1 > MAX_FILES:
                raise ApiError(400, "too_many_files", f"Số lượng file vượt quá giới hạn {MAX_FILES}")

            target = (dest_resolved / rel).resolve()
            if not target.is_relative_to(dest_resolved):
                skipped += 1
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            target = self._dedup_target(target)
            shutil.move(str(tmp_path), str(target))
            total_bytes += size
            num_files += 1

        return num_files, total_bytes, skipped

    async def _stage_upload_files(
        self, files: list[UploadFile], dest_dir: Path, kind: str
    ) -> tuple[int, int, int]:
        if not files:
            raise ApiError(422, "invalid_params", "Cần gửi ít nhất 1 file")

        valid_exts = self._valid_exts(kind)
        dest_dir.mkdir(parents=True, exist_ok=True)

        with tempfile.TemporaryDirectory(dir=str(self.settings.uploads_dir)) as tmp_stage:
            tmp_stage_path = Path(tmp_stage)
            is_single_zip = len(files) == 1 and (files[0].filename or "").lower().endswith(".zip")

            if is_single_zip:
                zip_path = tmp_stage_path / "upload.zip"

                def _copy_zip() -> None:
                    with open(zip_path, "wb") as out:
                        shutil.copyfileobj(files[0].file, out)

                await run_in_threadpool(_copy_zip)
                try:
                    return await run_in_threadpool(self._extract_zip_sync, zip_path, dest_dir, valid_exts)
                except zipfile.BadZipFile as exc:
                    raise ApiError(400, "invalid_zip", "File .zip không hợp lệ hoặc bị hỏng") from exc
            else:
                staged: list[tuple[str, Path]] = []

                def _copy_all() -> None:
                    for i, f in enumerate(files):
                        p = tmp_stage_path / f"f_{i}"
                        with open(p, "wb") as out:
                            shutil.copyfileobj(f.file, out)
                        staged.append((f.filename or f"file_{i}", p))

                await run_in_threadpool(_copy_all)
                return await run_in_threadpool(self._save_individual_files_sync, staged, dest_dir, valid_exts)

    def _list_rel_files(self, base_dir: Path) -> list[str]:
        if not base_dir.exists():
            return []
        return sorted(
            p.relative_to(base_dir).as_posix()
            for p in base_dir.rglob("*")
            if p.is_file()
        )

    async def create_upload(
        self,
        kind: str,
        files: list[UploadFile],
        name: str | None = None,
        linked_upload_id: str | None = None,
    ) -> dict:
        self._valid_exts(kind)

        linked_meta: dict | None = None
        if linked_upload_id is not None:
            linked_meta = self.get_meta(linked_upload_id)
            if linked_meta["kind"] == kind:
                raise ApiError(400, "invalid_link", "Hai upload liên kết phải khác kind (images vs gt)")
            if linked_meta.get("linked_upload_id") is not None:
                raise ApiError(409, "already_linked", f"Upload {linked_upload_id} đã được liên kết với upload khác")

        upload_id = new_id()
        dest_dir = self.upload_dir(upload_id)
        try:
            num_files, total_bytes, skipped = await self._stage_upload_files(files, dest_dir, kind)
        except Exception:
            shutil.rmtree(dest_dir, ignore_errors=True)
            raise

        total_mb = round(total_bytes / (1024 * 1024), 4)
        meta = {
            "upload_id": upload_id,
            "kind": kind,
            "name": (name or "").strip() or f"{kind}_{upload_id}",
            "created_at": now_iso(),
            "num_files": num_files,
            "total_mb": total_mb,
            "linked_upload_id": linked_upload_id,
        }
        self._save_meta(meta)

        if linked_meta is not None:
            linked_meta["linked_upload_id"] = upload_id
            self._save_meta(linked_meta)

        rel_files = self._list_rel_files(dest_dir)
        return {
            **meta,
            "sample_files": rel_files[:10],
            "skipped": skipped,
        }

    async def create_pair(
        self,
        images: list[UploadFile],
        gt: list[UploadFile],
        name: str | None = None,
    ) -> dict:
        img_id = new_id()
        gt_id = new_id()
        img_dir = self.upload_dir(img_id)
        gt_dir = self.upload_dir(gt_id)

        try:
            (img_num, img_bytes, img_skip), (gt_num, gt_bytes, gt_skip) = await asyncio.gather(
                self._stage_upload_files(images, img_dir, "images"),
                self._stage_upload_files(gt, gt_dir, "gt"),
            )
        except Exception:
            shutil.rmtree(img_dir, ignore_errors=True)
            shutil.rmtree(gt_dir, ignore_errors=True)
            raise

        created = now_iso()
        base_name = (name or "").strip()
        img_meta = {
            "upload_id": img_id,
            "kind": "images",
            "name": f"{base_name}_images" if base_name else f"images_{img_id}",
            "created_at": created,
            "num_files": img_num,
            "total_mb": round(img_bytes / (1024 * 1024), 4),
            "linked_upload_id": gt_id,
        }
        gt_meta = {
            "upload_id": gt_id,
            "kind": "gt",
            "name": f"{base_name}_gt" if base_name else f"gt_{gt_id}",
            "created_at": created,
            "num_files": gt_num,
            "total_mb": round(gt_bytes / (1024 * 1024), 4),
            "linked_upload_id": img_id,
        }
        self._save_meta(img_meta)
        self._save_meta(gt_meta)

        return {
            "images": {
                **img_meta,
                "sample_files": self._list_rel_files(img_dir)[:10],
                "skipped": img_skip,
            },
            "gt": {
                **gt_meta,
                "sample_files": self._list_rel_files(gt_dir)[:10],
                "skipped": gt_skip,
            },
        }

    def _ensure_not_in_use(self, upload_ids: list[str]) -> None:
        in_use_jobs: list[str] = []
        for uid in upload_ids:
            for jid in self._jobs_using_cb(uid):
                if jid not in in_use_jobs:
                    in_use_jobs.append(jid)
        if in_use_jobs:
            raise ApiError(
                409,
                "upload_in_use",
                "Upload đang được sử dụng bởi job đang chạy hoặc chờ",
                job_ids=in_use_jobs,
            )

    async def replace_upload(self, upload_id: str, files: list[UploadFile]) -> dict:
        meta = self.get_meta(upload_id)
        self._ensure_not_in_use([upload_id])

        kind = meta["kind"]
        target_dir = self.upload_dir(upload_id)
        temp_dir = self.settings.uploads_dir / f"{upload_id}_tmp_{new_id()}"
        backup_dir = self.settings.uploads_dir / f"{upload_id}_bak_{new_id()}"

        try:
            num_files, total_bytes, skipped = await self._stage_upload_files(files, temp_dir, kind)
        except Exception:
            shutil.rmtree(temp_dir, ignore_errors=True)
            raise

        if num_files == 0:
            shutil.rmtree(temp_dir, ignore_errors=True)
            raise ApiError(
                400,
                "no_valid_files",
                "Không có file hợp lệ; dữ liệu upload cũ được giữ nguyên",
                skipped=skipped,
            )

        def _swap() -> None:
            if target_dir.exists():
                target_dir.rename(backup_dir)
            temp_dir.rename(target_dir)
            if backup_dir.exists():
                shutil.rmtree(backup_dir, ignore_errors=True)

        await run_in_threadpool(_swap)

        meta["num_files"] = num_files
        meta["total_mb"] = round(total_bytes / (1024 * 1024), 4)
        self._save_meta(meta)

        return {
            **meta,
            "sample_files": self._list_rel_files(target_dir)[:10],
            "skipped": skipped,
        }

    def delete_upload(self, upload_id: str, cascade: bool = True) -> dict:
        meta = self.get_meta(upload_id)
        linked_id = meta.get("linked_upload_id")

        to_check = [upload_id]
        if cascade and linked_id:
            to_check.append(linked_id)
        self._ensure_not_in_use(to_check)

        deleted_ids = [upload_id]
        shutil.rmtree(self.upload_dir(upload_id), ignore_errors=True)
        self._meta_path(upload_id).unlink(missing_ok=True)

        if linked_id:
            if cascade:
                shutil.rmtree(self.upload_dir(linked_id), ignore_errors=True)
                self._meta_path(linked_id).unlink(missing_ok=True)
                deleted_ids.append(linked_id)
            else:
                linked_mp = self._meta_path(linked_id)
                if linked_mp.exists():
                    linked_meta = json.loads(linked_mp.read_text(encoding="utf-8"))
                    linked_meta["linked_upload_id"] = None
                    self._save_meta(linked_meta)

        return {"deleted": deleted_ids}

    def list_uploads(self, kind: str | None = None, unlinked: bool | None = None) -> list[dict]:
        if kind is not None:
            self._valid_exts(kind)
        items: list[dict] = []
        for mp in self.settings.uploads_meta_dir.glob("*.json"):
            try:
                meta = json.loads(mp.read_text(encoding="utf-8"))
            except Exception:
                continue
            if kind is not None and meta.get("kind") != kind:
                continue
            if unlinked is True and meta.get("linked_upload_id") is not None:
                continue
            items.append(meta)
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

    def get_upload_detail(self, upload_id: str) -> dict:
        meta = self.get_meta(upload_id)
        rel_files = self._list_rel_files(self.upload_dir(upload_id))
        return {**meta, "sample_files": rel_files[:10]}

    def list_upload_files(self, upload_id: str, offset: int = 0, limit: int = 100) -> dict:
        self.get_meta(upload_id)
        base_dir = self.upload_dir(upload_id)
        rel_files = self._list_rel_files(base_dir)
        total = len(rel_files)
        sliced = rel_files[offset : offset + limit]
        items = []
        for rel in sliced:
            fp = base_dir / rel
            size_kb = round(fp.stat().st_size / 1024.0, 2) if fp.exists() else 0.0
            items.append({
                "name": rel,
                "size_kb": size_kb,
                "url": f"/uploads/{upload_id}/files/{rel}",
            })
        return {"total": total, "items": items}

    def get_upload_file_path(self, upload_id: str, rel_path: str) -> Path:
        self.get_meta(upload_id)
        target = safe_resolve(self.upload_dir(upload_id), rel_path)
        if not target.is_file():
            raise ApiError(404, "not_found", f"Không tìm thấy file: {rel_path}")
        return target
