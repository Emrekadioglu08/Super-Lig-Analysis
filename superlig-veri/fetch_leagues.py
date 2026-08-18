import os
import requests

API_KEY = os.environ["API_SPORTS_KEY"]

headers = {
    "x-apisports-key": API_KEY
}

# Türkiye'deki tüm ligleri ara, Süper Lig'i bulalım
response = requests.get(
    "https://v3.football.api-sports.io/leagues",
    headers=headers,
    params={"country": "Turkey"}
)

data = response.json()

for league in data["response"]:
    print(league["league"]["id"], "-", league["league"]["name"])
