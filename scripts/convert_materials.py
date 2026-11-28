"""Convert a local source document with Microsoft MarkItDown and record provenance."""
import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    output = args.output.resolve()
    if not source.is_file():
        parser.error("Source must be an existing local file; URLs are not accepted.")
    if source == output:
        parser.error("Output must differ from the source.")
    from markitdown import MarkItDown
    converter = MarkItDown(enable_plugins=False)
    result = converter.convert_local(str(source))
    content = result.markdown
    if not content.strip():
        raise SystemExit("Conversion returned empty text; inspect the source and optional dependencies.")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(content, encoding="utf-8")
    manifest = {
        "source_name": source.name,
        "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "output_name": output.name,
        "output_sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
        "converter": "microsoft/markitdown",
        "version": version("markitdown"),
        "method": "convert_local",
        "plugins_enabled": False,
        "characters": len(content),
        "note": "Searchable extraction; the original document is authoritative."
    }
    output.with_suffix(".manifest.json").write_text(json.dumps(manifest, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(manifest, indent=2))

if __name__ == "__main__":
    main()
