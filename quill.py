#!/usr/bin/env python3
"""Quill — a lightweight notepad app (GTK 4)."""

import json
import os
import sys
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

_adw_cache = {}


def load_settings():
    data = DEFAULT_SETTINGS.copy()
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            stored = json.load(f)
        for key in DEFAULT_SETTINGS:
            if key in stored:
                data[key] = stored[key]
    except Exception:
        pass
    return data


def save_settings(settings):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(settings, f, indent=2)
    except Exception:
        pass  # settings are a convenience; never let them crash the app


def apply_font_css(size_pt):
    """Best-effort monospace styling; skipped silently if unsupported."""
    css = ("textview text { font-family: monospace; "
           "font-size: %dpt; }" % int(size_pt)).encode()
    try:
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    except Exception:
        pass


def apply_theme(mode):
    """Apply 'system', 'light' or 'dark'. Prefers libadwaita's style
    manager; falls back to the classic GTK property if unavailable."""
    if mode not in ("system", "light", "dark"):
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
    """A filter for plain-text files, so the Save dialog leans towards .txt."""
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


class SettingsDialog(Gtk.Dialog):
    """Live-applying settings dialog (no blocking run() in GTK 4)."""

    def __init__(self, parent, settings, on_change):
        super().__init__(title="Settings", transient_for=parent, modal=True)
        self.set_default_size(420, 320)
        self._on_change = on_change
        self.add_button("Close", Gtk.ResponseType.CLOSE)
        self.connect("response", lambda d, _r: d.destroy())

        box = self.get_content_area()
        box.set_margin_top(16)
        box.set_margin_bottom(16)
        box.set_margin_start(16)
        box.set_margin_end(16)
        box.set_spacing(12)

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
        theme_drop.set_selected(theme_map.index(settings.get("theme", "system")))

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
        self._dirty = False
        self._autosave_id = None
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
        self._install_actions()
        self._restart_autosave()
        self._refresh_title()

    # ---------- keyboard shortcuts ----------

    def _install_actions(self):
        for name, callback, accel in (
            ("new", self.on_new, ["<Ctrl>N"]),
            ("open", self.on_open, ["<Ctrl>O"]),
            ("save", self.on_save, ["<Ctrl>S"]),
            ("save-as", self.on_save_as, []),
            ("settings", self.on_settings, ["<Ctrl>comma"]),
        ):
            action = Gio.SimpleAction(name=name)
            action.connect("activate", lambda _a, _p, cb=callback: cb(None))
            self.add_action(action)
            self.app.set_accels_for_action(f"win.{name}", accel)

    # ---------- settings ----------

    def on_settings(self, _btn):
        SettingsDialog(self, self.settings, self._setting_changed)

    def _setting_changed(self, key, value):
        self.settings[key] = value
        save_settings(self.settings)
        if key == "theme":
            apply_theme(value)
        elif key == "font_size":
            apply_font_css(value)
        elif key in ("autosave", "autosave_minutes"):
            self._restart_autosave()

    # ---------- autosave ----------

    def _restart_autosave(self):
        if self._autosave_id is not None:
            GLib.source_remove(self._autosave_id)
            self._autosave_id = None
        if self.settings.get("autosave"):
            seconds = max(30, int(self.settings.get("autosave_minutes", 1)) * 60)
            self._autosave_id = GLib.timeout_add_seconds(seconds, self._autosave_tick)

    def _autosave_tick(self):
        if self.file is not None and self._dirty:
            self._write_file(self.file)
        return GLib.SOURCE_CONTINUE

    # ---------- helpers ----------

    def _refresh_title(self):
        name = self.file.get_basename() if self.file else "Untitled"
        star = "*" if self._dirty else ""
        self.set_title(f"{star}{name} — Quill")

    def _on_changed(self, buf):
        if not self._dirty:
            self._dirty = True
            self._refresh_title()

    def _confirm_discard_async(self, on_result):
        """GTK 4 has no blocking dialog run(); ask asynchronously."""
        if not self._dirty:
            on_result(True)
            return
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.QUESTION,
            text="Discard unsaved changes?",
        )
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button("Discard", Gtk.ResponseType.OK)

        def on_response(dlg, resp):
            dlg.destroy()
            on_result(resp == Gtk.ResponseType.OK)

        dialog.connect("response", on_response)
        dialog.present()

    def _error(self, msg):
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.ERROR,
            text=msg,
        )
        dialog.add_button("Close", Gtk.ResponseType.CLOSE)
        dialog.connect("response", lambda d, _r: d.destroy())
        dialog.present()

    def _load_file(self, gfile):
        try:
            ok, contents, _etag = gfile.load_contents(None)
        except GLib.Error as e:
            self._error(f"Could not open file: {e.message}")
            return
        if not ok:
            self._error("Could not open file.")
            return
        self.buffer.set_text(contents.decode("utf-8", errors="replace"))
        self.file = gfile
        self._dirty = False
        self._refresh_title()

    def _write_file(self, gfile):
        start, end = self.buffer.get_bounds()
        text = self.buffer.get_text(start, end, True)
        try:
            gfile.replace_contents(text.encode("utf-8"), None, False,
                                   Gio.FileCreateFlags.NONE, None)
        except GLib.Error as e:
            self._error(f"Could not save file: {e.message}")
            return False
        self.file = gfile
        self._dirty = False
        self._refresh_title()
        return True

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

        def cb(d, res):
            try:
                gfile = d.open_finish(res)
            except GLib.Error:
                return  # cancelled
            if gfile is not None:
                self._load_file(gfile)

        dlg.open(self, None, cb)

    def _choose_save(self):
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
                return  # cancelled
            if gfile is not None:
                self._write_file(self._with_txt_suffix(gfile))

        dlg.save(self, None, cb)

    # ---------- actions ----------

    def on_new(self, _btn):
        def proceed(ok):
            if not ok:
                return
            self.buffer.set_text("")
            self.file = None
            self._dirty = False
            self._refresh_title()

        self._confirm_discard_async(proceed)

    def on_open(self, _btn):
        def proceed(ok):
            if ok:
                self._choose_open()

        self._confirm_discard_async(proceed)

    def on_save(self, _btn):
        if self.file is None:
            self._choose_save()
        else:
            self._write_file(self.file)

    def on_save_as(self, _btn):
        self._choose_save()

    def on_close_request(self, _win):
        if not self._dirty:
            return False  # allow close

        def proceed(discard):
            if discard:
                self._dirty = False
                self.destroy()
            # else: user cancelled; window stays open

        self._confirm_discard_async(proceed)
        return True  # block the default close; destroy() handles it above


class QuillApp(Gtk.Application):
    def __init__(self, initial_path=None):
        super().__init__(application_id=APP_ID)
        self.initial_path = initial_path

    def do_startup(self):
        Gtk.Application.do_startup(self)
        # Reinforce identity for Wayland: the GApplication ID must be set
        # before activation, which __init__ already does; also give Gtk an
        # explicit program name so no fallback to the interpreter occurs.
        GLib.set_prgname(APP_ID)

    def do_activate(self):
        try:
            win = QuillWindow(self)
            self.add_window(win)
            win.present()
            if self.initial_path:
                win._load_file(Gio.File.new_for_path(self.initial_path))
        except Exception:
            import traceback
            traceback.print_exc()
            sys.stderr.flush()
            os._exit(1)  # fail loudly, never silently


def main():
    args = sys.argv[1:]
    initial_path = args[0] if args else None
    app = QuillApp(initial_path=initial_path)
    return app.run([])


if __name__ == "__main__":
    sys.exit(main())
