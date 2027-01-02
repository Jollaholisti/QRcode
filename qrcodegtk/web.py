# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""Reading facts from a web address."""
import urllib.parse
import urllib.request
from html.parser import HTMLParser

from PIL import ImageColor

from .constants import APP_VERSION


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
