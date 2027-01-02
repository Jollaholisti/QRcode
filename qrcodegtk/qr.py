# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""QR encoding and the SVG and PNG output."""
import math
import qrcode
from functools import lru_cache

from PIL import Image, ImageDraw

from .constants import (
    DEFAULT_ECC_LEVEL,
    DEFAULT_LOGO_RATIO,
    MAX_FRAME_RADIUS_RATIO,
    PNG_DPI,
)


ECC_LEVELS = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}


def deg_to_frame_radius_modules(degrees: float, matrix_size: int) -> float:
    clamped = max(0.0, min(90.0, float(degrees)))
    if clamped <= 0.001 or matrix_size <= 0:
        return 0.0
    max_r = (matrix_size * 0.5) * MAX_FRAME_RADIUS_RATIO
    return (clamped / 90.0) * max_r


def apply_logo_cutout(matrix, ratio: float = DEFAULT_LOGO_RATIO):
    """Return a copy of matrix with a centered square cleared to False (white)."""
    n = len(matrix)
    cleared = [list(row) for row in matrix]
    if ratio <= 0.0 or n <= 0:
        return cleared, None

    # Size the area from the code itself, counting at most 4 modules of quiet
    # zone per side, so that a wider border cannot make it cover more data.
    quiet = next((i for i, row in enumerate(matrix) if any(row)), 0)
    size = max(3, int(round(min(n, n - 2 * quiet + 8) * ratio)))
    if size % 2 != n % 2:
        size += 1
    start = (n - size) // 2
    end = start + size

    blank = [False] * (end - start)
    for row in cleared[start:end]:
        row[start:end] = blank
    return cleared, (start, end)


def build_merged_loops(matrix):
    """Trace the outlines of the dark areas, keeping only the corner points."""
    n = len(matrix)
    outgoing = {}
    light_row = [False] * n

    def add_edge(a, b):
        outgoing.setdefault(a, []).append(b)

    # Only emit edges that border a light module (clockwise around dark areas).
    for y, row in enumerate(matrix):
        above = matrix[y - 1] if y else light_row
        below = matrix[y + 1] if y + 1 < n else light_row
        for x, dark in enumerate(row):
            if not dark:
                continue
            if not above[x]:
                add_edge((x, y), (x + 1, y))
            if x + 1 == n or not row[x + 1]:
                add_edge((x + 1, y), (x + 1, y + 1))
            if not below[x]:
                add_edge((x + 1, y + 1), (x, y + 1))
            if not x or not row[x - 1]:
                add_edge((x, y + 1), (x, y))

    loops = []
    for start in sorted(outgoing):
        while outgoing[start]:
            curr = outgoing[start].pop()
            dx, dy = curr[0] - start[0], curr[1] - start[1]
            corners = [start]
            while curr != start:
                choices = outgoing[curr]
                if len(choices) > 1:
                    # Two modules touch diagonally here: turn right.
                    nxt = (curr[0] - dy, curr[1] + dx)
                    choices.remove(nxt)
                else:
                    nxt = choices.pop()
                step = (nxt[0] - curr[0], nxt[1] - curr[1])
                if step != (dx, dy):
                    corners.append(curr)
                    dx, dy = step
                curr = nxt
            loops.append(corners)
    return loops


def loops_to_svg_path(loops):
    """Compact path data using only horizontal and vertical line commands."""
    parts = []
    for loop in loops:
        x, y = loop[0]
        parts.append(f"M{x} {y}")
        for nx, ny in loop[1:]:
            parts.append(f"H{nx}" if ny == y else f"V{ny}")
            x, y = nx, ny
        parts.append("Z")
    return "".join(parts)


@lru_cache(maxsize=8)
def build_qr_matrix(data: str, border: int = 4, ecc_level: str = DEFAULT_ECC_LEVEL):
    error_correction = ECC_LEVELS.get(ecc_level, qrcode.constants.ERROR_CORRECT_M)
    qr = qrcode.QRCode(
        version=None,
        error_correction=error_correction,
        box_size=1,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    # Immutable, because the result is cached and shared.
    return tuple(tuple(row) for row in qr.get_matrix())


def generate_clean_qr_svg(
    matrix,
    target_size: int,
    filename: str,
    frame_angle: float = 0.0,
    logo_enabled: bool = False,
    logo_ratio: float = DEFAULT_LOGO_RATIO,
):
    n = len(matrix)
    if logo_enabled:
        # The cleared modules show the white background; no extra rect needed.
        matrix, _ = apply_logo_cutout(matrix, ratio=logo_ratio)

    d_attr = loops_to_svg_path(build_merged_loops(matrix))
    r_mod = deg_to_frame_radius_modules(frame_angle, n)
    rounding = f' rx="{r_mod:.3f}"' if r_mod > 0.0 else ""

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{target_size}" height="{target_size}" viewBox="0 0 {n} {n}">\n'
        f'  <rect width="{n}" height="{n}"{rounding} fill="#ffffff"/>\n'
        f'  <path d="{d_attr}" fill="#000000" fill-rule="evenodd" shape-rendering="crispEdges"/>\n'
        f"</svg>\n"
    )
    with open(filename, "w", encoding="utf-8") as f:
        f.write(svg)


def _rounded_mask(size_px: int, frame_angle: float, matrix_size: int):
    """Alpha mask with anti-aliased corners. Only one corner is supersampled."""
    r_mod = deg_to_frame_radius_modules(frame_angle, matrix_size)
    radius = (r_mod / max(1, matrix_size)) * size_px
    if radius <= 0.5:
        return None

    # Anti-aliasing is invisible on huge exports and would cost much memory.
    aa = 4 if radius <= 1024 else 1
    side = math.ceil(radius)
    big = Image.new("L", (side * aa, side * aa), 0)
    diameter = round(2 * radius * aa) - 1
    ImageDraw.Draw(big).ellipse((0, 0, diameter, diameter), fill=255)
    corner = big.resize((side, side), resample=Image.Resampling.LANCZOS)

    mask = Image.new("L", (size_px, size_px), 255)
    mirrored = corner.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    far = size_px - side
    mask.paste(corner, (0, 0))
    mask.paste(mirrored, (far, 0))
    mask.paste(corner.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (0, far))
    mask.paste(mirrored.transpose(Image.Transpose.FLIP_TOP_BOTTOM), (far, far))
    return mask


def render_qr_image(matrix, size_px: int, frame_angle: float = 0.0):
    """Grayscale QR image ("L"), or "LA" when rounded corners need transparency."""
    n = len(matrix)
    pixels = bytes(0 if cell else 255 for row in matrix for cell in row)
    image = Image.frombytes("L", (n, n), pixels).resize(
        (size_px, size_px), resample=Image.Resampling.NEAREST
    )
    mask = _rounded_mask(size_px, frame_angle, n)
    if mask is not None:
        image.putalpha(mask)
    return image


def generate_png(
    matrix,
    target_size: int,
    png_filename: str,
    frame_angle: float = 0.0,
    logo_enabled: bool = False,
    logo_ratio: float = DEFAULT_LOGO_RATIO,
):
    if logo_enabled:
        matrix, _ = apply_logo_cutout(matrix, ratio=logo_ratio)
    image = render_qr_image(matrix, target_size, frame_angle)
    if image.mode == "L":
        image = image.convert("1", dither=Image.Dither.NONE)
    image.save(png_filename, format="PNG", dpi=PNG_DPI)
