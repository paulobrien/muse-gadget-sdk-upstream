#!/usr/bin/env python3
# Licensed under the Apache License, Version 2.0; see LICENSE in the root
# directory of this source tree.
"""Assemble the Pocket-Dongle-S3's own flashing page from web-flasher/.

Usage: build_site.py BUILD_DIR SITE_DIR COMMIT

Packages the firmware in BUILD_DIR and writes the whole page to SITE_DIR. The
installer is web-flasher/ as it is. This adds the page around it, in the design
system's style, and stops if what it changes in index.html has moved.
"""

import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FLASHER = ROOT / "web-flasher"
BOARD = "pocket-dongle-s3"
REPO = "https://github.com/paulobrien/muse-gadget-sdk-upstream"
GUIDE = f"{REPO}/blob/esp32/{BOARD}/esp32/devices/README.md#{BOARD}"

BUY = "https://www.aliexpress.com/item/1005009024098181.html"
SEARCH = "https://www.aliexpress.com/wholesale?SearchText=Pocket-Dongle-S3+N16R8+0.96"
# By language: every key replaces web-flasher/i18n.js's text, or adds to it.
TEXT = json.loads((HERE / "text.json").read_text())


def replace(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        sys.exit(f"build_site.py: expected once in web-flasher/, found {text.count(old)} times: {old[:70]!r}")
    return text.replace(old, new)


def strings(source: str) -> str:
    """i18n.js with TEXT in each language's table."""
    for lang, texts in TEXT.items():
        name = lang if lang.isalpha() else json.dumps(lang)
        start = re.search(rf"^  {re.escape(name)}: Object\.freeze\(\{{\n", source, re.M)
        if not start:
            sys.exit(f"build_site.py: no {lang} table in web-flasher/i18n.js")
        end = source.index("\n  }),", start.end())
        table = source[start.end():end]
        for key, text in texts.items():
            line = f"    {json.dumps(key)}: {json.dumps(text, ensure_ascii=False)},"
            old = re.search(rf"^    {re.escape(json.dumps(key))}: .*$", table, re.M)
            if old:
                table = table[:old.start()] + line + table[old.end():]
            elif key.startswith("dongle."):
                table += "\n" + line
            else:
                sys.exit(f"build_site.py: no {key} in web-flasher/i18n.js")
        source = source[:start.end()] + table + source[end:]
    return source


def between(text: str, start: str, end: str, new: str) -> str:
    """text with everything from start up to end replaced; end stays."""
    replace(text, start, start)   # each only once
    i = text.index(start)
    return text[:i] + new + text[text.index(end, i):]


def part(name: str) -> str:
    """One of this folder's HTML files, with its English text and links."""
    out = (HERE / name).read_text()
    for key, url in (("GUIDE", GUIDE), ("BUY", BUY), ("SEARCH", SEARCH)):
        out = out.replace("{{%s}}" % key, html.escape(url))
    return re.sub(r'(data-i18n="([^"]+)"[^>]*>)(?=</)', lambda m: m[1] + html.escape(TEXT["en"][m[2]], quote=False), out)


def page(source: str) -> str:
    title, lede = (html.escape(TEXT["en"][k]) for k in ("page.title", "page.lede"))
    source = replace(source, '<html lang="en">', '<html lang="en" data-theme="fun">')
    source = replace(source, "<title>Muse Gadget Web Flasher</title>",
                     f'<title>{title}</title>\n  <meta name="description" content="{lede}">')
    source = between(source, "  <style>", "</head>", """  <link rel="stylesheet" href="pds.css">
  <link rel="stylesheet" href="page.css">
  <script src="theme.js"></script>
""")
    source = replace(source, "<body>\n  <main>\n", "<body>\n" + part("top.html") + '  <main id="main" tabindex="-1">\n')
    source = between(source, '    <header class="page-head">', "    <noscript>", part("intro.html"))
    # A new dongle takes an install only if BOOT is held as it's plugged in: its own step, before Install.
    source = replace(source, '    <section class="card step" id="step-install">', part("boot.html") + '    <section class="card step" id="step-install">')
    source = replace(source, '<span class="badge">2</span>\n        <h2 data-i18n="install.heading">', '<span class="badge">3</span>\n        <h2 data-i18n="install.heading">')
    source = replace(source, '        <p class="note" data-i18n="install.note">', '        <p class="after" data-i18n="dongle.after">' + html.escape(TEXT["en"]["dongle.after"], quote=False) + '</p>\n        <p class="note" data-i18n="install.note">')
    # The design system's controls. page.js sets none of these classes.
    source = source.replace('class="button secondary small"', 'class="pds-button pds-button-sm pds-button-outline"')
    source = source.replace('class="button secondary"', 'class="pds-button pds-button-outline"')
    source = source.replace('class="button"', 'class="pds-button pds-button-primary"')
    source = replace(source, '<input id="token"', '<input id="token" class="pds-input"')
    source = replace(source, '<select id="board"', '<select id="board" class="pds-input"')
    # The dongle has none of the settings this card changes; its elements stay for page.js.
    source = replace(source, '<details class="card" id="settings">', '<details class="card" id="settings" hidden>')
    source = replace(source, 'id="commit" href="https://github.com/meta/muse-gadget-sdk"', f'id="commit" href="{REPO}"')
    source = replace(source, '    <footer class="note">', '  </main>\n    <footer class="foot note"><p>')
    return replace(source, "    </footer>\n  </main>", '    </p><p><a href="LICENSE.txt">Apache License 2.0</a> · <a href="pds-LICENSE.txt">Paul Design System: MIT</a></p></footer>')


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    build, site, commit = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    if site.exists() and any(site.iterdir()):
        sys.exit(f"build_site.py: {site} isn't empty")
    boards = [b for b in json.loads((FLASHER / "boards.json").read_text()) if b["board"] == BOARD]
    if len(boards) != 1:
        sys.exit(f"build_site.py: {BOARD} isn't in web-flasher/boards.json once")
    site.mkdir(parents=True, exist_ok=True)
    for script in FLASHER.glob("*.js"):
        shutil.copy(script, site)
    for name in ("pds.css", "pds-LICENSE.txt", "page.css", "theme.js"):
        shutil.copy(HERE / name, site)
    shutil.copytree(HERE / "images", site / "images")
    shutil.copytree(FLASHER / "vendor/esp-web-tools", site / "vendor/esp-web-tools")
    shutil.copy(ROOT / "LICENSE", site / "LICENSE.txt")
    (site / "i18n.js").write_text(strings((FLASHER / "i18n.js").read_text()))
    (site / "index.html").write_text(page((FLASHER / "index.html").read_text()))
    (site / "boards.json").write_text(json.dumps(boards, indent=2) + "\n")
    (site / "build.json").write_text(json.dumps({"commit": commit}) + "\n")
    run = lambda *args: subprocess.run([sys.executable, *map(str, args)], check=True)
    run(FLASHER / "make_manifest.py", build, site / "firmware" / BOARD, f"Muse Gadget ({boards[0]['name']})")
    run(FLASHER / "stamp_modules.py", site, commit)


if __name__ == "__main__":
    main()
