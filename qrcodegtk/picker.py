# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""Screen colour picker (eyedropper)."""
from gi.repository import Gdk, GdkPixbuf, Gtk


class ScreenColorPicker(Gtk.Window):
    """Shows a frozen screenshot; a click returns the colour under the pointer (X11)."""

    def __init__(self, hint, done):
        super().__init__(type=Gtk.WindowType.TOPLEVEL, title=hint, decorated=False)
        self.done = done
        root = Gdk.get_default_root_window()
        self.scale = root.get_scale_factor()
        width, height = root.get_width(), root.get_height()
        self.shot = Gdk.pixbuf_get_from_window(root, 0, 0, width, height)
        shown = self.shot
        if self.scale > 1:  # HiDPI: the screenshot is in device pixels
            shown = shown.scale_simple(width, height, GdkPixbuf.InterpType.BILINEAR)
        area = Gtk.EventBox()
        area.add(Gtk.Image(pixbuf=shown, halign=Gtk.Align.START, valign=Gtk.Align.START))
        area.set_tooltip_text(hint)
        area.connect("button-press-event", self.on_click)
        self.add(area)
        self.connect("key-press-event", self.on_key)
        self.connect("realize", self.on_realize)
        self.move(0, 0)
        self.set_default_size(width, height)
        self.set_keep_above(True)
        self.fullscreen()
        self.show_all()

    def on_realize(self, _widget):
        window = self.get_window()
        window.set_fullscreen_mode(Gdk.FullscreenMode.ALL_MONITORS)
        window.set_cursor(Gdk.Cursor.new_from_name(window.get_display(), "crosshair"))

    def color_at(self, x, y):
        x = min(max(int(x * self.scale), 0), self.shot.get_width() - 1)
        y = min(max(int(y * self.scale), 0), self.shot.get_height() - 1)
        offset = y * self.shot.get_rowstride() + x * self.shot.get_n_channels()
        return "#%02x%02x%02x" % tuple(self.shot.get_pixels()[offset:offset + 3])

    def on_click(self, _widget, event):
        if event.button == 1:
            self.done(self.color_at(event.x_root, event.y_root))
        self.destroy()

    def on_key(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            self.destroy()
