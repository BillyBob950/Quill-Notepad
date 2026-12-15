# Quill Notepad

A lightweight notepad app for Kubuntu 26.04, written in Python 3 with GTK 4.

## Features

- Create, open, edit and save plain-text files
- Standard shortcuts: Ctrl+N (new), Ctrl+O (open), Ctrl+S (save)
- Word-wrap and monospace editing font
- Unsaved-changes guard (won't lose your work)
- Open a file from the command line: `quill ~/notes.txt`

## Requirements

- Kubuntu 26.04 (or any recent Ubuntu-based distro)
- Python 3 with PyGObject GTK 4 bindings

## Install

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

```bash
rm ~/.local/bin/quill ~/.local/share/applications/quill.desktop
```
