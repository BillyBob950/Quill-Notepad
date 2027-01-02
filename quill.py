#!/usr/bin/env python3
"""Quill — a lightweight notepad app (GTK 4)."""

import json
import os
import sys
import tempfile
import traceback

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib, Gdk  # noqa: E402


APP_ID = "io.github.BillyBob950.Quill"
CONFIG_DIR = os.path.join(GLib.get_user_config_dir(), "quill")
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")
DEFAULT_SETTINGS = {
    "theme": "system",
    "autosave": False,
    "autosave_minutes": 1,
    "font_size": 11,
}
THEMES = ("system", "light", "dark")
# Ask before opening anything larger than this.
MAX_OPEN_BYTES = 8 * 1024 * 1024

_adw_cache = {}
_font_css_provider = None


def validate_settings(stored):
    """Return a settings dict containing only well-typed, in-range values."""
    data = DEFAULT_SETTINGS.copy()
    if not isinstance(stored, dict):
        return data
    theme = stored.get("theme")
    if isinstance(theme, str) and theme in THEMES:
        data["theme"] = theme
    autosave = stored.get("autosave")
    if isinstance(autosave, bool):
        data["autosave"] = autosave
    minutes = stored.get("autosave_minutes")
    if (isinstance(minutes, int) and not isinstance(minutes, bool)
            and 1 <= minutes <= 120):
        data["autosave_minutes"] = minutes
    size = stored.get("font_size")
    if (isinstance(size, int) and not isinstance(size, bool)
            and 6 <= size <= 32):
        data["font_size"] = size
    return data


def load_settings():
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            stored = json.load(f)
    except FileNotFoundError:
        return DEFAULT_SETTINGS.copy()
    except (OSError, json.JSONDecodeError) as e:
        print(f"quill: could not read settings: {e}", file=sys.stderr)
        return DEFAULT_SETTINGS.copy()
    return validate_settings(stored)


def save_settings(settings):
    """Write settings atomically, so a crash cannot leave a half-written file."""
    tmp_path = None
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(prefix=".settings-", suffix=".json",
                                        dir=CONFIG_DIR)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, SETTINGS_FILE)
        tmp_path = None
    except OSError as e:
        print(f"quill: could not save settings: {e}", file=sys.stderr)
    finally:
        if tmp_path is not None:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass


def apply_font_css(size_pt):
    """Best-effort monospace styling; skipped silently if unsupported."""
    global _font_css_provider
    display = Gdk.Display.get_default()
    if display is None:
        return
    css = ("textview text { font-family: monospace; font-size: %dpt; }"
           % int(size_pt)).encode()
    try:
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
    except GLib.Error as e:
        print(f"quill: could not apply font style: {e.message}", file=sys.stderr)
        return
    # Replace the previous provider instead of stacking a new one on top.
    if _font_css_provider is not None:
        Gtk.StyleContext.remove_provider_for_display(display, _font_css_provider)
    Gtk.StyleContext.add_provider_for_display(
        display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    _font_css_provider = provider


def apply_theme(mode):
    """Apply 'system', 'light' or 'dark'. Prefers libadwaita's style
    manager; falls back to the classic GTK property if unavailable."""
    if mode not in THEMES:
        mode = "system"
    if "adw" not in _adw_cache:
        try:
            gi.require_version("Adw", "1")
            from gi.repository import Adw as _Adw
            _Adw.init()
            _adw_cache["adw"] = _Adw
        except Exception:
            _adw_cache["adw"] = None
    adw = _adw_cache.get("adw")
    if adw is not None:
        try:
            schemes = {
                "dark": adw.ColorScheme.FORCE_DARK,
                "light": adw.ColorScheme.FORCE_LIGHT,
                "system": adw.ColorScheme.DEFAULT,
            }
            adw.StyleManager.get_default().set_color_scheme(schemes[mode])
            return
        except Exception:
            pass
    try:
        s = Gtk.Settings.get_default()
        if s is not None:
            s.set_property("gtk-application-prefer-dark-theme", mode == "dark")
    except Exception:
        pass


def text_file_filter():
    """A filter for plain-text files, so the dialogs lean towards .txt."""
    f = Gtk.FileFilter()
    f.set_name("Text files (*.txt)")
    try:
        f.add_suffix("txt")
    except AttributeError:
        pass
    try:
        f.add_mime_type("text/plain")
    except Exception:
        pass
    return f


class SettingsDialog(Gtk.Window):
    """Live-applying settings window (no deprecated Gtk.Dialog)."""

    def __init__(self, parent, settings, on_change):
        super().__init__(title="Settings", transient_for=parent, modal=True)
        self.set_default_size(420, 320)
        self._on_change = on_change

        header = Gtk.HeaderBar()
        close_button = Gtk.Button(label="Close")
        close_button.connect("clicked", lambda _b: self.close())
        header.pack_end(close_button)
        self.set_titlebar(header)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)
        self.set_child(box)

        # --- Theme ---
        theme_row = Gtk.Box(spacing=12)
        theme_label = Gtk.Label(label="Theme", halign=Gtk.Align.START)
        theme_label.set_hexpand(True)
        theme_drop = Gtk.DropDown.new_from_strings(["System", "Light", "Dark"])
        theme_drop.set_valign(Gtk.Align.CENTER)
        theme_row.append(theme_label)
        theme_row.append(theme_drop)
        box.append(theme_row)

        theme_map = ["system", "light", "dark"]
        current = settings.get("theme", "system")
        theme_drop.set_selected(theme_map.index(current) if current in theme_map
                                else 0)

        def on_theme(_obj, _pspec):
            self._on_change("theme", theme_map[theme_drop.get_selected()])

        theme_drop.connect("notify::selected", on_theme)

        # --- Autosave ---
        auto_row = Gtk.Box(spacing=12)
        auto_label = Gtk.Label(label="Autosave", halign=Gtk.Align.START)
        auto_label.set_hexpand(True)
        auto_switch = Gtk.Switch()
        auto_switch.set_valign(Gtk.Align.CENTER)
        auto_switch.set_active(bool(settings.get("autosave")))
        auto_row.append(auto_label)
        auto_row.append(auto_switch)
        box.append(auto_row)

        def on_auto(_sw, state):
            self._on_change("autosave", bool(state))
            return False

        auto_switch.connect("state-set", on_auto)

        # --- Autosave interval ---
        interval_row = Gtk.Box(spacing=12)
        interval_label = Gtk.Label(label="Autosave every (minutes)",
                                   halign=Gtk.Align.START)
        interval_label.set_hexpand(True)
        interval_adj = Gtk.Adjustment(
            lower=1, upper=120, step_increment=1, page_increment=5,
            value=int(settings.get("autosave_minutes", 1)))
        interval_spin = Gtk.SpinButton(adjustment=interval_adj)
        interval_spin.set_valign(Gtk.Align.CENTER)
        interval_row.append(interval_label)
        interval_row.append(interval_spin)
        box.append(interval_row)

        def on_interval(_spin):
            self._on_change("autosave_minutes", int(interval_spin.get_value()))

        interval_spin.connect("value-changed", on_interval)

        # --- Font size ---
        font_row = Gtk.Box(spacing=12)
        font_label = Gtk.Label(label="Font size (pt)", halign=Gtk.Align.START)
        font_label.set_hexpand(True)
        font_adj = Gtk.Adjustment(
            lower=6, upper=32, step_increment=1, page_increment=2,
            value=int(settings.get("font_size", 11)))
        font_spin = Gtk.SpinButton(adjustment=font_adj)
        font_spin.set_valign(Gtk.Align.CENTER)
        font_row.append(font_label)
        font_row.append(font_spin)
        box.append(font_row)

        def on_font(_spin):
            self._on_change("font_size", int(font_spin.get_value()))

        font_spin.connect("value-changed", on_font)

        self.present()


class QuillWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.app = app
        self.set_default_size(900, 650)
        self.file = None
        self._etag = None
        self._dirty = False
        self._revision = 0
        self._saved_revision = 0
        self._autosave_id = None
        self._saving = False
        self._autosave_blocked = False
        self._last_autosave_error = None
        # True when the buffer text came from a lossy (non-UTF-8) decode and
        # has not yet been saved as UTF-8 with the user's consent.
        self._lossy = False
        self.settings = load_settings()

        # Identity for the desktop environment: a Quill window is a Quill
        # window, never an anonymous python3 process.
        self.set_title("Quill")

        apply_font_css(self.settings.get("font_size", 11))
        apply_theme(self.settings.get("theme", "system"))

        header = Gtk.HeaderBar()
        self.set_titlebar(header)

        # Single dropdown menu (hamburger) in the upper-left corner
        menu = Gio.Menu()
        file_section = Gio.Menu()
        file_section.append("New", "win.new")
        file_section.append("Open…", "win.open")
        file_section.append("Save", "win.save")
        file_section.append("Save As…", "win.save-as")
        menu.append_section(None, file_section)
        settings_section = Gio.Menu()
        settings_section.append("Settings", "win.settings")
        menu.append_section(None, settings_section)

        menu_btn = Gtk.MenuButton()
        menu_btn.set_icon_name("open-menu-symbolic")
        menu_btn.set_tooltip_text("Menu")
        menu_btn.set_menu_model(menu)
        header.pack_start(menu_btn)

        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True)
        self.buffer = Gtk.TextBuffer()
        self.buffer.connect("changed", self._on_changed)

        self.textview = Gtk.TextView(buffer=self.buffer)
        self.textview.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.textview.set_top_margin(8)
        self.textview.set_bottom_margin(8)
        self.textview.set_left_margin(8)
        self.textview.set_right_margin(8)

        scroller.set_child(self.textview)
        self.set_child(scroller)

        self.connect("close-request", self.on_close_request)
        self.connect("destroy", self._on_destroy)
        self._install_actions()
        self._restart_autosave()
        self._refresh_title()

    # ---------- keyboard shortcuts ----------

    def _install_actions(self):
        for name, callback, accel in (
            ("new", self.on_new, ["<Ctrl>N"]),
            ("open", self.on_open, ["<Ctrl>O"]),
            ("save", self.on_save, ["<Ctrl>S"]),
            ("save-as", self.on_save_as, ["<Ctrl><Shift>S"]),
            ("settings", self.on_settings, ["<Ctrl>comma"]),
        ):
            action = Gio.SimpleAction(name=name)
            action.connect("activate", lambda _a, _p, cb=callback: cb(None))
            self.add_action(action)
            self.app.set_accels_for_action(f"win.{name}", accel)

    # ---------- generic dialogs ----------

    def _alert(self, heading, body, buttons, on_response, default=None,
               close=None):
        """Show a dialog. `buttons` is a list of (response_id, label)."""
        adw = _adw_cache.get("adw")
        if adw is not None and hasattr(adw, "AlertDialog"):
            dialog = adw.AlertDialog()
            dialog.set_heading(heading)
            if body:
                dialog.set_body(body)
            for response_id, label in buttons:
                dialog.add_response(response_id, label)
            if default is not None:
                dialog.set_default_response(default)
            if close is not None:
                dialog.set_close_response(close)

            def on_adw_response(dlg, response):
                dlg.destroy()
                on_response(response)

            dialog.connect("response", on_adw_response)
            dialog.present(self)
            return

        # Fallback for systems without libadwaita 1.5+.
        dialog = Gtk.MessageDialog(transient_for=self, modal=True,
                                   message_type=Gtk.MessageType.QUESTION,
                                   text=heading)
        if body:
            dialog.set_property("secondary-text", body)
        response_ids = {}
        for index, (response_id, label) in enumerate(buttons, start=1):
            dialog.add_button(label, index)
            response_ids[index] = response_id

        def on_gtk_response(dlg, response):
            dlg.destroy()
            on_response(response_ids.get(response, close or "cancel"))

        dialog.connect("response", on_gtk_response)
        dialog.present()

    def _error(self, msg):
        self._alert("Error", msg, [("ok", "Close")], lambda _r: None,
                    default="ok", close="ok")

    def _ask_unsaved(self, on_response):
        """on_response receives 'save', 'discard' or 'cancel'."""
        self._alert(
            "Unsaved changes",
            "Do you want to save your changes before continuing?",
            [("cancel", "Cancel"), ("discard", "Discard"), ("save", "Save")],
            on_response, default="save", close="cancel")

    def _confirm_discard_async(self, on_result):
        """Ask what to do with unsaved changes; on_result(True) means proceed."""
        if not self._dirty:
            on_result(True)
            return

        def responded(choice):
            if choice == "discard":
                on_result(True)
            elif choice == "save":
                self._save_then(on_result)
            else:
                on_result(False)

        self._ask_unsaved(responded)

    # ---------- settings ----------

    def on_settings(self, _btn=None):
        self._settings_window = SettingsDialog(self, self.settings,
                                               self._setting_changed)

    def _setting_changed(self, key, value):
        self.settings[key] = value
        save_settings(self.settings)
        if key == "theme":
            apply_theme(value)
        elif key == "font_size":
            apply_font_css(value)
        elif key in ("autosave", "autosave_minutes"):
            self._last_autosave_error = None
            self._restart_autosave()

    # ---------- autosave ----------

    def _restart_autosave(self):
        self._stop_autosave()
        if self.settings.get("autosave"):
            seconds = max(30, int(self.settings.get("autosave_minutes", 1)) * 60)
            self._autosave_id = GLib.timeout_add_seconds(seconds,
                                                         self._autosave_tick)

    def _stop_autosave(self):
        if self._autosave_id is not None:
            GLib.source_remove(self._autosave_id)
            self._autosave_id = None

    def _on_destroy(self, _widget):
        self._stop_autosave()

    def _autosave_tick(self):
        if self._autosave_blocked:
            return GLib.SOURCE_CONTINUE
        if self.file is not None and self._dirty:
            self._write_file(self.file, autosave=True)
        return GLib.SOURCE_CONTINUE

    # ---------- helpers ----------

    def _refresh_title(self):
        name = self.file.get_basename() if self.file else "Untitled"
        star = "*" if self._dirty else ""
        self.set_title(f"{star}{name} — Quill")

    def _on_changed(self, buf):
        self._revision += 1
        if not self._dirty:
            self._dirty = True
            self._refresh_title()

    def _set_text(self, text):
        """Replace the buffer contents without leaving the old text in undo."""
        self.buffer.set_enable_undo(False)
        self.buffer.set_text(text)
        self.buffer.set_enable_undo(True)
        self._dirty = False
        self._saved_revision = self._revision
        self._refresh_title()

    # ---------- file I/O ----------

    def open_file(self, gfile):
        """Open a file, asking about unsaved changes first."""
        self.present()

        def proceed(ok):
            if ok:
                self._load_file(gfile)

        self._confirm_discard_async(proceed)

    def _load_file(self, gfile):
        try:
            info = gfile.query_info("standard::size",
                                    Gio.FileQueryInfoFlags.NONE, None)
            size = info.get_size()
        except GLib.Error as e:
            self._error(f"Could not open file: {e.message}")
            return
        if size > MAX_OPEN_BYTES:
            def proceed(choice):
                if choice == "open":
                    self._load_contents(gfile)

            self._alert(
                "Large file",
                "“%s” is %.1f MiB. Opening it may be slow. Open anyway?"
                % (gfile.get_basename(), size / (1024 * 1024)),
                [("cancel", "Cancel"), ("open", "Open")], proceed,
                default="cancel", close="cancel")
            return
        self._load_contents(gfile)

    def _load_contents(self, gfile):
        def done(f, res):
            try:
                ok, contents, etag = f.load_contents_finish(res)
            except GLib.Error as e:
                self._error(f"Could not open file: {e.message}")
                return
            if not ok:
                self._error("Could not open file.")
                return
            if b"\0" in contents:
                self._error("This is not a text file.")
                return
            lossy = False
            try:
                text = contents.decode("utf-8")
            except UnicodeDecodeError:
                # Not UTF-8: show what we can, but remember that saving will
                # change the file and ask for confirmation first.
                text = contents.decode("utf-8", errors="replace")
                lossy = True
            self.file = gfile
            self._etag = etag
            self._autosave_blocked = False
            self._lossy = lossy
            self._set_text(text)

        gfile.load_contents_async(None, done)

    def _write_file(self, gfile, on_done=None, force=False, autosave=False,
                    conversion_confirmed=False):
        if self._saving:
            if on_done:
                on_done(False)
            return

        def finish(ok):
            self._saving = False
            if on_done:
                on_done(ok)

        # A file loaded from non-UTF-8 bytes: saving will convert it for good,
        # so ask once. Autosave never converts behind the user's back.
        if self._lossy and not conversion_confirmed:
            if autosave:
                return
            start, end = self.buffer.get_bounds()
            count = self.buffer.get_text(start, end, True).count("\ufffd")

            def responded(choice):
                if choice == "convert":
                    self._write_file(gfile, on_done=on_done, force=force,
                                     conversion_confirmed=True)
                else:
                    finish(False)

            self._alert(
                "Non-UTF-8 file",
                "“%s” is not valid UTF-8 text. Saving will convert it to "
                "UTF-8 and replace the %d unrecognised character(s) shown "
                "as \ufffd. This cannot be undone."
                % (gfile.get_basename(), count),
                [("cancel", "Cancel"), ("convert", "Convert and Save")],
                responded, default="cancel", close="cancel")
            return

        start, end = self.buffer.get_bounds()
        data = self.buffer.get_text(start, end, True).encode("utf-8")
        revision = self._revision
        etag = None
        if not force and self.file is not None and gfile.equal(self.file):
            etag = self._etag
        self._saving = True

        def report(message):
            if autosave:
                if message != self._last_autosave_error:
                    self._last_autosave_error = message
                    self._error(message)
            else:
                self._error(message)

        def done(f, res):
            try:
                _ok, new_etag = f.replace_contents_finish(res)
            except GLib.Error as e:
                if e.matches(Gio.io_error_quark(),
                             Gio.IOErrorEnum.WRONG_ETAG):
                    self._saving = False
                    if autosave:
                        self._autosave_blocked = True
                        report("“%s” has changed on disk since it was last "
                               "read. Autosave is paused until you save "
                               "manually." % gfile.get_basename())
                        finish(False)
                        return

                    def responded(choice):
                        if choice == "overwrite":
                            self._write_file(gfile, on_done=on_done,
                                             force=True,
                                             conversion_confirmed=True)
                        else:
                            finish(False)

                    self._alert(
                        "File changed on disk",
                        "“%s” has been changed by another program. Overwrite "
                        "it with the text in this window?"
                        % gfile.get_basename(),
                        [("cancel", "Cancel"), ("overwrite", "Overwrite")],
                        responded, default="cancel", close="cancel")
                    return
                self._saving = False
                report(f"Could not save file: {e.message}")
                finish(False)
                return

            self.file = gfile
            self._etag = new_etag
            self._autosave_blocked = False
            self._last_autosave_error = None
            # The file on disk is now UTF-8; it is no longer lossy.
            self._lossy = False
            if revision == self._revision:
                self._dirty = False
                self._saved_revision = revision
            elif not autosave:
                self._dirty = True
            self._refresh_title()
            finish(True)

        gfile.replace_contents_async(data, etag, False,
                                     Gio.FileCreateFlags.NONE, None, done)

    @staticmethod
    def _with_txt_suffix(gfile):
        """Ensure saved notes carry a .txt extension so upload dialogs and
        other programs recognise them as text files."""
        name = gfile.get_basename()
        if name.lower().endswith(".txt"):
            return gfile
        parent = gfile.get_parent()
        if parent is None:
            return gfile
        return parent.get_child(name + ".txt")

    # ---------- file dialogs (GTK 4 FileDialog) ----------

    def _choose_open(self):
        dlg = Gtk.FileDialog()
        dlg.set_title("Open File")
        try:
            dlg.set_default_filter(text_file_filter())
        except Exception:
            pass

        def cb(d, res):
            try:
                gfile = d.open_finish(res)
            except GLib.Error:
                return  # cancelled
            if gfile is not None:
                self._load_file(gfile)

        dlg.open(self, None, cb)

    def _choose_save(self, on_done=None):
        dlg = Gtk.FileDialog()
        dlg.set_title("Save As")
        try:
            dlg.set_default_filter(text_file_filter())
        except Exception:
            pass
        if self.file is not None:
            dlg.set_initial_file(self.file)
        else:
            dlg.set_initial_name("Untitled.txt")

        def cb(d, res):
            try:
                gfile = d.save_finish(res)
            except GLib.Error:
                if on_done:
                    on_done(False)
                return
            if gfile is None:
                if on_done:
                    on_done(False)
                return
            target = self._with_txt_suffix(gfile)
            if not target.equal(gfile) and target.query_exists(None):
                def responded(choice):
                    if choice == "replace":
                        self._write_file(target, on_done=on_done, force=True)
                    elif on_done:
                        on_done(False)

                self._alert(
                    "Replace file?",
                    "“%s” already exists. Do you want to replace it?"
                    % target.get_basename(),
                    [("cancel", "Cancel"), ("replace", "Replace")], responded,
                    default="cancel", close="cancel")
                return
            self._write_file(target, on_done=on_done)

        dlg.save(self, None, cb)

    def _save_then(self, on_done):
        if self.file is None:
            self._choose_save(on_done)
        else:
            self._write_file(self.file, on_done=on_done)

    # ---------- actions ----------

    def on_new(self, _btn=None):
        def proceed(ok):
            if not ok:
                return
            self.file = None
            self._etag = None
            self._autosave_blocked = False
            self._lossy = False
            self._set_text("")

        self._confirm_discard_async(proceed)

    def on_open(self, _btn=None):
        self._confirm_discard_async(
            lambda ok: self._choose_open() if ok else None)

    def on_save(self, _btn=None):
        if self.file is None:
            self._choose_save()
        else:
            self._write_file(self.file)

    def on_save_as(self, _btn=None):
        self._choose_save()

    def on_close_request(self, _win):
        if not self._dirty:
            self._stop_autosave()
            return False  # allow close

        def responded(choice):
            if choice == "discard":
                self._dirty = False
                self._stop_autosave()
                self.destroy()
            elif choice == "save":
                def after(ok):
                    if ok:
                        self._stop_autosave()
                        self.destroy()
                self._save_then(after)
            # cancel: window stays open

        self._ask_unsaved(responded)
        return True  # block the default close


class QuillApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID,
                         flags=Gio.ApplicationFlags.HANDLES_OPEN)
        self._window = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        # Reinforce identity for Wayland: the GApplication ID must be set
        # before activation, which __init__ already does; also give Gtk an
        # explicit program name so no fallback to the interpreter occurs.
        GLib.set_prgname(APP_ID)

    def _ensure_window(self):
        if self._window is None:
            self._window = QuillWindow(self)
            self.add_window(self._window)
        return self._window

    def do_activate(self):
        try:
            self._ensure_window().present()
        except Exception:
            traceback.print_exc()
            sys.stderr.flush()
            raise

    def do_open(self, files, n_files, hint):
        # Called both on first launch with a file argument and when an
        # already-running instance is asked to open a file.
        try:
            window = self._ensure_window()
            window.present()
            if n_files:
                window.open_file(files[0])
        except Exception:
            traceback.print_exc()
            sys.stderr.flush()
            raise


USAGE = "Usage: quill [FILE]"


def main():
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(USAGE)
        return 0
    app = QuillApp()
    return app.run([sys.argv[0]] + args)


if __name__ == "__main__":
    sys.exit(main())
