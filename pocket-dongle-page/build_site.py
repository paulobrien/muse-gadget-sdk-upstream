#!/usr/bin/env python3
# Licensed under the Apache License, Version 2.0; see LICENSE in the root
# directory of this source tree.
"""Assemble the Pocket-Dongle-S3's own flashing page from web-flasher/.

Usage: build_site.py BUILD_DIR SITE_DIR COMMIT

Packages the firmware in BUILD_DIR and writes the whole page to SITE_DIR. The
installer is web-flasher/ as it is; this changes only its words, its list of
boards and its links, and stops if the text it changes has moved.
"""

import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FLASHER = ROOT / "web-flasher"
BOARD = "pocket-dongle-s3"
REPO = "https://github.com/paulobrien/muse-gadget-sdk-upstream"
GUIDE = f"{REPO}/blob/esp32/{BOARD}/esp32/devices/README.md#{BOARD}"

# By language: every key replaces web-flasher/i18n.js's text, or adds to it.
TEXT = {
    "en": {
        "page.title": "Pocket-Dongle-S3 for Muse",
        "page.lede": "Turn a Pocket-Dongle-S3 into a Muse Home Link gadget, straight from Chrome or Edge on a desktop computer. Its screen shows the connection, your network and live traffic.",
        "dongle.unofficial": "Unofficial and experimental: a community build, not made or supported by Meta. It has been tested on one Pocket-Dongle-S3 0.96. Once paired, it gives your Muse a way into your home network.",
        "dongle.guide": "What it does, and how to use its button and screen",
    },
    "ja": {
        "page.title": "Muse用Pocket-Dongle-S3",
        "page.lede": "PCのChromeまたはEdgeから直接、Pocket-Dongle-S3をMuseのHome Linkガジェットにします。画面には接続状態、ネットワーク、通信量が表示されます。",
        "dongle.unofficial": "非公式の実験的なファームウェアです。コミュニティによるビルドで、Metaが作成・サポートするものではありません。動作確認はPocket-Dongle-S3 0.96の1台のみです。ペアリングすると、Museがホームネットワークにアクセスできるようになります。",
        "dongle.guide": "機能と、ボタンや画面の使い方（英語）",
    },
    "pt-BR": {
        "page.title": "Pocket-Dongle-S3 para o Muse",
        "page.lede": "Transforme um Pocket-Dongle-S3 em um gadget Home Link do Muse, direto do Chrome ou do Edge no computador. A tela mostra a conexão, a rede e o tráfego em tempo real.",
        "dongle.unofficial": "Não oficial e experimental: uma versão da comunidade, que não é feita nem tem suporte da Meta. Foi testada em um único Pocket-Dongle-S3 0.96. Depois de pareado, ele dá ao seu Muse acesso à sua rede doméstica.",
        "dongle.guide": "O que ele faz e como usar o botão e a tela (em inglês)",
    },
}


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


def page(source: str) -> str:
    flasher = (FLASHER / "i18n.js").read_text()
    for key in ("page.title", "page.lede"):
        old = json.loads(re.search(rf'^    "{re.escape(key)}": (".*"),$', flasher, re.M)[1])
        source = replace(source, f'data-i18n="{key}">{html.escape(old, quote=False)}<',
                         f'data-i18n="{key}">{html.escape(TEXT["en"][key], quote=False)}<')
    source = replace(source, "<title>Muse Gadget Web Flasher</title>", f"<title>{TEXT['en']['page.title']}</title>")
    source = replace(source, "    <noscript>\n", f"""    <p class="warning" data-i18n="dongle.unofficial">{TEXT["en"]["dongle.unofficial"]}</p>
    <p><a href="{GUIDE}" data-i18n="dongle.guide">{TEXT["en"]["dongle.guide"]}</a></p>
    <noscript>
""")
    # The dongle has none of the settings this card changes; its elements stay for page.js.
    source = replace(source, '<details class="card" id="settings">', '<details class="card" id="settings" hidden>')
    source = replace(source, 'id="commit" href="https://github.com/meta/muse-gadget-sdk"', f'id="commit" href="{REPO}"')
    return replace(source, "    </footer>", '      <br><a href="LICENSE.txt">Apache License 2.0</a>\n    </footer>')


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
