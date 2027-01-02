# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""The main window."""
import os
import threading
from itertools import count

from gi.repository import Gdk, GdkPixbuf, GLib, Gtk
from PIL import ImageDraw

from .card import render_card
from .changelog import CHANGELOG
from .constants import (
    APP_ID,
    APP_VERSION,
    DEFAULT_ECC_LEVEL,
    DEFAULT_FRAME_ANGLE,
    DEFAULT_LOGO_RATIO,
    ECC_KEYS,
    LOCAL_ICON,
    MAX_RESOLUTION,
    PNG_DPI,
)
from .desktop import system_language
from .picker import ScreenColorPicker
from .qr import (
    apply_logo_cutout,
    build_qr_matrix,
    generate_clean_qr_svg,
    generate_png,
    render_qr_image,
)
from .translations import TRANSLATIONS
from .web import fetch_page_info, url_host, url_warnings


SAVE_BUTTON_CSS = b"""
button.qr-save { background-image: none; background-color: #2379e2; border-color: #1b62ba;
                 color: #ffffff; text-shadow: none; }
button.qr-save label { color: #ffffff; }
button.qr-save:hover { background-color: #3b8beb; }
button.qr-save:active { background-color: #1b62ba; }
button.qr-save:disabled { opacity: 0.5; }
"""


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

        self.res_spin = Gtk.SpinButton.new_with_range(64, MAX_RESOLUTION, 1)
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
