# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""Drawing the square info card."""
import math

from PIL import Image, ImageColor, ImageDraw, ImageFont

from .qr import _rounded_mask, deg_to_frame_radius_modules, render_qr_image


CARD_COLOR = "#1f5077"


CARD_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"


def _text_on(color):
    """White or near-black, whichever contrasts better with the background."""
    r, g, b = (c / 255 for c in ImageColor.getrgb(color))
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in (r, g, b))
    light = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return "#ffffff" if 1.05 / (light + 0.05) >= (light + 0.05) / 0.06 else "#111111"


def _wrap(text, font, width):
    """Wrap by words, splitting words that are wider than a line."""
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if font.getlength(candidate) <= width:
            line = candidate
            continue
        if line:
            lines.append(line)
        line = ""
        for char in word:
            if line and font.getlength(line + char) > width:
                lines.append(line)
                line = ""
            line += char
    return lines + [line] if line else lines


def render_card(matrix, side, title, host, redirect, cta, color="", angle=0):
    """Square card: header, QR code and call to action."""
    if side < 300:  # too small to lay out text directly
        large = render_card(matrix, 600, title, host, redirect, cta, color, angle)
        return large.resize((side, side), resample=Image.Resampling.LANCZOS)
    u = side / 600
    pad, gap, margin = round(24 * u), round(10 * u), round(24 * u)
    # Keep the first and last text rows clear of the rounded corners.
    n = len(matrix)
    radius = deg_to_frame_radius_modules(angle, n) / n * side
    if radius > pad:
        inset = radius - math.sqrt(radius ** 2 - (radius - pad) ** 2)
        margin = max(margin, round(inset + 8 * u))
    text_width = side - 2 * margin
    color = color or CARD_COLOR
    on_color = _text_on(color)

    def block(text, size, bold, fill, limit):
        """Text rows. Shrinks to fit the line limit."""
        for points in range(size, 11, -2):
            font = ImageFont.truetype(CARD_FONT % ("-Bold" if bold else ""), round(points * u))
            lines = _wrap(text, font, text_width)
            if len(lines) <= limit or (bold and points <= size - 8):
                break
        if bold and len(lines) > limit:  # only free text is ever shortened
            lines = lines[:limit]
            lines[-1] = lines[-1][:-1] + "…"
        return [(line, font, fill, round(points * 1.3 * u)) for line in lines]

    # The domain is never cut: that could hide who owns it.
    head = block(title, 34, True, on_color, 2) + block(host, 26, False, on_color, 3)
    if redirect:
        head += block("→ " + redirect, 22, False, on_color, 2)
    foot = block(cta, 28, True, on_color, 2)
    head_h = sum(row[3] for row in head) + 2 * pad
    foot_h = sum(row[3] for row in foot) + 2 * pad if foot else 0
    qr_size = min(side - 2 * gap, side - head_h - foot_h - 2 * gap)

    card = Image.new("RGB", (side, side), "#ffffff")
    draw = ImageDraw.Draw(card)
    draw.rectangle((0, 0, side, head_h - 1), fill=color)
    top = head_h + (side - head_h - foot_h - qr_size) // 2
    card.paste(render_qr_image(matrix, qr_size), ((side - qr_size) // 2, top))
    if foot:
        draw.rectangle((0, side - foot_h, side, side), fill=color)
    for rows, y in ((head, pad), (foot, side - foot_h + pad)):
        for line, font, fill, height in rows:
            draw.text(((side - font.getlength(line)) / 2, y), line, font=font, fill=fill)
            y += height
    mask = _rounded_mask(side, angle, n)
    if mask is not None:
        card.putalpha(mask)  # transparent outside the corners
    return card
