#!/bin/sh
# Downloads the toolkit docs built by the nightly GitHub Actions workflow
# (.github/workflows/toolkit-docs.yml) into toolkit-docs/. Run by the Vercel
# build (vercel.json); if it fails, docs_placeholder.sh writes a placeholder.
set -e

REPO="${VERCEL_GIT_REPO_OWNER:-qc2-chalmers}/${VERCEL_GIT_REPO_SLUG:-qc2-website}"
URL="https://github.com/$REPO/releases/download/toolkit-docs/toolkit-docs.tar.gz"

tmp=$(mktemp -d)
curl -fsSL --retry 3 -o "$tmp/docs.tar.gz" "$URL"
tar -xzf "$tmp/docs.tar.gz" -C "$tmp"
test -s "$tmp/toolkit-docs/index.html"
rm -rf toolkit-docs
mv "$tmp/toolkit-docs" toolkit-docs
rm -rf "$tmp"
echo "Toolkit docs downloaded from $URL"
