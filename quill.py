#!/usr/bin/env python3
"""Quill — a lightweight notepad app (GTK 4)."""

import os
import sys
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib, Gdk  # noqa: E402


APP_ID = "io.github.BillyBob950.Quill"

CSS = b"""
textview text {
  font-family: monospace;
  font-size: 11pt;
}
"""


def apply_monospace():
    """Best-effort monospace styling; skipped silently if unsupported."""
    css = b"textview text { font-family: monospace; font-size: 11pt; }"
    try:
        provider = Gtk.CssProvider()
        provider.load_from_data(css)
        display = Gdk.Display.get_default()
        if display is not None:
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    except Exception:
        pass  # cosmetic only — never let styling kill the app


class QuillWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.app = app
        self.set_default_size(900, 650)
        self.file = None
        self._dirty = False

        apply_monospace()

        header = Gtk.HeaderBar()
        self.set_titlebar(header)

        # Single dropdown menu (hamburger) in the upper-left corner
        menu = Gio.Menu()
        section = Gio.Menu()
        section.append("New", "win.new")
        section.append("Open…", "win.open")
        section.append("Save", "win.save")
        section.append("Save As…", "win.save-as")
        menu.append_section(None, section)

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

    # ---------- keyboard shortcuts ----------

    def _install_actions(self):
        for name, callback, accel in (
            ("new", self.on_new, ["<Ctrl>N"]),
            ("open", self.on_open, ["<Ctrl>O"]),
            ("save", self.on_save, ["<Ctrl>S"]),
            ("save-as", self.on_save_as, []),
        ):
            action = Gio.SimpleAction(name=name)
            action.connect("activate", lambda _a, _p, cb=callback: cb(None))
            self.add_action(action)
            self.app.set_accels_for_action(f"win.{name}", accel)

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

        def cb(d, res):
            try:
                gfile = d.save_finish(res)
            except GLib.Error:
                return  # cancelled
            if gfile is not None:
                self._write_file(gfile)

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
