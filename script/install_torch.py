#!/usr/bin/env python3
"""Tự động cài PyTorch.

Mặc định: cài bản CUDA (GPU).
Ép CPU:   thêm flag --cpu.

Tự động chọn cu124/cu121/cu118 dựa trên driver NVIDIA nếu có,
fallback cu124 nếu không detect được driver (vẫn cố cài GPU).

Xử lý các tình huống thực tế:
  - Ghi đè bản CPU cũ (--force-reinstall --no-cache-dir).
  - Retry khi mạng rớt (--timeout 600 --retries 5).
  - Fallback mirror khi download.pytorch.org reset kết nối.
  - Verify sau cài (bắt buộc __version__ chứa '+cu' nếu cài GPU).

Cách dùng:
    python install_torch.py                  # mặc định GPU
    python install_torch.py --cpu            # ép CPU
    python install_torch.py --dry-run
    python install_torch.py --force-cu121
    python install_torch.py --no-mirror
    python install_torch.py --uninstall-only
"""

from __future__ import annotations

import os
from pathlib import Path
import argparse
import json
import re
import shutil
import subprocess
import sys
from typing import Optional


# (tên wheel index, driver major tối thiểu) — sắp xếp mới → cũ
CUDA_BUILDS: list[tuple[str, int]] = [
    ("cu124", 550),
    ("cu121", 530),
    ("cu118", 520),
]

# This bootstrap command runs before the project's dependencies are installed.
for filename in (".env", ".env.example"):
    path = Path(__file__).resolve().parents[1] / filename
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, _, value = line.partition("=")
            if key.strip() in ("TORCH_INDEX_BASE", "TORCH_MIRROR_BASE"):
                os.environ.setdefault(key.strip(), value.strip().strip(chr(34) + chr(39)))

OFFICIAL_URL_TEMPLATE = os.environ["TORCH_INDEX_BASE"].rstrip("/") + "/{index}"
MIRROR_URL_TEMPLATE = os.environ["TORCH_MIRROR_BASE"].rstrip("/") + "/{index}/simple"

DRIVER_RE = re.compile(r"Driver Version:\s*(\d+)\.(\d+)")


# --------------------------------------------------------------------------- #
#  Helpers
# --------------------------------------------------------------------------- #
def run(cmd: list[str], check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def detect_nvidia_gpu() -> Optional[int]:
    """Trả về major driver version nếu có GPU NVIDIA, None nếu không."""
    if shutil.which("nvidia-smi") is None:
        return None
    try:
        result = run(["nvidia-smi"])
    except OSError:
        return None
    if result.returncode != 0:
        return None
    match = DRIVER_RE.search(result.stdout)
    if match is None:
        return None
    return int(match.group(1))


def pick_build(driver_major: int) -> str:
    for name, min_driver in CUDA_BUILDS:
        if driver_major >= min_driver:
            return name
    print(
        f"[WARNING] Driver major {driver_major} quá cũ. "
        f"Thử cu118 (cần driver >= 520). Nếu lỗi, hãy cập nhật driver NVIDIA.",
        file=sys.stderr,
    )
    return "cu118"


def installed_torch_info() -> dict:
    code = (
        "import json\n"
        "try:\n"
        "    import torch\n"
        "    print(json.dumps({\n"
        "        'installed': True,\n"
        "        'version': torch.__version__,\n"
        "        'cuda_version': torch.version.cuda,\n"
        "        'cuda_available': torch.cuda.is_available(),\n"
        "        'device': (torch.cuda.get_device_name(0)\n"
        "                   if torch.cuda.is_available() else 'CPU'),\n"
        "    }))\n"
        "except Exception as e:\n"
        "    print(json.dumps({'installed': False, 'error': repr(e)}))\n"
    )
    result = run([sys.executable, "-c", code])
    if result.returncode != 0:
        return {"installed": False, "error": result.stderr.strip()}
    try:
        return json.loads(result.stdout.strip().splitlines()[-1])
    except Exception:
        return {"installed": False, "error": "Không parse được output verify"}


def uninstall_torch_stack() -> bool:
    print("[INFO] Gỡ bản torch cũ (nếu có)...")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "uninstall", "-y",
         "torch", "torchvision", "torchaudio"],
    )
    return result.returncode == 0


def build_pip_command(index: str, index_url: str) -> list[str]:
    return [
        sys.executable, "-m", "pip", "install",
        "torch", "torchvision", "torchaudio",
        "--index-url", index_url,
        "--force-reinstall",
        "--no-cache-dir",
        "--timeout", "600",
        "--retries", "5",
        "--progress-bar", "on",
    ]


def try_install(index: str, index_url: str) -> bool:
    cmd = build_pip_command(index, index_url)
    print(f"[INFO] Lệnh: {' '.join(cmd)}")
    print(f"[INFO] Đang cài từ: {index_url}")
    print("[INFO] Có thể mất 5-15 phút do dung lượng lớn...\n")
    result = subprocess.run(cmd)
    return result.returncode == 0


# --------------------------------------------------------------------------- #
#  Verify
# --------------------------------------------------------------------------- #
def verify_install(expected_cuda: bool) -> bool:
    info = installed_torch_info()
    if not info.get("installed"):
        print(f"[ERROR] Không import được torch: {info.get('error')}",
              file=sys.stderr)
        return False

    version = str(info.get("version", "?"))
    cuda_avail = bool(info.get("cuda_available"))

    print("\n[INFO] Kiểm tra sau khi cài:")
    print(f"       torch          : {version}")
    print(f"       cuda_built     : {info.get('cuda_version')}")
    print(f"       cuda_available : {cuda_avail}")
    print(f"       device         : {info.get('device')}")

    if expected_cuda:
        if "+cu" not in version:
            print(
                "[ERROR] Bản cài không phải CUDA (không có '+cu' trong version). "
                "Có thể pip vẫn dùng cache/site-packages cũ. "
                "Thử: python install_torch.py --force-cu124",
                file=sys.stderr,
            )
            return False
        if not cuda_avail:
            print(
                "[ERROR] Đã cài bản CUDA nhưng torch.cuda.is_available() = False.\n"
                "        Kiểm tra: (1) driver NVIDIA đã cài chưa? "
                "(2) chạy 'nvidia-smi' xem có OK?\n"
                "        (3) WSL/container thiếu GPU passthrough?\n"
                "        Nếu không có GPU, chạy lại với --cpu.",
                file=sys.stderr,
            )
            return False

    print("[OK] Cài đặt thành công.")
    return True


# --------------------------------------------------------------------------- #
#  Quyết định index
# --------------------------------------------------------------------------- #
def decide_index(args: argparse.Namespace) -> tuple[str, str, bool]:
    """
    Trả về (index, lý do, expected_cuda).
    - args.cpu=True            → ("cpu", ..., False)
    - args.force_cuXXX         → ("cuXXX", ..., True)
    - mặc định (không --cpu)   → cài GPU, tự chọn build theo driver
    """
    if args.cpu:
        return "cpu", "flag --cpu", False

    if args.force_cu124:
        return "cu124", "flag --force-cu124", True
    if args.force_cu121:
        return "cu121", "flag --force-cu121", True
    if args.force_cu118:
        return "cu118", "flag --force-cu118", True

    # Mặc định = GPU
    driver_major = detect_nvidia_gpu()
    if driver_major is None:
        print(
            "[WARNING] Không phát hiện GPU NVIDIA qua nvidia-smi. "
            "Vẫn thử cài cu124 (mặc định GPU). "
            "Nếu verify fail, chạy lại với --cpu.",
            file=sys.stderr,
        )
        return "cu124", "mặc định GPU (không detect được driver)", True

    build = pick_build(driver_major)
    return build, f"mặc định GPU, driver major={driver_major}", True


# --------------------------------------------------------------------------- #
#  Main
# --------------------------------------------------------------------------- #
def main() -> int:
    parser = argparse.ArgumentParser(
        description="Cài PyTorch. Mặc định cài GPU (CUDA). "
                    "Dùng --cpu để ép bản CPU."
    )
    parser.add_argument(
        "--cpu", "--force-cpu", dest="cpu", action="store_true",
        help="Ép cài bản CPU (mặc định: GPU/CUDA)",
    )
    parser.add_argument("--force-cu124", action="store_true",
                        help="Ép cu124, bỏ qua auto-detect")
    parser.add_argument("--force-cu121", action="store_true",
                        help="Ép cu121")
    parser.add_argument("--force-cu118", action="store_true",
                        help="Ép cu118")
    parser.add_argument("--dry-run", action="store_true",
                        help="Chỉ in kế hoạch, không thực thi")
    parser.add_argument("--no-mirror", action="store_true",
                        help="Không fallback mirror")
    parser.add_argument("--uninstall-only", action="store_true",
                        help="Chỉ gỡ bản cũ rồi thoát")
    args = parser.parse_args()

    # 1) Quyết định index
    index, reason, expected_cuda = decide_index(args)
    print(f"[INFO] Chọn bản PyTorch: {index}  ({reason})")

    # 2) In trạng thái hiện tại
    current = installed_torch_info()
    if current.get("installed"):
        print(f"[INFO] Hiện đang có torch: {current.get('version')} "
              f"(cuda_built={current.get('cuda_version')})")

    # 3) --uninstall-only
    if args.uninstall_only:
        return 0 if uninstall_torch_stack() else 1

    # 4) --dry-run
    if args.dry_run:
        official = OFFICIAL_URL_TEMPLATE.format(index=index)
        print("\n[INFO] Kế hoạch cài (dry-run):")
        print(f"       1) pip uninstall -y torch torchvision torchaudio")
        print(f"       2) {sys.executable} -m pip install torch torchvision "
              f"torchaudio \\\n"
              f"            --index-url {official} \\\n"
              f"            --force-reinstall --no-cache-dir "
              f"--timeout 600 --retries 5")
        if expected_cuda and not args.no_mirror:
            print(f"       3) Fallback mirror nếu mạng reset: "
                  f"{MIRROR_URL_TEMPLATE.format(index=index)}")
        print("[OK] --dry-run: không thực thi.")
        return 0

    # 5) Gỡ bản cũ
    if not uninstall_torch_stack():
        print("[ERROR] Gỡ bản cũ thất bại. Kiểm tra process đang giữ file "
              "hoặc chạy với quyền admin.", file=sys.stderr)
        return 1

    # 6) Cài từ server chính thức
    official_url = OFFICIAL_URL_TEMPLATE.format(index=index)
    ok = try_install(index, official_url)

    # 7) Fallback mirror nếu fail và là CUDA
    if not ok and expected_cuda and not args.no_mirror:
        print("\n[WARNING] Cài từ server chính thức thất bại.")
        mirror_url = MIRROR_URL_TEMPLATE.format(index=index)
        print(f"[INFO] Thử lại với mirror: {mirror_url}")
        ok = try_install(index, mirror_url)

    if not ok:
        print("\n[ERROR] Cài đặt thất bại sau tất cả các lần thử.",
              file=sys.stderr)
        if expected_cuda:
            print(
                "\n[GỢI Ý KHẮC PHỤC]\n"
                f"  1) Tải thủ công .whl từ {official_url}"
                " rồi:\n"
                "     pip install <torch.whl> <torchvision.whl> "
                "<torchaudio.whl> --force-reinstall\n"
                "  2) Chạy tạm bằng CPU:\n"
                "     python install_torch.py --cpu",
                file=sys.stderr,
            )
        else:
            print("  Kiểm tra kết nối mạng và thử lại.", file=sys.stderr)
        return 1

    # 8) Verify
    if not verify_install(expected_cuda):
        if expected_cuda:
            print(
                "\n[GỢI Ý] Nếu không sửa được CUDA ngay, chạy tạm CPU:\n"
                "        python install_torch.py --cpu",
                file=sys.stderr,
            )
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())