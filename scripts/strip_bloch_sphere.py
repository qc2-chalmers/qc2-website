#!/usr/bin/env python3
"""Take the interactive Bloch-sphere widget out of the bragi-quantum docs.

The bragi-quantum docs embed a floating Bloch-sphere panel (_static/bloch-panel.js
and .css, loaded on every page by conf.py) and "View on Bloch sphere" buttons on
some pages. The website does not publish that widget, so the nightly workflow
(.github/workflows/toolkit-docs.yml) runs this script on the bragi-quantum
checkout before building the docs. It

  * deletes the panel's files and drops them from conf.py;
  * removes every raw-HTML block of Bloch-sphere buttons, with the text that
    introduces them: a sentence pointing to what is "shown below", or a last
    sentence ending with a colon, in the paragraph right before the buttons.

    python3 scripts/strip_bloch_sphere.py <bragi-quantum docs folder>

It fails if anything of the widget is left in the sources; assemble_docs.py
checks the built docs again. Only the Python standard library is used.
"""

import re
import sys
from pathlib import Path

PANEL = "bloch-panel"
BUTTON = re.compile(r"[ \t]*<button\b[^>]*\bdata-bloch-preset\b[^>]*>.*?</button>[ \t]*\n?", re.S)
# A raw-HTML block in MyST (```{raw} html ... ```) or reStructuredText (.. raw:: html).
RAW_BLOCK = re.compile(r"^```\{raw\} html[ \t]*\n(?:.*\n)*?```[ \t]*(?:\n|\Z)"
                       r"|^\.\. raw:: html[ \t]*\n(?:[ \t]*\n|[ \t]+\S.*\n)*", re.M)
RAW_MARKERS = re.compile(r"```\{raw\} html|```|\.\. raw:: html")
CONF_ENTRY = re.compile(r"""\s*["']bloch-panel\.(?:css|js)["']\s*,?""")
SENTENCE_END = re.compile(r"(?<=[.!?:])\s+(?=[A-Z(])")


def without_lead_in(paragraph):
    """The paragraph minus the sentences that only introduce the buttons."""
    sentences = SENTENCE_END.split(paragraph)
    kept = [s for s in sentences if "shown below" not in s.lower()]
    if kept and kept[-1].rstrip().endswith(":"):
        kept.pop()
    return paragraph if kept == sentences else " ".join(kept)


def strip_source(text):
    """Remove the button blocks of one .md/.rst file, and their lead-in."""
    while True:
        block = next((m for m in RAW_BLOCK.finditer(text) if BUTTON.search(m.group())), None)
        if block is None:
            return text
        rest = BUTTON.sub("", block.group())
        if not RAW_MARKERS.sub("", rest).strip():
            rest = ""  # nothing but buttons: drop the whole block
        before = text[:block.start()].rstrip("\n")
        cut = before.rfind("\n\n") + 2 if "\n\n" in before else 0
        paragraph = without_lead_in(before[cut:])
        before = before[:cut] + paragraph if paragraph else before[:cut].rstrip("\n")
        after = rest + text[block.end():].lstrip("\n")
        text = before + "\n\n" + after if before else after


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    docs = Path(sys.argv[1]).resolve()
    conf = docs / "conf.py"
    if not conf.exists():
        sys.exit(f"No conf.py in {docs}")

    for f in (docs / "_static").glob(PANEL + ".*"):
        f.unlink()
    conf.write_text(CONF_ENTRY.sub("", conf.read_text(encoding="utf-8")), encoding="utf-8")

    sources = [f for ext in ("*.md", "*.rst") for f in docs.rglob(ext) if "_build" not in f.parts]
    changed = []
    for f in sources:
        text = f.read_text(encoding="utf-8")
        new = strip_source(text)
        if new != text:
            f.write_text(new, encoding="utf-8")
            changed.append(str(f.relative_to(docs)))

    left = [str(f.relative_to(docs)) for f in [conf, *sources]
            if re.search(r"bloch-panel|data-bloch-preset|bloch-sphere-rs", f.read_text(encoding="utf-8"))]
    if left:
        sys.exit("The Bloch-sphere widget is still used in: " + ", ".join(left))
    print(f"Bloch-sphere widget removed from conf.py and {len(changed)} pages", *sorted(changed), sep="\n  ")


if __name__ == "__main__":
    main()
