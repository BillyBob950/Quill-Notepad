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
- Non-UTF-8 text files open for reading; the first save asks before converting the file to UTF-8, since the original characters cannot be restored afterwards
- Binary files are refused
- Detects when a file was changed by another program and asks before overwriting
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

1. Go to the [Releases page](../../releases/latest) and download the file for your architecture.
2. Make the file executable: right-click it → Properties → Permissions → tick "Is executable" (the wording varies by file manager), then double-click it to run.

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

### Flatpak

Requires `flatpak`, `flatpak-builder`, and the GNOME 50 SDK:

```bash
flatpak remote-add --user --if-not-exists flathub https://flathub.org/repo/flathub.flatpakrepo
flatpak install --user flathub org.gnome.Sdk//50
flatpak-builder --user --install --force-clean build-dir io.github.BillyBob950.Quill.json
flatpak build-bundle ~/.local/share/flatpak/repo quill.flatpak io.github.BillyBob950.Quill
```

### AppImage

The AppImage is assembled from a shell script rather than a manifest, so there is no single command to reproduce it here. The authoritative build lives in the GitHub Actions workflow — see the **build-appimage** job in [`.github/workflows/build-packages.yml`](../../blob/main/.github/workflows/build-packages.yml).

It works in three steps:

1. **Install dependencies** — `python3`, `python3-gi`, `gir1.2-gtk-4.0`, `gir1.2-adw-1`, the GTK 4 and libadwaita runtime libraries, `libgdk-pixbuf-2.0-0`, `librsvg2-common` and `librsvg2-bin` (the last is used to render the SVG icon to PNG).
2. **Assemble an `AppDir`** — copy `quill.py`, the `.desktop` file and the icon into it, along with the Python interpreter and standard library, the `gi` bindings, the GObject typelibs, the shared libraries resolved with `ldd`, the gdk-pixbuf loaders, generated AppStream metadata, a `.DirIcon`, and an `AppRun` launcher script that sets the library and typelib paths.
3. **Pack it** with `appimagetool`:

```bash
curl -sSL -o appimagetool-x86_64.AppImage \
  https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
chmod +x appimagetool-x86_64.AppImage
ARCH=x86_64 ./appimagetool-x86_64.AppImage --appimage-extract-and-run AppDir quill-x86_64.AppImage
```

For an aarch64 build, run the same steps on an arm64 machine and substitute `aarch64` for `x86_64` in the tool name and the `ARCH=` value.

## Run from source (no packaging)

```bash
python3 quill.py
```

## How it's built

Quill is one Python file — around 500 lines of GTK 4 through PyGObject, with no third-party dependencies.

Every push goes through the same pipeline in GitHub Actions (`.github/workflows/build-packages.yml`). The tests run first; then the two packages — a Flatpak built from the manifest and an AppImage assembled by a shell script — are built for x86_64 and aarch64 in parallel. Each package is launched on a virtual display and must stay alive for 20 seconds before it counts as good, which catches import errors, missing libraries and broken manifests without needing a real screen. A package that fails that check never reaches a release.

Releasing follows one rule: a change to the code gets a new version, and anything else does not. The version number lives in a single place at the top of the workflow, and that one value stamps the bundle filenames, the release tag and notes, and the AppStream metadata. On a push to `main` the workflow looks at what changed. If the change touches only the README, other documentation, the tests or the workflow itself, nothing is built or published. If it touches code, the build runs and publishes only when `VERSION` is one that has not been released before — if it still points at an existing tag, the run stops and asks for a bump. Pushes to `fix/*` branches are built and tested but are never published.

Quill was developed with the assistance of [Lumo](https://proton.me/lumo), Proton's AI assistant.

## Tests

Requires GTK 4 and pytest (no display needed to import the module):

```bash
python3 -m pytest tests
```

## License

[MIT](LICENSE) © 2026 BillyBob950
