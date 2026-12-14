"""Bounded plain TAR inspection only. Never expand layers or extract paths."""
import json
import tarfile
from pathlib import PurePosixPath

LIMIT = 16 * 1024**2


def inspect_tar(path):
    files = {}
    with path.open("rb") as f:
        size = path.stat().st_size
        for _ in range(1024):
            block = f.read(512)
            if block == bytes(512):
                if f.read(512) != bytes(512) or any(f.read()):
                    raise ValueError("Invalid TAR trailer")
                break
            entry = tarfile.TarInfo.frombuf(block, "utf-8", "strict")
            name = entry.name
            if (not name or name.startswith("/") or ".." in PurePosixPath(name).parts
                    or ":" in name or "\\" in name or name in files or entry.size < 0
                    or entry.type not in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE)
                    or f.tell() + entry.size > size):
                raise ValueError("Invalid TAR entry")
            if not entry.isdir():
                files[name] = f.tell(), entry.size
            f.seek((entry.size + 511) // 512 * 512, 1)
        else:
            raise ValueError("Too many entries")

        def metadata(name):
            offset, length = files[name]
            if length > 65536:
                raise ValueError("Metadata too large")
            f.seek(offset)
            return json.loads(f.read(length))

        manifest = metadata("manifest.json")
        if not isinstance(manifest, list) or len(manifest) != 1:
            raise ValueError("Expected one image")
        item = manifest[0]
        config = metadata(item["Config"])
        layers = item["Layers"]
        if (config["os"] != "linux" or config["architecture"] not in ("amd64", "arm64")
                or not isinstance(layers, list) or not layers or len(layers) > 128
                or any(not isinstance(layer, str) or layer not in files
                       or layer in ("manifest.json", item["Config"]) or files[layer][1] == 0
                       for layer in layers)):
            raise ValueError("Invalid platform or layers")
        return config["architecture"], len(layers)
