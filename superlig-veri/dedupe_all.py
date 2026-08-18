import json
from collections import defaultdict

STAT_FIELDS = [
    "position", "goals", "assists", "pass_accuracy",
    "dribbles_success", "dribbles_attempts", "minutes_played",
    "yellow_cards", "red_cards",
]


def stat_key(p):
    return tuple(p.get(f) for f in STAT_FIELDS)


def dedupe_players():
    data = json.load(open("all_players.json", encoding="utf-8"))

    groups = defaultdict(list)
    for p in data:
        groups[p["name"]].append(p)

    kept = []
    kept_team_for_name_stats = {}  # (name, stat_key) -> team kept
    dup_report = []

    for name, entries in groups.items():
        if len(entries) == 1:
            kept.append(entries[0])
            continue

        by_stats = defaultdict(list)
        for e in entries:
            by_stats[stat_key(e)].append(e)

        for skey, dupe_entries in by_stats.items():
            keep_entry = dupe_entries[0]
            kept.append(keep_entry)
            kept_team_for_name_stats[(name, skey)] = keep_entry["team"]
            if len(dupe_entries) > 1:
                dropped_teams = [e["team"] for e in dupe_entries[1:]]
                dup_report.append(
                    f"{name}: tutulan takım={keep_entry['team']}, "
                    f"çıkarılan takım(lar)={dropped_teams}"
                )

    with open("all_players_deduped.json", "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, indent=2)

    print(f"all_players.json: {len(data)} kayıt")
    print(f"all_players_deduped.json: {len(kept)} kayıt "
          f"({len(data) - len(kept)} mükerrer kayıt çıkarıldı)")
    print(f"\nMükerrer oyuncu grupları ({len(dup_report)} grup):")
    for line in dup_report:
        print("  " + line)

    return kept_team_for_name_stats


def dedupe_position_finetune(kept_team_for_name_stats):
    """input format: 'Name (Team) - Mevcut pozisyon: X - N dakika, ...'"""
    path_in = "position_finetune_data.jsonl"
    path_out = "position_finetune_data_clean.jsonl"

    with open("all_players.json", encoding="utf-8") as f:
        players = json.load(f)
    lookup = {}
    for p in players:
        lookup[(p["name"], p["team"])] = stat_key(p)

    total = 0
    kept_n = 0
    with open(path_in, encoding="utf-8") as f, open(path_out, "w", encoding="utf-8") as out:
        for line in f:
            line = line.strip()
            if not line:
                continue
            total += 1
            obj = json.loads(line)
            inp = obj["input"]
            name = inp.split(" (")[0]
            team = inp.split(" (", 1)[1].split(")")[0]

            skey = lookup.get((name, team))
            if skey is None:
                out.write(line + "\n")
                kept_n += 1
                continue

            kept_team = kept_team_for_name_stats.get((name, skey))
            if kept_team is not None and kept_team != team:
                continue  # this is the dropped duplicate

            out.write(line + "\n")
            kept_n += 1

    print(f"\n{path_in}: {total} satır -> {path_out}: {kept_n} satır "
          f"({total - kept_n} mükerrer satır çıkarıldı)")
    return path_out


def dedupe_fit_analysis():
    """input format: 'Name - position - N dk, ...' (no team) -> dedupe by
    exact identical input text, keep first occurrence only."""
    path_in = "fit_analysis_all.jsonl"
    path_out = "fit_analysis_all_clean.jsonl"

    seen_inputs = set()
    total = 0
    kept_n = 0
    with open(path_in, encoding="utf-8") as f, open(path_out, "w", encoding="utf-8") as out:
        for line in f:
            line = line.strip()
            if not line:
                continue
            total += 1
            obj = json.loads(line)
            inp = obj["input"]
            if inp in seen_inputs:
                continue
            seen_inputs.add(inp)
            out.write(line + "\n")
            kept_n += 1

    print(f"{path_in}: {total} satır -> {path_out}: {kept_n} satır "
          f"({total - kept_n} mükerrer satır çıkarıldı)")
    return path_out


def rebuild_balanced(position_path, fit_path):
    out_path = "balanced_finetune_data_clean.jsonl"
    total = 0
    with open(out_path, "w", encoding="utf-8") as out:
        for src in [position_path, fit_path]:
            with open(src, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    json.loads(line)
                    out.write(line + "\n")
                    total += 1
    print(f"\nbalanced_finetune_data_clean.jsonl: {total} satır")

    # validate
    n = 0
    with open(out_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            json.loads(line)
            n += 1
    print(f"Doğrulama: {n} satırın hepsi geçerli JSON")


if __name__ == "__main__":
    kept_team_for_name_stats = dedupe_players()
    pos_path = dedupe_position_finetune(kept_team_for_name_stats)
    fit_path = dedupe_fit_analysis()
    rebuild_balanced(pos_path, fit_path)

    print("\n=== ÖNCE/SONRA ÖZET ===")
    import subprocess
    for f in ["all_players.json"]:
        pass
