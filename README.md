# Quill Notepad

A lightweight notepad app, distributed as a Flatpak. Runs on any Linux distribution — Kubuntu/KDE Plasma, GNOME, XFCE, and friends.

## Features

- Create, open, edit and save plain-text files
- Standard shortcuts: Ctrl+N (new), Ctrl+O (open), Ctrl+S (save)
- Word-wrap and monospace editing font
- Unsaved-changes guard (won't lose your work)
- Open a file from the command line: `quill ~/notes.txt`

## Install (Flatpak)

### If you have Flathub set up (recommended for auto-updates)

Quill is not yet on Flathub, but you can install the released bundle directly:

```bash
flatpak install --user quill.flatpak
```

### Installing the released bundle

1. Go to the [Releases page](../../releases/latest).
2. Download `quill.flatpak`.
3. Install it:

```bash
flatpak install quill.flatpak
```

Kubuntu 26.04 ships with Flatpak support out of the box via Discover, and Discover → Settings → Flatpak is where newly installed bundles appear.

Every push to this repository rebuilds the Flatpak bundle automatically via GitHub Actions.

## Uninstall

```bash
flatpak uninstall io.github.BillyBob950.Quill
```

## Build it yourself

Requires `flatpak`, `flatpak-builder`, and the GNOME 48 SDK:

```bash
flatpak-builder --user --install --force-clean build-dir io.github.BillyBob950.Quill.json
flatpak build-bundle /var/lib/flatpak/repo quill.flatpak io.github.BillyBob950.Quill
```

## Run from source (no packaging)

```bash
python3 quill.py
```
