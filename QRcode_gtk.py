#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""Starts QRcode, both from the source folder and when installed."""
import locale
import os
import sys

here = os.path.dirname(os.path.realpath(__file__))
if not os.path.isdir(os.path.join(here, "qrcodegtk")):
    here = "/usr/share/qrcode-gtk"  # installed from the .deb package
sys.path.insert(0, here)

from gi.repository import GLib  # noqa: E402

from qrcodegtk.app import QRcodeApp  # noqa: E402
from qrcodegtk.constants import APP_ID  # noqa: E402

if __name__ == "__main__":
    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass
    GLib.set_prgname(APP_ID)
    QRcodeApp().run(None)
