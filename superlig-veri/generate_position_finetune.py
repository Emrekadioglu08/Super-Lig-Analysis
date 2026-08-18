import json
import random

random.seed(42)

players_by_key = {}
with open("all_players.json", encoding="utf-8") as f:
    for p in json.load(f):
        players_by_key[(p["name"], p["team"])] = p

analysis = json.load(open("position_analysis.json", encoding="utf-8"))

INSTRUCTION_VARIANTS = [
    "Bu oyuncu hangi pozisyonda en iyi performans gösterir?",
    "Bu oyuncunun en uygun pozisyonunu analiz et.",
    "Verilere göre bu oyuncu hangi pozisyonda oynamalı?",
    "Bu oyuncu için pozisyon uyumluluk analizi yap.",
]


def fmt_pass(pa):
    return f"%{pa} pas isabeti" if pa is not None else "pas isabeti verisi yok"


def build_input(stat, analysis_row):
    dk = stat.get("minutes_played")
    gol = stat.get("goals") or 0
    asist = stat.get("assists") or 0
    ds = stat.get("dribbles_success") or 0
    da = stat.get("dribbles_attempts") or 0
    sari = stat.get("yellow_cards") or 0
    kirmizi = stat.get("red_cards") or 0
    pas = fmt_pass(stat.get("pass_accuracy"))

    return (
        f"{analysis_row['oyuncu']} ({analysis_row['takim']}) - "
        f"Mevcut pozisyon: {analysis_row['mevcut_pozisyon']} - "
        f"{dk} dakika, {gol} gol, {asist} asist, "
        f"dribbling {ds}/{da}, {pas}, "
        f"{sari} sarı kart, {kirmizi} kırmızı kart"
    )


def build_output(row):
    skorlar = row["skorlar"]
    oneri = row["onerilen_pozisyon"]
    mevcut = row["mevcut_pozisyon"]
    uyumsuz = row["pozisyon_uyumsuzlugu"]
    not_ = row["not"]

    sorted_scores = sorted(skorlar.items(), key=lambda kv: kv[1], reverse=True)
    skor_ozeti = ", ".join(f"{k}: {v}/10" for k, v in sorted_scores)

    parts = []
    parts.append(f"Pozisyon profili skorları — {skor_ozeti}.")

    if uyumsuz:
        parts.append(
            f"En yüksek skor {oneri} profilinde çıkıyor, oysa oyuncu şu an "
            f"{mevcut} olarak listeleniyor — bu net bir pozisyon uyumsuzluğu. "
            f"Önerilen pozisyon: {oneri}."
        )
    else:
        parts.append(
            f"En yüksek skor {oneri} profilinde ve bu mevcut pozisyonu "
            f"({mevcut}) ile büyük ölçüde örtüşüyor. Önerilen pozisyon: {oneri}."
        )

    parts.append(not_)

    return " ".join(parts)


out_path = "position_finetune_data.jsonl"
count = 0
with open(out_path, "w", encoding="utf-8") as out:
    for row in analysis:
        key = (row["oyuncu"], row["takim"])
        stat = players_by_key.get(key)
        if stat is None:
            continue

        instruction = INSTRUCTION_VARIANTS[count % len(INSTRUCTION_VARIANTS)]
        example = {
            "instruction": instruction,
            "input": build_input(stat, row),
            "output": build_output(row),
        }
        out.write(json.dumps(example, ensure_ascii=False) + "\n")
        count += 1

print(f"{count} position finetune örneği yazıldı -> {out_path}")

# --- combine ---
combined_path = "combined_finetune_data.jsonl"
total = 0
with open(combined_path, "w", encoding="utf-8") as out:
    for src in ["finetune_data_expanded.jsonl", out_path]:
        with open(src, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                json.loads(line)  # validate
                out.write(line + "\n")
                total += 1

print(f"{total} toplam örnek -> {combined_path}")

# --- validate both files line-by-line ---
for path in [out_path, combined_path]:
    n = 0
    with open(path, encoding="utf-8") as f:
        for i, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                json.loads(line)
            except json.JSONDecodeError as e:
                print(f"HATA: {path} satır {i} geçersiz JSON: {e}")
                raise
            n += 1
    print(f"{path}: {n} satır, hepsi geçerli JSON")
