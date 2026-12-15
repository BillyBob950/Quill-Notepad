#!/usr/bin/env python3
"""Quill — a lightweight notepad app for Kubuntu 26.04.

Requirements (installed automatically by install.sh):
  sudo apt install python3 gir1.2-gtk-4.0

Run:  ./quill.py [optional-file-to-open]
"""

import sys
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib, Pango  # noqa: E402


APP_ID = "io.github.BillyBob950.Quill"


class QuillWindow(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.app = app
        self.set_default_size(900, 650)
        self.file = None
        self._dirty = False

        header = Gtk.HeaderBar()
        self.set_titlebar(header)

        open_btn = Gtk.Button(label="Open")
        open_btn.connect("clicked", self.on_open)
        header.pack_start(open_btn)

        save_btn = Gtk.Button(label="Save")
        save_btn.connect("clicked", self.on_save)
        header.pack_end(save_btn)

        save_as_btn = Gtk.Button(label="Save As…")
        save_as_btn.connect("clicked", self.on_save_as)
        header.pack_end(save_as_btn)

        new_btn = Gtk.Button(label="New")
        new_btn.connect("clicked", self.on_new)
        header.pack_end(new_btn)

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
        self.textview.set_font(Pango.FontDescription("Monospace 11"))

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

    def _confirm_discard(self):
        if not self._dirty:
            return True
        dialog = Gtk.MessageDialog(
            transient_for=self, modal=True,
            message_type=Gtk.MessageType.QUESTION,
            text="Discard unsaved changes?",
            buttons=Gtk.ButtonsType.NONE,
        )
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button("Discard", Gtk.ResponseType.OK)
        resp = dialog.run()
        dialog.destroy()
        return resp == Gtk.ResponseType.OK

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

    def _error(self, msg):
        dialog = Gtk.MessageDialog(
            transient_for=self, modal=True,
            message_type=Gtk.MessageType.ERROR,
            text=msg, buttons=Gtk.ButtonsType.CLOSE)
        dialog.run()
        dialog.destroy()

    # ---------- actions ----------

    def on_new(self, _btn):
        if not self._confirm_discard():
            return
        self.buffer.set_text("")
        self.file = None
        self._dirty = False
        self._refresh_title()

    def on_open(self, _btn):
        if not self._confirm_discard():
            return
        dialog = Gtk.FileChooserDialog(
            title="Open File", transient_for=self, action=Gtk.FileChooserAction.OPEN)
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button("Open", Gtk.ResponseType.ACCEPT)
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            self._load_file(dialog.get_file())
        dialog.destroy()

    def on_save(self, _btn):
        if self.file is None:
            self.on_save_as(_btn)
        else:
            self._write_file(self.file)

    def on_save_as(self, _btn):
        dialog = Gtk.FileChooserDialog(
            title="Save As", transient_for=self, action=Gtk.FileChooserAction.SAVE)
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button("Save", Gtk.ResponseType.ACCEPT)
        if dialog.run() == Gtk.ResponseType.ACCEPT:
            self._write_file(dialog.get_file())
        dialog.destroy()

    def on_close_request(self, _win):
        return not self._confirm_discard()


class QuillApp(Gtk.Application):
    def __init__(self, initial_path=None):
        super().__init__(application_id=APP_ID)
        self.initial_path = initial_path

    def do_activate(self):
        win = QuillWindow(self)
        self.add_window(win)
        win.present()
        if self.initial_path:
            win._load_file(Gio.File.new_for_path(self.initial_path))


def main():
    args = sys.argv[1:]
    initial_path = args[0] if args else None
    app = QuillApp(initial_path=initial_path)
    return app.run([])


if __name__ == "__main__":
    sys.exit(main())
