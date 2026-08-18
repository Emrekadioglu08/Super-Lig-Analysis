import json
from collections import defaultdict

STAT_FIELDS = [
    "position", "goals", "assists", "pass_accuracy",
    "dribbles_success", "dribbles_attempts", "minutes_played",
    "yellow_cards", "red_cards",
]


def stat_key(p):
    return tuple(p.get(f) for f in STAT_FIELDS)


def main():
    data = json.load(open("all_players.json", encoding="utf-8"))

    groups = defaultdict(list)
    for p in data:
        groups[p["name"]].append(p)

    kept = []
    removed_pairs = set()  # (name, team) that got dropped
    kept_pairs = set()
    dup_report = []

    for name, entries in groups.items():
        if len(entries) == 1:
            kept.append(entries[0])
            kept_pairs.add((name, entries[0]["team"]))
            continue

        by_stats = defaultdict(list)
        for e in entries:
            by_stats[stat_key(e)].append(e)

        if len(by_stats) == len(entries):
            # all distinct stats -> different players sharing a short name, keep all
            for e in entries:
                kept.append(e)
                kept_pairs.add((name, e["team"]))
            continue

        # some (or all) share identical stats -> true duplicate records
        for stats, dupe_entries in by_stats.items():
            keep_entry = dupe_entries[0]
            kept.append(keep_entry)
            kept_pairs.add((name, keep_entry["team"]))
            if len(dupe_entries) > 1:
                dropped_teams = [e["team"] for e in dupe_entries[1:]]
                for e in dupe_entries[1:]:
                    removed_pairs.add((name, e["team"]))
                dup_report.append(
                    f"{name}: tutulan={keep_entry['team']}, "
                    f"çıkarılan={dropped_teams}"
                )

    with open("all_players_deduped.json", "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, indent=2)

    print(f"all_players.json: {len(data)} kayıt")
    print(f"all_players_deduped.json: {len(kept)} kayıt "
          f"({len(data) - len(kept)} mükerrer çıkarıldı)")
    print(f"\nMükerrer gruplar ({len(dup_report)}):")
    for line in dup_report:
        print("  " + line)

    return removed_pairs


def name_team_from_input(input_str):
    # input format starts with "<Name> (<Team>) - ..." (position_finetune)
    # or "<Name> - <position> - ..." (fit_analysis, no team in text)
    if input_str.startswith("") and " (" in input_str.split(" - ")[0]:
        pass
    return None


def clean_jsonl(path, out_path, removed_pairs, team_in_input):
    """team_in_input: True if input string is 'Name (Team) - ...',
    False if input string is 'Name - position - ...' (no team, use
    the order of all_players.json/position_analysis.json to reconstruct)."""
    kept_lines = 0
    dropped_lines = 0
    with open(path, encoding="utf-8") as f, open(out_path, "w", encoding="utf-8") as out:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            inp = obj["input"]

            if team_in_input:
                name = inp.split(" (")[0]
                team = inp.split(" (")[1].split(")")[0]
            else:
                # fit_analysis_all.jsonl has no team; match on name only
                # combined with position/stats isn't reliable, so we
                # instead rely on a name-only removal pass done by caller
                name = None
                team = None

            if team_in_input and (name, team) in removed_pairs:
                dropped_lines += 1
                continue

            out.write(line + "\n")
            kept_lines += 1

    return kept_lines, dropped_lines


if __name__ == "__main__":
    main()
