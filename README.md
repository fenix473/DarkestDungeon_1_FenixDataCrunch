# DarkestDungeon_1_FenixDataCrunch

Data driven decision making in the RPG puzzle game, Darkest Dungeon.

Enemy and hero data for **Darkest Dungeon 1** (base game + The Crimson Court, The Shieldbreaker, The Color of Madness, Musketeer and The Fire's Edge), built for one job: **choosing a party for a given dungeon**.

> "Don't bring the Plague Doctor's blight to the Weald, bring a bleeder" — now with numbers.

## Files

| File | What it is |
|---|---|
| `data/monsters.csv` | **One row per (dungeon, monster).** The dungeon is the leading key; a monster found in several dungeons appears once per dungeon. Resistances (stun, blight, bleed, debuff, move) at Apprentice / Veteran / Champion, plus HP, PROT, DODGE, SPD, enemy type, what it inflicts on you, its abilities, and notes. |
| `data/heroes.csv` | One row per hero class (20). Base resistances (stun, blight, bleed, disease, debuff, move, trap, death's-door), the same at Resolve 6, base stats, and a count of how many skills stun, blight, bleed, burn, move enemies, mark, heal and heal stress, plus damage bonuses against enemy types. |
| `data/hero_skills.csv` | Every hero combat skill (142): usable-from and target ranks, effects at level 1 and level 5, status chances (stun/blight/bleed/move), marks, burn, and bonuses against enemy types. |
| `data/hero_dungeon_fit.csv` | **The party-picking table.** For every hero × dungeon × difficulty: that hero's best stun, blight and bleed skill, and **how often it actually lands** on that dungeon's regular enemies (average landing %, and the % of enemies it lands on at least half the time). Also the share of enemies matching the hero's type bonus (e.g. Crusader vs Unholy). |
| `data/dungeon_resist_summary.csv` | Per dungeon and difficulty: median, mean, min and max of each resistance, and the share of enemies at ≤40% / ≥100% / ≥140%. |
| `data/curios.csv` | **One row per curio**, keyed by `dungeon` like the monsters table; a curio that can appear anywhere has `dungeon = Any`. One reaction column per item (`no_item_reaction`, `holy_water_reaction`, `torch_reaction`, `shovel_reaction`, `skeleton_key_reaction`, `medicinal_herbs_reaction`, `antivenom_reaction`, `bandage_reaction`, `dog_treats_reaction`, `the_blood_reaction`, `quest_item_reaction`), each summarising every possible outcome with its chance. Also room type, curio types, good/bad chance without an item, the best item and a one-line `advice`. |
| `data/curio_outcomes.csv` | The same curio data in long form: one row per (curio, item, outcome) with chance %, outcome, good/bad/neutral, effect and flavour text. Use this one for filtering and maths. |
| `data/dungeon_curio_provisions.csv` | Per dungeon and provision: how many curios it's **good** to use it on (and which), plus the curios where it does nothing useful or backfires. A shopping list for provisions. |
| `data/DarkestDungeon1_data.xlsx` | All of the above in one workbook, with filters and colour scales (green = easy to land, red = resisted). |
| `data/qa_discrepancies.txt` | The 33 values where the wiki contradicts itself (monster page vs. enemy list), so you know where to be sceptical. |
| `guide/` | **Visual field guide**: a single page (`index.html` + `data.json`) with three screens. The Atlas shows each dungeon's resistances and which provisions its curios want. Hero ratings gives every hero a 1–5 score per dungeon. Expedition picks a dungeon and shows the best heroes, its threats, bosses and a packing list. Run `python3 scripts/fetch_guide_images.py` once to download the hero portraits, provision icons and location art from the wiki into `guide/img/` (Red Hook Studios' art, so it isn't committed here; the page works without it). Then open it with `cd guide && python3 -m http.server` and visit http://localhost:8000. Live copy: https://fenix473.github.io/DarkestDungeon_1_FenixDataCrunch/ (deployed by `.github/workflows/pages.yml`, which fetches the art at deploy time). |
| `scripts/` | `fetch_wiki.py` re-downloads the source pages; `build.py` rebuilds every CSV; `build_curios.py` rebuilds the curio CSVs; `make_xlsx.py` rebuilds the workbook; `build_guide.py` rebuilds `guide/data.json`; `fetch_guide_images.py` downloads the guide's artwork. |
| `raw_wikitext/` | The exact wiki source the tables were built from (snapshot, December 2026). |

### Monster columns worth knowing

* `category`: `Common`, `Elite (Veteran/Champion only)`, or `Boss / boss fight` (boss parts such as the Prophet's pews or the Crocodilian's reeds are included).
* `type_1` / `type_2`: enemy type, split; `type_2` is empty for single-type enemies (e.g. Necromancer = Unholy + Eldritch). The order follows the wiki, so filter on both columns.
* `is_human`, `is_beast`, `is_eldritch`, `is_unholy`, `is_bloodsucker`, `is_husk`: one-hot flags (`yes` / empty) for the six main types, matching hero damage bonuses (Crusader/Vestal vs Unholy, Occultist vs Eldritch, Bounty Hunter vs Human, Houndmaster vs Beast). Object types such as Stonework or Carpentry only appear in `type_1`/`type_2`.
* `native_to_dungeon`: `yes` = this dungeon's own roster; empty = one of the wandering "shared" enemies (brigands, cultists, Madman, spiders, Bone Rabble, Ghoul, Gargoyle …) that appear in all four main dungeons.
* `conditional_spawn`: `yes` = only shows up in special cases (Crimson Court infestation, Shieldbreaker camp ambush, Collector, Shambler, Thing From The Stars, Fanatic, town-event bosses). The `notes` column says which.
* `resist_values` tells you how trustworthy the Veteran/Champion numbers are:
  * `wiki (all levels)`: all three levels are on the wiki.
  * `wiki Apprentice; Veteran/Champion estimated (+20/+45)`: see "Estimated values" below.
  * `fixed (single-level enemy)`: the enemy only exists at one strength (the Darkest Dungeon, Crimson Court bosses, …), so the same number is repeated.
* `inflicts_*`: what the monster can do to you (stun, bleed, blight, stress, horror, disease, move/shuffle, mark, debuff, torch drain, Crimson Curse, summon, heal, guard). Use these for provisions and trinkets (antivenom, bandages, stun resist …).

## How to read resistances

In DD1 the chance for a status to land is **the skill's base chance (plus trinkets and buffs) minus the target's resistance**. A level 5 skill usually has 140% base, so:

* resist **≤ 40%**: lands reliably even at low skill levels
* resist **≈ 100%**: about 40% at best with a maxed skill
* resist **≥ 140%**: effectively immune without trinkets

## Headline: what each dungeon resists (Champion, native enemies)

Median resistance; in brackets, the share of native regular enemies at ≥100% (bosses and conditional spawns excluded).

| Dungeon | Stun | Blight | Bleed | Debuff | Move |
|---|---|---|---|---|---|
| Ruins | 70 (14%) | 55 (0%) | **245 (100%)** | 60 (0%) | 70 (14%) |
| Weald | 90 (33%) | **105 (78%)** | 65 (22%) | 85 (22%) | 70 (22%) |
| Warrens | 77.5 (12%) | **100 (62%)** | 65 (25%) | 60 (0%) | 80 (25%) |
| Cove | 92.5 (12%) | 55 (0%) | **95 (38%)** | 55 (0%) | 55 (0%) |
| Courtyard | 90 (11%) | 85 (22%) | 65 (22%) | 75 (11%) | 75 (22%) |
| Farmstead | **100 (50%)** | 82.5 (17%) | 82.5 (50%) | 85 (33%) | 60 (17%) |
| Darkest Dungeon | 72.5 (0%) | 77.5 (0%) | 67.5 (27%) | 67.5 (0%) | 73 (18%) |

What that means for your party:

* **Ruins**: skeletons are effectively immune to bleed (200–245%). Bring blight (Plague Doctor, Grave Robber, Antiquarian, Shieldbreaker, Abomination). Mostly Unholy, so Crusader and Vestal bonuses apply.
* **Weald**: the native roster resists blight hard (Ectoplasm, fungal enemies, Crone, Giant). Bleed lands well; Houndmaster, Hellion, Jester and Flagellant shine.
* **Warrens**: the same pattern as the Weald (blight resisted, bleed fine). Many Beast and Human enemies, so Houndmaster and Bounty Hunter bonuses apply.
* **Cove**: blight lands very well; bleed is mediocre (fish scales) and stun resist is high. Occultist's Eldritch bonus applies.
* **Courtyard**: Bloodsuckers resist blight more than bleed, so lean on bleed.
* **Farmstead**: high stun and bleed resists across the board; damage and blight are the safer bet. Farmstead waves also pull enemies from every other dungeon (not duplicated here).
* **Darkest Dungeon**: a single fixed level with everything around 60–80% and no clean weakness; pick on raw damage.

At Champion, the average landing chance of a maxed (level 5) skill against native regular enemies:

| | Ruins | Weald | Warrens | Cove | Courtyard | Farmstead | Darkest |
|---|---|---|---|---|---|---|---|
| Best blight (140%) | **83%** | 36% | 35% | **84%** | 49% | 56% | 65% |
| Best bleed (Houndmaster 150%) | 0% | 72% | 76% | 52% | 75% | 52% | 64% |
| Best bleed (140%) | **0%** | 62% | 66% | 42% | 65% | 44% | 56% |
| Best stun (150%) | 70% | 55% | 72% | 66% | 58% | 46% | 70% |

Filter `hero_dungeon_fit.csv` by `hero` to see every dungeon and difficulty for one class, or by `dungeon` to rank all classes. The `enemy_pool` column switches between `native only` and `native + wandering` (wandering enemies have low resists and soften every dungeon's numbers).

## Curios

79 curios (base game, Crimson Court and Color of Madness). Curio data comes from the wiki's [Module:Curios/Data](https://darkestdungeon.wiki.gg/wiki/Module:Curios/Data), the structured table behind the wiki's [Curios](https://darkestdungeon.wiki.gg/wiki/Curios) page.

* Every curio belongs either to exactly one dungeon (67 curios) or to any dungeon (12 curios, `dungeon = Any`); none are limited to a subset of dungeons. The Farmstead has its own curio set, and the wiki data has no Darkest Dungeon curios.
* `dungeon_curio_provisions.csv` lists the `Any` curios as their own group, so for a given dungeon add its rows to the `Any` rows.
* `location`: Corridor, Curio Room, Treasure Room, Secret Room, or Anywhere.
* `advice` is a simple rule: use the provision with the best chance of a good outcome and no bad one. If there's no such provision, skip the curio when the bad chance by hand is higher than the good chance; otherwise interact by hand. When two items both guarantee a good outcome, `best_item` lists both, but the rewards can differ (e.g. Heirloom Chest: Skeleton Key gives 4 heirlooms, Antivenom 3), so check the reaction columns.
* Good / bad: loot, heirlooms, buffs, heals, stress heals, scouting, light and positive quirks count as good; stress, bleed, blight, debuffs, diseases, negative quirks, light drops, ambushes and the Crimson Curse count as bad; "nothing" and quest-item uses are neutral.
* Two curios have outcome chances that don't add up to 100% on the wiki: Heirloom Chest (1) by hand (125%, the trap is probably bleed *or* blight) and Hooded Shrew (93%). They're kept as published and flagged in `notes`.

## Where the data comes from

Everything is parsed from the community [Darkest Dungeon Wiki](https://darkestdungeon.wiki.gg) (wiki.gg):

* dungeon membership, boss/elite markers and abilities come from the [Enemies (Darkest Dungeon)](https://darkestdungeon.wiki.gg/wiki/Enemies_(Darkest_Dungeon)) list
* per-level resists and stats come from each monster's infobox
* hero numbers come from each hero page's infobox and skill templates

Every row has a `source` link back to its wiki page.

### Estimated values (please read)

The wiki gives all three difficulty levels for about half the monsters. For the rest (mostly the shared wanderers such as cultists, brigands, spiders and the Madman), only the Apprentice value is published.

For those, the Veteran and Champion values are **estimated** as Apprentice +20 and Apprentice +45. This is the scaling the game uses: across the 59 monsters where the wiki lists all three levels, Veteran is always +20, and Champion is +45 (171 cases) or +40 (103 cases). So an estimate can be off by about 5 points at Champion, which doesn't change a party decision. These rows say so in `resist_values`.

### Other caveats

* "Shared" enemies are listed in all four main dungeons (Ruins, Weald, Warrens, Cove), as the wiki does. In practice some show up more in certain regions (e.g. Gargoyles mostly in the Ruins); see `notes`.
* Hero resistances at Resolve 6 are base + 60 (the wiki says each Resolve level adds +10 to stun, blight, bleed, move, debuff and trap). Disease and death's-door resist don't scale.
* The landing-chance maths ignores trinkets, camping buffs, quirks and resist-shred debuffs (e.g. Rain of Sorrows' −33% bleed resist), all of which push the numbers up in practice.
* The Runaway's Burn can't be resisted (per the wiki), so it isn't scored against resistances.
* Where the wiki contradicts itself, monster-page values win; every conflict is listed in `data/qa_discrepancies.txt`.

## How the hero ratings work

Each rating is computed per dungeon and difficulty, against that dungeon's own regular enemies. It adds three parts:

* **Status:** how far above 50% the hero's stun, blight and bleed skills land, weighted by how many such skills the hero has. Burn counts as a DoT that lands 75% of the time.
* **Bonus:** the share of enemies the hero gets a damage bonus against.
* **Defence:** how well the hero's own resistances, plus the usual Resolve, cover what the dungeon inflicts.

Within each dungeon and difficulty the scores are cut into quintiles, so **5** means top fifth of the roster for that dungeon. It is a rating relative to the other heroes, not an absolute measure of power, and it ignores party synergy, trinkets and camping skills.

## Rebuild

```bash
python3 scripts/fetch_wiki.py raw_wikitext   # optional: refresh the wiki snapshot
python3 scripts/build.py                      # -> monster / hero CSVs
python3 scripts/build_curios.py               # -> curio CSVs
python3 scripts/make_xlsx.py                  # -> data/DarkestDungeon1_data.xlsx (needs openpyxl)
python3 scripts/build_guide.py                # -> guide/data.json
```

## License

The code in `scripts/` is MIT licensed (see `LICENSE`). The game data in `data/` and `raw_wikitext/` is derived from the Darkest Dungeon Wiki, whose text is licensed CC BY-SA, so the data is shared under CC BY-SA. *Darkest Dungeon* is a trademark of Red Hook Studios; this is an unofficial fan project.
