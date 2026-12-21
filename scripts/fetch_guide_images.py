"""Download the artwork the visual guide uses from the Darkest Dungeon wiki.

Hero roster portraits, provision icons and the dungeon loading screens are
downloaded from darkestdungeon.wiki.gg, resized, and written to guide/img/.
The art belongs to Red Hook Studios. It is NOT committed to this repository
(guide/img/ is git-ignored); run this script to get it locally.

    python3 scripts/fetch_guide_images.py        # needs Pillow

The guide still works without the images; it just shows no pictures.
"""
import io
import json
import os
import re
import sys
import urllib.parse
import urllib.request

from PIL import Image

API = "https://darkestdungeon.wiki.gg/api.php"
UA = {"User-Agent": "dd-data-collector/1.0"}
OUT = os.path.join(os.path.dirname(__file__), "..", "guide", "img")

HEROES = {
    "Abomination": "Abomination portrait roster.png",
    "Antiquarian": "Antiquarian portrait roster.png",
    "Arbalest": "Arbalest portrait roster.png",
    "Bounty Hunter": "Bounty hunter portrait roster.png",
    "Crusader": "Crusader portrait roster.png",
    "Duelist": "Duelist portrait roster.png",
    "Flagellant": "Flagellant portrait roster.png",
    "Grave Robber": "Grave robber portrait roster.png",
    "Hellion": "Hellion portrait roster.png",
    "Highwayman": "Highwayman portrait roster.png",
    "Houndmaster": "Houndmaster portrait roster.png",
    "Jester": "Jester portrait roster.png",
    "Leper": "Leper portrait roster.png",
    "Man-at-Arms": "Man at arms portrait roster.png",
    "Musketeer": "Musketeer portrait.png",
    "Occultist": "Occultist portrait roster.png",
    "Plague Doctor": "Plague doctor portrait roster.png",
    "Runaway": "Runaway portrait roster.png",
    "Shieldbreaker": "Shieldbreaker portrait roster.png",
    "Vestal": "Vestal portrait roster.png",
}
PLACES = {
    "Ruins": "Loading screen Crypts.png",
    "Weald": "Loading screen Weald.png",
    "Warrens": "Loading screen Warrens.png",
    "Cove": "Loading screen Cove.png",
    "Courtyard": "Darkest Dungeon Courtyard background.png",
    "Farmstead": "Farmstead loading2.png",
    "Darkest Dungeon": "Loading screen Darkest Dungeon.png",
    "Hamlet": "Loading screen Town.png",
}
ITEMS = {
    "Antivenom": "Antivenom.png",
    "Bandage": "Bandage.png",
    "Dog Treats": "Dog Treats.png",
    "Holy Water": "Holy Water.png",
    "Medicinal Herbs": "Medicinal Herbs.png",
    "Shovel": "Shovel.png",
    "Skeleton Key": "Skeleton Key.png",
    "The Blood": "The Blood.png",
    "Torch": "Torch.png",
    "Laudanum": "Laudanum.png",
    "Food": "Food.png",
}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def urls(files):
    out = {}
    names = list(files)
    for i in range(0, len(names), 40):
        q = urllib.parse.urlencode({"action": "query", "format": "json", "prop": "imageinfo", "iiprop": "url",
                                    "titles": "|".join("File:" + n for n in names[i:i + 40])})
        r = json.load(urllib.request.urlopen(urllib.request.Request(API + "?" + q, headers=UA)))
        norm = {n["to"]: n["from"] for n in r["query"].get("normalized", [])}
        for p in r["query"]["pages"].values():
            if "imageinfo" in p:
                out[norm.get(p["title"], p["title"])[5:]] = p["imageinfo"][0]["url"]
    return out


def fetch(url):
    return Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url, headers=UA)).read()))


def main():
    for sub in ("hero", "place", "item"):
        os.makedirs(os.path.join(OUT, sub), exist_ok=True)
    jobs = [("hero", k, v) for k, v in HEROES.items()] + [("place", k, v) for k, v in PLACES.items()] + \
           [("item", k, v) for k, v in ITEMS.items()]
    found = urls({v for _, _, v in jobs})
    missing = []
    for kind, name, file in jobs:
        url = found.get(file) or found.get(file.replace("_", " "))
        if not url:
            missing.append(file)
            continue
        im = fetch(url).convert("RGB")
        if kind == "hero":
            im.resize((96, 96), Image.LANCZOS).save(os.path.join(OUT, "hero", slug(name) + ".png"), optimize=True)
        elif kind == "item":
            im.thumbnail((72, 144), Image.LANCZOS)
            im.save(os.path.join(OUT, "item", slug(name) + ".png"), optimize=True)
        else:
            im.thumbnail((1400, 1400), Image.LANCZOS)
            im.save(os.path.join(OUT, "place", slug(name) + ".jpg"), quality=74, optimize=True, progressive=True)
        print("ok  ", kind, name)
    for m in missing:
        print("miss", m, file=sys.stderr)


if __name__ == "__main__":
    main()
