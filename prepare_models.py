"""Download and verify the shared Qwen checkpoint used by Docker Compose."""

import hashlib
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

FILENAME = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
REVISION = "91cad51170dc346986eccefdc2dd33a9da36ead9"
SHA256 = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
URL = f"https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/{REVISION}/{FILENAME}"


def prepare(model_directory):
    path = model_directory / FILENAME
    model_directory.mkdir(exist_ok=True)
    if path.exists():
        with path.open("rb") as existing:
            checksum = hashlib.file_digest(existing, "sha256").hexdigest()
        if checksum != SHA256:
            raise ValueError(f"Checksum mismatch for {path}. Move the invalid file aside and rerun.")
        return path

    print(f"Downloading {FILENAME} (1.1 GB)", flush=True)
    checksum = hashlib.sha256()
    temporary = tempfile.NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False)
    partial = Path(temporary.name)
    try:
        with temporary as download:
            with urlopen(URL, timeout=60) as response:
                while chunk := response.read(1024 * 1024):
                    checksum.update(chunk)
                    download.write(chunk)
        if checksum.hexdigest() != SHA256:
            raise ValueError("Downloaded checkpoint failed SHA-256 verification")
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)
    return path


if __name__ == "__main__":
    try:
        print(f"Verified {prepare(Path(__file__).resolve().parent / 'models')}")
    except (OSError, ValueError) as exc:
        sys.exit(f"Model setup failed: {exc}")
