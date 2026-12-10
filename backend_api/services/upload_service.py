# UploadService: meta ngoài data, pair, replace atomic, convert GT sang YOLO lúc upload.
from __future__ import annotations

import hashlib
import asyncio
import json
import logging
import shutil
import threading
import uuid
import zipfile
from pathlib import Path
from typing import Callable, Optional

from fastapi import UploadFile
from starlette.concurrency import run_in_threadpool

from backend_api.core import (
    ApiError, Settings, check_id, now_iso, paginate, read_json,
    safe_join, stream_to_disk, swap_dir, write_json,
)
from script.convert import convert_to_yolo

log = logging.getLogger("prelabel_api")

ANN_FORMATS = {"yolo", "coco", "voc", "supervisely", "datasetninja"}
GEOMETRIES = {"rectangle", "polygon", "line"}
NEEDS_IMAGES = {"voc", "supervisely", "datasetninja"}


class UploadService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.uploads_root = settings.uploads_root
        self.meta_root = settings.meta_root
        self.uploads_root.mkdir(parents=True, exist_ok=True)
        self.meta_root.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._inflight: set[str] = set()
        self.reserve: Callable[[list[str]], list[str]] = lambda _ids: []
        self.release: Callable[[list[str]], None] = lambda _ids: None

    def bind_jobs(
        self,
        reserve: Callable[[list[str]], list[str]],
        release: Callable[[list[str]], None],
    ) -> None:
        self.reserve = reserve
        self.release = release

    def list_uploads(self, kind: Optional[str], unlinked: Optional[bool]) -> list[dict]:
        if kind is not None and kind not in ("images", "gt"):
            raise ApiError(400, "invalid_kind", "kind phải là 'images' hoặc 'gt'")
        rows = []
        for path in self.meta_root.glob("*.json"):
            meta = read_json(path)
            if not isinstance(meta, dict):
                continue
            if kind is not None and meta.get("kind") != kind:
                continue
            linked = meta.get("linked_upload_id")
            if unlinked is True and linked:
                continue
            if unlinked is False and not linked:
                continue
            rows.append(self._list_meta(meta))
        rows.sort(key=lambda row: row.get("created_at") or "", reverse=True)
        return rows

    def detail(self, upload_id: str) -> dict:
        meta = self.get(upload_id)
        root = self.uploads_root / upload_id
        return {**self._full_meta(meta), "sample_files": self._sample(root, 10)}

    def get(self, upload_id: str) -> dict:
        check_id(upload_id, "upload_id")
        meta = self._read(upload_id)
        if meta is None:
            raise ApiError(404, "not_found", f"Upload {upload_id} không tồn tại")
        return meta

    def require_kind(self, upload_id: str, kind: str) -> dict:
        meta = self.get(upload_id)
        if meta.get("kind") != kind:
            raise ApiError(
                400,
                "invalid_kind",
                f"Upload {upload_id} là kind={meta.get('kind')}, cần {kind}",
            )
        if not (self.uploads_root / upload_id).is_dir():
            raise ApiError(404, "not_found", f"Thư mục upload {upload_id} không tồn tại")
        return meta

    def list_files(self, upload_id: str, offset: int, limit: int) -> dict:
        self.get(upload_id)
        root = (self.uploads_root / upload_id).resolve()
        rows = []
        for path in self._iter_files(root):
            rel = path.relative_to(root).as_posix()
            rows.append(
                {
                    "name": rel,
                    "size_kb": round(path.stat().st_size / 1024, 2),
                    "url": f"/uploads/{upload_id}/files/{rel}",
                }
            )
        return paginate(rows, offset, limit)

    def resolve_file(self, upload_id: str, rel_path: str) -> Path:
        self.get(upload_id)
        return safe_join(self.uploads_root / upload_id, rel_path)

    def save(
        self,
        kind: str,
        files: list[UploadFile],
        name: Optional[str],
        linked_upload_id: Optional[str],
        ann_format: Optional[str],
        gt_geometry: Optional[str],
    ) -> dict:
        if kind not in ("images", "gt"):
            raise ApiError(400, "invalid_kind", "kind phải là 'images' hoặc 'gt'")
        ann, geom = self._parse_gt_options(kind, ann_format, gt_geometry)
        if kind == "gt":
            self._require_images_link(linked_upload_id)
        if linked_upload_id:
            check_id(linked_upload_id, "linked_upload_id")
            with self._lock:
                self._validate_link_locked(kind, linked_upload_id)
        upload_id = uuid.uuid4().hex[:12]
        staging = self.uploads_root / f".{upload_id}.in"
        try:
            num, skipped, _sample, total_mb = self._fill(staging, files, kind)
            if num == 0:
                raise ApiError(400, "no_valid_files", "Không có file hợp lệ sau khi lọc")
            final, gt_fields, num, total_mb = self._finish_dir(
                staging, upload_id, kind, ann, geom, linked_upload_id, num, total_mb
            )
            if final != self.uploads_root / upload_id:
                final.rename(self.uploads_root / upload_id)
            meta = self._new_meta(upload_id, kind, name, num, total_mb, gt_fields)
            meta["content_hash"] = _content_hash(self.uploads_root / upload_id)
            meta["revision"] = 1
            with self._lock:
                if linked_upload_id:
                    self._validate_link_locked(kind, linked_upload_id)
                    peer = self._read(linked_upload_id)
                    meta["linked_upload_id"] = linked_upload_id
                    peer["linked_upload_id"] = upload_id
                    write_json(self._meta_path(upload_id), meta)
                    write_json(self._meta_path(linked_upload_id), peer)
                else:
                    write_json(self._meta_path(upload_id), meta)
        except Exception:
            shutil.rmtree(staging, ignore_errors=True)
            shutil.rmtree(self.uploads_root / upload_id, ignore_errors=True)
            shutil.rmtree(self.uploads_root / f".{upload_id}.yolo", ignore_errors=True)
            self._meta_path(upload_id).unlink(missing_ok=True)
            raise

        log.info("Upload %s id=%s files=%d skipped=%d", kind, upload_id, num, skipped)
        return self._created(meta, skipped)

    async def save_pair(
        self,
        images: list[UploadFile],
        gt_files: list[UploadFile],
        name: Optional[str],
        ann_format: Optional[str],
        gt_geometry: Optional[str],
    ) -> dict:
        ann, geom = self._parse_gt_options("gt", ann_format, gt_geometry)
        results = await asyncio.gather(
            run_in_threadpool(self.save, "images", images, name, None, None, None),
            run_in_threadpool(self._save_raw_gt, gt_files, name),
            return_exceptions=True,
        )
        saved_ids = []
        error = None
        for item in results:
            if isinstance(item, Exception):
                if error is None:
                    error = item
            else:
                saved_ids.append(item["upload_id"])
        if error is not None:
            for upload_id in saved_ids:
                self.purge(upload_id)
            raise error
        images_meta, gt_meta = results[0], results[1]
        try:
            gt_meta = await run_in_threadpool(
                self._convert_stored_gt,
                gt_meta["upload_id"],
                ann,
                geom,
                images_meta["upload_id"],
                gt_meta.get("skipped", 0),
            )
            self.link_pair(images_meta["upload_id"], gt_meta["upload_id"])
        except Exception:
            self.purge(images_meta["upload_id"])
            self.purge(gt_meta["upload_id"])
            raise
        images_meta = self._created(self.get(images_meta["upload_id"]), images_meta.get("skipped", 0))
        images_meta["linked_upload_id"] = gt_meta["upload_id"]
        gt_meta["linked_upload_id"] = images_meta["upload_id"]
        return {"images": images_meta, "gt": gt_meta}

    def link_pair(self, images_id: str, gt_id: str) -> None:
        with self._lock:
            images = self._read(images_id)
            gt = self._read(gt_id)
            if images is None or gt is None:
                raise ApiError(404, "not_found", "Upload của pair không còn tồn tại")
            if images.get("kind") != "images" or gt.get("kind") != "gt":
                raise ApiError(400, "invalid_kind", "Pair phải là một images và một gt")
            if images.get("linked_upload_id") or gt.get("linked_upload_id"):
                raise ApiError(409, "already_linked", "Upload đã được liên kết với upload khác")
            images["linked_upload_id"] = gt_id
            gt["linked_upload_id"] = images_id
            write_json(self._meta_path(images_id), images)
            write_json(self._meta_path(gt_id), gt)

    def replace(
        self,
        upload_id: str,
        files: list[UploadFile],
        ann_format: Optional[str],
        gt_geometry: Optional[str],
    ) -> dict:
        check_id(upload_id, "upload_id")
        with self._lock:
            meta = self._read(upload_id)
            if meta is None:
                raise ApiError(404, "not_found", f"Upload {upload_id} không tồn tại")
            if upload_id in self._inflight:
                raise ApiError(409, "upload_in_use", "Upload đang được cập nhật", job_ids=[])
            self._inflight.add(upload_id)
            meta = dict(meta)
        tmp = self.uploads_root / f".{upload_id}.tmp"
        yolo_tmp = self.uploads_root / f".{upload_id}.yolo"
        try:
            busy = self.reserve([upload_id])
            if busy:
                raise ApiError(409, "upload_in_use", "Upload đang được job sử dụng", job_ids=busy)
            if tmp.exists():
                shutil.rmtree(tmp)
            num, skipped, _sample, total_mb = self._fill(tmp, files, meta["kind"])
            if num == 0:
                raise ApiError(400, "no_valid_files", "Không có file hợp lệ sau khi lọc")
            ann = geom = None
            if meta["kind"] == "gt":
                chosen = ann_format if ann_format else meta.get("ann_format")
                geom_raw = gt_geometry
                ann, geom = self._parse_gt_options("gt", chosen, geom_raw)
                linked = meta.get("linked_upload_id")
                self._require_images_link(linked)
                final, gt_fields, num, total_mb = self._finish_dir(
                    tmp, upload_id, "gt", ann, geom, linked, num, total_mb
                )
            else:
                final, gt_fields = tmp, {}
            swap_dir(final, self.uploads_root / upload_id)
            with self._lock:
                current = self._read(upload_id) or meta
                current["num_files"] = num
                current["total_mb"] = total_mb
                current["content_hash"] = _content_hash(self.uploads_root / upload_id)
                current["revision"] = int(current.get("revision") or 1) + 1
                if meta["kind"] == "gt":
                    current.update(gt_fields)
                write_json(self._meta_path(upload_id), current)
                meta = current
                
            return self._created(meta, skipped)
        finally:
            self.release([upload_id])
            shutil.rmtree(tmp, ignore_errors=True)
            shutil.rmtree(yolo_tmp, ignore_errors=True)
            with self._lock:
                self._inflight.discard(upload_id)

    def delete(self, upload_id: str, cascade: bool = True) -> None:
        check_id(upload_id, "upload_id")
        with self._lock:
            meta = self._read(upload_id)
            if meta is None:
                raise ApiError(404, "not_found", f"Upload {upload_id} không tồn tại")
            targets = [upload_id]
            linked = meta.get("linked_upload_id")
            if cascade and linked:
                targets.append(linked)
            if any(item in self._inflight for item in targets):
                raise ApiError(409, "upload_in_use", "Upload đang được cập nhật", job_ids=[])
            self._inflight.update(targets)
        try:
            busy = self.reserve(targets)
            if busy:
                raise ApiError(409, "upload_in_use", "Upload đang được job sử dụng", job_ids=busy)
            if not cascade and linked:
                with self._lock:
                    peer = self._read(linked)
                    if peer and peer.get("linked_upload_id") == upload_id:
                        peer["linked_upload_id"] = None
                        write_json(self._meta_path(linked), peer)
            for item in targets:
                shutil.rmtree(self.uploads_root / item, ignore_errors=True)
                self._meta_path(item).unlink(missing_ok=True)
            log.info("Deleted uploads %s cascade=%s", targets, cascade)
        finally:
            self.release(targets)
            with self._lock:
                self._inflight.difference_update(targets)

    

    def purge(self, upload_id: str) -> None:
        with self._lock:
            meta = self._read(upload_id)
            if meta and meta.get("linked_upload_id"):
                peer = self._read(meta["linked_upload_id"])
                if peer and peer.get("linked_upload_id") == upload_id:
                    peer["linked_upload_id"] = None
                    write_json(self._meta_path(meta["linked_upload_id"]), peer)
            shutil.rmtree(self.uploads_root / upload_id, ignore_errors=True)
            self._meta_path(upload_id).unlink(missing_ok=True)

    def import_from_path(
        self,
        kind: str,
        src_path: str,
        name: Optional[str],
        linked_upload_id: Optional[str],
        ann_format: Optional[str],
        gt_geometry: Optional[str],
    ) -> dict:
        if not self.settings.allowed_import_roots:
            raise ApiError(403, "import_not_allowed", "Tính năng import từ đường dẫn đang tắt")
        if kind not in ("images", "gt"):
            raise ApiError(400, "invalid_kind", "kind phải là 'images' hoặc 'gt'")
        root = Path(src_path).resolve()
        if not any(root.is_relative_to(allowed) for allowed in self.settings.allowed_import_roots):
            raise ApiError(403, "import_not_allowed", "Đường dẫn ngoài thư mục cho phép")
        if not root.exists():
            raise ApiError(400, "invalid_params", "Đường dẫn không tồn tại")
        ann, geom = self._parse_gt_options(kind, ann_format, gt_geometry)
        if kind == "gt":
            self._require_images_link(linked_upload_id)
        if linked_upload_id:
            check_id(linked_upload_id, "linked_upload_id")
            with self._lock:
                self._validate_link_locked(kind, linked_upload_id)
        upload_id = uuid.uuid4().hex[:12]
        staging = self.uploads_root / f".{upload_id}.in"
        try:
            if staging.exists():
                shutil.rmtree(staging)
            staging.mkdir(parents=True)
            allowed = self.settings.image_exts if kind == "images" else self.settings.gt_exts
            num, skipped, total_mb = self._copy_from_path(root, staging, allowed)
            if num == 0:
                raise ApiError(400, "no_valid_files", "Không có file hợp lệ sau khi lọc")
            final, gt_fields, num, total_mb = self._finish_dir(
                staging, upload_id, kind, ann, geom, linked_upload_id, num, total_mb
            )
            if final != self.uploads_root / upload_id:
                if (self.uploads_root / upload_id).exists():
                    shutil.rmtree(self.uploads_root / upload_id)
                final.rename(self.uploads_root / upload_id)
            meta = self._new_meta(upload_id, kind, name, num, total_mb, gt_fields)
            meta["content_hash"] = _content_hash(self.uploads_root / upload_id)
            meta["revision"] = 1
            with self._lock:
                if linked_upload_id:
                    self._validate_link_locked(kind, linked_upload_id)
                    peer = self._read(linked_upload_id)
                    meta["linked_upload_id"] = linked_upload_id
                    peer["linked_upload_id"] = upload_id
                    write_json(self._meta_path(upload_id), meta)
                    write_json(self._meta_path(linked_upload_id), peer)
                else:
                    write_json(self._meta_path(upload_id), meta)
        except Exception:
            shutil.rmtree(staging, ignore_errors=True)
            shutil.rmtree(self.uploads_root / upload_id, ignore_errors=True)
            shutil.rmtree(self.uploads_root / f".{upload_id}.yolo", ignore_errors=True)
            self._meta_path(upload_id).unlink(missing_ok=True)
            raise
        log.info("Import %s id=%s files=%d from=%s", kind, upload_id, num, root)
        return self._created(meta, skipped)

    def _copy_from_path(self, src: Path, dest: Path, allowed: set[str]) -> tuple[int, int, float]:
        skipped = 0
        num = 0
        written = 0
        items = [src] if src.is_file() else list(src.rglob("*"))
        for item in items:
            if not item.is_file():
                continue
            rel = self._rel_or_none(str(item.relative_to(src)) if src.is_dir() else item.name, allowed)
            if rel is None:
                skipped += 1
                continue
            if num >= self.settings.max_upload_files:
                raise ApiError(400, "too_many_files", f"Vượt {self.settings.max_upload_files} file")
            target = self._unique(dest, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            written += item.stat().st_size
            if written > self.settings.max_upload_bytes:
                raise ApiError(400, "too_large", "Dung lượng vượt giới hạn")
            shutil.copy2(item, target)
            num += 1
        return num, skipped, round(written / (1024 * 1024), 2)

    def _save_raw_gt(self, files: list[UploadFile], name: Optional[str]) -> dict:
        """Lưu GT gốc chưa convert. Pair sẽ convert sau khi đã có thư mục ảnh."""
        upload_id = uuid.uuid4().hex[:12]
        dest = self.uploads_root / upload_id
        try:
            num, skipped, sample, total_mb = self._fill(dest, files, "gt")
            if num == 0:
                raise ApiError(400, "no_valid_files", "Không có file hợp lệ sau khi lọc")
            meta = self._new_meta(
                upload_id,
                "gt",
                name,
                num,
                total_mb,
                {"ann_format": "yolo", "converted": False, "classes": None, "notice": None},
            )
            write_json(self._meta_path(upload_id), meta)
        except Exception:
            shutil.rmtree(dest, ignore_errors=True)
            self._meta_path(upload_id).unlink(missing_ok=True)
            raise
        created = self._created(meta, skipped)
        created["sample_files"] = sample
        return created

    def _convert_stored_gt(
        self, upload_id: str, ann: str, geom: list[str], images_id: str, skipped: int = 0
    ) -> dict:
        live = self.uploads_root / upload_id
        meta = self.get(upload_id)
        staging = self.uploads_root / f".{upload_id}.src"
        if staging.exists():
            shutil.rmtree(staging)
        live.rename(staging)
        try:
            final, fields, num, total_mb = self._finish_dir(
                staging, upload_id, "gt", ann, geom, images_id, meta["num_files"], meta["total_mb"]
            )
            if final.resolve() != live.resolve():
                if live.exists():
                    shutil.rmtree(live)
                final.rename(live)
            meta.update(fields)
            meta["num_files"] = num
            meta["total_mb"] = total_mb
            meta["content_hash"] = _content_hash(live)
            meta["revision"] = 1
            write_json(self._meta_path(upload_id), meta)
        except Exception:
            if not live.exists() and staging.exists():
                staging.rename(live)
            shutil.rmtree(staging, ignore_errors=True)
            shutil.rmtree(self.uploads_root / f".{upload_id}.yolo", ignore_errors=True)
            raise
        return self._created(meta, skipped)

    def _finish_dir(
        self,
        src: Path,
        upload_id: str,
        kind: str,
        ann: Optional[str],
        geom: Optional[list[str]],
        linked_upload_id: Optional[str],
        num: int,
        total_mb: float,
    ) -> tuple[Path, dict, int, float]:
        if kind != "gt":
            return src, {}, num, total_mb
        assert ann is not None and geom is not None
        source_format = _detect_gt_format(src) if ann == "yolo" else ann
        images_dir = self._images_dir(linked_upload_id, source_format)
        out = self.uploads_root / f".{upload_id}.yolo"
        if out.exists():
            shutil.rmtree(out)
        out.mkdir()
        yolo = out / "gt_yolo"
        gt_path = _coco_json(src) if source_format == "coco" else src
        classes_file = next(src.rglob("classes.txt"), None) if source_format == "yolo" else None
        images_arg = images_dir if images_dir is not None else Path(".")
        try:
            stats = convert_to_yolo(
                gt_path,
                source_format,
                images_arg,
                yolo,
                categories=None,
                geometry_filter=tuple(geom),
                classes_file=classes_file,
            )
            if not any(p.name != "classes.txt" for p in yolo.rglob("*.txt")):
                raise ApiError(400, "invalid_gt", "Không tìm thấy nhãn GT khớp với bộ ảnh đã liên kết")
        except ApiError:
            shutil.rmtree(out, ignore_errors=True)
            raise
        except Exception as exc:
            shutil.rmtree(out, ignore_errors=True)
            log.exception("Convert GT thất bại id=%s", upload_id)
            raise ApiError(400, "convert_failed", str(exc)) from exc
        if ann == "yolo":
            shutil.rmtree(src)
        else:
            src.rename(out / f"gt_{source_format}")
        classes = _read_classes(yolo)
        num_files, size_mb = _measure(out)
        notice = f"GT {source_format} đã được chuyển sang YOLO."
        log.info("Converted GT id=%s format=%s stats=%s", upload_id, source_format, stats)
        return out, _gt_fields(ann, True, classes, notice), num_files, size_mb

    def _images_dir(self, linked_upload_id: Optional[str], ann: str) -> Optional[Path]:
        if ann not in NEEDS_IMAGES:
            if linked_upload_id:
                path = self.uploads_root / linked_upload_id
                return path if path.is_dir() else None
            return None
        if not linked_upload_id:
            raise ApiError(
                400,
                "images_required",
                "Định dạng này cần thư mục ảnh. Truyền linked_upload_id hoặc dùng POST /uploads/pair.",
            )
        path = self.uploads_root / linked_upload_id
        if not path.is_dir():
            raise ApiError(409, "upload_missing", "Thư mục ảnh liên kết không còn")
        return path

    def _require_images_link(self, linked_upload_id: Optional[str]) -> None:
        if not linked_upload_id:
            raise ApiError(
                400,
                "images_required",
                "GT cần linked_upload_id của bộ ảnh đã upload, hoặc dùng POST /uploads/pair.",
            )

    def _parse_gt_options(
        self, kind: str, ann_format: Optional[str], gt_geometry: Optional[str]
    ) -> tuple[Optional[str], Optional[list[str]]]:
        if kind != "gt":
            return None, None
        ann = (ann_format or "yolo").strip().lower()
        if ann not in ANN_FORMATS:
            raise ApiError(
                422,
                "invalid_params",
                "ann_format không hợp lệ",
                missing=[],
                invalid=[{"field": "ann_format", "reason": "yolo|coco|voc|supervisely|datasetninja"}],
            )
        return ann, _parse_geometry(gt_geometry)

    def _validate_link_locked(self, kind: str, linked_upload_id: str) -> None:
        peer = self._read(linked_upload_id)
        if peer is None:
            raise ApiError(404, "not_found", f"Upload {linked_upload_id} không tồn tại")
        if peer.get("kind") == kind:
            raise ApiError(400, "invalid_kind", "Hai upload liên kết phải khác kind")
        if peer.get("linked_upload_id"):
            raise ApiError(409, "already_linked", "Upload đã được liên kết với upload khác")

    def _fill(self, dest: Path, files: list[UploadFile], kind: str) -> tuple[int, int, list[str], float]:
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        allowed = self.settings.image_exts if kind == "images" else self.settings.gt_exts
        if len(files) == 1 and (files[0].filename or "").lower().endswith(".zip"):
            return self._fill_zip(dest, files[0], allowed)
        return self._fill_loose(dest, files, allowed)

    def _fill_zip(self, dest: Path, upload: UploadFile, allowed: set[str]) -> tuple[int, int, list[str], float]:
        zip_path = dest.parent / f".{dest.name}.zip"
        try:
            stream_to_disk(upload, zip_path, self.settings.max_upload_bytes)
            return self._extract_zip(zip_path, dest, allowed)
        finally:
            zip_path.unlink(missing_ok=True)

    def _extract_zip(self, zip_path: Path, dest: Path, allowed: set[str]) -> tuple[int, int, list[str], float]:
        skipped = 0
        valid: list[tuple[zipfile.ZipInfo, Path]] = []
        declared = 0
        try:
            archive = zipfile.ZipFile(zip_path)
        except zipfile.BadZipFile as exc:
            raise ApiError(400, "invalid_archive", "File zip không hợp lệ") from exc
        with archive:
            for info in archive.infolist():
                if info.is_dir():
                    continue
                rel = self._rel_or_none(info.filename, allowed)
                if rel is None:
                    skipped += 1
                    continue
                valid.append((info, rel))
                declared += max(info.file_size, 0)
            if declared > self.settings.max_upload_bytes:
                raise ApiError(400, "too_large", "Dung lượng giải nén vượt giới hạn")
            if len(valid) > self.settings.max_upload_files:
                raise ApiError(400, "too_many_files", f"Vượt {self.settings.max_upload_files} file")
            num = 0
            written = 0
            sample: list[str] = []
            for info, rel in valid:
                target = self._unique(dest, rel)
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as src, open(target, "wb") as out:
                    while True:
                        chunk = src.read(1024 * 1024)
                        if not chunk:
                            break
                        written += len(chunk)
                        if written > self.settings.max_upload_bytes:
                            raise ApiError(400, "too_large", "Dung lượng giải nén vượt giới hạn")
                        out.write(chunk)
                num += 1
                if len(sample) < 10:
                    sample.append(target.relative_to(dest).as_posix())
        return num, skipped, sample, round(written / (1024 * 1024), 2)

    def _fill_loose(
        self, dest: Path, files: list[UploadFile], allowed: set[str]
    ) -> tuple[int, int, list[str], float]:
        skipped = 0
        num = 0
        written = 0
        sample: list[str] = []
        for upload in files:
            rel = self._rel_or_none(upload.filename or "", allowed)
            if rel is None:
                skipped += 1
                continue
            if num >= self.settings.max_upload_files:
                raise ApiError(400, "too_many_files", f"Vượt {self.settings.max_upload_files} file")
            target = self._unique(dest, rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            written += stream_to_disk(upload, target, self.settings.max_upload_bytes - written)
            num += 1
            if len(sample) < 10:
                sample.append(target.relative_to(dest).as_posix())
        return num, skipped, sample, round(written / (1024 * 1024), 2)

    def _rel_or_none(self, filename: str, allowed: set[str]) -> Optional[Path]:
        name = filename.replace("\\", "/").strip()
        if not name:
            return None
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts:
            return None
        if any(part.startswith(".") or part == "__MACOSX" for part in rel.parts):
            return None
        if rel.suffix.lower() not in allowed:
            return None
        return rel

    def _unique(self, dest: Path, rel: Path) -> Path:
        candidate = dest / rel
        if not candidate.exists():
            return candidate
        index = 1
        while True:
            alt = rel.parent / f"{rel.stem}_{index}{rel.suffix}"
            candidate = dest / alt
            if not candidate.exists():
                log.warning("Tên file trùng, đổi thành %s", alt.as_posix())
                return candidate
            index += 1

    def _iter_files(self, root: Path) -> list[Path]:
        if not root.is_dir():
            return []
        files = []
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(root)
            if any(part.startswith(".") or part == "__MACOSX" for part in rel.parts):
                continue
            files.append(path)
        files.sort(key=lambda path: path.relative_to(root).as_posix())
        return files

    def _sample(self, root: Path, limit: int) -> list[str]:
        return [path.relative_to(root).as_posix() for path in self._iter_files(root)[:limit]]

    def _read(self, upload_id: str) -> Optional[dict]:
        data = read_json(self._meta_path(upload_id))
        return data if isinstance(data, dict) else None

    def _meta_path(self, upload_id: str) -> Path:
        return self.meta_root / f"{upload_id}.json"

    def _new_meta(self, upload_id, kind, name, num, total_mb, gt_fields: dict) -> dict:
        meta = {
            "upload_id": upload_id,
            "kind": kind,
            "name": name or "",
            "created_at": now_iso(),
            "num_files": num,
            "total_mb": total_mb,
            "linked_upload_id": None,
        }
        if kind == "gt":
            meta.update(gt_fields)
        return meta

    def _created(self, meta: dict, skipped: int) -> dict:
        root = self.uploads_root / meta["upload_id"]
        body = self._full_meta(meta)
        body["sample_files"] = self._sample(root, 10)
        body["skipped"] = skipped
        body["notice"] = meta.get("notice") if meta.get("kind") == "gt" else None
        return body

    @staticmethod
    def _list_meta(meta: dict) -> dict:
        return {
            "upload_id": meta.get("upload_id"),
            "kind": meta.get("kind"),
            "name": meta.get("name") or "",
            "created_at": meta.get("created_at"),
            "num_files": meta.get("num_files", 0),
            "total_mb": meta.get("total_mb", 0),
            "linked_upload_id": meta.get("linked_upload_id"),
            "ann_format": meta.get("ann_format") if meta.get("kind") == "gt" else None,
            "converted": meta.get("converted") if meta.get("kind") == "gt" else None,
            "content_hash": meta.get("content_hash"),
            "revision": int(meta.get("revision") or 1),
        }

    @staticmethod
    def _full_meta(meta: dict) -> dict:
        body = UploadService._list_meta(meta)
        body["classes"] = meta.get("classes") if meta.get("kind") == "gt" else None
        return body


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _content_hash(root: Path) -> str:
    """sha256 của danh sách (rel_path, size, sha256) sắp theo rel_path."""
    rows = []
    for path in sorted(root.rglob("*"), key=lambda p: p.relative_to(root).as_posix()):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if any(part.startswith(".") or part == "__MACOSX" for part in Path(rel).parts):
            continue
        rows.append((rel, path.stat().st_size, _sha256_file(path)))
    h = hashlib.sha256()
    for rel, size, digest in rows:
        h.update(f"{rel}\0{size}\0{digest}\n".encode("utf-8"))
    return h.hexdigest()


def _detect_gt_format(root: Path) -> str:
    labels = [p for p in root.rglob("*.txt") if p.name.lower() != "classes.txt"]
    if labels:
        try:
            for path in labels:
                for line in path.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    parts = line.split()
                    if len(parts) != 5 or int(parts[0]) < 0:
                        raise ValueError()
                    [float(value) for value in parts[1:]]
            return "yolo"
        except (UnicodeError, ValueError):
            pass
    for path in root.rglob("*.json"):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (UnicodeError, ValueError):
            continue
        if isinstance(data, dict) and {"images", "annotations", "categories"} <= data.keys():
            return "coco"
        if isinstance(data, dict) and isinstance(data.get("objects"), list):
            return "datasetninja"
    if any(root.rglob("*.xml")):
        return "voc"
    raise ApiError(400, "invalid_gt", "Không nhận diện được định dạng GT trong ZIP")


def _gt_fields(ann: str, converted: bool, classes: Optional[list[str]], notice: str) -> dict:
    return {"ann_format": ann, "converted": converted, "classes": classes, "notice": notice}


def _read_classes(root: Path) -> Optional[list[str]]:
    path = root / "classes.txt"
    if not path.is_file():
        return None
    names = [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return names or None


def _measure(root: Path) -> tuple[int, float]:
    total = 0
    count = 0
    for path in root.rglob("*"):
        if path.is_file() and not any(part.startswith(".") for part in path.relative_to(root).parts):
            count += 1
            total += path.stat().st_size
    return count, round(total / (1024 * 1024), 2)


def _coco_json(root: Path) -> Path:
    found = [
        path
        for path in root.rglob("*.json")
        if path.is_file() and not any(part.startswith(".") for part in path.relative_to(root).parts)
    ]
    if len(found) != 1:
        raise ApiError(400, "invalid_gt", "ann_format=coco yêu cầu đúng 1 file .json trong GT upload")
    return found[0]


def _parse_geometry(value: Optional[str]) -> list[str]:
    if value is None or not str(value).strip():
        return ["rectangle"]
    parts = [part.strip() for part in str(value).replace(";", ",").split(",") if part.strip()]
    bad = [part for part in parts if part not in GEOMETRIES]
    if not parts or bad:
        raise ApiError(
            422,
            "invalid_params",
            "gt_geometry không hợp lệ",
            missing=[],
            invalid=[{"field": "gt_geometry", "reason": "chỉ nhận rectangle, polygon, line"}],
        )
    return parts
