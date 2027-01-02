# Changelog

All notable changes to QRcode are listed here, newest first.

## [2.7.0] - 2027-01-02

- Code split into modules; maximum resolution is now 16384 px.

## [2.6.1] - 2027-01-02

- The info card is now saved at exactly the chosen resolution, also below 600 px.

## [2.6.0] - 2026-12-31

- Eyedropper for picking the info card colour from anywhere on the screen; blue save button.

## [2.5.1] - 2026-12-31

- The info card now follows the corner rounding setting, and its call to action uses the same colour as the header.

## [2.5.0] - 2026-12-31

- The info card is now square (1:1) and can use the site's theme colour; all PNG files are tagged 300 DPI.

## [2.4.0] - 2026-12-31

- Optional info card (PNG) showing the real domain, a title and a call to action, with link warnings.

## [2.3.0] - 2026-12-30

- The interface language now follows the system language; the manual language menu was removed.

## [2.2.2] - 2026-12-29

- A wide quiet zone no longer enlarges the logo area over the QR code.

## [2.2.1] - 2026-12-29

- Menu and panel icon fix, logo size slider disabled when unused, tidier preview info.

## [2.2.0] - 2026-12-29

- Renamed to QRcode, new app icon, shown also in the top-left corner of the window.

## [2.1.1]

- Added author and GPL-3.0-or-later license information.

## [2.1.0]

- Export runs in the background, smaller PNG files, no redundant preview redraws, asks before replacing an existing PNG.

## [2.0.0]

- Native GTK 3 interface that follows the Linux Mint theme, dark mode, font and language.

## [1.8.0]

- Faster preview and export, smaller SVG/PNG files, far lower memory use; fixed PNG overwriting the SVG and a 1 px logo overdraw.

## [1.7.1]

- Auto-detected Linux Mint-style default UI font (Ubuntu / Noto Sans / Liberation Sans) with Tk fallback.

## [1.7.0]

- Set transparent PNG export checkbox to be unchecked by default.

## [1.6.9]

- Defaulted save dialog directory to user home folder with hidden files/folders hidden.

## [1.6.8]

- Displayed center logo area size (%) in the live preview panel and center guide.

## [1.6.7]

- Improved live preview responsiveness, visible error feedback, and fallback logo preview.

## [1.6.6]

- Moved outer frame rounding readout inline next to slider; removed spinbox & label below.

## [1.6.5]

- Added numeric percentage readout next to the center logo size slider.

## [1.6.4]

- Added optional white center logo space toggle & size slider (SVG & PNG).

## [1.6.3]

- Added optional Error Correction level selector (L / M / Q / H, default M).

## [1.6.2]

- Fixed syntax/paste issues, separated PNG error handling & clean SVG frame.

## [1.6.1]

- Removed the 0° reset button next to outer frame rounding.

## [1.6.0]

- Added 0–90° outer frame corner rounding (default 30°) for SVG & transparent PNG.
