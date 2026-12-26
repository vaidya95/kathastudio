"""Fetch the small tessdata_fast 4.1.0 files during installation only."""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent / "tessdata"
HASHES = {
    "eng": "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
    "hin": "4c73ffc59d497c186b19d1e90f5d721d678ea6b2e277b719bee4e2af12271825",
    "mar": "0ba3f2d116972e72fe9e176bc84c38e81dfb6670f4ed1f7f6c8e16a27da7cb61",
}

if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    for lang, digest in HASHES.items():
        path = ROOT / f"{lang}.traineddata"
        if path.exists() and sha256(path.read_bytes()).hexdigest() == digest:
            continue
        with urlopen(f"https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/4.1.0/{path.name}",
                     timeout=60) as response:
            data = response.read()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"Checksum mismatch for {lang}")
        path.write_bytes(data)
    print("Verified English, Hindi and Marathi language files.")
