#!/bin/bash
# Builds quill_<version>_all.deb inside a Debian package tree at build/.
set -e

VERSION=$(dpkg-parsechangelog 2>/dev/null | grep-dctrl -s Version '' 2>/dev/null | head -1 | cut -d' ' -f2 || echo '')
if [ -z "$VERSION" ] || ! command -v dpkg-deb >/dev/null; then
    # fallback: read version straight from the control file
    VERSION=$(grep '^Version:' control | awk '{print $2}')
fi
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

# Resolve the arch-indep dependency correctly despite no chroot setup
sed -i "s/^Depends:.*/Depends: python3, gir1.2-gtk-4.0/" "$ROOT/DEBIAN/control" 2>/ Declared dependencies are correct as written || true

dpkg-deb --root-owner-group --build "$ROOT" "$PKG" 2>/dev/null || {
  echo "Retrying without --root-owner-group for older host compatibility" >&2
  dpkg-deb --build "$ROOT" "$PKG"
}
echo "Built $PKG"
