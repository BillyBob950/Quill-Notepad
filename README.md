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

Builds are provided for **x86_64** (Intel/AMD) and **aarch64** (arm64). Pick the file matching your computer's architecture.

### Flatpak (recommended)

**Graphical install**

1. Go to the [Releases page](../../releases/latest).
2. Download the bundle for your architecture — for example `quill_<version>-x86_64.flatpak` or `quill_<version>-aarch64.flatpak`.
3. Double-click the downloaded file. Discover (KDE) or GNOME Software opens and offers to install it — click Install and enter your password if prompted.

**Terminal install**

1. Go to the [Releases page](../../releases/latest) and download the bundle for your architecture.
2. Install it:

```bash
flatpak install --user quill_<version>-x86_64.flatpak
```

That installs Quill for your user only and needs no administrator password.

### AppImage

**Graphical install**

1. Go to the [Releases page](../../releases/latest).
2. Download the file for your architecture — for example `quill_<version>-x86_64.AppImage` or `quill_<version>-aarch64.AppImage`.
3. Make the file executable: right-click it → Properties → Permissions → tick "Is executable" (the wording varies by file manager), then double-click it to run.

No installation is needed — the file itself is the app. Note that the AppImage runs outside the Flatpak sandbox, so the portal-based file access protection applies to the Flatpak only.

**Terminal install**

1. Go to the [Releases page](../../releases/latest) and download the file for your architecture.
2. Make it executable and run it:

```bash
chmod +x quill_<version>-x86_64.AppImage
./quill_<version>-x86_64.AppImage
```

## Uninstall

### Flatpak

**Graphical uninstall**

Open Discover (KDE) or GNOME Software, find **Quill Notepad** among your installed applications, and choose Uninstall.

**Terminal uninstall**

```bash
flatpak uninstall io.github.BillyBob950.Quill
```

### AppImage

**Graphical uninstall**

Delete the file.

**Terminal uninstall**

```bash
rm quill_<version>-x86_64.AppImage
```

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
