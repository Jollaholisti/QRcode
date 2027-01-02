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
import urllib.parse
import urllib.request
from functools import lru_cache
from html.parser import HTMLParser
from itertools import count

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk
import qrcode
from PIL import Image, ImageColor, ImageDraw, ImageFont

APP_ID = "qrcode-gtk"
# Lets the icon work when the script is run straight from a source folder.
LOCAL_ICON = os.path.join(os.path.dirname(os.path.realpath(__file__)), APP_ID + ".svg")
APP_VERSION = "2.6.1"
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
        ("2.6.1", "The info card is now saved at exactly the chosen resolution, also below 600 px."),
        ("2.6.0", "Eyedropper for picking the info card colour from anywhere on the screen; blue save button."),
        ("2.5.1", "The info card now follows the corner rounding setting, and its call to action uses the same colour as the header."),
        ("2.5.0", "The info card is now square (1:1) and can use the site's theme colour; all PNG files are tagged 300 DPI."),
        ("2.4.0", "Optional info card (PNG) showing the real domain, a title and a call to action, with link warnings."),
        ("2.3.0", "The interface language now follows the system language; the manual language menu was removed."),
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
        ("2.6.1", "Tietokortti tallentuu nyt täsmälleen valitun resoluution kokoisena, myös alle 600 px:n asetuksilla."),
        ("2.6.0", "Pipetti, jolla tietokortin värin voi poimia mistä tahansa näytöltä; sininen tallennuspainike."),
        ("2.5.1", "Tietokortti noudattaa nyt reunojen pyöristystä, ja toimintakehotteen alue on samanvärinen kuin yläosa."),
        ("2.5.0", "Tietokortti on nyt neliö (1:1) ja voi käyttää sivuston teemaväriä; kaikkiin PNG-tiedostoihin merkitään 300 DPI."),
        ("2.4.0", "Valinnainen tietokortti (PNG), jossa näkyvät todellinen verkkotunnus, otsikko ja toimintakehote, sekä linkkivaroitukset."),
        ("2.3.0", "Käyttöliittymän kieli valitaan nyt järjestelmän kielen mukaan; käsin tehtävä kielivalinta poistettiin."),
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
        "card_small": '⚠ The card is small: text and code may be hard to read. Test before use.',
        "card_pick": 'Pick colour from screen',
        "card_reset": 'Automatic colour',
        "pick_hint": 'Click to pick a colour, Esc cancels',
        "pick_done": 'Card colour: {color}',
        "pick_failed": 'Picking from the screen does not work in this session (Wayland).',
        "card_check": 'Also save an info card (PNG)',
        "card_fetch": 'Fetch info from link',
        "card_title": 'Card title',
        "card_cta": 'Call to action',
        "card_default_cta": 'Scan to open',
        "card_privacy": 'Fetching opens the page once from this computer.',
        "card_need_url": 'The card needs a full http:// or https:// address.',
        "card_fetching": 'Fetching…',
        "card_fetched": 'Info fetched. Check the text before saving.',
        "card_failed": 'Could not fetch the page: {err}',
        "card_saved": '\n\nInfo card:\n{path}',
        "card_error": '\n\nThe info card failed: {err}',
        "warn_http": '⚠ Not encrypted (http).',
        "warn_redirect": '⚠ The link redirects to another address: {host}',
        "warn_idn": '⚠ The domain has special characters. Check it carefully.',
        "warn_userinfo": '⚠ The address contains “@”, which can mislead.',
        "title": "QRcode",
        "subtitle": "Vector SVG & crisp PNG export with live preview",
        "menu_info": "Info",
        "menu_about": "About & Changelog...",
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
        "card_small": '⚠ Kortti on pieni: teksti ja koodi voivat olla vaikealukuisia. Testaa ennen käyttöä.',
        "card_pick": 'Poimi väri näytöltä',
        "card_reset": 'Automaattinen väri',
        "pick_hint": 'Poimi väri napsauttamalla, Esc peruuttaa',
        "pick_done": 'Kortin väri: {color}',
        "pick_failed": 'Värin poiminta näytöltä ei toimi tässä istunnossa (Wayland).',
        "card_check": 'Tallenna myös tietokortti (PNG)',
        "card_fetch": 'Hae tiedot linkistä',
        "card_title": 'Kortin otsikko',
        "card_cta": 'Toimintakehote',
        "card_default_cta": 'Skannaa ja avaa',
        "card_privacy": 'Haku avaa sivun kerran tältä koneelta.',
        "card_need_url": 'Kortti vaatii kokonaisen http:// tai https:// -osoitteen.',
        "card_fetching": 'Haetaan…',
        "card_fetched": 'Tiedot haettu. Tarkista teksti ennen tallennusta.',
        "card_failed": 'Sivua ei voitu hakea: {err}',
        "card_saved": '\n\nTietokortti:\n{path}',
        "card_error": '\n\nTietokortin luonti epäonnistui: {err}',
        "warn_http": '⚠ Yhteys ei ole salattu (http).',
        "warn_redirect": '⚠ Linkki ohjaa toiseen osoitteeseen: {host}',
        "warn_idn": '⚠ Verkkotunnuksessa on erikoismerkkejä. Tarkista se huolella.',
        "warn_userinfo": '⚠ Osoitteessa on @-merkki, joka voi johtaa harhaan.',
        "title": "QRcode",
        "subtitle": "Vektori-SVG ja terävä PNG-vienti reaaliaikaisella esikatselulla",
        "menu_info": "Info",
        "menu_about": "Tietoja ja päivitykset...",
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
    image.save(png_filename, format="PNG", dpi=PNG_DPI)


PNG_DPI = (300, 300)
CARD_COLOR = "#1f5077"
CARD_FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"


def url_host(url):
    """Host name of a web address, in its ASCII form, or "" if not a web link."""
    try:
        parts = urllib.parse.urlsplit(url)
        host = parts.hostname or ""
        if parts.scheme not in ("http", "https") or not host:
            return ""
        return host.encode("idna").decode("ascii")
    except (ValueError, UnicodeError):
        return ""


def url_warnings(url, final_url):
    """Translation keys (and the target host) for things worth checking."""
    found = []
    host = url_host(url)
    if url.lower().startswith("http://"):
        found.append(("warn_http", ""))
    if "@" in urllib.parse.urlsplit(url).netloc:
        found.append(("warn_userinfo", ""))
    if "xn--" in host:
        found.append(("warn_idn", ""))
    target = url_host(final_url) if final_url else ""
    if target and target != host:
        found.append(("warn_redirect", target))
    return found


class _HeadParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.og_title, self.in_title = "", "", False
        self.colors = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            name = (attrs.get("name") or "").lower()
            if attrs.get("property") == "og:title":
                self.og_title = attrs.get("content") or ""
            elif name in ("theme-color", "msapplication-tilecolor"):
                # Keep the first one: later ones are often dark-mode variants.
                self.colors.setdefault(name, attrs.get("content") or "")

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data


def fetch_page_info(url):
    """(title, final address, theme colour or ""). Reads at most 512 KiB of the page."""
    request = urllib.request.Request(url, headers={"User-Agent": "QRcode/" + APP_VERSION})
    with urllib.request.urlopen(request, timeout=8) as response:
        final_url = response.geturl()
        charset = response.headers.get_content_charset() or "utf-8"
        data = response.read(512 * 1024)
    try:
        page = data.decode(charset, "replace")
    except LookupError:
        page = data.decode("utf-8", "replace")
    parser = _HeadParser()
    parser.feed(page)
    # Drop control and direction-changing characters that could disguise text.
    title = "".join(c for c in " ".join((parser.og_title or parser.title).split()) if c.isprintable())
    color = parser.colors.get("theme-color") or parser.colors.get("msapplication-tilecolor")
    return title[:80], final_url, _hex_color(color)


def _hex_color(value):
    """A CSS colour as #rrggbb, or "" if it cannot be read."""
    try:
        return "#%02x%02x%02x" % ImageColor.getrgb((value or "").strip())[:3]
    except ValueError:
        return ""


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


SAVE_BUTTON_CSS = b"""
button.qr-save { background-image: none; background-color: #2379e2; border-color: #1b62ba;
                 color: #ffffff; text-shadow: none; }
button.qr-save label { color: #ffffff; }
button.qr-save:hover { background-color: #3b8beb; }
button.qr-save:active { background-color: #1b62ba; }
button.qr-save:disabled { opacity: 0.5; }
"""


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


class QRcodeWindow(Gtk.ApplicationWindow):
    PREVIEW_SIZE = 280

    def __init__(self, app):
        super().__init__(application=app)
        self.lang = system_language()
        self.last_dir = os.path.expanduser("~")
        self.preview_job = None
        self.preview_key = None
        self.final_url = self.page_color = self.picked_color = ""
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

        rows = count()

        def add(key, widget):
            form.attach(self._label(key, bold=True), 0, next(rows), 1, 1)
            widget.set_hexpand(True)
            form.attach(widget, 0, next(rows), 1, 1)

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

        self.card_check = self._translated(Gtk.CheckButton(), "card_check")
        form.attach(self.card_check, 0, next(rows), 1, 1)
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.fetch_button = self._translated(Gtk.Button(), "card_fetch")
        self.fetch_button.connect("clicked", self.on_fetch)
        card.add(self.fetch_button)
        self.title_entry = Gtk.Entry(max_length=80)
        self.cta_entry = Gtk.Entry(max_length=60, text=self.t("card_default_cta"))
        for key, entry in (("card_title", self.title_entry), ("card_cta", self.cta_entry)):
            card.add(self._label(key))
            card.add(entry)
            entry.connect("changed", self.schedule_preview)
        colors = Gtk.Box(spacing=6, homogeneous=True)
        pick = self._translated(Gtk.Button(), "card_pick")
        pick.set_image(Gtk.Image.new_from_icon_name("color-select-symbolic", Gtk.IconSize.BUTTON))
        pick.set_always_show_image(True)
        pick.connect("clicked", self.on_pick_color)
        reset = self._translated(Gtk.Button(), "card_reset")
        reset.connect("clicked", lambda _b: self.set_picked_color(""))
        colors.add(pick)
        colors.add(reset)
        card.add(colors)
        self.card_status = self._label()
        self.translators.append(lambda: self.card_status.set_text(self.t("card_privacy")))
        self.card_status.set_line_wrap(True)
        self.card_status.set_max_width_chars(40)
        card.add(self.card_status)
        self.revealer = Gtk.Revealer()
        self.revealer.add(card)
        form.attach(self.revealer, 0, next(rows), 1, 1)
        self.card_check.connect("toggled", self.on_card_toggled)
        self.url_entry.connect("changed", self.forget_page)

        save = self.save_button = self._translated(Gtk.Button(), "save_btn")
        save.get_style_context().add_class("qr-save")
        css = Gtk.CssProvider()
        css.load_from_data(SAVE_BUTTON_CSS)
        save.get_style_context().add_provider(css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        save.get_child() and save.get_child().get_style_context().add_provider(
            css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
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

    def on_card_toggled(self, check):
        self.revealer.set_reveal_child(check.get_active())
        self.schedule_preview()

    def forget_page(self, *_args):
        """Fetched facts belong to one address only."""
        self.final_url = self.page_color = ""
        self.title_entry.set_text("")
        self.card_status.set_text(self.t("card_privacy"))

    def on_fetch(self, _button):
        url = self.url_entry.get_text().strip()
        if not url_host(url):
            self.card_status.set_text(self.t("card_need_url"))
            return
        self.fetch_button.set_sensitive(False)
        self.card_status.set_text(self.t("card_fetching"))

        def work():
            try:
                result = fetch_page_info(url), None
            except Exception as error:
                result = None, str(error)
            GLib.idle_add(self.on_fetched, url, *result)

        threading.Thread(target=work, daemon=True).start()

    def on_fetched(self, url, info, error):
        self.fetch_button.set_sensitive(True)
        if url != self.url_entry.get_text().strip():
            self.card_status.set_text(self.t("card_privacy"))
        elif error:
            self.card_status.set_text(self.t("card_failed").format(err=error))
        else:
            title, self.final_url, self.page_color = info
            self.title_entry.set_text(title)
            self.card_status.set_text(self.t("card_fetched"))
            self.schedule_preview()
        return False

    def card_data(self, url):
        """Card contents, or None when no card is wanted or possible."""
        host = url_host(url)
        if not self.card_check.get_active() or not host:
            return None
        target = url_host(self.final_url) if self.final_url else ""
        return dict(title=self.title_entry.get_text().strip(), host=host,
                    redirect=target if target != host else "",
                    cta=self.cta_entry.get_text().strip(), color=self.picked_color or self.page_color,
                    angle=round(self.radius_scale.get_value()))

    def on_pick_color(self, _button):
        if "Wayland" in type(Gdk.Display.get_default()).__name__:
            self.card_status.set_text(self.t("pick_failed"))
            return
        self.picker = ScreenColorPicker(self.t("pick_hint"), self.set_picked_color)

    def set_picked_color(self, color):
        """A picked colour wins over the site's own; "" returns to automatic."""
        self.picked_color = color
        self.card_status.set_text(
            self.t("pick_done").format(color=color) if color else self.t("card_privacy"))
        self.schedule_preview()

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
        card = self.card_data(url)
        key = (url, border, res, round(angle), pct, logo, self.ecc_level,
               self.card_check.get_active(), self.final_url, str(card))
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
        if card:
            image = render_card(matrix, 600, **card)
            image.thumbnail((self.PREVIEW_SIZE, self.PREVIEW_SIZE))
            image = image.convert("RGBA")
        # Transparent corners show the theme's own background.
        self.preview.set_from_pixbuf(GdkPixbuf.Pixbuf.new_from_bytes(
            GLib.Bytes.new(image.tobytes()), GdkPixbuf.Colorspace.RGB, True, 8,
            image.width, image.height, image.width * 4))
        notes = []
        if self.card_check.get_active():
            if card is None:
                notes.append(self.t("card_need_url"))
            else:
                if res < 300:
                    notes.append(self.t("card_small"))
                notes += [self.t(k).format(host=h) for k, h in url_warnings(url, self.final_url)]
        if notes:
            self.logo_label.set_text("\n".join([self.logo_label.get_text()] + notes))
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
        card = self.card_data(s["url"])
        card_path = os.path.splitext(path)[0] + "_card.png" if card else None
        if card_path and os.path.exists(card_path):
            if self._message(Gtk.MessageType.QUESTION, os.path.basename(card_path) + " ?",
                             card_path, Gtk.ButtonsType.OK_CANCEL) != Gtk.ResponseType.OK:
                return
        if card:
            card["path"] = card_path
        self.last_dir = os.path.dirname(path)
        self._set_busy(True)
        # Widgets are read above; the worker only gets plain values.
        threading.Thread(
            target=self._export,
            args=(s, self.ecc_level, path, png_path if want_png else None, card),
        ).start()

    def _set_busy(self, busy):
        self.busy = busy
        self.save_button.set_sensitive(not busy)
        window = self.get_window()
        if window:
            cursor = Gdk.Cursor.new_from_name(window.get_display(), "progress") if busy else None
            window.set_cursor(cursor)

    def _export(self, s, ecc_level, path, png_path, card=None):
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
        if card:
            card_path = card.pop("path")
            try:
                if s["logo"]:
                    matrix, _ = apply_logo_cutout(matrix, ratio=s["pct"] / 100)
                side = s["res"]
                render_card(matrix, side, **card).save(card_path, format="PNG", dpi=PNG_DPI)
                text += self.t("card_saved").format(path=card_path)
            except Exception as error:
                text += self.t("card_error").format(err=error)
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
