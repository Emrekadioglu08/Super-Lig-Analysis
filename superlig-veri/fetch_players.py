import json
import os
import time

import requests

API_KEY = os.environ["API_SPORTS_KEY"]
BASE_URL = "https://v3.football.api-sports.io/players"
LEAGUE_ID = 203
SEASON = 2024
REQUEST_DELAY_SECONDS = 1

headers = {
    "x-apisports-key": API_KEY
}


def extract_player_data(entry):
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
        "team": team.get("name"),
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


def fetch_all_players():
    players = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        response = requests.get(
            BASE_URL,
            headers=headers,
            params={"league": LEAGUE_ID, "season": SEASON, "page": page}
        )
        response.raise_for_status()
        data = response.json()

        if data.get("errors"):
            print(f"API uyarısı (page {page}): {data['errors']}")
            print("Toplama burada durduruluyor, mevcut sonuçlar kaydediliyor.")
            break

        for entry in data["response"]:
            players.append(extract_player_data(entry))

        paging = data.get("paging", {})
        total_pages = paging.get("total", 1)
        current_page = paging.get("current", page)

        print(f"Page {current_page}/{total_pages} fetched, "
              f"{len(data['response'])} players")

        page += 1
        if page <= total_pages:
            time.sleep(REQUEST_DELAY_SECONDS)

    return players


def main():
    players = fetch_all_players()

    with open("players_data.json", "w", encoding="utf-8") as f:
        json.dump(players, f, ensure_ascii=False, indent=2)

    print(f"\nToplam {len(players)} oyuncu çekildi.")
    print("İlk 3 oyuncu:")
    for p in players[:3]:
        print(json.dumps(p, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
