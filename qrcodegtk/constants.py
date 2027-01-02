# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""Values shared by all modules."""
import os


APP_ID = "qrcode-gtk"


MAX_RESOLUTION = 16384


# Lets the icon work when the script is run straight from a source folder.
LOCAL_ICON = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), APP_ID + ".svg")


APP_VERSION = "2.7.0"


DEFAULT_FRAME_ANGLE = 30.0


DEFAULT_ECC_LEVEL = "M"


DEFAULT_LOGO_RATIO = 0.18  # 18% of matrix width


MAX_FRAME_RADIUS_RATIO = 0.45


ECC_KEYS = ("L", "M", "Q", "H")


PNG_DPI = (300, 300)
