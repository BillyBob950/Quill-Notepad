# Quill Notepad

A lightweight notepad app for Linux.

![Quill Notepad screenshot](Quillshot.png)

## Features

- Create, open, edit and save plain-text files
- Save dialogs default to `.txt`, and files without an extension get one automatically
- Word-wrap and a monospace editing font
- Standard shortcuts: Ctrl+N (new), Ctrl+O (open), Ctrl+S (save), Ctrl+, (settings)
- Settings dialog: light/dark/system theme, autosave with adjustable interval, font size
- Unsaved-changes guard (won't lose your work)
- Sandboxed: file access only through the desktop's portals, no blanket filesystem permission

## Install

Builds are provided for **x86_64** (Intel/AMD) and **aarch64** (arm64, including Apple Silicon Macs running Asahi Linux). Pick the file matching your computer's architecture.

### Flatpak (recommended)

1. Go to the [Releases page](../../releases/latest).
2. Download the bundle for your architecture — for example `quill_1.3.8-x86_64.flatpak` or `quill_1.3.8-aarch64.flatpak`.
3. Install it:

```bash
flatpak install --user quill_1.3.8-x86_64.flatpak
```

That installs Quill for your user only and needs no administrator password. Discover (KDE) and GNOME Software handle the same bundle file if you prefer a graphical install: double-click it.

### AppImage

Also on the [Releases page](../../releases/latest): `quill_<version>-x86_64.AppImage` or `quill_<version>-aarch64.AppImage`.

```bash
chmod +x quill_1.3.8-x86_64.AppImage
./quill_1.3.8-x86_64.AppImage
```

No installation needed. Note that the AppImage runs outside the Flatpak sandbox, so the portal-based file access protection applies to the Flatpak only.

## Uninstall

```bash
flatpak uninstall io.github.BillyBob950.Quill
```

(For the AppImage, simply delete the file.)

## Build it yourself

Requires `flatpak`, `flatpak-builder`, and the GNOME 50 SDK:

```bash
flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
flatpak install --user flathub org.gnome.Sdk//50
flatpak-builder --user --install --force-clean build-dir io.github.BillyBob950.Quill.json
flatpak build-bundle ~/.local/share/flatpak/repo quill.flatpak io.github.BillyBob950.Quill
```

## Run from source (no packaging)

```bash
python3 quill.py
```

## How it's built

Quill is a single Python file (GTK 4 via PyGObject) with no third-party dependencies — about 500 lines, readable in one sitting. On every push, GitHub Actions builds a Flatpak and an AppImage for both x86_64 and aarch64, and every build is smoke-tested: the freshly built app is launched on a virtual display and must stay alive for 20 seconds before the bundle is published to a release. Version numbers live in one place in the workflow and stamp the bundle filename, the release tag, and the release notes together.

## License

[MIT](LICENSE) © 2026 BillyBob950
