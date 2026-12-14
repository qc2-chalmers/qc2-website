#!/usr/bin/env python3
"""Put the calibration toolkit documentation together for the website.

Takes the Sphinx docs of bragi-quantum (docs/_build/html), built by the nightly
GitHub Actions workflow (.github/workflows/toolkit-docs.yml), and writes them to
``toolkit-docs/``. The docs embed the interactive Bloch-sphere widget, which they
load from the absolute address of its hosted copy (a bloch-sphere-rs/ folder);
that address is published unchanged. The script fails, publishing nothing, if
any file names a Chalmers host other than the public git.chalmers.se outside
that address, so no other internal address is ever published.

    python3 scripts/assemble_docs.py <docs html folder>
    python3 -m http.server   # then open http://localhost:8000/toolkit-docs/

Only the Python standard library is used.
"""

import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_NAME = "toolkit-docs"
OUT_DIR = ROOT / OUT_NAME

# Any absolute address of a bloch-sphere-rs/ folder is where the docs load the
# widget from, and may be published.
WIDGET_URL = re.compile(rb"https?://[^\s\"'`<>()]+/bloch-sphere-rs/")
CHALMERS_HOST = re.compile(rb"[a-z0-9-]+(?:\.[a-z0-9-]+)*\.chalmers\.se", re.IGNORECASE)
PUBLIC_HOSTS = {b"git.chalmers.se"}


def leaks(folder):
    """Each file of the build that names a non-public Chalmers host, with the hosts."""
    found = {}
    for f in sorted(folder.rglob("*")):
        if not f.is_file():
            continue
        data = WIDGET_URL.sub(b"", f.read_bytes())
        hosts = {h.lower() for h in CHALMERS_HOST.findall(data)} - PUBLIC_HOSTS
        if hosts:
            found[str(f.relative_to(folder))] = ", ".join(sorted(h.decode() for h in hosts))
    return found


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    docs = Path(sys.argv[1]).resolve()
    if not (docs / "index.html").exists():
        sys.exit(f"No index.html in {docs}: build the docs first")

    tmp = Path(tempfile.mkdtemp()) / OUT_NAME
    shutil.copytree(docs, tmp, ignore=shutil.ignore_patterns(".buildinfo", ".doctrees"))

    found = leaks(tmp)
    if found:
        sys.exit("Non-public Chalmers hosts are still referenced in:\n"
                 + "\n".join(f"  {name}: {hosts}" for name, hosts in found.items()))

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    shutil.move(str(tmp), OUT_DIR)
    print(f"Docs, with the Bloch-sphere widget, written to {OUT_NAME}/")


if __name__ == "__main__":
    main()
