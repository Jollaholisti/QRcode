# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""Application start-up."""
from gi.repository import Gtk

from .desktop import ColorScheme
from .window import QRcodeWindow


class QRcodeApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="io.github.jollaholisti.qrcode")

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.color_scheme = ColorScheme()

    def do_activate(self):
        window = self.get_active_window()
        if window is None:
            window = QRcodeWindow(self)
            window.show_all()
        window.present()
