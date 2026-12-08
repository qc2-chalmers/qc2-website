#!/usr/bin/env python3
"""Put the calibration toolkit documentation together for the website.

Takes two local builds, made by the nightly GitHub Actions workflow
(.github/workflows/toolkit-docs.yml) from the public repositories:

  * the Sphinx docs of bragi-quantum        (docs/_build/html)
  * the interactive Bloch-sphere widget     (bloch-sphere-rs, built with trunk)

and writes them to ``toolkit-docs/``, with the widget in ``toolkit-docs/_ext/``.
The docs load the widget from the group's file share; that address is rewritten
to the copy served by the website, and the script fails if any reference to the
share is left, so it never appears on the published site.

    python3 scripts/assemble_docs.py <docs html folder> <widget dist folder>
    python3 -m http.server   # then open http://localhost:8000/toolkit-docs/

Only the Python standard library is used.
"""

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_NAME = "toolkit-docs"
OUT_DIR = ROOT / OUT_NAME
WIDGET_DIR = "_ext/bloch-sphere-rs/"

# Where the docs expect the widget, and the host that must not be published.
WIDGET_SOURCE_URL = "https://webfiles.portal.chalmers.se/qt-white/bloch-sphere-rs/"
FORBIDDEN = ("webfiles.portal.chalmers.se", "qt-white")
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
            new = text.replace(WIDGET_SOURCE_URL, f"/{OUT_NAME}/{WIDGET_DIR}")
            if new != text:
                f.write_text(new, encoding="utf-8")

    leaks = sorted(str(f.relative_to(tmp)) for f in tmp.rglob("*") if f.is_file()
                   and any(word.encode() in f.read_bytes() for word in FORBIDDEN))
    if leaks:
        sys.exit("The file share is still referenced in: " + ", ".join(leaks))

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    shutil.move(str(tmp), OUT_DIR)
    print(f"Docs and Bloch-sphere widget written to {OUT_NAME}/")


if __name__ == "__main__":
    main()
