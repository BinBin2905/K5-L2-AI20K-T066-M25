"""Local configuration shared by API, landing server and CLI tools."""
import os
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
for filename in (".env", ".env.example"):
    load_dotenv(ROOT / filename, encoding="utf-8-sig")


def origin(key):
    value = os.environ[key].strip().rstrip("/")
    url = urlsplit(value)
    if (url.scheme != "http" or not url.hostname or not url.port or url.path
            or url.query or url.fragment or url.username is not None):
        raise ValueError(f"{key} must be an HTTP origin with an explicit port")
    return url


def cors_origins():
    frontend = origin("FRONTEND_URL")
    allowed = [frontend.geturl()]
    if frontend.hostname in ("127.0.0.1", "localhost"):
        alias = "localhost" if frontend.hostname == "127.0.0.1" else "127.0.0.1"
        allowed.append(frontend._replace(netloc=f"{alias}:{frontend.port}").geturl())
    allowed.extend(item.strip().rstrip("/") for item in os.environ["CORS_EXTRA_ORIGINS"].split(",") if item.strip())
    return allowed
