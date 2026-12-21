#!/usr/bin/env python3
"""Build guide/data.json (the data behind the visual guide page) from the CSVs in data/.

Hero rating per dungeon and difficulty (1-5) = quintile of a fit score made of three parts, all against
the dungeon's native regular enemies (no bosses, no conditional spawns):
  status  = for stun, blight and bleed (Burn ignores resists; valued as a DoT landing 75%, max 2 skills): (skills with that effect / 7) * (average landing % - 50) / 50
  bonus   = (share of enemies of the hero's bonus type) * (skills with that bonus / 7)
  defence = 0.5 * (hero resist vs what the dungeon inflicts, weighted by how many enemies inflict it, - 50) / 100
Hero resists get the usual Resolve bonus for the difficulty: Apprentice +10, Veteran +30, Champion +50
(stun, blight, bleed, move; disease doesn't scale).
Dungeon resist spread = min, 25th percentile, 75th percentile, max and count of the same enemy pool as the medians.
"""
import csv, json, os, re, statistics
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = lambda f: list(csv.DictReader(open(os.path.join(ROOT, "data", f))))
monsters, heroes, fit, summary = D("monsters.csv"), D("heroes.csv"), D("hero_dungeon_fit.csv"), D("dungeon_resist_summary.csv")
curios, prov = D("curios.csv"), D("dungeon_curio_provisions.csv")

DUNGEONS = ["Ruins", "Weald", "Warrens", "Cove", "Courtyard", "Farmstead", "Darkest Dungeon"]
LEVELS = [("app", "Apprentice", 10), ("vet", "Veteran", 30), ("champ", "Champion", 50)]
RES = ["stun", "blight", "bleed", "debuff", "move"]
THREATS = ["stun", "bleed", "blight", "stress", "horror", "disease", "move", "mark", "debuff", "torch", "crimson_curse", "summon"]
DEF = {"stun": "stun_res", "bleed": "bleed_res", "blight": "blight_res", "disease": "disease_res", "move": "move_res", "debuff": "debuff_res"}
TYPES = ["Unholy", "Eldritch", "Human", "Beast", "Bloodsucker", "Husk"]


def f(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def regular(m, d):
    return m["dungeon"] == d and m["native_to_dungeon"] == "yes" and m["category"] != "Boss / boss fight" and not m["conditional_spawn"]


# ---- dungeons
out_d = []
for d in DUNGEONS:
    pool = [m for m in monsters if regular(m, d)]
    med = {lv: {} for lv, _, _ in LEVELS}
    for r in summary:
        if r["dungeon"] == d and r["enemy_pool"] == "native only":
            lv = {"Apprentice": "app", "Veteran": "vet", "Champion": "champ"}[r["level"]]
            med[lv][r["resist"]] = f(r["median"])
    # spread of the same pool the medians use (regular natives; elites skipped at Apprentice): quartiles + min/max
    spread = {lv: {} for lv, _, _ in LEVELS}
    for lv, _, _ in LEVELS:
        for rs in RES:
            vals = sorted(f(m[f"{rs}_res_{lv}"]) for m in monsters
                          if m["dungeon"] == d and m["native_to_dungeon"] == "yes" and m["category"] != "Boss / boss fight"
                          and not m["conditional_spawn"] and m[f"{rs}_res_{lv}"] != ""
                          and not (lv == "app" and m["category"].startswith("Elite")))
            if vals:
                q1, _, q3 = statistics.quantiles(vals, n=4, method="inclusive") if len(vals) > 1 else (vals[0],) * 3
                spread[lv][rs] = [vals[0], round(q1, 1), round(q3, 1), vals[-1], len(vals)]
    threat = {t: round(100 * sum(m[f"inflicts_{t}"] == "yes" for m in pool) / len(pool)) for t in THREATS}
    types = defaultdict(int)
    for m in pool:
        for t in (m["type_1"], m["type_2"]):
            if t:
                types[t] += 1
    enemies = []
    for m in [m for m in monsters if m["dungeon"] == d and m["native_to_dungeon"] == "yes"]:
        enemies.append(dict(
            name=m["monster"], cat={"Common": "common", "Elite (Veteran/Champion only)": "elite"}.get(m["category"], "boss"),
            types=[t for t in (m["type_1"], m["type_2"]) if t], cond=bool(m["conditional_spawn"]),
            res={lv: [f(m[f"{r}_res_{lv}"]) for r in RES] for lv, _, _ in LEVELS},
            hp={lv: f(m[f"hp_{lv}"]) for lv, _, _ in LEVELS},
            inflicts=[t for t in THREATS if m[f"inflicts_{t}"] == "yes"],
            est="estimated" in m["resist_values"]))
    out_d.append(dict(name=d, medians=med, spread=spread, threat=threat, types=dict(types), pool=len(pool), enemies=enemies))

# ---- curios (dungeon + Any)
out_c = [dict(dungeon=c["dungeon"], name=c["curio"], loc=c["location"], advice=c["advice"], best=c["best_item"],
              hand=c["no_item_reaction"], good=f(c["no_item_good_pct"]), bad=f(c["no_item_bad_pct"]),
              uses={k[:-9]: v for k, v in c.items() if k.endswith("_reaction") and v and k != "no_item_reaction"})
         for c in curios]
out_p = [dict(dungeon=p["dungeon"], item=p["item"], good=int(p["good_uses"]), where=p["curios_where_good"], not_good=p["curios_where_not_good"])
         for p in prov]

# ---- hero ratings
fitx = {(r["hero"], r["dungeon"], r["level"]): r for r in fit if r["enemy_pool"] == "native only"}
scores = {}
for h in heroes:
    nb = defaultdict(int)
    for part in h["dmg_bonus_vs"].split("; "):
        for t in TYPES:
            if re.search(rf"\b{t}\b", part):
                nb[t] += 1
    for di, dd in enumerate(out_d):
        d = dd["name"]
        pool = [m for m in monsters if regular(m, d)]
        for lv, label, resolve in LEVELS:
            fr = fitx.get((h["hero"], d, label), {})
            why, status = [], 0.0
            for eff in ["stun", "blight", "bleed"]:
                n = min(3, int(h[f"skills_that_{eff}"] or 0))
                land = f(fr.get(f"avg_{eff}_land_pct"))
                if n and land is not None:
                    status += n / 7 * (land - 50) / 50
                    why.append(dict(k=eff, v=round(land), n=n))
            nburn = min(2, int(h["skills_that_burn"] or 0))
            if nburn:  # Burn can't be resisted: it always lands
                status += nburn / 7 * (75 - 50) / 50  # valued as a solid DoT, not a guaranteed win
                why.append(dict(k="burn", v=100, n=nburn))
            bonus = 0.0
            for t, n in nb.items():
                share = sum(1 for m in pool if t in (m["type_1"], m["type_2"])) / len(pool)
                if share:
                    bonus += share * n / 7
                    why.append(dict(k="bonus", t=t, v=round(100 * share)))
            wsum, dsum = 0.0, 0.0
            for t, col in DEF.items():
                w = sum(1 for m in pool if m[f"inflicts_{t}"] == "yes") / len(pool)
                r = f(h[col]) + (0 if t == "disease" else resolve)
                wsum += w
                dsum += w * r
            defence_res = dsum / wsum if wsum else 50
            defence = 0.5 * (defence_res - 50) / 100
            scores[(h["hero"], d, lv)] = dict(score=status + bonus + defence, status=round(status, 3), bonus=round(bonus, 3),
                                             defence=round(defence, 3), def_res=round(defence_res), why=why)
# quintiles per difficulty level across all hero x dungeon cells
for lv, _, _ in LEVELS:
    cells = sorted(v["score"] for (h, d, l), v in scores.items() if l == lv)
    cuts = [cells[int(len(cells) * q / 5)] for q in range(1, 5)]
    for (h, d, l), v in scores.items():
        if l == lv:
            v["rating"] = 1 + sum(v["score"] >= c for c in cuts)
out_h = []
for h in heroes:
    out_h.append(dict(
        name=h["hero"], dlc=h["dlc"],
        res={k: f(h[k + "_res"]) for k in ["stun", "blight", "bleed", "disease", "debuff", "move", "deathblow"]},
        kit={k: int(h[f"skills_that_{k}"] or 0) for k in ["stun", "blight", "bleed", "burn"]} | {"heal": int(h["heal_skills"]), "stress_heal": int(h["stress_heal_skills"])},
        bonus=h["dmg_bonus_vs"],
        rating={d: {lv: {k: v for k, v in scores[(h["hero"], d, lv)].items() if k != "score"} for lv, _, _ in LEVELS} for d in DUNGEONS}))

os.makedirs(os.path.join(ROOT, "guide"), exist_ok=True)
with open(os.path.join(ROOT, "guide", "data.json"), "w") as fh:
    json.dump(dict(dungeons=out_d, heroes=out_h, curios=out_c, provisions=out_p), fh, separators=(",", ":"))
print("guide/data.json", os.path.getsize(os.path.join(ROOT, "guide", "data.json")), "bytes")
for h in out_h:
    print(h["name"][:14].ljust(15), " / ".join(str(h["rating"][d]["champ"]["rating"]) for d in DUNGEONS))
