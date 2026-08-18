# -*- coding: utf-8 -*-
import json
import importlib.util
import sys

sys.path.insert(0, "/Users/emrekadioglu/Desktop/superlig-veri")

ALL = {}
for modname in ["fit_batch1", "fit_batch2", "fit_batch3", "fit_batch4",
                 "fit_batch5", "fit_batch6", "fit_batch7", "fit_batch8"]:
    spec = importlib.util.spec_from_file_location(
        modname, f"/Users/emrekadioglu/Desktop/superlig-veri/{modname}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ALL.update(mod.OUTPUTS)

with open("/Users/emrekadioglu/Desktop/superlig-veri/all_players.json", encoding="utf-8") as f:
    data = json.load(f)

outfield = [p for p in data if p["position"] != "Goalkeeper"]
print("outfield count:", len(outfield))
print("OUTPUTS count:", len(ALL))

missing = [i for i in range(len(outfield)) if i not in ALL]
print("missing indices:", missing)


def fmt_pass(pa):
    return f"%{pa} pas isabeti" if pa is not None else "pas isabeti verisi yok"


def fmt_dribble(ds, da):
    if da is None or da == 0:
        if ds is None or ds == 0:
            return "dribbling denemesi yok"
        return f"{ds} başarılı dribbling"
    pct = round((ds or 0) / da * 100)
    return f"{ds or 0}/{da} dribbling (%{pct})"


def build_input(p):
    dk = p.get("minutes_played")
    gol = p.get("goals") or 0
    asist = p.get("assists") or 0
    pas = fmt_pass(p.get("pass_accuracy"))
    drib = fmt_dribble(p.get("dribbles_success"), p.get("dribbles_attempts"))
    sari = p.get("yellow_cards") or 0
    kirmizi = p.get("red_cards") or 0

    line = (f"{p['name']} - {p['position']} - {dk} dk, {gol} gol, {asist} asist, "
            f"{pas}, {drib}, {sari} sarı kart")
    if kirmizi:
        line += f", {kirmizi} kırmızı kart"
    return line


out_path = "/Users/emrekadioglu/Desktop/superlig-veri/fit_analysis_all.jsonl"
count = 0
with open(out_path, "w", encoding="utf-8") as out:
    for i, p in enumerate(outfield):
        name_check, team_check, output_text = ALL[i]
        if team_check != p["team"]:
            raise AssertionError(f"team mismatch at {i}: {team_check} vs {p['team']}")
        example = {
            "instruction": "Bu oyuncu Galatasaray'ın oyun stiline uygun mu?",
            "input": build_input(p),
            "output": output_text,
        }
        out.write(json.dumps(example, ensure_ascii=False) + "\n")
        count += 1

print(f"{count} fit-analysis örneği yazıldı -> {out_path}")

# --- combine with position_finetune_data.jsonl ---
combined_path = "/Users/emrekadioglu/Desktop/superlig-veri/balanced_finetune_data.jsonl"
total = 0
with open(combined_path, "w", encoding="utf-8") as out:
    for src in ["/Users/emrekadioglu/Desktop/superlig-veri/position_finetune_data.jsonl",
                out_path]:
        with open(src, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                json.loads(line)
                out.write(line + "\n")
                total += 1

print(f"{total} toplam örnek -> {combined_path}")

# --- validate ---
for path in ["/Users/emrekadioglu/Desktop/superlig-veri/position_finetune_data.jsonl",
             out_path, combined_path]:
    n = 0
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                json.loads(line)
            except json.JSONDecodeError as e:
                print(f"HATA: {path} satır {i}: {e}")
                raise
            n += 1
    print(f"{path}: {n} satır, hepsi geçerli JSON")
