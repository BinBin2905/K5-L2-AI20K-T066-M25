"""Start the main Compose project with its CUDA worker and trusted Image Manager."""
import argparse
import os
from pathlib import Path
import re
import secrets
import subprocess

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"
KEYS = ("M25_MANAGER_KEY", "M25_SUBMIT_KEY", "M25_REVIEW_KEY")


def prepare_keys():
    missing = [name for name in KEYS if name not in os.environ]
    values = {name: os.environ[name] if name in os.environ else secrets.token_hex(32) for name in KEYS}
    if len(set(values.values())) != 3 or any(len(key) < 32 for key in values.values()):
        raise SystemExit("Cần ba khóa khác nhau, mỗi khóa ít nhất 32 ký tự. Kiểm tra .env.")
    if missing:
        with ENV.open("a", encoding="utf-8") as file:
            file.write("\n" + "".join(f"{name}={values[name]}\n" for name in missing))
        os.environ.update(values)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("up", "submit", "review"))
    parser.add_argument("-p", "--project", help="Tên project Docker Compose đang dùng")
    args = parser.parse_args()
    load_dotenv(ENV, encoding="utf-8-sig")
    if args.action != "up":
        key = os.getenv(f"M25_{args.action.upper()}_KEY")
        if not key:
            raise SystemExit("Chưa cấu hình khóa cho vai trò này.")
        subprocess.run(["clip.exe"], input=key.encode("utf-16le"), check=True)
        return

    if not args.project:
        parser.error("Chỉ định -p với tên project hiện tại để tránh chạy trùng backend.")
    compose = ["docker", "compose", "-p", args.project]
    for file in ("compose.yaml", "compose.gpu.yaml", "compose.dynamic.yaml"):
        compose.extend(["-f", file])

    if os.getenv("M25_QWEN_MODEL") or (ROOT / "workspace/qwen/Qwen3-1.7B-Q8_0.gguf").is_file():
        compose.extend(["-f", "compose.qwen-local.yaml"])

    image = os.getenv("M25_FIXTURE_IMAGE") or subprocess.check_output(
        ["docker", "build", "--provenance=false", "-q", "examples/custom_model_api"],
        cwd=ROOT, text=True,
    ).strip()
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image):
        raise SystemExit("M25_FIXTURE_IMAGE phải là Image ID đầy đủ.")
    os.environ["M25_FIXTURE_IMAGE"] = image
    print(f"Image ID: {image}", flush=True)
    prepare_keys()
    subprocess.run([*compose, "config", "--quiet"], cwd=ROOT, check=True)
    subprocess.run([*compose, "up", "-d", "--build", "--wait"], cwd=ROOT, check=True)
    port = os.getenv("M25_API_PORT") or "8000"
    with httpx.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False, timeout=10) as api:
        health = api.get("/health").raise_for_status().json()
        mode = api.get("/image-submissions/availability").raise_for_status().json()["mode"]
    print("GPU:", health["gpu_name"], "| Image Manager:", mode)
    if not health["cuda_available"] or mode != "docker":
        raise SystemExit("CUDA hoặc Docker Images chưa sẵn sàng.")


if __name__ == "__main__":
    main()
