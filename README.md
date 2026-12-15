# Quill Notepad

A lightweight notepad app for Kubuntu 26.04, written in Python 3 with GTK 4.

## Features

- Create, open, edit and save plain-text files
- Standard shortcuts: Ctrl+N (new), Ctrl+O (open), Ctrl+S (save)
- Word-wrap and monospace editing font
- Unsaved-changes guard (won't lose your work)
- Open a file from the command line: `quill ~/notes.txt`

## Install the easy way (.deb — recommended)

1. Go to the [Releases page](../../releases/latest).
2. Download `quill_1.0.0_all.deb`.
3. Double-click the downloaded file — Discover (Kubuntu's installer) opens and installs it.

Or from the terminal:

```bash
sudo apt install ./quill_1.0.0_all.deb
```

Every push to this repository rebuilds the `.deb` automatically via GitHub Actions.

## Install from source

```bash
git clone https://github.com/BillyBob950/kubuntu-notepad.git
cd kubuntu-notepad
./install.sh
```

Or run directly without installing:

```bash
python3 quill.py
```

## Uninstall

`.deb` install:

```bash
sudo apt remove quill
```

Source install:

```bash
rm ~/.local/bin/quill ~/.local/share/applications/quill.desktop
```
