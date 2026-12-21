#!/usr/bin/env python3
"""Build the positioning tables: what each enemy and hero can do from, and to, each rank.

Usage:  python3 scripts/build_positions.py   (run after build.py; reads raw_wikitext/ and data/, writes data/)

Writes one file per difficulty (apprentice / veteran / champion):
  monster_moves_<level>.csv  every monster move, with expected "threat points" per category
  enemies_<level>.csv        one row per (dungeon, monster): danger from each rank, pressure on each of your ranks,
                             primary / secondary threat
  hero_moves_<level>.csv     every hero skill, with the same points per category
  hero_reach_<level>.csv     one row per hero: how well they hit each enemy rank, primary / secondary strength

Points are on one scale: 1 point = 1 HP of expected damage = 1 stress. A landed stun is worth half of the turn it
cancels: half a typical hero turn when a monster stuns you, half a typical monster turn when you stun it.
"Typical turn" = the median damage + stress + DoT points of one attack at that difficulty. See POINTS for every weight.
"""
import csv, glob, os, re, statistics, sys
from collections import OrderedDict, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, "raw_wikitext")
DATA = os.path.join(ROOT, "data")
sys.path.insert(0, HERE)
from wikiparse import find_templates, params, ENEMY_T  # noqa: E402

LEVELS = [("apprentice", "app", 1, 10), ("veteran", "vet", 2, 30), ("champion", "champ", 3, 50)]
# (file suffix, monsters.csv column suffix, wiki ability level, hero resolve bonus to resists)
# Heroes at Apprentice are resolve 0-2, Veteran 3-4, Champion 5-6; each resolve level adds +10 resist.
HERO_SKILL_LV = {"apprentice": 1, "veteran": 3, "champion": 5}  # same assumption as hero_dungeon_fit.csv

# Weights per landed effect. stun / move: multiples of the victim's typical turn (what it cancels or disrupts);
# everything else: multiples of the user's own typical turn.
POINTS = dict(stun=0.5, mark=0.25, move=0.25, debuff=0.25, disease=0.5, crimson_curse=0.5, torch_per_10=0.1,
              guard=0.5, buff=0.25, summon=1.0, riposte=0.25, stealth=0.25, cure=0.25, transform=0.5)
HEAL_WEIGHT = 0.75     # 1 HP healed = 0.75 points (heroes and monsters)
DOT_ROUNDS = 3         # default bleed/blight/horror duration when the wiki leaves it out
BURN_FACTOR = 2        # burn decays; N burn ~ 2N damage over the fight
BURN_LAND = 0.75       # burn can't be resisted; same 75% the hero ratings use

ENEMY_CATS = ["damage", "stress", "stun", "blight", "bleed", "disease", "move", "mark", "debuff", "torch", "support"]
HERO_CATS = ["damage", "stun", "blight", "bleed", "burn", "move", "mark", "debuff", "heal", "stress_heal", "buff"]
HERO_OFFENSE = ["damage", "stun", "blight", "bleed", "burn", "move", "mark", "debuff"]


# ---------------------------------------------------------------- helpers
def clean(s):
    s = re.sub(r"<!--.*?-->", "", s or "", flags=re.S)
    s = re.sub(r"\[\[File:[^\]]*\]\]", "", s)
    s = re.sub(r"\{\{excl[^{}]*\}\}", "", s)
    s = re.sub(r"\{\{BuffEffect\|[^{}]*?\|([a-z]+)\|val=([^{}|]*)\}\}", r"\1 \2", s)
    for _ in range(3):
        s = re.sub(r"\{\{EnemyEffect\|([a-z]+)([^{}]*)\}\}", lambda m: m.group(1) + " " + re.sub(r"\|?(p|val|dur)=", lambda k: {"p": " chance ", "val": " ", "dur": " rds "}[k.group(1)], m.group(2)), s)
        s = re.sub(r"\{\{[^{}|]*\|([^{}|]*)[^{}]*\}\}", r"\1", s)
        s = re.sub(r"\{\{([^{}|]*)\}\}", r"\1", s)
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"'''?", "", s).replace("&nbsp;", " ")
    s = re.sub(r"<br\s*/?>", "; ", s)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", s).strip(" ;.")

def key(name):
    return re.sub(r"[^a-z0-9]", "", clean(name).lower().replace("(darkest dungeon)", ""))

def fnum(v):
    m = re.search(r"-?\d+(?:\.\d+)?", v or "")
    return float(m.group()) if m else None

def avg_range(v):
    m = re.search(r"(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)", v or "")
    if m:
        return (float(m.group(1)) + float(m.group(2))) / 2
    return fnum(v)

def r1(x):
    return round(x, 1) if x else 0

def land(chance, res):
    return max(0.0, min(100.0, chance - res)) / 100

def rel5(v, top):
    """0-5 relative to the best value of the same unit (top = 5); anything that does something is at least 1"""
    if not v or not top:
        return 0
    return max(1, min(5, round(5 * v / top)))

def quintiles(values):
    """value -> 1..5 by quintile among the given values (higher = 5)"""
    s = sorted(values)
    def q(v):
        below = sum(1 for x in s if x < v)
        return min(5, 1 + int(5 * below / len(s)))
    return q

def ranks(v):
    """'1, 2, 3, 4.' / '1+2' / '1,2,3,4<br>(allies)' -> ('1234', aoe, allies, extra_target_pct)"""
    v = v or ""
    allies = bool(re.search(r"all(y|ies)", v, re.I))
    extra = re.search(r"(\d+)%\s*\+\s*1\s*target", v, re.I)
    core = re.split(r"<br|\(|,?\s*\d+%", v)[0]
    digits = "".join(sorted(set(re.findall(r"[1-4]", core))))
    aoe = "+" in core and len(digits) > 1
    return digits, aoe, allies, (float(extra.group(1)) / 100 if extra else 0.0)


# ---------------------------------------------------------------- inputs from build.py
def read(name):
    with open(os.path.join(DATA, name)) as fh:
        return list(csv.DictReader(fh))

monster_rows = read("monsters.csv")
hero_rows = {h["hero"]: h for h in read("heroes.csv")}
hero_skills = read("hero_skills.csv")
uniq = OrderedDict()
for m in monster_rows:
    uniq.setdefault(m["monster"], m)


# ---------------------------------------------------------------- 1. monster moves from the wiki pages
ALIASES = {"bonearbalest": "bonearbalist", "shrieker": "theshrieker", "thefanatic": "fanatic", "ancestor": "ancestorfirstform", "drownedthrall": "drownedpustulantbloatedthrall", "cauldron": "cauldronempty"}
blocks_by_name = defaultdict(list)   # key(infobox name) -> [(file, level, form_index, params)]
for f in sorted(glob.glob(os.path.join(RAW, "*.wiki"))):
    text = open(f).read()
    names = [key(params(b).get("name", "")) for _, b in find_templates(text, ENEMY_T)]
    if not names:
        continue
    abil = re.search(r"\n==\s*Abilities\s*==", text)
    body = text[abil.start():] if abil else text
    heads = [(m.start(), key(m.group(1))) for m in re.finditer(r"\n={3,4}\s*([^=\n]+?)\s*={3,4}", body)]
    seen = defaultdict(int)
    for m in re.finditer(r"\{\{\s*monsterabilities", body, re.I):
        _, b = find_templates(body[m.start():], ["monsterabilities", "Monsterabilities", "MonsterAbilities"])[0]
        p = params(b)
        head = [h for pos, h in heads if pos < m.start() and h in names]
        owner = head[-1] if head else names[0]
        lv = p.get("level", "").strip()
        seen[(owner, lv)] += 1
        blocks_by_name[owner].append((os.path.basename(f), lv, seen[(owner, lv)], p))

def blocks_for(monster, wiki_level):
    """the monsterabilities block for this monster at this difficulty (1-3), or None"""
    base = monster.split(" (form")[0]
    form = int(re.search(r"form (\d)", monster).group(1)) if "(form" in monster else 1
    k = key(base)
    cands = blocks_by_name.get(k) or blocks_by_name.get(ALIASES.get(k, ""), [])
    def pick(hits):
        return ([c for c in hits if c[2] == form] or hits[:1])[0]
    for lv_ok in (lambda lv: lv == str(wiki_level), lambda lv: lv.startswith("4"),
                  lambda lv: lv == "2+" and wiki_level >= 2):
        hits = [c for c in cands if lv_ok(c[1])]
        if hits:
            return pick(hits), ""
    # the page only shows another difficulty: use the nearest one and say so
    levelled = sorted((abs(int(c[1][0]) - wiki_level), c[1]) for c in cands if c[1][:1] in "123")
    if levelled:
        lv = levelled[0][1]
        return pick([c for c in cands if c[1] == lv]), "wiki shows %s moves only" % ["Apprentice", "Veteran", "Champion"][int(lv[0]) - 1]
    return None, ""

ICON_KIND = {"poptext_bleed": "bleed", "poptext_poison": "blight", "poptext_stun": "stun", "tray_afflicted": "stress",
             "poptext_horror": "horror", "poptext_disease": "disease", "poptext_tagged": "mark", "poptext_move": "move",
             "poptext_debuff": "debuff", "poptext_guard": "guard", "skill_attribute_heal": "heal",
             "campfire_flame_invert": "torch", "vampire_passive": "crimson_curse", "new_game_plus_save_icon": "summon",
             "poptext_riposte": "riposte", "poptext_buff": "buff", "tray_virtued": "stressheal"}
EE_KIND = {"pull": "move", "push": "move", "shufflep": "move", "vmark": "mark", "healdot": "heal"}

def effects(cell):
    """wiki effect cell -> [(kind, chance or None, value or None, duration or None)]"""
    out = []
    for line in re.split(r"<br\s*/?>|\n", cell or ""):
        if not line.strip() or re.fullmatch(r"\s*No Effect\s*", line, re.I):
            continue
        for kind, rest in re.findall(r"\{\{EnemyEffect\|([a-z]+)((?:[^{}]|\{\{[^{}]*\}\})*)\}\}", line):
            g = lambda n: (re.search(r"\|%s=([^|}]*)" % n, rest) or [None, None])[1]
            out.append((EE_KIND.get(kind, kind), fnum(g("p")), avg_range(g("val")) if kind not in ("debuff", "buff") else None, fnum(g("dur"))))
        if "EnemyEffect" in line:
            continue
        icons = [re.sub(r"\.(png|gif)$", "", f.strip().lower()).replace(" ", "_") for f in re.findall(r"\[\[File:([^|\]]+)", line, re.I)]
        kinds = [ICON_KIND[i] for i in icons if i in ICON_KIND]
        txt = clean(line)
        if not kinds:  # plain-text effects
            for word, kd in (("Stress", "stress"), ("Stun", "stun"), ("Bleed", "bleed"), ("Blight", "blight"), ("Horror", "horror"),
                             ("Knockback", "move"), ("Pull", "move"), ("Shuffle", "move"), ("Immobilize", "move"), ("Torch", "torch"), ("Debuff", "debuff")):
                if re.search(r"\b%s\b" % word, txt):
                    kinds = [kd]
                    break
            if re.search(r"^\s*(Clear|Remove)\b", txt):
                kinds = []  # "Clear Mark" etc. affect the monster itself
        if not kinds:
            continue
        kd = kinds[0]
        if kd == "disease" and "Crimson Curse" in txt:
            kd = "crimson_curse"
        ch = re.search(r"(\d+(?:\.\d+)?)\s*%", txt)
        after = re.search(r"(?:Stress|Bleed|Blight|Horror|Knockback|Pull|Torch|Heal)\D*?([+-]?\d+(?:\s*-\s*\d+)?)", txt)
        dur = re.search(r"(\d+)\s*(?:rds|rounds|turns)", txt)
        out.append((kd, float(ch.group(1)) if ch else None, avg_range(after.group(1)) if after else None,
                    float(dur.group(1)) if dur else None))
    return out

# average hero resists (base + resolve bonus per difficulty)
def hero_mean(col):
    return statistics.mean(float(h[col]) for h in hero_rows.values() if h[col] != "")
HERO_RES = {k: hero_mean(k + "_res") for k in ("stun", "blight", "bleed", "disease", "debuff", "move")}

def monster_move(p, i, wl):
    pre = f"attack{i}"
    name = clean(p.get(pre + "name", ""))
    if not name:
        return None
    use = ranks(p.get(pre + "req", ""))[0]
    tdig, aoe, allies, extra = ranks(p.get(pre + "tar", ""))
    tar_raw = clean(p.get(pre + "tar", ""))
    selfish = re.match(r"\s*(self|none)", tar_raw, re.I)
    kind = clean(p.get(pre + "type", "")).capitalize()
    acc = fnum(p.get(pre + "acc", ""))
    crit = fnum(p.get(pre + "crit", "")) or 0
    dmg = avg_range(re.split(r",|<br", p.get(pre + "damage", ""))[0]) or 0
    effs = effects(p.get(pre + "effect", ""))
    n = 0 if selfish else ((len(tdig) if aoe else 1) + extra)
    return dict(name=name, kind=kind or "", use=use, targets=("+".join(tdig) if aoe else tdig) if not selfish else tar_raw,
                allies=allies, n=n, acc=acc, crit=crit, dmg_raw=clean(p.get(pre + "damage", "")), dmg=dmg, effs=effs,
                effect=clean(p.get(pre + "effect", "")), self_effect=clean(p.get(pre + "self", "")))

def score_monster_move(mv, U, rb, V):
    """expected points per target, by category; rb = resolve bonus on hero resists;
    U = typical monster turn, V = typical hero turn (what a stun cancels)"""
    pts = dict.fromkeys(ENEMY_CATS, 0.0)
    hit = min(mv["acc"], 100) / 100 if mv["acc"] else 1.0
    if not mv["allies"]:
        pts["damage"] = mv["dmg"] * hit * (1 + mv["crit"] / 200)
    for kd, ch, val, dur in mv["effs"]:
        c = 100 if ch is None else ch
        res = lambda r: land(c, HERO_RES[r] + rb)
        if mv["allies"] or kd in ("heal", "guard", "buff", "summon", "riposte", "stealth", "cure", "transform", "stressheal"):
            if kd == "heal":
                pts["support"] += HEAL_WEIGHT * (val or U)
            elif kd in POINTS:
                pts["support"] += POINTS[kd] * U
            continue
        if kd == "stress":
            pts["stress"] += (val or 0) * min(c, 100) / 100 * hit
        elif kd == "horror":
            pts["stress"] += (val or 0) * (dur or DOT_ROUNDS) * min(c, 100) / 100 * hit
        elif kd in ("bleed", "blight"):
            pts[kd] += (val or 0) * (dur or DOT_ROUNDS) * res(kd) * hit
        elif kd == "stun":
            pts["stun"] += POINTS["stun"] * V * res("stun") * hit
        elif kd in ("disease", "crimson_curse"):
            pts["disease"] += POINTS[kd] * U * res("disease") * hit
        elif kd == "move":
            pts["move"] += POINTS["move"] * V * res("move") * hit
        elif kd == "debuff":
            pts["debuff"] += POINTS["debuff"] * U * res("debuff") * hit
        elif kd == "mark":
            pts["mark"] += POINTS["mark"] * U * hit
        elif kd == "torch":
            pts["torch"] += POINTS["torch_per_10"] * U * abs(val or 10) / 10
    return pts


# ---------------------------------------------------------------- 2. hero skills
def hero_avg_dmg(h):
    return avg_range(hero_rows[h]["damage"]) or 0

def mult(v):
    v = (v or "").strip()
    m = re.fullmatch(r"([+-])\s*(\d+(?:\.\d+)?)%", v)
    if m:
        return max(0.0, 1 + (1 if m.group(1) == "+" else -1) * float(m.group(2)) / 100)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)%", v)
    return float(m.group(1)) / 100 if m else None

def interp(a, b, lv):
    if a is None and b is None:
        return None
    a = b if a is None else a
    b = a if b is None else b
    return a + (b - a) * (lv - 1) / 4

def dot(effect, word):
    m = re.search(word + r"\s*\((\d+)% base\);?\s*(\d+)\s*pts?/rd for (\d+)", effect or "")
    return (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m else None

def score_hero_skill(s, U, lv, enemy_res, V):
    """expected points per target, by category, at skill level lv (1/3/5);
    U = typical hero turn, V = typical monster turn (what a stun cancels)"""
    pts = dict.fromkeys(HERO_CATS, 0.0)
    support = s["support_kind"] or s["targets"] == "self"
    acc = fnum(s["acc_lv1"])
    hit = min((acc or 100) + 5 * (lv - 1), 100) / 100  # skills gain about +5 ACC per level
    crit = (fnum(s["crit_lv1"]) or 0)
    e1, e5 = s["effect_lv1"], s["effect_lv5"]
    if support:
        heal = s["dmg_mod_lv1"]
        if s["support_kind"] == "heal" and not s["dmg_mod_lv1"].endswith("rds"):
            hp = 0.33 * float(hero_rows[s["hero"]]["hp"]) if "max HP" in heal else (avg_range(heal) or 0)
            pts["heal"] = HEAL_WEIGHT * hp
        def stress_heal(e):
            healed = sum(float(a or b) * (float(c) / 100 if c else 1)
                         for a, b, c in re.findall(r"(?:Stress -(\d+)|-(\d+) Stress)(?: \((\d+)% base\))?", e))
            return healed - sum(float(x) for x in re.findall(r"\+(\d+) Stress", s["self_effect"]))  # e.g. Endure costs stress
        pts["stress_heal"] = max(0.0, interp(stress_heal(e1 + "; " + s["self_effect"]), stress_heal(e5 + "; " + s["self_effect"]), lv))
        if s["support_kind"] == "buff/utility" or re.search(r"Guard Ally|\+\d+ (?:ACC|DODGE|SPD)|% (?:DMG|PROT)", e5):
            pts["buff"] = POINTS["buff"] * U
        return pts
    m = mult(s["dmg_mod_lv1"])
    if m:
        pts["damage"] = hero_avg_dmg(s["hero"]) * m * hit * (1 + crit / 200)
    for eff, word in (("stun", "stun"), ("move", "move")):
        c = interp(fnum(s[f"{eff}_chance_lv1"]), fnum(s[f"{eff}_chance_lv5"]), lv)
        if c:
            pts[eff] = POINTS[eff] * V * land(c, enemy_res[word]) * hit
    for eff in ("blight", "bleed"):
        d1, d5 = dot(e1, eff.capitalize()), dot(e5, eff.capitalize())
        if d1 or d5:
            c = interp(d1 and d1[0], d5 and d5[0], lv)
            val = interp(d1 and d1[1], d5 and d5[1], lv)
            rounds = (d5 or d1)[2]
            pts[eff] = val * rounds * land(c, enemy_res[eff]) * hit
    b1, b5 = re.search(r"Burn (\d+)", e1), re.search(r"Burn (\d+)", e5)
    if b1 or b5:
        pts["burn"] = interp(b1 and float(b1.group(1)), b5 and float(b5.group(1)), lv) * BURN_FACTOR * BURN_LAND * hit
    if s["applies_mark"]:
        pts["mark"] = POINTS["mark"] * U * hit
    dc = re.search(r"-\d+%?\s*(?:ACC|DMG|PROT|DODGE|SPD|Blight Resist|Bleed Resist|Stun Resist)[^;]*?\((\d+)%\s*base", e1, re.I)
    if dc:
        c = interp(float(dc.group(1)), fnum(s["debuff_chance_lv5"]), lv)
        pts["debuff"] = POINTS["debuff"] * U * land(c, enemy_res["debuff"]) * hit
    return pts


# ---------------------------------------------------------------- 3. build per difficulty
def regular(m):
    return m["category"] != "Boss / boss fight" and not m["conditional_spawn"]

def write(name, rows):
    with open(os.path.join(DATA, name), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

def threats(cat_pts, cats):
    top = max(cat_pts.values()) if cat_pts else 0
    order = sorted((c for c in cats if cat_pts[c] > 0), key=lambda c: -cat_pts[c])
    first = order[0] if order else ""
    second = order[1] if len(order) > 1 else ""
    return first, rel5(cat_pts.get(first), top), second, rel5(cat_pts.get(second), top), {c: rel5(cat_pts[c], top) for c in cats}

report = []
for label, col, wl, rb in LEVELS:
    # -- monsters
    parsed, notes = OrderedDict(), {}
    for name, m in uniq.items():
        if m["category"].startswith("Elite") and wl == 1:
            continue  # elites never spawn at Apprentice
        b, note = blocks_for(name, wl)
        notes[name] = note
        if not b:
            parsed[name] = None
            continue
        p = b[3]
        idx = sorted({int(k[6:-4]) for k in p if re.fullmatch(r"attack\d+name", k)})
        parsed[name] = (b, [mv for mv in (monster_move(p, i, wl) for i in idx) if mv])
    # typical turns, from damage + stress + DoTs only (control effects are priced in these units)
    enemy_res = {}
    for r in ("stun", "blight", "bleed", "debuff", "move"):
        vals = [float(m[f"{r}_res_{col}"]) for m in uniq.values() if regular(m) and m[f"{r}_res_{col}"] != ""]
        enemy_res[r] = statistics.mean(vals)
    lv = HERO_SKILL_LV[label]
    base_m = [sum(score_monster_move(mv, 0, rb, 0).values()) for v in parsed.values() if v for mv in v[1] if not mv["allies"]]
    U = statistics.median([x for x in base_m if x > 0])
    base_h = [sum(score_hero_skill(s, 0, lv, enemy_res, 0)[c] for c in HERO_OFFENSE) for s in hero_skills
              if not s["support_kind"] and s["targets"] != "self"]
    HU = statistics.median([x for x in base_h if x > 0])

    move_rows, per_monster = [], {}
    for name, v in parsed.items():
        if not v:
            per_monster[name] = None
            continue
        b, moves = v
        scored = []
        for mv in moves:
            pt = score_monster_move(mv, U, rb, HU)
            per_target = sum(pt.values())
            total = per_target * (mv["n"] or 1)
            scored.append((mv, pt, per_target, total))
            row = OrderedDict(monster=name, move=mv["name"], level=label.capitalize(), move_type=mv["kind"],
                              use_from_ranks=mv["use"], target_ranks=mv["targets"],
                              targets_allies="yes" if mv["allies"] else "", targets_hit=r1(mv["n"]),
                              damage=mv["dmg_raw"], accuracy=mv["acc"] if mv["acc"] is not None else "", crit=mv["crit"],
                              effect=mv["effect"], self_effect=mv["self_effect"])
            for c in ENEMY_CATS:
                row["pts_" + c] = r1(pt[c])
            row["pts_per_target"] = r1(per_target)
            row["pts_total"] = r1(total)
            row["source_page"] = b[0][:-5]
            move_rows.append(row)
        per_monster[name] = scored
    write(f"monster_moves_{label}.csv", move_rows)

    danger_max = {n: max((t for _, _, _, t in s), default=0) for n, s in per_monster.items() if s}
    qd = quintiles([v for v in danger_max.values() if v > 0])
    enemy_rows = []
    for m in monster_rows:
        name = m["monster"]
        if name not in parsed:
            continue
        s = per_monster.get(name)
        row = OrderedDict(dungeon=m["dungeon"], monster=name, level=label.capitalize(), category=m["category"],
                          type="/".join(t for t in (m["type_1"], m["type_2"]) if t), native_to_dungeon=m["native_to_dungeon"],
                          conditional_spawn=m["conditional_spawn"])
        if not s:
            row.update(damage_type="", moves=0)
            for i in "1234":
                row[f"danger_pos{i}"] = ""
            for i in "1234":
                row[f"best_move_pos{i}"] = ""
            for i in "1234":
                row[f"targets_your_pos{i}"] = ""
            row.update(primary_threat="", primary_score="", secondary_threat="", secondary_score="")
            for c in ENEMY_CATS:
                row["threat_" + c] = ""
            row.update(danger_points="", overall_danger="", move_data="no move list on the wiki")
            enemy_rows.append(row)
            continue
        attacks = [x for x in s if not x[0]["allies"] and x[0]["kind"] in ("Melee", "Ranged") and x[3] > 0]
        kinds = {x[0]["kind"] for x in attacks}
        row["damage_type"] = "mixed" if len(kinds) > 1 else (kinds.pop().lower() if kinds else "none")
        row["moves"] = len(s)
        top = danger_max[name]
        best = {}
        for i in "1234":
            cands = [x for x in s if i in x[0]["use"]]
            bx = max(cands, key=lambda x: x[3]) if cands else None
            best[i] = bx
            row[f"danger_pos{i}"] = rel5(bx[3], top) if bx else 0
        for i in "1234":
            row[f"best_move_pos{i}"] = best[i][0]["name"] if best[i] and best[i][3] > 0 else ""
        tgt = {i: max([x[2] for x in s if not x[0]["allies"] and i in x[0]["targets"]] or [0]) for i in "1234"}
        ttop = max(tgt.values())
        for i in "1234":
            row[f"targets_your_pos{i}"] = rel5(tgt[i], ttop)
        cat_pts = {c: max(x[1][c] * (x[0]["n"] or 1) for x in s) for c in ENEMY_CATS}
        f1, s1, f2, s2, by = threats(cat_pts, ENEMY_CATS)
        row.update(primary_threat=f1, primary_score=s1, secondary_threat=f2, secondary_score=s2)
        for c in ENEMY_CATS:
            row["threat_" + c] = by[c]
        row["danger_points"] = r1(top)
        row["overall_danger"] = qd(top) if top > 0 else 0
        row["move_data"] = notes.get(name) or "wiki"
        enemy_rows.append(row)
    write(f"enemies_{label}.csv", enemy_rows)

    # -- heroes
    hm_rows, per_hero = [], defaultdict(list)
    for s in hero_skills:
        pt = score_hero_skill(s, HU, lv, enemy_res, U)
        tdig, aoe, _, _ = ranks(s["targets"])
        support = bool(s["support_kind"]) or s["targets"] == "self" or (not any(pt[c] for c in HERO_OFFENSE) and any(pt[c] for c in ("heal", "stress_heal", "buff")))
        n = 0 if s["targets"] == "self" else (len(tdig) if aoe else 1)
        per_target = sum(pt.values())
        total = per_target * (n or 1)
        per_hero[s["hero"]].append((s, pt, per_target, total, support, tdig))
        row = OrderedDict(hero=s["hero"], skill=s["skill"], level=label.capitalize(), skill_level=lv,
                          use_from_ranks=s["use_from_ranks"], target_ranks=s["targets"],
                          targets_allies="yes" if support and s["targets"] != "self" else "", targets_hit=n,
                          dmg_mod=s["dmg_mod_lv1"], accuracy_lv1=s["acc_lv1"], crit_lv1=s["crit_lv1"],
                          effect=s["effect_lv5"] if lv == 5 else s["effect_lv1"])
        for c in HERO_CATS:
            row["pts_" + c] = r1(pt[c])
        row["pts_per_target"] = r1(per_target)
        row["pts_total"] = r1(total)
        hm_rows.append(row)
    write(f"hero_moves_{label}.csv", hm_rows)

    off_max = {h: max([x[3] for x in v if not x[4]] or [0]) for h, v in per_hero.items()}
    qo = quintiles(list(off_max.values()))
    reach_rows = []
    for h, v in per_hero.items():
        off = [x for x in v if not x[4]]
        row = OrderedDict(hero=h, level=label.capitalize(),
                          attacks_from_ranks="".join(sorted({c for x in off for c in x[0]["use_from_ranks"]})))
        hit = {i: max([x for x in off if i in x[5]], key=lambda x: x[2], default=None) for i in "1234"}
        top = max([x[2] for x in hit.values() if x] or [0])
        for i in "1234":
            row[f"hit_pos{i}"] = rel5(hit[i][2], top) if hit[i] else 0
        for i in "1234":
            row[f"best_skill_pos{i}"] = hit[i][0]["skill"] if hit[i] and hit[i][2] > 0 else ""
        cat_pts = {c: max(x[1][c] * (len(x[5]) if "+" in x[0]["targets"] else 1) for x in v) for c in HERO_CATS}
        f1, s1, f2, s2, by = threats(cat_pts, HERO_CATS)
        row.update(primary_strength=f1, primary_score=s1, secondary_strength=f2, secondary_score=s2)
        for c in HERO_CATS:
            row["strength_" + c] = by[c]
        row["offense_points"] = r1(off_max[h])
        row["overall_offense"] = qo(off_max[h])
        reach_rows.append(row)
    write(f"hero_reach_{label}.csv", reach_rows)
    missing = sorted(n for n, v in parsed.items() if not v)
    report.append(f"{label}: {len(move_rows)} monster moves, {len(enemy_rows)} enemy rows, typical monster turn={U:.1f}, hero turn={HU:.1f}; "
                  f"no move list: {', '.join(missing) or 'none'}")
print("\n".join(report))
