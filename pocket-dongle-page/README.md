# The Pocket-Dongle-S3's flashing page

An unofficial page that explains, helps people buy and flashes only the
Pocket-Dongle-S3. The installer is this repository's [web
flasher](../web-flasher/README.md), unchanged; `build_site.py` puts the page
around it, and stops if the HTML it changes has moved.

| File | What it is |
|---|---|
| `text.json` | The page's words in each language. Keys that web-flasher/i18n.js has replace its text |
| `top.html`, `intro.html`, `boot.html` | The header, everything above the installer, and its "hold BOOT" step; text comes from `text.json` |
| `page.css` | Layout, in the design system's tokens |
| `pds.css`, `theme.js` | The compiled Paul Design System (Fun theme) and its light and dark switch, copied from `paulobrien/bot-board`'s `public/`. MIT, see `pds-LICENSE.txt`. Don't edit them here |
| `images/` | The dongle's photo, with example values put on its screen, and the screens `screens.c` draws |
| `build_site.py` | Makes the site. The AliExpress links are at its top |

To draw the screens again after changing `view.c`, from this folder:

```sh
E=../esp32; cc -std=gnu11 -D'CONFIG_HOMEHUB_BUTTON_LABEL="BOOT"' \
  -DCONFIG_HOMEHUB_LED_BACKEND_POCKET_DONGLE_ST7735=1 \
  -I$E/main/boards/pocket-dongle-s3 -I$E/main screens.c $E/main/pixel_font.c -o /tmp/screens
/tmp/screens /tmp   # home, traffic, device and pair.ppm: save each at 4x as images/screen-*.png
```

This branch, `pocket-dongle-flasher`, is `esp32/pocket-dongle-s3` plus this
folder and `.github/workflows/pocket-dongle-page.yml`. **A push to it builds
the firmware and publishes the page.** To publish new firmware, merge
`esp32/pocket-dongle-s3` into it and push. These files stay out of pull
requests to `meta/muse-gadget-sdk`.

## Set up once, before the first push

In the fork's settings on GitHub:

1. **Pages:** set **Source** to **GitHub Actions**.
2. **Environments > github-pages:** under **Deployment branches and tags**, add
   `pocket-dongle-flasher`. GitHub otherwise publishes only from `main`.

## Try it on this computer

With the firmware built in `esp32/build-pocket-dongle-s3`:

```sh
python3 pocket-dongle-page/build_site.py esp32/build-pocket-dongle-s3 /tmp/dongle-site "$(git rev-parse HEAD)"
python3 -m http.server -d /tmp/dongle-site 8766 --bind 127.0.0.1
```

Then open <http://localhost:8766> in Chrome or Edge.
