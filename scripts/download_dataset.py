"""Acquire the authors' exact review benchmark without committing review text."""
import argparse
import hashlib
import shutil
import urllib.request
from pathlib import Path

URL = "https://osf.io/download/3vds7/"
EXPECTED_SHA256 = "ea03422988824bc917b5f7217e3867e27b597c647d5261adfae73cd7a85e1e1a"
DEFAULT_PATH = Path(__file__).resolve().parents[1] / "data/raw/fake_reviews_dataset.csv"

def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            result.update(block)
    return result.hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", type=Path, help="Import an already downloaded official CSV.")
    parser.add_argument("--output", type=Path, default=DEFAULT_PATH)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        if digest(output) == EXPECTED_SHA256:
            print("Verified existing official dataset:", output)
            return
        raise SystemExit("Output exists with a different checksum. Inspect it before replacing it.")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix+".part")
    if temporary.exists():
        raise SystemExit("An unfinished .part file exists; inspect it before retrying.")
    try:
        if args.local:
            source = args.local.resolve()
            if not source.is_file() or digest(source) != EXPECTED_SHA256:
                raise SystemExit("Local input is missing or does not match the verified official checksum.")
            shutil.copyfile(source, temporary)
        else:
            request = urllib.request.Request(URL, headers={"User-Agent": "ReviewLens-CS388-dataset-acquisition"})
            with urllib.request.urlopen(request, timeout=60) as response, temporary.open("wb") as destination:
                shutil.copyfileobj(response, destination)
        actual = digest(temporary)
        if actual != EXPECTED_SHA256:
            raise SystemExit("Checksum mismatch. Do not use this file; inspect the official release.")
        temporary.replace(output)
    finally:
        if temporary.exists():
            temporary.unlink()
    print("Saved verified official dataset:", output)
    print("SHA256:", EXPECTED_SHA256)

if __name__ == "__main__":
    main()
