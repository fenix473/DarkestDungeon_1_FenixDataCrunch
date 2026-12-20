#!/usr/bin/env python3
"""Build the curio tables from the wiki's Module:Curios/Data (saved in raw_wikitext/curios/).

Writes data/curios.csv (wide, one row per dungeon x curio), data/curio_outcomes.csv (long, one row per
possible outcome) and data/dungeon_curio_provisions.csv (which provisions curios accept, per dungeon).
"""
import csv, os, re, sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from lua_curios import parse  # noqa: E402

SRC = os.path.join(ROOT, "raw_wikitext", "curios", "Module_Curios_Data.lua")
OUT = os.path.join(ROOT, "data")
WIKI = "https://darkestdungeon.wiki.gg/wiki/Curios"

GROUP_DUNGEONS = {"All": ["Ruins", "Weald", "Warrens", "Cove", "Courtyard"]}  # "may appear in any dungeon"
LOCATIONS = {"corridor": "Corridor", "curio_room": "Curio Room", "treasure_room": "Treasure Room",
             "secret_room": "Secret Room", None: "Anywhere"}
# item id -> (column, display name)
ITEMS = OrderedDict([
    ("hand", ("no_item", "No item")), ("holy_water", ("holy_water", "Holy Water")), ("torch", ("torch", "Torch")),
    ("shovel", ("shovel", "Shovel")), ("skeleton_key", ("skeleton_key", "Skeleton Key")),
    ("medicinal_herbs", ("medicinal_herbs", "Medicinal Herbs")), ("antivenom", ("antivenom", "Antivenom")),
    ("bandage", ("bandage", "Bandage")), ("dog_treats", ("dog_treats", "Dog Treats")), ("blood", ("the_blood", "The Blood")),
    ("consecrated_essence", ("quest_item", "Consecrated Essence")), ("potent_salve", ("quest_item", "Potent Salve")),
    ("pineal_gland", ("quest_item", "Pineal Gland")), ("pick_axe", ("quest_item", "Pick-Axe")),
])
GOOD = {"loot", "heirloom", "buff", "heal", "reduce_stress", "scouting", "positive_quirk", "positive_quirk_random", "torch",
        "journal", "remove_negative_quirk", "torchlight", "blood", "firewood"}
BAD = {"stress", "bleed", "blight", "debuff", "disease", "disease_random", "negative_quirk", "negative_quirk_random",
       "decrease_light", "summon", "crimson_curse"}
LABEL = {"reduce_stress": "stress heal", "positive_quirk_random": "random positive quirk", "negative_quirk_random": "random negative quirk",
         "remove_negative_quirk": "remove negative quirk", "disease_random": "random disease", "decrease_light": "light drop",
         "torchlight": "torchlight", "summon": "ambush (fight)", "crimson_curse": "Crimson Curse", "positive_quirk": "positive quirk",
         "negative_quirk": "negative quirk"}


def clean(s):
    if not s:
        return ""
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\{\{[^{}|]*\|([^{}|]*)[^{}]*\}\}", r"\1", s)
    s = re.sub(r"'''?|<[^>]+>", "", s)
    return re.sub(r"\s+", " ", s).strip()


def status(rt):
    return "good" if rt in GOOD else "bad" if rt in BAD else "neutral"


def pct(x):
    return round(100 * x, 1) if x is not None else ""


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


curios = parse(open(SRC).read())
wide, longrows = [], []
prov = defaultdict(lambda: defaultdict(list))
for c in curios:
    m = re.match(r"(All|Ruins|Weald|Cove|Warrens|Courtyard|Farmstead)", c["group"])
    region = m.group(1)
    dungeons = GROUP_DUNGEONS.get(region, [region])
    name, cid = c["name"], slug(c["name"])
    reactions, item_good = {}, {}
    total_chance_issue = []
    for it in c["interactions"]:
        col, disp = ITEMS[it["item"]]
        parts, good, bad = [], 0.0, 0.0
        tot = sum(r["chance"] or 0 for r in it["results"])
        if abs(tot - 1) > 0.02:
            total_chance_issue.append(f"{disp}: outcome chances sum to {round(100 * tot)}% on the wiki")
        for r in it["results"]:
            st = status(r["result_type"])
            good += (r["chance"] or 0) if st == "good" else 0
            bad += (r["chance"] or 0) if st == "bad" else 0
            label = LABEL.get(r["result_type"], r["result_type"].replace("_", " "))
            eff = clean(r["effect"])
            parts.append(f"{pct(r['chance']):g}% {label}" + (f" ({eff})" if eff else ""))
            longrows.append(OrderedDict(
                curio_id=cid, curio=name, dungeons=", ".join(dungeons), location=LOCATIONS.get(c["location"], c["location"]),
                item=disp, chance_pct=pct(r["chance"]), outcome=label, good_bad=st, effect=eff,
                flavour_text=clean(r["description"])))
        txt = "; ".join(parts)
        if col == "quest_item":
            txt = f"[{disp}] " + txt
            reactions[col] = (reactions.get(col, "") + " | " if col in reactions else "") + txt
        else:
            reactions[col] = txt
        item_good[disp] = (good, bad)
    hand_good, hand_bad = item_good.get("No item", (0.0, 0.0))
    # best item = a provision (not 'no item') with the highest good chance and no bad outcome
    safe = {d: g for d, (g, b) in item_good.items() if d != "No item" and b == 0 and g > 0}
    top = max(safe.values(), default=0)
    best = sorted(d for d, g in safe.items() if g == top)
    best_item = " or ".join(best)
    if best and top >= 0.999:
        advice = f"Use {best_item}"
    elif best:
        advice = f"Use {best_item} ({round(100 * top)}% good)"
    elif hand_bad > hand_good:
        advice = "Skip (risky by hand)"
    elif "No item" in item_good:
        advice = "Interact by hand"
    else:
        advice = "Needs an item"
    for d in dungeons:
        row = OrderedDict()
        row["dungeon"], row["curio"], row["curio_id"] = d, name, cid
        row["location"] = LOCATIONS.get(c["location"], c["location"])
        row["shared_curio"] = "yes" if region == "All" else ""
        row["curio_types"] = ", ".join(t.capitalize() if t != "ccrave" else "Crimson Court craving" for t in c["types"])
        for _, (col, _) in ITEMS.items():
            if col + "_reaction" not in row:
                row[col + "_reaction"] = reactions.get(col, "")
        row["no_item_good_pct"] = pct(hand_good) if "No item" in item_good else ""
        row["no_item_bad_pct"] = pct(hand_bad) if "No item" in item_good else ""
        row["best_item"] = best_item
        row["advice"] = advice
        row["description"] = clean(c["description"])
        row["notes"] = "; ".join(x for x in [clean(c["notes"])] + total_chance_issue if x)
        row["source"] = WIKI
        wide.append(row)
        for it in c["interactions"]:
            if it["item"] != "hand":
                disp = ITEMS[it["item"]][1]
                g, b = item_good[disp]
                prov[d][disp].append((name, "bad" if b > 0 else "good" if g > 0 else "neutral"))

ORDER = ["Ruins", "Weald", "Warrens", "Cove", "Courtyard", "Farmstead"]
wide.sort(key=lambda r: (ORDER.index(r["dungeon"]), r["shared_curio"] == "yes", r["curio"]))
provrows = []
for d in ORDER:
    for item, uses in sorted(prov[d].items(), key=lambda kv: (-sum(u[1] == "good" for u in kv[1]), kv[0])):
        good = sorted(n for n, st in uses if st == "good")
        other = sorted(f"{n} ({st})" for n, st in uses if st != "good")
        provrows.append(OrderedDict(dungeon=d, item=item, good_uses=len(good), curios_where_good=", ".join(good),
                                    curios_where_not_good=", ".join(other)))


def write(name, rows):
    with open(os.path.join(OUT, name), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


write("curios.csv", wide)
write("curio_outcomes.csv", longrows)
write("dungeon_curio_provisions.csv", provrows)
print(f"curios: {len(curios)} unique, {len(wide)} dungeon rows, {len(longrows)} outcomes, {len(provrows)} provision rows")
