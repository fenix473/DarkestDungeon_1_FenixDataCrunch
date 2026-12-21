#!/usr/bin/env python3
"""Bundle the CSVs in data/ into one formatted Excel workbook (needs openpyxl)."""
import csv, os
from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SHEETS = [("Monsters", "monsters.csv"), ("Heroes", "heroes.csv"), ("Hero skills", "hero_skills.csv"),
          ("Hero x Dungeon fit", "hero_dungeon_fit.csv"), ("Dungeon resist summary", "dungeon_resist_summary.csv"),
          ("Curios", "curios.csv"), ("Curio outcomes", "curio_outcomes.csv"), ("Curio provisions", "dungeon_curio_provisions.csv")]
for _lv in ("apprentice", "veteran", "champion"):
    SHEETS += [(f"Enemies ({_lv.title()})", f"enemies_{_lv}.csv"), (f"Monster moves ({_lv.title()})", f"monster_moves_{_lv}.csv"),
               (f"Hero reach ({_lv.title()})", f"hero_reach_{_lv}.csv"), (f"Hero moves ({_lv.title()})", f"hero_moves_{_lv}.csv")]
HEAD = PatternFill("solid", fgColor="3B1F1F")
# low resist = green (good for you), high resist = red
RES_SCALE = dict(start_type="num", start_value=0, start_color="63BE7B", mid_type="num", mid_value=70, mid_color="FFEB84",
                 end_type="num", end_value=140, end_color="F8696B")
LAND_SCALE = dict(start_type="num", start_value=0, start_color="F8696B", mid_type="num", mid_value=50, mid_color="FFEB84",
                  end_type="num", end_value=100, end_color="63BE7B")

def as_value(v):
    try:
        f = float(v)
        return int(f) if f.is_integer() else f
    except ValueError:
        return v

wb = Workbook()
wb.remove(wb.active)
for title, fn in SHEETS:
    ws = wb.create_sheet(title)
    with open(os.path.join(DATA, fn)) as fh:
        rows = list(csv.reader(fh))
    for r in rows:
        ws.append([rows[0][i] if r is rows[0] else as_value(v) for i, v in enumerate(r)] if r is not rows[0] else r)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HEAD
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions
    n = ws.max_row
    for i, h in enumerate(rows[0], start=1):
        col = get_column_letter(i)
        long = h.startswith(("abilities", "effect", "self_effect", "notes", "source", "dmg_bonus", "resist_values", "flavour", "description", "curios")) or h.endswith("_reaction")
        ws.column_dimensions[col].width = 45 if long else max(9, min(24, len(h) + 2))
        rng = f"{col}2:{col}{n}"
        if "_res" in h and title != "Dungeon resist summary":
            ws.conditional_formatting.add(rng, ColorScaleRule(**RES_SCALE))
        if title == "Dungeon resist summary" and h in ("median", "mean"):
            ws.conditional_formatting.add(rng, ColorScaleRule(**RES_SCALE))
        if h == "no_item_bad_pct":
            ws.conditional_formatting.add(rng, ColorScaleRule(start_type="num", start_value=0, start_color="63BE7B",
                                                              end_type="num", end_value=100, end_color="F8696B"))
        if h.startswith(("danger_pos", "targets_your_pos", "threat_", "overall_danger")):  # 0-5, red = dangerous
            ws.conditional_formatting.add(rng, ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF",
                                                              end_type="num", end_value=5, end_color="F8696B"))
        if h.startswith(("hit_pos", "strength_", "overall_offense")):  # 0-5, green = strong
            ws.conditional_formatting.add(rng, ColorScaleRule(start_type="num", start_value=0, start_color="FFFFFF",
                                                              end_type="num", end_value=5, end_color="63BE7B"))
        if h.startswith(("avg_",)) and h.endswith("land_pct"):
            ws.conditional_formatting.add(rng, ColorScaleRule(**LAND_SCALE))
    ws.row_dimensions[1].height = 45
out = os.path.join(DATA, "DarkestDungeon1_data.xlsx")
wb.save(out)
print("wrote", out)
