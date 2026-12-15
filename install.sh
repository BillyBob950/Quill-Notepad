#!/bin/bash
# Install script for Quill notepad on Kubuntu 26.04
set -e

echo "Installing dependencies..."
sudo apt update
sudo apt install -y python3 gir1.2-gtk-4.0 desktop-file-utils

echo "Installing application..."
APP_DIR="$HOME/.local/share/applications"
BIN_DIR="$HOME/.local/bin"

mkdir -p "$APP_DIR" "$BIN_DIR"

cp "$(dirname "$0")/quill.py" "$BIN_DIR/quill"
chmod +x "$BIN_DIR/quill"

# Desktop entry
cat > "$APP_DIR/quill.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Quill Notepad
Comment=A lightweight notepad
Exec=$BIN_DIR/quill
Icon=text-editor
Terminal=false
Categories=Utility;TextEditor;
Keywords=notepad;text;editor;
EOF

update-desktop-database "$APP_DIR" 2>/dev/null || true

echo "Done! Find 'Quill Notepad' in your app launcher, or run: quill"
