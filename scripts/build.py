#!/usr/bin/env python3
"""Build the Darkest Dungeon 1 monster / hero tables from saved wiki wikitext.

Usage:  python3 scripts/build.py            (reads raw_wikitext/, writes data/)
Re-download the source pages first with scripts/fetch_wiki.py if you want fresh data.
"""
import csv, glob, json, os, re, statistics, sys
from collections import defaultdict, OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "raw_wikitext")
OUT = os.path.join(ROOT, "data")
sys.path.insert(0, HERE)
from wikiparse import find_templates, params, enemy_infoboxes, num  # noqa: E402

WIKI = "https://darkestdungeon.wiki.gg/wiki/"
RES = ["stun", "blight", "bleed", "debuff", "move"]
LEVELS = [("app", "A"), ("vet", "B"), ("champ", "C")]
VET_STEP, CHAMP_STEP = 20, 45  # standard DD1 resist scaling (measured on wiki pages with all 3 levels)
MAIN4 = ["Ruins", "Weald", "Warrens", "Cove"]

# ---------------------------------------------------------------- helpers
def clean(s):
    s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
    s = re.sub(r"\[\[File:[^\]]*\]\]", "", s)
    s = re.sub(r"\{\{excl[^{}]*\}\}", "", s)
    for _ in range(3):
        s = re.sub(r"\{\{(?:excl|CC-DLC|SB-DLC|CoM-DLC|FE-DLC)\|?([^{}|]*)[^{}]*\}\}", r"\1", s)
        s = re.sub(r"\{\{[^{}|]*\|([^{}|]*)[^{}]*\}\}", r"\1", s)
        s = re.sub(r"\{\{([^{}|]*)\}\}", r"\1", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"'''?", "", s)
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", s).strip()

def key(name):
    return re.sub(r"[^a-z0-9]", "", clean(name).lower().replace("(darkest dungeon)", ""))

def fmt(v):
    if v is None or v == "":
        return ""
    return int(v) if float(v).is_integer() else round(v, 2)

# ---------------------------------------------------------------- 1. master list (dungeon membership + base stats + abilities)
master_src = open(os.path.join(RAW, "Enemies (Darkest Dungeon).wiki")).read()
master_src = re.sub(r"<!--(?:(?!-->).)*?\n\|-.*?-->", "", master_src, flags=re.S)  # commented-out placeholder rows
TOP = ["shared", "ruins", "warrens", "weald", "cove", "courtyard", "farmstead", "darkest"]
spans = []
for s in TOP:
    b = re.search(r'<section begin="%s"\s*/>' % s, master_src).end()
    e = re.search(r'<section end="%s"\s*/>' % s, master_src).start()
    spans.append((b, e, s))

def section_at(pos):
    for b, e, s in spans:
        if b <= pos < e:
            return s
    return "event"  # the "Event Bosses" table (Vvulf, Shrieker) sits outside every labelled section

EFFECT_ICONS = {
    "poptext_bleed": "bleed", "poptext_poison": "blight", "poptext_stun": "stun",
    "tray_afflicted": "stress", "poptext_horror": "horror", "poptext_disease": "disease",
    "poptext_tagged": "mark", "poptext_move": "move", "poptext_debuff": "debuff",
    "poptext_guard": "guard", "skill_attribute_heal": "heal", "campfire_flame_invert": "torch",
    "vampire_passive": "crimson_curse", "new_game_plus_save_icon": "summon", "poptext_riposte": "riposte",
    "poptext_buff": "buff", "tray_virtued": "stress_heal", "tagdamage": "bonus_vs_mark",
}

def ability_summary(cell):
    tags, parts = set(), []
    for line in re.split(r"<br\s*/?>|\n", cell):
        if not line.strip():
            continue
        alts = []
        for f, alt in re.findall(r"\[\[File:([^|\]]+)\|[^\]|]*(?:\|([^\]]*))?\]\]", line):
            icon = re.sub(r"\.(png|gif)$", "", f.strip().lower()).replace(" ", "_")
            if icon in EFFECT_ICONS:
                tags.add(EFFECT_ICONS[icon])
            if alt and not alt.startswith("link="):
                alts.append(alt.strip())
        name = clean(line)
        if not name and not alts:
            continue
        parts.append(name + (" [" + "; ".join(alts) + "]" if alts else ""))
    # "Debuff: ..." alt texts that are self buffs should not count as debuffing heroes
    return " | ".join(p for p in parts if p), tags

master = []
prev = None
for m in re.finditer(r"\n\|-", master_src):
    start = m.end()
    nxt = re.search(r"\n\|-|\n\|\}", master_src[start:])
    chunk = master_src[start:start + (nxt.start() if nxt else len(master_src))]
    if not re.search(r"(Stun|Blight)\s*-\s*[\d.]+%", chunk):
        continue
    sec = section_at(start)
    cells = [c for c in re.split(r"\n\|(?![-}])", "\n" + chunk.strip("\n")) if c.strip()]
    cells = [re.sub(r'^\s*(style|rowspan|colspan|class|align)="?[^|]*\|', "", c) if re.match(r'^\s*(style|rowspan|colspan|class|align)=', c) else c for c in cells]
    first = cells[0]
    links = [l for l in re.findall(r"\[\[(?!File:)([^\]|]+)(?:\|[^\]]*)?\]\]", first) if not l.startswith("Enemy Type")]
    if links:
        page = links[-1].strip()
        disp = re.findall(r"\[\[(?!File:)[^\]|]+(?:\|([^\]]*))?\]\]", first)
        name = clean(first) or page
        gid = re.search(r"<!--\s*([a-z_0-9]+)\s*-->", first)
        gid = gid.group(1) if gid else ""
        boss, elite = "'''" in first, ("''" in first and "'''" not in first)
        form = ""
    else:  # rowspan continuation row = another form of the previous enemy
        page, name, gid, boss, elite = prev["page"], prev["name"], "", prev["boss"], prev["elite"]
        form = "alt form"
    dlc = []
    if re.search(r"vampire_resist|CC-DLC", first, re.I): dlc.append("The Crimson Court")
    if re.search(r"health damage block|SB-DLC", first, re.I): dlc.append("The Shieldbreaker")
    if re.search(r"CoM", first): dlc.append("The Color of Madness")
    res = {}
    for k, v in re.findall(r"(Stun|Blight|Bleed|Debuff|Move)\s*-\s*([\d.]+)%", chunk):
        res.setdefault(k.lower(), float(v))
    cleaned = [clean(c) for c in cells[1:]]
    nums = [c for c in cleaned if re.fullmatch(r"-?[\d.]+%?", c)]
    types = re.findall(r"\[\[Enemy[ _]Type[^\]|]*\|([^\]]+)\]\]", chunk)
    abil_cell = cells[-1] if not re.search(r"Stun\s*-", cells[-1]) else ""
    abilities, tags = ability_summary(abil_cell)
    row = dict(section=sec, page=page, name=name, game_id=gid, boss=boss, elite=elite, form=form,
               dlc=dlc, res=res, hp=nums[0] if nums else "", dodge=nums[1] if len(nums) > 1 else "",
               prot=nums[2] if len(nums) > 2 else "", spd=nums[3] if len(nums) > 3 else "",
               type="/".join(t.strip().title() for t in types) or (prev["type"] if prev and form else ""),
               abilities=abilities, tags=tags)
    master.append(row)
    prev = row
if not master:
    sys.exit("master list parse failed")

# number repeated forms (Countess 3 forms, Sycophant 2 forms)
counts = defaultdict(int)
for r in master:
    if r["form"]:
        counts[(r["section"], r["page"])] += 1
        r["name"] = f'{r["name"]} (form {counts[(r["section"], r["page"])] + 1})'

# ---------------------------------------------------------------- 2. per-page infoboxes (per-level values)
infobox = defaultdict(list)  # key(name) -> [(params, page_file)]
for f in sorted(glob.glob(os.path.join(RAW, "*.wiki"))):
    for p in enemy_infoboxes(f):
        infobox[key(p.get("name", ""))].append((p, os.path.basename(f)[:-5]))
ALIASES = {"bonearbalest": "bonearbalist", "fanatic": "fanatic", "thefanatic": "fanatic",
           "thingfromthestars": "thingfromthestars", "miller": "miller", "shrieker": "theshrieker",
           "drownedthrall": "drownedpustulantbloatedthrall", "cauldron": "cauldronempty"}

def get_ib(r):
    k = key(r["name"].split(" (form")[0])
    for cand in (k, ALIASES.get(k, k)):
        if cand in infobox:
            lst = infobox[cand]
            if r["form"] or "(form" in r["name"]:
                idx = int(re.search(r"form (\d)", r["name"]).group(1)) - 1 if "(form" in r["name"] else 0
                return lst[min(idx, len(lst) - 1)]
            if "(form" not in r["name"] and len(lst) > 1 and counts.get((r["section"], r["page"])):
                return lst[0]
            return lst[0]
    return None

def present(p, k):
    return k in p and p[k].strip() != "" and num(p[k]) is not None

def level_values(r, ib):
    """returns {res: (app, vet, champ)}, scaling label"""
    out = {}
    if ib is None:
        for rs in RES:
            v = r["res"].get(rs)
            out[rs] = (v, v, v)
        return out, "fixed (single-level enemy; wiki enemy list)"
    p = ib[0]
    # NB: on DD_EnemyInfobox pages hpB is the Stygian/Bloodmoon HP, not Veteran, so don't use it
    leveled = any(present(p, x) for x in ("hpC", "varB", "varC", "speedB", "speedC", "protectionB", "protectionC", "dodgeB", "dodgeC"))
    labels = set()
    for rs in RES:
        ik = "mov" if rs == "move" else rs
        if present(p, ik + "A") and present(p, ik + "C"):
            vals = (num(p[ik + "A"]), num(p.get(ik + "B", "")) if present(p, ik + "B") else None, num(p[ik + "C"]))
            labels.add("wiki (all levels)")
        else:
            base = num(p[ik + "A"]) if present(p, ik + "A") else (num(p[ik]) if present(p, ik) else r["res"].get(rs))
            if base is None:
                vals = (None, None, None)
            elif leveled and not r["elite"]:
                vals = (base, base + VET_STEP, base + CHAMP_STEP)
                labels.add("wiki Apprentice; Veteran/Champion estimated (+20/+45)")
            elif leveled:  # elite: enemy list shows its Veteran value; page shows Apprentice base
                vals = (base, base + VET_STEP, base + CHAMP_STEP)
                labels.add("wiki base; Veteran/Champion estimated (+20/+45)")
            else:
                lv = r["res"].get(rs)  # single-level enemy: enemy list gives the value at the level it spawns
                v = lv if lv is not None else base
                vals = (v, v, v)
                labels.add("fixed (single-level enemy)")
        out[rs] = vals
    return out, "; ".join(sorted(labels))

def stat_levels(p, stat, fallback):
    if p is None:
        v = num(fallback) if fallback else None
        return (v, v, v)
    a = num(p[stat + "A"]) if present(p, stat + "A") else (num(p[stat]) if present(p, stat) else (num(fallback) if fallback else None))
    b = num(p[stat + "B"]) if present(p, stat + "B") else None
    c = num(p[stat + "C"]) if present(p, stat + "C") else None
    if b is None and c is None:
        return (a, None, None) if any(present(p, x) for x in ("hpC", "varB", "varC")) else (a, a, a)
    return (a, b, c)

# ---------------------------------------------------------------- 3. dungeon assignment
COURTYARD_ALSO = {"Supplicant", "Sycophant", "Chevalier"}  # in the Courtyard roster on Template:EnemyNav
NOTES = {
    "Supplicant": "Main dungeons: only when Crimson Court infestation is high", "Sycophant": "Main dungeons: only when Crimson Court infestation is high",
    "Gatekeeper": "Only when Crimson Court infestation is high", "Chevalier": "Main dungeons: only when Crimson Court infestation is high",
    "Pliskin": "Shieldbreaker camp ambush only", "Rattler": "Shieldbreaker camp ambush only", "Adder": "Shieldbreaker camp ambush only",
    "Shambler": "Summoned by lighting the Shambler's Altar curio with a torch", "Shambler Tentacle": "Summoned by the Shambler",
    "The Collector": "Wandering boss, random hallway encounter (Veteran+)", "Collected Highwayman": "Summoned by the Collector",
    "Collected Man-at-Arms": "Summoned by the Collector", "Collected Vestal": "Summoned by the Collector",
    "The Fanatic": "Stalks parties with 2+ Crimson Curse carriers", "Pyre": "Part of the Fanatic fight",
    "Thing From The Stars": "Wandering boss, one region per week (Color of Madness)",
    "Brigand Vvulf": "Town event 'Wolves at the Door' (fought in the Hamlet)",
    "Shrieker": "Town event 'Shrieker's Prize' / 'A Thief in the Night'", "Shrieker's Nest": "Part of the Shrieker fight",
    "Gargoyle": "Mostly Ruins (Veteran/Champion); rare elsewhere", "Madman": "Not in the Courtyard",
}
CONDITIONAL = {"Supplicant", "Sycophant", "Gatekeeper", "Chevalier", "Pliskin", "Rattler", "Adder", "Shambler", "Shambler Tentacle",
               "The Collector", "Collected Highwayman", "Collected Man-at-Arms", "Collected Vestal", "The Fanatic", "Pyre",
               "Thing From The Stars", "Brigand Vvulf", "Shrieker", "Shrieker's Nest"}

def dungeons_for(r):
    base = r["name"].split(" (form")[0]
    s = r["section"]
    if s == "shared":
        d = list(MAIN4)
        if base in COURTYARD_ALSO:
            d.append("Courtyard")
        return d
    if s == "event":
        return ["Hamlet (town event)"] if "Vvulf" in base else ["Weald"]
    return {"ruins": ["Ruins"], "weald": ["Weald"], "warrens": ["Warrens"], "cove": ["Cove"],
            "courtyard": ["Courtyard"], "farmstead": ["Farmstead"], "darkest": ["Darkest Dungeon"]}[s]

# ---------------------------------------------------------------- 4. assemble monster rows
TAG_COLS = ["stun", "bleed", "blight", "stress", "horror", "disease", "move", "mark", "debuff", "torch", "crimson_curse", "summon", "heal", "guard"]
monsters, qa = [], []
for r in master:
    ib = get_ib(r)
    vals, scaling = level_values(r, ib)
    p = ib[0] if ib else None
    # QA: compare page infobox base (Apprentice) vs enemy-list value
    for rs in RES:
        lv = r["res"].get(rs)
        if lv is not None and vals[rs][0] is not None and abs(lv - vals[rs][0]) > 0.01 and abs(lv - (vals[rs][1] or -999)) > 0.01:
            qa.append(f'{r["name"]}: {rs} enemy-list={lv} page(app/vet/champ)={vals[rs]}')
    category = "Boss / boss fight" if r["boss"] else ("Elite (Veteran/Champion only)" if r["elite"] else "Common")
    base = r["name"].split(" (form")[0]
    hp, dodge, prot, spd = (stat_levels(p, "hp", r["hp"]), stat_levels(p, "dodge", r["dodge"]),
                            stat_levels(p, "protection", r["prot"]), stat_levels(p, "speed", r["spd"]))
    for d in dungeons_for(r):
        row = OrderedDict()
        row["dungeon"] = d
        row["monster"] = r["name"]
        row["category"] = category
        types = [t for t in re.split(r"[/ ]+", r["type"]) if t] or [""]
        types = [t.replace("Poor", "Poor Soul") for t in types if t != "Soul"]  # 'Poor Soul' is one type
        row["type_1"] = types[0]
        row["type_2"] = types[1] if len(types) > 1 else ""
        for t in ["Human", "Beast", "Eldritch", "Unholy", "Bloodsucker", "Husk"]:
            row["is_" + t.lower()] = "yes" if t in types else ""
        row["dlc"] = ", ".join(r["dlc"]) or "Base game"
        row["native_to_dungeon"] = "" if r["section"] == "shared" else "yes"
        row["conditional_spawn"] = "yes" if base in CONDITIONAL else ""
        for rs in RES:
            for lname, i in zip(["app", "vet", "champ"], range(3)):
                # elites never spawn at Apprentice level -> leave that column empty
                row[f"{rs}_res_{lname}"] = "" if (r["elite"] and i == 0) else fmt(vals[rs][i])
        row["resist_values"] = scaling
        for lname, i in zip(["app", "vet", "champ"], range(3)):
            row[f"hp_{lname}"] = fmt(hp[i])
        for lname, i in zip(["app", "vet", "champ"], range(3)):
            row[f"prot_{lname}"] = fmt(prot[i])
        for lname, i in zip(["app", "vet", "champ"], range(3)):
            row[f"dodge_{lname}"] = fmt(dodge[i])
        for lname, i in zip(["app", "vet", "champ"], range(3)):
            row[f"speed_{lname}"] = fmt(spd[i])
        for t in TAG_COLS:
            row[f"inflicts_{t}"] = "yes" if t in r["tags"] else ""
        row["abilities (lowest level)"] = r["abilities"]
        row["notes"] = NOTES.get(base, "")
        row["game_id"] = r["game_id"]
        row["source"] = WIKI + r["page"].replace(" ", "_")
        monsters.append(row)

DUNGEON_ORDER = ["Ruins", "Weald", "Warrens", "Cove", "Courtyard", "Farmstead", "Darkest Dungeon", "Hamlet (town event)"]
monsters.sort(key=lambda x: (DUNGEON_ORDER.index(x["dungeon"]), x["native_to_dungeon"] != "yes", ["Common", "Elite (Veteran/Champion only)", "Boss / boss fight"].index(x["category"]), x["monster"]))

# ---------------------------------------------------------------- 5. heroes
HERO_DLC = {"Flagellant": "The Crimson Court", "Shieldbreaker": "The Shieldbreaker", "Musketeer": "Musketeer (free DLC)",
            "Runaway": "The Fire's Edge", "Duelist": "The Fire's Edge"}
TYPE_BONUS_RE = re.compile(r"\+(\d+)%\s*DMG vs (Unholy|Eldritch|Human|Beast|Marked|Stunned|Burning|Husk|Bloodsucker)", re.I)

def eff_text(s):
    s = re.sub(r"<span[^>]*>|</span>", "", s or "").replace("&nbsp;", " ")
    s = re.sub(r"\{\{Move\|(\w+)\|(\d+)\}\}", lambda m: m.group(1).capitalize() + " " + m.group(2), s)
    s = re.sub(r"\{\{(\w+)(?:\|-)?\}\}", r"\1", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"'''?", "", s)
    s = re.sub(r"<br\s*/?>", "; ", s)
    return re.sub(r"\s+", " ", s).strip(" ;")

def chance(effect, word):
    m = re.search(word + r"[^;]*?\((\d+)%\s*base", effect, re.I)
    return int(m.group(m.lastindex)) if m else ""

heroes, skills = [], []
for f in sorted(glob.glob(os.path.join(RAW, "*(Darkest Dungeon).wiki"))):
    t = open(f).read()
    ibs = find_templates(t, ["CharacterInfobox"])
    if not ibs:
        continue
    p = params(ibs[0][1])
    hero = clean(p.get("name", os.path.basename(f)[:-26]))
    hs = []
    for _, b in find_templates(t, ["heroability", "Heroability", "HeroAbility"]):
        q = params(b)
        e1, e5 = eff_text(q.get("effect", "")), eff_text(q.get("effectlv5", q.get("effect", "")))
        e3 = eff_text(q.get("effectlv3", q.get("effect", "")))
        heal = q.get("heal", "").strip().lower()
        s = OrderedDict(hero=hero, skill=clean(q.get("name", "")), range=q.get("range", "").strip(),
                        use_from_ranks=q.get("rank", "").strip(), targets=q.get("target", "").strip(),
                        dmg_mod_lv1=clean(q.get("value", "")), acc_lv1=clean(q.get("accuracy", "")), crit_lv1=clean(q.get("crit", "")),
                        effect_lv1=e1, effect_lv5=e5, self_effect=eff_text(q.get("self", "")),
                        support_kind={"yes": "heal", "buff": "buff/utility"}.get(heal, ""))
        both = e1 + " ; " + e5
        offensive = heal != "yes"  # e.g. Wyrd Reconstruction bleeds the ally it heals: not an attack
        def ch(e, w):
            return chance(e, w) if offensive else ""
        s["stun_chance_lv1"], s["stun_chance_lv5"] = ch(e1, r"\bStun"), ch(e5, r"\bStun")
        s["blight_chance_lv1"], s["blight_chance_lv5"] = ch(e1, r"(?<!-)\bBlight(?! Resist)"), ch(e5, r"(?<!-)\bBlight(?! Resist)")
        s["bleed_chance_lv1"], s["bleed_chance_lv5"] = ch(e1, r"(?<!-)\bBleed(?! Resist)"), ch(e5, r"(?<!-)\bBleed(?! Resist)")
        s["move_chance_lv1"], s["move_chance_lv5"] = ch(e1, r"\b(?:Knockback|Pull|Shuffle)"), ch(e5, r"\b(?:Knockback|Pull|Shuffle)")
        s["stress_heal"] = "yes" if re.search(r"(^|; )-\d+ Stress|Stress Heal|Stress -\d+", e5 + " ; " + eff_text(q.get("selflv5", ""))) else ""
        for lv, e in (("lv1", e1), ("lv3", e3), ("lv5", e5)):  # internal, used by the fit matrix
            s["_stun_" + lv], s["_blight_" + lv], s["_bleed_" + lv] = ch(e, r"\bStun"), ch(e, r"(?<!-)\bBlight(?! Resist)"), ch(e, r"(?<!-)\bBleed(?! Resist)")
        s["applies_burn"] = "yes" if re.search(r"\bBurn\b\s*\d", both) else ""
        s["applies_mark"] = "yes" if re.search(r"Mark (Target|Self)", both) and not re.search(r"vs Mark", both) else ""
        s["debuff_chance_lv5"] = ch(e5, r"(?:^|; )-\d+%?\s*(?:ACC|DMG|PROT|DODGE|SPD|Blight Resist|Bleed Resist|Stun Resist)")
        bonus = TYPE_BONUS_RE.findall(e5)
        s["dmg_bonus_vs"] = ", ".join(f"{b[1].title()} +{b[0]}%" for b in bonus)
        skills.append(s)
        hs.append(s)
    def n(col):
        return sum(1 for s in hs if s[col] not in ("", None))
    row = OrderedDict()
    row["hero"] = hero
    row["dlc"] = HERO_DLC.get(hero, "Base game")
    for k in ["stun", "blight", "bleed", "disease", "debuff", "mov", "trap", "deathblow"]:
        row[("move" if k == "mov" else k) + "_res"] = fmt(num(p.get(k)))
    for k in ["stun", "blight", "bleed", "debuff", "mov", "trap"]:
        v = num(p.get(k))
        row[("move" if k == "mov" else k) + "_res_resolve6"] = fmt(v + 60) if v is not None else ""
    row["hp"] = fmt(num(p.get("maxhp")))
    row["hp_per_level"] = fmt(num(p.get("maxhpperrank")))
    row["dodge"] = fmt(num(p.get("dodge")))
    row["prot"] = fmt(num(p.get("protection")))
    row["speed"] = fmt(num(p.get("speed")))
    row["crit"] = fmt(num(p.get("criticalhit")))
    row["damage"] = clean(p.get("damage", ""))
    row["religious"] = clean(p.get("religious", ""))
    row["skills_that_stun"] = n("stun_chance_lv1")
    row["skills_that_blight"] = n("blight_chance_lv1")
    row["skills_that_bleed"] = n("bleed_chance_lv1")
    row["skills_that_burn"] = sum(1 for s in hs if s["applies_burn"])
    row["skills_that_move_enemies"] = n("move_chance_lv1")
    row["skills_that_mark"] = sum(1 for s in hs if s["applies_mark"])
    row["heal_skills"] = sum(1 for s in hs if s["support_kind"] == "heal")
    row["stress_heal_skills"] = sum(1 for s in hs if s["stress_heal"])
    row["max_stun_chance_lv5"] = max([s["stun_chance_lv5"] for s in hs if s["stun_chance_lv5"] != ""], default="")
    row["max_blight_chance_lv5"] = max([s["blight_chance_lv5"] for s in hs if s["blight_chance_lv5"] != ""], default="")
    row["max_bleed_chance_lv5"] = max([s["bleed_chance_lv5"] for s in hs if s["bleed_chance_lv5"] != ""], default="")
    row["dmg_bonus_vs"] = "; ".join(sorted({f"{s['skill']}: {s['dmg_bonus_vs']}" for s in hs if s["dmg_bonus_vs"]}))
    row["crit_bonus"] = clean(p.get("critbonus", ""))
    row["source"] = WIKI + os.path.basename(f)[:-5].replace(" ", "_")
    heroes.append(row)

# ---------------------------------------------------------------- 6. dungeon summary (what actually resists what)
summary = []
POOLS = [("native only", lambda m: m["native_to_dungeon"] == "yes"), ("native + wandering", lambda m: True)]
def regular(m, d):
    return m["dungeon"] == d and m["category"] != "Boss / boss fight" and not m["conditional_spawn"]
for (pool_name, pool_fn), d in [(pp, d) for d in DUNGEON_ORDER for pp in POOLS]:
    rows = [m for m in monsters if regular(m, d) and pool_fn(m)]
    if not rows or (pool_name != "native only" and all(m["native_to_dungeon"] for m in rows)):
        continue
    for lname, label in [("app", "Apprentice"), ("vet", "Veteran"), ("champ", "Champion")]:
        for rs in RES:
            vals = []
            for m in rows:
                v = m[f"{rs}_res_{lname}"]
                if v == "":
                    continue
                if m["category"].startswith("Elite") and lname == "app":
                    continue  # elites never spawn at Apprentice
                vals.append(float(v))
            if not vals:
                continue
            summary.append(OrderedDict(
                dungeon=d, enemy_pool=pool_name, level=label, resist=rs, enemies=len(vals),
                median=fmt(statistics.median(vals)), mean=fmt(round(statistics.mean(vals), 1)),
                min=fmt(min(vals)), max=fmt(max(vals)),
                pct_at_or_below_40=round(100 * sum(v <= 40 for v in vals) / len(vals)),
                pct_at_or_above_100=round(100 * sum(v >= 100 for v in vals) / len(vals)),
                pct_at_or_above_140=round(100 * sum(v >= 140 for v in vals) / len(vals)),
            ))

# ---------------------------------------------------------------- 7. hero x dungeon fit (how often do this hero's statuses land?)
# DD1: chance to apply = skill base chance (+ trinkets/buffs) - target resist. Skill level assumed: Apprentice=1, Veteran=3, Champion=5.
fit = []
TYPES = ["Unholy", "Eldritch", "Human", "Beast", "Bloodsucker", "Husk"]
for h in heroes:
    hs = [s for s in skills if s["hero"] == h["hero"]]
    for (pool_name, pool_fn), d in [(pp, d) for d in DUNGEON_ORDER for pp in POOLS]:
        pool = [m for m in monsters if regular(m, d) and pool_fn(m)]
        if not pool or (pool_name != "native only" and all(m["native_to_dungeon"] for m in pool)):
            continue
        for lname, label, lv in [("app", "Apprentice", "lv1"), ("vet", "Veteran", "lv3"), ("champ", "Champion", "lv5")]:
            row = OrderedDict(hero=h["hero"], dungeon=d, enemy_pool=pool_name, level=label)
            for eff in ["stun", "blight", "bleed"]:
                cands = [(s["_%s_%s" % (eff, lv)], s["skill"]) for s in hs if s["_%s_%s" % (eff, lv)] != ""]
                if not cands:
                    row[f"best_{eff}_skill"], row[f"{eff}_skill_chance"], row[f"avg_{eff}_land_pct"], row[f"pct_enemies_{eff}_lands_50plus"] = "", "", "", ""
                    continue
                c, nm = max(cands)
                lands = [max(0.0, min(100.0, c - float(m[f"{eff}_res_{lname}"]))) for m in pool if m[f"{eff}_res_{lname}"] != ""]
                row[f"best_{eff}_skill"], row[f"{eff}_skill_chance"] = nm, c
                row[f"avg_{eff}_land_pct"] = round(statistics.mean(lands)) if lands else ""
                row[f"pct_enemies_{eff}_lands_50plus"] = round(100 * sum(x >= 50 for x in lands) / len(lands)) if lands else ""
            bon = sorted({b.split(" +")[0] for s in hs for b in s["dmg_bonus_vs"].split(", ") if b.split(" +")[0] in TYPES})
            if bon:
                share = sum(1 for m in pool if any(t in (m["type_1"], m["type_2"]) for t in bon)) / len(pool)
                row["type_bonus_vs"] = "/".join(bon)
                row["pct_enemies_of_bonus_type"] = round(100 * share)
            else:
                row["type_bonus_vs"], row["pct_enemies_of_bonus_type"] = "", ""
            fit.append(row)
for s in skills:
    for k in [k for k in s if k.startswith("_")]:
        del s[k]

# ---------------------------------------------------------------- write
os.makedirs(OUT, exist_ok=True)
def write(name, rows):
    with open(os.path.join(OUT, name), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
write("monsters.csv", monsters)
write("heroes.csv", heroes)
write("hero_skills.csv", skills)
write("dungeon_resist_summary.csv", summary)
write("hero_dungeon_fit.csv", fit)
with open(os.path.join(OUT, "qa_discrepancies.txt"), "w") as fh:
    fh.write("Values where a monster's own wiki page disagrees with the wiki's 'Enemies (Darkest Dungeon)' list.\n"
             "The table uses the monster page values.\n\n" + "\n".join(qa) + "\n")
print(f"monsters rows: {len(monsters)} (unique monsters: {len({m['monster'] for m in monsters})})")
print(f"heroes: {len(heroes)}  skills: {len(skills)}  summary rows: {len(summary)}  qa: {len(qa)}")
unmatched = sorted({r['name'] for r in master if get_ib(r) is None})
print("no per-page infobox (used enemy-list values):", unmatched)
