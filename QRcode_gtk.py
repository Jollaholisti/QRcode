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
"""QR code generator, GTK 3 edition for Linux Mint (follows the system theme)."""
import locale
import math
import os
import threading
from functools import lru_cache

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk
import qrcode
from PIL import Image, ImageDraw

APP_ID = "qrcode-gtk"
# Lets the icon work when the script is run straight from a source folder.
LOCAL_ICON = os.path.join(os.path.dirname(os.path.realpath(__file__)), APP_ID + ".svg")
APP_VERSION = "2.2.2"
DEFAULT_FRAME_ANGLE = 30.0
DEFAULT_ECC_LEVEL = "M"
DEFAULT_LOGO_RATIO = 0.18  # 18% of matrix width
MAX_FRAME_RADIUS_RATIO = 0.45
ECC_KEYS = ("L", "M", "Q", "H")

ECC_LEVELS = {
    "L": qrcode.constants.ERROR_CORRECT_L,
    "M": qrcode.constants.ERROR_CORRECT_M,
    "Q": qrcode.constants.ERROR_CORRECT_Q,
    "H": qrcode.constants.ERROR_CORRECT_H,
}

CHANGELOG = {
    "en": [
        ("2.2.2", "A wide quiet zone no longer enlarges the logo area over the QR code."),
        ("2.2.1", "Menu and panel icon fix, logo size slider disabled when unused, tidier preview info."),
        ("2.2.0", "Renamed to QRcode, new app icon, shown also in the top-left corner of the window."),
        ("2.1.1", "Added author and GPL-3.0-or-later license information."),
        ("2.1.0", "Export runs in the background, smaller PNG files, no redundant preview redraws, asks before replacing an existing PNG."),
        ("2.0.0", "Native GTK 3 interface that follows the Linux Mint theme, dark mode, font and language."),
        ("1.8.0", "Faster preview and export, smaller SVG/PNG files, far lower memory use; fixed PNG overwriting the SVG and a 1 px logo overdraw."),
        ("1.7.1", "Auto-detected Linux Mint-style default UI font (Ubuntu / Noto Sans / Liberation Sans) with Tk fallback."),
        ("1.7.0", "Set transparent PNG export checkbox to be unchecked by default."),
        ("1.6.9", "Defaulted save dialog directory to user home folder with hidden files/folders hidden."),
        ("1.6.8", "Displayed center logo area size (%) in the live preview panel and center guide."),
        ("1.6.7", "Improved live preview responsiveness, visible error feedback, and fallback logo preview."),
        ("1.6.6", "Moved outer frame rounding readout inline next to slider; removed spinbox & label below."),
        ("1.6.5", "Added numeric percentage readout next to the center logo size slider."),
        ("1.6.4", "Added optional white center logo space toggle & size slider (SVG & PNG)."),
        ("1.6.3", "Added optional Error Correction level selector (L / M / Q / H, default M)."),
        ("1.6.2", "Fixed syntax/paste issues, separated PNG error handling & clean SVG frame."),
        ("1.6.1", "Removed the 0° reset button next to outer frame rounding."),
        ("1.6.0", "Added 0–90° outer frame corner rounding (default 30°) for SVG & transparent PNG."),
    ],
    "fi": [
        ("2.2.2", "Leveä reunus ei enää suurenna logoaluetta QR-koodin päälle."),
        ("2.2.1", "Korjaus valikon ja paneelin kuvakkeeseen, logon kokosäädin pois käytöstä kun sitä ei tarvita, siistimpi esikatselun tietorivi."),
        ("2.2.0", "Uusi nimi QRcode ja oma kuvake, joka näkyy myös ikkunan vasemmassa yläkulmassa."),
        ("2.1.1", "Lisätty tekijätiedot ja GPL-3.0-or-later-lisenssi."),
        ("2.1.0", "Vienti taustalla, pienemmät PNG-tiedostot, ei turhia esikatselun piirtoja, kysyy ennen olemassa olevan PNG:n korvaamista."),
        ("2.0.0", "Natiivi GTK 3 -käyttöliittymä, joka seuraa Linux Mintin teemaa, tummaa tilaa, fonttia ja kieltä."),
        ("1.8.0", "Nopeampi esikatselu ja vienti, pienemmät SVG/PNG-tiedostot, selvästi pienempi muistinkulutus; korjattu PNG:n tallentuminen SVG:n päälle ja logoalueen 1 px ylipiirto."),
        ("1.7.1", "Lisätty Linux Mintin oletusfontin automaattinen tunnistus (Ubuntu / Noto Sans / Liberation Sans) Tk-varalla."),
        ("1.7.0", "Muutettu läpinäkyvän PNG-kopion vientivalinta olemaan oletuksena pois päältä."),
        ("1.6.9", "Asetettu tallennusikkunan oletuskansioksi käyttäjän kotikansio ilman piilotiedostoja."),
        ("1.6.8", "Lisätty keskialueen koon (%) näyttö esikatseluikkunaan ja keskiruudun ohjeviivaan."),
        ("1.6.7", "Parannettu esikatselun reagointia, näkyvä virheilmoitus ja varapiirto logoalueelle."),
        ("1.6.6", "Siirretty ulkoreunan pyöristyksen lukema palkin perään; poistettu spinbox ja alateksti."),
        ("1.6.5", "Lisätty prosenttilukeman näyttö logoalueen kokoliukusäätimen viereen."),
        ("1.6.4", "Lisätty valinnainen valkoinen logoalue keskelle ja koon säätö (SVG ja PNG)."),
        ("1.6.3", "Lisätty valinnainen virheenkorjaustaso (L / M / Q / H, oletus M)."),
        ("1.6.2", "Korjattu liitos-/syntaksivirheet, erotettu PNG-virheet ja siistitty SVG-kehys."),
        ("1.6.1", "Poistettu 0° palautuspainike ulkoreunan pyöristyksen vierestä."),
        ("1.6.0", "Lisätty ulkoreunan pyöristys 0–90° (oletus 30°) SVG- ja läpinäkyvään PNG-vientiin."),
    ],
}

TRANSLATIONS = {
    "en": {
        "title": "QRcode",
        "subtitle": "Vector SVG & crisp PNG export with live preview",
        "menu_info": "Info",
        "menu_about": "About & Changelog...",
        "language": "Language",
        "url": "URL or text",
        "resolution": "Resolution (px)",
        "border": "Quiet zone / border",
        "ecc": "Error correction",
        "ecc_options": [
            "L — Low (~7%)",
            "M — Medium (~15%)",
            "Q — Quartile (~25%, logos)",
            "H — High (~30%, logos)",
        ],
        "frame_radius": "Outer frame rounding (0–90°)",
        "logo_space": "Reserve white center area for logo",
        "logo_size": "Center area size (%)",
        "export_png": "Also export transparent PNG (GIMP / Facebook / social)",
        "save_btn": "Generate & Save SVG",
        "preview_label": "Live Preview",
        "preview_hint": "Enter a URL or text to preview",
        "preview_info": "Matrix: {n}x{n}  •  ECC: {ecc}  •  Export: {res}x{res} px",
        "preview_logo_on": "Center area: {pct}% ({px}x{px} px)",
        "preview_logo_off": "Center area: Off ({pct}%)",
        "info_title": "About & Changelog",
        "info_version": "Version {ver}",
        "info_desc": "Generates sharp merged SVG QR codes with selectable ECC, optional white logo area, outer rounding, and PNG export.",
        "info_changelog_hdr": "What's new / Update history",
        "close_btn": "Close",
        "missing_url_title": "Missing URL",
        "missing_url_msg": "Please enter a valid URL or text first.",
        "logo_ecc_warn_title": "Low error correction for logo",
        "logo_ecc_warn_msg": "With a center logo area, Q or H error correction is recommended. Continue anyway?",
        "dialog_title": "Save QR Code SVG",
        "file_type": "SVG Vector Image",
        "done_title": "Saved",
        "done_msg": "Saved SVG:\n{svg_path}",
        "done_png_line": "\n\nSaved PNG:\n{png_path}",
        "png_error_warn": "\n\nNote: SVG saved, but PNG export failed:\n{err}",
        "error_title": "Error",
        "error_msg": "Failed to save SVG:\n{err}",
    },
    "fi": {
        "title": "QRcode",
        "subtitle": "Vektori-SVG ja terävä PNG-vienti reaaliaikaisella esikatselulla",
        "menu_info": "Info",
        "menu_about": "Tietoja ja päivitykset...",
        "language": "Kieli",
        "url": "Linkki (URL) tai teksti",
        "resolution": "Resoluutio (px)",
        "border": "Reunamarginaali",
        "ecc": "Virheenkorjaus",
        "ecc_options": [
            "L — Matala (~7 %)",
            "M — Keskitaso (~15 %)",
            "Q — Korkea (~25 %, logot)",
            "H — Maksimi (~30 %, logot)",
        ],
        "frame_radius": "Ulkoreunan pyöristys (0–90°)",
        "logo_space": "Varaa valkoinen logoalue keskelle",
        "logo_size": "Logoalueen koko (%)",
        "export_png": "Tallenna myös läpinäkyvä PNG (GIMP / Facebook / some)",
        "save_btn": "Luo ja tallenna SVG",
        "preview_label": "Esikatselu",
        "preview_hint": "Syötä linkki tai teksti esikatselua varten",
        "preview_info": "Ruudukko: {n}x{n}  •  ECC: {ecc}  •  Vienti: {res}x{res} px",
        "preview_logo_on": "Logoalue: {pct} % ({px}x{px} px)",
        "preview_logo_off": "Logoalue: Pois ({pct} %)",
        "info_title": "Tietoja ja päivitykset",
        "info_version": "Versio {ver}",
        "info_desc": "Luo teräviä yhdistettyjä SVG QR-koodeja valittavalla virheenkorjauksella, valinnaisella valkoisella logoalueella ja PNG-viennillä.",
        "info_changelog_hdr": "Päivityshistoria",
        "close_btn": "Sulje",
        "missing_url_title": "Puuttuva linkki",
        "missing_url_msg": "Syötä ensin kelvollinen linkki tai teksti.",
        "logo_ecc_warn_title": "Matala virheenkorjaus logolle",
        "logo_ecc_warn_msg": "Logoalueen kanssa suositellaan tasoa Q tai H. Jatketaanko silti?",
        "dialog_title": "Tallenna QR-koodi SVG",
        "file_type": "SVG Vektorikuva",
        "done_title": "Tallennettu",
        "done_msg": "SVG tallennettiin:\n{svg_path}",
        "done_png_line": "\n\nPNG tallennettiin:\n{png_path}",
        "png_error_warn": "\n\nHuom: SVG tallennettiin, mutta PNG-vienti epäonnistui:\n{err}",
        "error_title": "Virhe",
        "error_msg": "SVG-tiedoston tallennus epäonnistui:\n{err}",
    },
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
            prev, curr = start, outgoing[start].pop()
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
    image.save(png_filename, format="PNG")


def system_language() -> str:
    name = locale.getlocale(locale.LC_MESSAGES)[0] or os.environ.get("LANG", "")
    return "fi" if name.lower().startswith("fi") else "en"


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


class QRcodeWindow(Gtk.ApplicationWindow):
    PREVIEW_SIZE = 280

    def __init__(self, app):
        super().__init__(application=app)
        self.lang = system_language()
        self.last_dir = os.path.expanduser("~")
        self.preview_job = None
        self.preview_key = None
        self.busy = False
        self.translators = []  # callables that refresh the visible texts
        self._setup_titlebar()
        self._build_ui()
        self.apply_language()
        self.connect("destroy", self._on_destroy)
        # Do not close in the middle of writing a file.
        self.connect("delete-event", lambda *_: self.busy)

    def _setup_titlebar(self):
        """Own title bar, so the icon is always visible in the top-left corner."""
        if Gtk.IconTheme.get_default().has_icon(APP_ID):
            self.set_icon_name(APP_ID)
            image = Gtk.Image.new_from_icon_name(APP_ID, Gtk.IconSize.LARGE_TOOLBAR)
        elif os.path.exists(LOCAL_ICON):
            self.set_icon_from_file(LOCAL_ICON)
            image = Gtk.Image.new_from_pixbuf(
                GdkPixbuf.Pixbuf.new_from_file_at_size(LOCAL_ICON, 24, 24))
        else:
            image = Gtk.Image()
        self.header = Gtk.HeaderBar(show_close_button=True)
        # Keep the system's window buttons, minus a second icon or app menu.
        layout = Gtk.Settings.get_default().get_property("gtk-decoration-layout") or ""
        sides = (layout or ":minimize,maximize,close").split(":")
        self.header.set_decoration_layout(":".join(
            ",".join(b for b in side.split(",") if b not in ("menu", "icon"))
            for side in sides))
        self.header.pack_start(image)
        self.set_titlebar(self.header)

    def t(self, key):
        return TRANSLATIONS[self.lang][key]

    def _label(self, key=None, bold=False, dim=False):
        label = Gtk.Label(xalign=0)
        if bold:
            label.get_style_context().add_class("heading")
        if dim:
            label.get_style_context().add_class("dim-label")
        if key:
            def refresh():
                if bold:
                    label.set_markup(f"<b>{GLib.markup_escape_text(self.t(key))}</b>")
                else:
                    label.set_text(self.t(key))
            self.translators.append(refresh)
        return label

    def _translated(self, widget, key):
        self.translators.append(lambda: widget.set_label(self.t(key)))
        return widget

    def _scale(self, low, high, value):
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, low, high, 1)
        scale.set_value(value)
        scale.set_digits(0)
        scale.set_value_pos(Gtk.PositionType.RIGHT)
        scale.connect("value-changed", self.schedule_preview)
        return scale

    def _build_ui(self):
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(root)

        # Traditional menubar, as in Mint's own XApps.
        menubar = Gtk.MenuBar()
        info = self._translated(Gtk.MenuItem(), "menu_info")
        menu = Gtk.Menu()
        about = self._translated(Gtk.MenuItem(), "menu_about")
        about.connect("activate", self.show_about)
        menu.append(about)
        info.set_submenu(menu)
        menubar.append(info)
        root.pack_start(menubar, False, False, 0)

        body = Gtk.Box(spacing=24, margin=18)
        root.pack_start(body, True, True, 0)
        form = Gtk.Grid(row_spacing=8, column_spacing=12, hexpand=True)
        body.pack_start(form, True, True, 0)

        rows = iter(range(20))

        def add(key, widget):
            form.attach(self._label(key, bold=True), 0, next(rows), 1, 1)
            widget.set_hexpand(True)
            form.attach(widget, 0, next(rows), 1, 1)

        self.lang_combo = Gtk.ComboBoxText()
        for code, name in (("en", "English (EN)"), ("fi", "Suomi (FI)")):
            self.lang_combo.append(code, name)
        self.lang_combo.set_active_id(self.lang)
        self.lang_combo.connect("changed", self.on_lang_change)
        add("language", self.lang_combo)

        self.url_entry = Gtk.Entry(text="https://example.com")
        self.url_entry.connect("changed", self.schedule_preview)
        add("url", self.url_entry)

        self.res_spin = Gtk.SpinButton.new_with_range(64, 32768, 1)
        self.res_spin.set_value(1024)
        self.res_spin.connect("value-changed", self.schedule_preview)
        add("resolution", self.res_spin)

        self.border_spin = Gtk.SpinButton.new_with_range(0, 20, 1)
        self.border_spin.set_value(4)
        self.border_spin.connect("value-changed", self.schedule_preview)
        add("border", self.border_spin)

        self.ecc_combo = Gtk.ComboBoxText()
        self.ecc_combo.connect("changed", self.schedule_preview)
        self.ecc_level = DEFAULT_ECC_LEVEL
        add("ecc", self.ecc_combo)

        self.radius_scale = self._scale(0, 90, DEFAULT_FRAME_ANGLE)
        add("frame_radius", self.radius_scale)

        self.logo_check = self._translated(Gtk.CheckButton(), "logo_space")
        self.logo_check.connect("toggled", self.schedule_preview)
        form.attach(self.logo_check, 0, next(rows), 1, 1)

        self.logo_scale = self._scale(10, 26, round(DEFAULT_LOGO_RATIO * 100))
        add("logo_size", self.logo_scale)
        self.logo_scale.set_sensitive(False)
        self.logo_check.connect(
            "toggled", lambda check: self.logo_scale.set_sensitive(check.get_active()))

        self.png_check = self._translated(Gtk.CheckButton(), "export_png")
        form.attach(self.png_check, 0, next(rows), 1, 1)

        save = self.save_button = self._translated(Gtk.Button(), "save_btn")
        save.get_style_context().add_class("suggested-action")  # theme accent
        save.connect("clicked", self.on_generate)
        form.attach(save, 0, next(rows), 1, 1)

        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        body.pack_start(side, False, False, 0)
        side.pack_start(self._label("preview_label", bold=True), False, False, 0)
        self.preview = Gtk.Image()
        self.preview.set_size_request(self.PREVIEW_SIZE, self.PREVIEW_SIZE)
        side.pack_start(self.preview, False, False, 0)
        self.info_label = self._label(dim=True)
        self.logo_label = self._label()
        for label in (self.info_label, self.logo_label):
            label.set_line_wrap(True)
            label.set_max_width_chars(34)
            label.set_xalign(0.5)
            side.pack_start(label, False, False, 0)

    def apply_language(self):
        title = f"{self.t('title')} v{APP_VERSION}"
        self.set_title(title)
        self.header.set_title(title)
        for refresh in self.translators:
            refresh()
        level = self.ecc_level
        self.ecc_combo.remove_all()
        for key, text in zip(ECC_KEYS, self.t("ecc_options")):
            self.ecc_combo.append(key, text)
        self.ecc_combo.set_active_id(level)
        self.schedule_preview()

    def on_lang_change(self, combo):
        self.lang = combo.get_active_id()
        self.apply_language()

    def schedule_preview(self, *_args):
        self.ecc_level = self.ecc_combo.get_active_id() or self.ecc_level
        if self.preview_job is None and hasattr(self, "logo_label"):
            self.preview_job = GLib.timeout_add(40, self.update_preview)

    def _on_destroy(self, *_args):
        if self.preview_job is not None:
            GLib.source_remove(self.preview_job)
            self.preview_job = None

    def _settings(self):
        for spin in (self.res_spin, self.border_spin):
            spin.update()  # commit text that is still being typed
        return dict(
            url=self.url_entry.get_text().strip(),
            res=self.res_spin.get_value_as_int(),
            border=self.border_spin.get_value_as_int(),
            angle=round(self.radius_scale.get_value()),
            logo=self.logo_check.get_active(),
            pct=round(self.logo_scale.get_value()),
        )

    def update_preview(self):
        self.preview_job = None
        url = self.url_entry.get_text().strip()
        border = self.border_spin.get_value_as_int()
        res = self.res_spin.get_value_as_int()
        angle = self.radius_scale.get_value()
        pct = round(self.logo_scale.get_value())
        logo = self.logo_check.get_active()
        key = (url, border, res, round(angle), pct, logo, self.ecc_level, self.lang)
        if key == self.preview_key:
            return False
        self.preview_key = key
        try:
            if not url or url == "https://":
                raise ValueError(self.t("preview_hint"))
            matrix = build_qr_matrix(url, border=border, ecc_level=self.ecc_level)
        except Exception as error:
            self.preview.clear()
            self.info_label.set_text(str(error))
            self.logo_label.set_text("")
            return False

        n, box = len(matrix), None
        if logo:
            matrix, box = apply_logo_cutout(matrix, ratio=pct / 100)
        image = render_qr_image(matrix, self.PREVIEW_SIZE, angle).convert("RGBA")
        if box:
            start, end = (round(v / n * self.PREVIEW_SIZE) for v in box)
            ImageDraw.Draw(image).rectangle((start, start, end - 1, end - 1), outline="#94a3b8")
            px = round((box[1] - box[0]) / n * res)
            self.logo_label.set_text(self.t("preview_logo_on").format(pct=pct, px=px))
        else:
            self.logo_label.set_text(self.t("preview_logo_off").format(pct=pct))
        size = self.PREVIEW_SIZE
        # Transparent corners show the theme's own background.
        self.preview.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_bytes(
            GLib.Bytes.new(image.tobytes()), GdkPixbuf.Colorspace.RGB, True, 8,
            size, size, size * 4))
        info = self.t("preview_info").format(n=n, ecc=self.ecc_level, res=res)
        # Break before the last item, so "px" never wraps on its own.
        self.info_label.set_text("\n".join(part.strip() for part in info.rsplit("•", 1)))
        return False

    def _message(self, kind, title, text="", buttons=Gtk.ButtonsType.OK):
        dialog = Gtk.MessageDialog(
            transient_for=self, modal=True, message_type=kind, buttons=buttons, text=title)
        dialog.format_secondary_text(text)
        answer = dialog.run()
        dialog.destroy()
        return answer

    def _ask_filename(self):
        dialog = Gtk.FileChooserNative.new(
            self.t("dialog_title"), self, Gtk.FileChooserAction.SAVE, None, None)
        dialog.set_current_folder(self.last_dir)
        dialog.set_current_name("qrcode.svg")
        dialog.set_do_overwrite_confirmation(True)
        dialog.set_show_hidden(False)
        only_svg = Gtk.FileFilter()
        only_svg.set_name(self.t("file_type"))
        only_svg.add_pattern("*.svg")
        dialog.add_filter(only_svg)
        path = dialog.get_filename() if dialog.run() == Gtk.ResponseType.ACCEPT else None
        dialog.destroy()
        return path

    def on_generate(self, _button):
        s = self._settings()
        if not s["url"] or s["url"] == "https://":
            self._message(Gtk.MessageType.WARNING, self.t("missing_url_title"), self.t("missing_url_msg"))
            return
        if s["logo"] and self.ecc_level in ("L", "M"):
            answer = self._message(
                Gtk.MessageType.QUESTION, self.t("logo_ecc_warn_title"),
                self.t("logo_ecc_warn_msg"), Gtk.ButtonsType.YES_NO)
            if answer != Gtk.ResponseType.YES:
                return
        chosen = self._ask_filename()
        if not chosen:
            return
        stem, ext = os.path.splitext(chosen)
        path = chosen if ext.lower() == ".svg" else (stem if ext.lower() == ".png" else chosen) + ".svg"
        # The dialog only confirmed the typed name, so check a changed one too.
        if path != chosen and os.path.exists(path):
            if self._message(Gtk.MessageType.QUESTION, os.path.basename(path) + " ?",
                             path, Gtk.ButtonsType.OK_CANCEL) != Gtk.ResponseType.OK:
                return
        want_png = self.png_check.get_active()
        png_path = os.path.splitext(path)[0] + ".png"
        if want_png and os.path.exists(png_path):
            if self._message(Gtk.MessageType.QUESTION, os.path.basename(png_path) + " ?",
                             png_path, Gtk.ButtonsType.OK_CANCEL) != Gtk.ResponseType.OK:
                return
        self.last_dir = os.path.dirname(path)
        self._set_busy(True)
        # Widgets are read above; the worker only gets plain values.
        threading.Thread(
            target=self._export,
            args=(s, self.ecc_level, path, png_path if want_png else None),
        ).start()

    def _set_busy(self, busy):
        self.busy = busy
        self.save_button.set_sensitive(not busy)
        window = self.get_window()
        if window:
            cursor = Gdk.Cursor.new_from_name(window.get_display(), "progress") if busy else None
            window.set_cursor(cursor)

    def _export(self, s, ecc_level, path, png_path):
        """Runs off the main loop, so large exports do not freeze the window."""
        options = dict(frame_angle=s["angle"], logo_enabled=s["logo"], logo_ratio=s["pct"] / 100)
        try:
            matrix = build_qr_matrix(s["url"], border=s["border"], ecc_level=ecc_level)
            generate_clean_qr_svg(matrix, s["res"], path, **options)
        except Exception as error:
            GLib.idle_add(self._export_done, Gtk.MessageType.ERROR, "error_title",
                          self.t("error_msg").format(err=error))
            return
        text = self.t("done_msg").format(svg_path=path)
        if png_path:
            try:
                generate_png(matrix, s["res"], png_path, **options)
                text += self.t("done_png_line").format(png_path=png_path)
            except Exception as error:
                text += self.t("png_error_warn").format(err=error)
        GLib.idle_add(self._export_done, Gtk.MessageType.INFO, "done_title", text)

    def _export_done(self, kind, title_key, text):
        self._set_busy(False)
        self._message(kind, self.t(title_key), text)
        return False

    def show_about(self, _item):
        dialog = Gtk.AboutDialog(transient_for=self, modal=True)
        dialog.set_program_name(self.t("title"))
        dialog.set_version(APP_VERSION)
        history = "\n".join(f"v{v}: {note}" for v, note in CHANGELOG[self.lang])
        dialog.set_comments(self.t("info_desc"))
        dialog.set_authors(["Jollaholisti <janne.tamming@protonmail.com>"])
        dialog.set_copyright("Copyright © 2026 Jollaholisti")
        dialog.set_license_type(Gtk.License.GPL_3_0)  # "version 3 or later"
        dialog.set_website("https://github.com/Jollaholisti")
        dialog.set_website_label("GitHub")
        dialog.set_logo_icon_name(APP_ID)
        view = Gtk.TextView(editable=False, wrap_mode=Gtk.WrapMode.WORD, left_margin=6)
        view.get_buffer().set_text(history)
        scroll = Gtk.ScrolledWindow(min_content_height=140, margin=12)
        scroll.add(view)
        dialog.get_content_area().pack_start(scroll, True, True, 0)
        scroll.show_all()
        dialog.run()
        dialog.destroy()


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


if __name__ == "__main__":
    try:
        locale.setlocale(locale.LC_ALL, "")
    except locale.Error:
        pass
    GLib.set_prgname(APP_ID)
    QRcodeApp().run(None)
