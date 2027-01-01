# The Pocket-Dongle-S3's flashing page

An unofficial page that flashes only the Pocket-Dongle-S3. It's this
repository's [web flasher](../web-flasher/README.md) with its own words, one
board and links to this fork: `build_site.py` makes it, and stops if the text
it changes has moved.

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
