"""Explicit, resumable download of the approved Qwen3 CPU model."""
from hashlib import file_digest
from pathlib import Path
from urllib.request import Request, urlopen

MODEL = Path(__file__).resolve().parent / "models" / "Qwen3-1.7B-Q4_K_M.gguf"
SIZE = 1107409472
SHA = "b139949c5bd74937ad8ed8c8cf3d9ffb1e99c866c823204dc42c0d91fa181897"


def verify(path):
    with path.open("rb") as data:
        if file_digest(data, "sha256").hexdigest() != SHA:
            raise ValueError("Incorrect model checksum. Check the file before retrying.")


if __name__ == "__main__":
    MODEL.parent.mkdir(exist_ok=True)
    if not MODEL.exists():
        part = MODEL.with_suffix(".partial")
        start = part.stat().st_size if part.exists() else 0
        while start < SIZE:
            end = min(start + 128 * 1024**2, SIZE) - 1
            request = Request("https://huggingface.co/unsloth/Qwen3-1.7B-GGUF/resolve/main/" +
                              MODEL.name + f"?download=true&offset={start}",
                              headers={"Range": f"bytes={start}-{end}"})
            with urlopen(request, timeout=45) as response:
                if response.headers.get("Content-Range") != f"bytes {start}-{end}/{SIZE}":
                    raise ValueError("Unexpected model size. Stopping download.")
                with part.open("ab") as out:
                    while chunk := response.read(1024 * 1024):
                        out.write(chunk)
            start = part.stat().st_size
            print(start, flush=True)
        verify(part)
        part.rename(MODEL)
    verify(MODEL)
    print("Model verified.")
