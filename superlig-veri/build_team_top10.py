import json
import re
from collections import defaultdict

STAT_FIELDS = [
    "position", "goals", "assists", "pass_accuracy",
    "dribbles_success", "dribbles_attempts", "minutes_played",
    "yellow_cards", "red_cards",
]


def stat_key(p):
    return tuple(p.get(f) for f in STAT_FIELDS)


players = json.load(open("all_players_deduped.json", encoding="utf-8"))
by_stat_key = {}
for p in players:
    by_stat_key[(p["name"], stat_key(p))] = p

score_re = re.compile(r"Uygunluk skoru:\s*(\d+)\s*/\s*10")

fit_by_name = defaultdict(list)
with open("fit_analysis_all_clean.jsonl", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        inp = obj["input"]
        name = inp.split(" - ")[0]
        m = score_re.search(obj["output"])
        score = int(m.group(1)) if m else None
        fit_by_name[name].append({
            "input": inp,
            "output": obj["output"],
            "score": score,
        })

teams = defaultdict(list)
for p in players:
    if p.get("position") == "Goalkeeper":
        continue

    candidates = fit_by_name.get(p["name"], [])
    match = None
    for c in candidates:
        # match by checking the input line was built from this exact player's stats
        if c["input"].startswith(p["name"]):
            match = c
            break

    score = match["score"] if match else None
    reason = match["output"] if match else "Uygunluk analizi mevcut değil."

    teams[p["team"]].append({
        "name": p["name"],
        "position": p["position"],
        "goals": p.get("goals"),
        "assists": p.get("assists"),
        "minutes_played": p.get("minutes_played"),
        "pass_accuracy": p.get("pass_accuracy"),
        "dribbles_success": p.get("dribbles_success"),
        "dribbles_attempts": p.get("dribbles_attempts"),
        "yellow_cards": p.get("yellow_cards"),
        "red_cards": p.get("red_cards"),
        "fit_score": score,
        "fit_reason": reason,
    })

GALATASARAY_STYLE = (
    "Ana sistem 4-2-3-1 (rakibe göre 3-5-2 veya 4-3-3'e geçiş, kritik "
    "maçlarda 3-4-1-2). Savunmada iki blok halinde kompakt ve disiplinli, "
    "iç saha/büyük maçlarda yüksek pres. Hücumda kanat oyuncularının içe "
    "kat etmesi (inverted winger) ve çift forvet kullanımı; orta sahada "
    "bir oyun kurucu + iki defansif orta saha dengesi. Bilinen zayıf "
    "nokta: ön alan baskısının maç boyunca dengeli uygulanamaması, "
    "savunma koordinasyon sorunları."
)

NO_STYLE_NOTE = (
    "Bu takım için oyun stili verisi toplanmadı — elimizde yalnızca "
    "Galatasaray'ın stil profili (galatasaray_profil.md) var. Aşağıdaki "
    "oyuncu listesi ve uygunluk skorları, oyuncuların Galatasaray'ın "
    "kriterlerine göre değerlendirilmesinden geliyor, bu takımın kendi "
    "stiline göre değil."
)

output = {}
for team, plist in teams.items():
    plist_sorted = sorted(
        plist, key=lambda p: (p["fit_score"] is None, -(p["fit_score"] or 0))
    )
    top10 = plist_sorted[:10]

    output[team] = {
        "style": GALATASARAY_STYLE if team == "Galatasaray" else None,
        "style_note": None if team == "Galatasaray" else NO_STYLE_NOTE,
        "player_count": len(plist),
        "top10": top10,
    }

with open("team_top10.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"{len(output)} takım için team_top10.json yazıldı.")
for t, d in sorted(output.items()):
    scored = sum(1 for p in d["top10"] if p["fit_score"] is not None)
    print(f"  {t}: {d['player_count']} oyuncu, top10 içinde {scored} skorlu")
