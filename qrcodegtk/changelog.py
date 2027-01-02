# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Jollaholisti <janne.tamming@protonmail.com>
#
# This program is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free Software
# Foundation, either version 3 of the License, or (at your option) any later
# version. It is distributed WITHOUT ANY WARRANTY; without even the implied
# warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See
# <https://www.gnu.org/licenses/> for details.
"""Version history shown in the About dialog."""

CHANGELOG = {
    "en": [
        ("2.7.0", "Code split into modules; maximum resolution is now 16384 px."),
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
        ("2.7.0", "Koodi jaettu moduuleihin; enimmäisresoluutio on nyt 16384 px."),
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
