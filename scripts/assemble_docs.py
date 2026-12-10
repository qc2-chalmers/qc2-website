#!/usr/bin/env python3
"""Put the calibration toolkit documentation together for the website.

Takes the Sphinx docs of bragi-quantum (docs/_build/html), built by the nightly
GitHub Actions workflow (.github/workflows/toolkit-docs.yml) after
strip_bloch_sphere.py took the Bloch-sphere widget out of their sources, and
writes them to ``toolkit-docs/``. The script fails, publishing nothing, if

  * anything of the Bloch-sphere widget is left in the pages, or
  * any file names a Chalmers host other than the public git.chalmers.se,
    so no internal address is ever published.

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

# What the Bloch-sphere widget leaves in a page: the panel's files, its buttons, the widget itself.
WIDGET = re.compile(rb"bloch-panel|data-bloch-preset|bloch-sphere-rs")
PAGE_EXT = {".html", ".txt"}  # the pages and the page sources shown by "Show source"
CHALMERS_HOST = re.compile(rb"[a-z0-9-]+(?:\.[a-z0-9-]+)*\.chalmers\.se", re.IGNORECASE)
PUBLIC_HOSTS = {b"git.chalmers.se"}


def problems(folder):
    """Each file of the build that must not be published, with the reason."""
    found = {}
    for f in sorted(folder.rglob("*")):
        if not f.is_file():
            continue
        name, data = str(f.relative_to(folder)), f.read_bytes()
        if f.name.startswith("bloch-panel.") or (f.suffix.lower() in PAGE_EXT and WIDGET.search(data)):
            found[name] = "Bloch-sphere widget"
        hosts = {h.lower() for h in CHALMERS_HOST.findall(data)} - PUBLIC_HOSTS
        if hosts:
            found[name] = ", ".join(sorted(h.decode() for h in hosts))
    return found


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    docs = Path(sys.argv[1]).resolve()
    if not (docs / "index.html").exists():
        sys.exit(f"No index.html in {docs}: build the docs first")

    tmp = Path(tempfile.mkdtemp()) / OUT_NAME
    shutil.copytree(docs, tmp, ignore=shutil.ignore_patterns(".buildinfo", ".doctrees"))

    found = problems(tmp)
    if found:
        sys.exit("Not published, because of what these files contain:\n"
                 + "\n".join(f"  {name}: {why}" for name, why in found.items()))

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    shutil.move(str(tmp), OUT_DIR)
    print(f"Docs written to {OUT_NAME}/")


if __name__ == "__main__":
    main()
