#!/usr/bin/env python3
"""
Copies what nessaid_ads already says of each app - its name and its description, in every
language the library carries - into tools/more_games_texts.json, which `site.py more_games`
puts into each game's file. Nothing is translated here: the words are the house ads' own,
so a game's description is one set of words wherever it is read.

  python tools/more_games_texts.py

Needs ../../nessaid_ads next to this repository (as the <queries> check does). Run it again
when houseads' strings change, then `site.py more_games`. Language keys are the family's
(`in`, `fil`, `pt-BR`, `zh-TW`), the same as the apps' own.
"""
import io
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOUSEADS = os.path.join(ROOT, "..", "..", "nessaid_ads", "houseads", "src", "main")
FOLDER_KEYS = {"values": "en", "values-pt-rBR": "pt-BR", "values-zh-rTW": "zh-TW"}


def android_text(raw):
    """What an Android string resource says: its backslash escapes undone."""
    escapes = {"n": "\n", "'": "'", '"': '"', "\\": "\\", "@": "@", "?": "?"}

    def one(match):
        code = match.group(1)
        if code.startswith("u"):
            return chr(int(code[1:], 16))
        return escapes.get(code, code)

    return re.sub(r"\\(u[0-9a-fA-F]{4}|.)", one, raw)


def strings(folder):
    path = os.path.join(HOUSEADS, "res", folder, "houseads_strings.xml")
    out = {}
    for node in ET.parse(path).getroot().iter("string"):
        out[node.get("name")] = android_text("".join(node.itertext()))
    return out


def main():
    if not os.path.isdir(HOUSEADS):
        sys.exit("no nessaid_ads next to this repository: " + HOUSEADS)
    folders = sorted(f for f in os.listdir(os.path.join(HOUSEADS, "res"))
                     if f.startswith("values") and os.path.exists(
                         os.path.join(HOUSEADS, "res", f, "houseads_strings.xml")))
    by_language = {FOLDER_KEYS.get(f, f[len("values-"):]): strings(f) for f in folders}
    assets = os.path.join(HOUSEADS, "assets", "nessaid_houseads")
    texts = {}
    for slug in sorted(os.listdir(assets)):
        props = os.path.join(assets, slug, "app.properties")
        if not os.path.exists(props):
            continue
        name = re.search(r"^name=(.*)$", io.open(props, encoding="utf-8").read(), re.M)
        key = "houseads_%s_description" % slug.replace("-", "_")
        description = {}
        for language in ["en"] + sorted(k for k in by_language if k != "en"):
            text = by_language.get(language, {}).get(key)
            if text:
                description[language] = text
        if name and "en" in description:
            texts[slug] = {"title": {"en": name.group(1).strip()}, "description": description}
    document = {"_comment": "Copied from nessaid_ads' houseads by tools/more_games_texts.py. Nothing here is translated for this file; do not edit by hand."}
    document.update(texts)
    path = os.path.join(ROOT, "tools", "more_games_texts.json")
    with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    print("more_games_texts.json: %d apps, %d languages" % (len(texts), len(by_language)))


main()
