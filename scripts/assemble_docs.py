#!/usr/bin/env python3
"""Put the calibration toolkit documentation together for the website.

Takes two local builds, made by the nightly GitHub Actions workflow
(.github/workflows/toolkit-docs.yml) from the public repositories:

  * the Sphinx docs of bragi-quantum        (docs/_build/html)
  * the interactive Bloch-sphere widget     (bloch-sphere-rs, built with trunk)

and writes them to ``toolkit-docs/``, with the widget in ``toolkit-docs/_ext/``.
The docs load the widget from an absolute address outside the website; it is
rewritten to the copy served by the website. The script then fails if any file
still names a Chalmers host other than the public git.chalmers.se, so no
internal address is ever published.

    python3 scripts/assemble_docs.py <docs html folder> <widget dist folder>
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
WIDGET_DIR = "_ext/bloch-sphere-rs/"

# Any absolute address of a bloch-sphere-rs/ folder is where the docs load the
# widget from; links to the public repository are left alone.
WIDGET_URL = re.compile(r"https?://(?!git\.chalmers\.se/)[^\s\"'`<>()]+/bloch-sphere-rs/")
CHALMERS_HOST = re.compile(rb"[a-z0-9-]+(?:\.[a-z0-9-]+)*\.chalmers\.se", re.IGNORECASE)
PUBLIC_HOSTS = {b"git.chalmers.se"}
TEXT_EXT = {".html", ".css", ".js", ".txt", ".json", ".xml", ".map"}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    docs, widget = (Path(a).resolve() for a in sys.argv[1:])
    for folder in (docs, widget):
        if not (folder / "index.html").exists():
            sys.exit(f"No index.html in {folder}: build it first")

    tmp = Path(tempfile.mkdtemp()) / OUT_NAME
    shutil.copytree(docs, tmp, ignore=shutil.ignore_patterns(".buildinfo", ".doctrees"))
    shutil.copytree(widget, tmp / WIDGET_DIR)

    # Site-absolute URL: the widget is opened in an iframe by a script, and
    # scripts resolve relative URLs against the page, not against themselves.
    for f in tmp.rglob("*"):
        if f.is_file() and f.suffix.lower() in TEXT_EXT:
            text = f.read_text(encoding="utf-8", errors="replace")
            new = WIDGET_URL.sub(f"/{OUT_NAME}/{WIDGET_DIR}", text)
            if new != text:
                f.write_text(new, encoding="utf-8")

    leaks = {}
    for f in sorted(tmp.rglob("*")):
        if f.is_file():
            hosts = {h.lower() for h in CHALMERS_HOST.findall(f.read_bytes())} - PUBLIC_HOSTS
            if hosts:
                leaks[str(f.relative_to(tmp))] = ", ".join(sorted(h.decode() for h in hosts))
    if leaks:
        sys.exit("Non-public Chalmers hosts are still referenced in:\n"
                 + "\n".join(f"  {name}: {hosts}" for name, hosts in leaks.items()))

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    shutil.move(str(tmp), OUT_DIR)
    print(f"Docs and Bloch-sphere widget written to {OUT_NAME}/")


if __name__ == "__main__":
    main()
