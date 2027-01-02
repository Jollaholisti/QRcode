# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""Following the desktop's language and dark mode."""
from gi.repository import Gio, GLib, Gtk

from .translations import TRANSLATIONS


def system_language() -> str:
    """The user's preferred supported language, English if there is none."""
    # Honours LANGUAGE, LC_ALL, LC_MESSAGES and LANG in the standard order.
    for name in GLib.get_language_names():
        code = name.split("_")[0].split(".")[0].lower()
        if code in TRANSLATIONS:
            return code
        if code == "c":
            break
    return "en"


class ColorScheme:
    """Follow Mint's "Dark mode" preference live.

    Theme, accent colour, icons and font need no code: GTK applies them itself.
    """

    SCHEMA, KEY = "org.x.apps.portal", "color-scheme"

    def __init__(self):
        self.gtk = Gtk.Settings.get_default()
        self.system_default = self.gtk.get_property("gtk-application-prefer-dark-theme")
        source = Gio.SettingsSchemaSource.get_default()
        if source is None or source.lookup(self.SCHEMA, True) is None:
            return  # Not Mint/XApp: leave GTK's own behaviour.
        self.settings = Gio.Settings.new(self.SCHEMA)
        self.settings.connect("changed::" + self.KEY, self.apply)
        self.apply()

    def apply(self, *_args):
        choice = self.settings.get_string(self.KEY)
        dark = {"prefer-dark": True, "prefer-light": False}.get(choice, self.system_default)
        self.gtk.set_property("gtk-application-prefer-dark-theme", dark)
