#!/bin/bash
# Builds quill_<version>_all.deb inside a Debian package tree at build/.
set -e

# Read the version straight from the control file (single source of truth).
VERSION=$(awk '/^Version:/ {print $2}' control)
PKG="quill_${VERSION}_all.deb"

ROOT="build/debian"
rm -rf build
mkdir -p "$ROOT/DEBIAN" \
         "$ROOT/usr/bin" \
         "$ROOT/usr/share/applications" \
         "$ROOT/usr/share/icons/hicolor/scalable/apps"

cp ../quill.py "$ROOT/usr/bin/quill"
chmod 755 "$ROOT/usr/bin/quill"
cp quill.desktop "$ROOT/usr/share/applications/quill.desktop"
cp ../assets/quill.svg "$ROOT/usr/share/icons/hicolor/scalable/apps/quill.svg"

cp control "$ROOT/DEBIAN/control"
cp postinst "$ROOT/DEBIAN/postinst"
chmod 755 "$ROOT/DEBIAN/postinst"

dpkg-deb --root-owner-group --build "$ROOT" "$PKG" 2>/dev/null || {
  echo "Retrying without --root-owner-group for older host compatibility" >&2
  dpkg-deb --build "$ROOT" "$PKG"
}
echo "Built $PKG"
