import json
import os
import time

import requests

API_KEY = os.environ["API_SPORTS_KEY"]
BASE_URL = "https://v3.football.api-sports.io"
LEAGUE_ID = 203
SEASON = 2024
REQUEST_DELAY_SECONDS = 7
MAX_PAGE_FREE_PLAN = 3

headers = {
    "x-apisports-key": API_KEY
}

request_count = 0
daily_limit = None


def api_get(path, params):
    global request_count, daily_limit

    while True:
        response = requests.get(f"{BASE_URL}/{path}", headers=headers, params=params)

        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After")
            wait = int(retry_after) if retry_after and retry_after.isdigit() else 15
            print(f"  [429] dakikalık limit doldu, {wait}s bekleniyor...")
            time.sleep(wait)
            continue

        response.raise_for_status()
        request_count += 1

        remaining = response.headers.get("x-ratelimit-requests-remaining")
        limit = response.headers.get("x-ratelimit-requests-limit")
        if limit is not None:
            daily_limit = limit
            print(f"  [rate limit] {remaining}/{limit} istek kaldı bugün")

        data = response.json()

        errors = data.get("errors")
        if isinstance(errors, dict) and "rateLimit" in errors:
            print(f"  [rateLimit] dakikalık limit doldu (body içinde), 20s bekleniyor...")
            time.sleep(20)
            continue

        return data


def fetch_teams():
    data = api_get("teams", {"league": LEAGUE_ID, "season": SEASON})

    if data.get("errors"):
        print(f"API hatası (teams): {data['errors']}")
        return []

    teams = []
    for entry in data["response"]:
        team = entry["team"]
        teams.append({"id": team["id"], "name": team["name"]})

    return teams


def extract_player_data(entry, team_name):
    player = entry["player"]
    stats = entry["statistics"][0] if entry["statistics"] else {}

    team = stats.get("team", {})
    games = stats.get("games", {})
    goals = stats.get("goals", {})
    passes = stats.get("passes", {})
    dribbles = stats.get("dribbles", {})
    cards = stats.get("cards", {})

    return {
        "name": player.get("name"),
        "team": team.get("name") or team_name,
        "position": games.get("position"),
        "goals": goals.get("total"),
        "assists": goals.get("assists"),
        "pass_accuracy": passes.get("accuracy"),
        "dribbles_success": dribbles.get("success"),
        "dribbles_attempts": dribbles.get("attempts"),
        "minutes_played": games.get("minutes"),
        "yellow_cards": cards.get("yellow"),
        "red_cards": cards.get("red"),
    }


def fetch_players_for_team(team_id, team_name):
    players = []
    page = 1
    total_pages = 1

    while page <= total_pages and page <= MAX_PAGE_FREE_PLAN:
        data = api_get("players", {"team": team_id, "season": SEASON, "page": page})

        if data.get("errors"):
            print(f"  API uyarısı ({team_name}, page {page}): {data['errors']}")
            print("  Bu takım için toplama durduruluyor.")
            break

        for entry in data["response"]:
            players.append(extract_player_data(entry, team_name))

        paging = data.get("paging", {})
        total_pages = paging.get("total", 1)
        current_page = paging.get("current", page)

        print(f"  Page {current_page}/{total_pages} fetched, "
              f"{len(data['response'])} oyuncu")

        if total_pages > MAX_PAGE_FREE_PLAN and page == MAX_PAGE_FREE_PLAN:
            print(f"  (free plan sayfa limiti {MAX_PAGE_FREE_PLAN}, "
                  f"{total_pages - MAX_PAGE_FREE_PLAN} sayfa daha var ama çekilmiyor)")

        page += 1
        if page <= total_pages:
            time.sleep(REQUEST_DELAY_SECONDS)

    return players


def main():
    print("Süper Lig takımları çekiliyor...")
    teams = fetch_teams()
    time.sleep(REQUEST_DELAY_SECONDS)

    print(f"\n{len(teams)} takım bulundu:")
    for t in teams:
        print(f"  {t['id']} - {t['name']}")

    all_players = []

    for i, team in enumerate(teams, start=1):
        print(f"\n[{i}/{len(teams)}] {team['name']} (id={team['id']}) için oyuncular çekiliyor...")
        team_players = fetch_players_for_team(team["id"], team["name"])
        all_players.extend(team_players)

        if i < len(teams):
            time.sleep(REQUEST_DELAY_SECONDS)

    before_filter = len(all_players)
    all_players = [
        p for p in all_players
        if p.get("minutes_played") not in (None, 0)
    ]

    with open("all_players.json", "w", encoding="utf-8") as f:
        json.dump(all_players, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 50)
    print(f"Toplam takım sayısı: {len(teams)}")
    print(f"Filtre öncesi oyuncu sayısı: {before_filter}")
    print(f"Filtre sonrası (dakika>0) oyuncu sayısı: {len(all_players)}")
    print(f"Toplam API isteği: {request_count}")
    if daily_limit is not None:
        print(f"Günlük limit: {daily_limit} istek "
              f"(bu çalışmada kullanılan: {request_count})")
    print("all_players.json kaydedildi.")


if __name__ == "__main__":
    main()
