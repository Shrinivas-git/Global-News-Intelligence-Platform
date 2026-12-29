# Orbivect

Live world news on an interactive map. Click a country to read its headlines and
facts, compare countries, and browse rankings.

## Features

- **News map:** world map and an India map by state, coloured by how much news there is
- **Headlines:** search, topic, time and source filters; repeated stories grouped;
  state-run publishers marked
- **Country profile:** facts, leaders, recent events, ranks and an AI summary
- **Rankings:** economy, population, defence, health and education, sports and more
- **Compare:** two countries side by side
- **Extras:** share buttons, saved stories, followed countries, keyword alerts,
  big-story alerts, disaster layer, dark and light mode
- **Map tools:** colour the map by a ranking; replay the last week
- **Explore:** big stories as timelines, daily quiz, coming elections, today in
  history, live TV from official YouTube channels
- **Phone:** install as an app, notifications while the page is open, listen to
  headlines, ten-year charts for each country
- **Email:** free daily news by topic and place

## Built with

| Part | Technology |
|------|------------|
| Website | React 19, TypeScript, Vite, Leaflet |
| Backend | FastAPI (Python), feedparser, pytest, run with Docker |
| Storage | SQLite (news history and subscribers) and JSON files (facts and rankings) |
| AI | Groq, when `GROQ_API_KEY` is set, for topic sorting and summaries |

## Run it

Copy `.env.example` to `.env` to add news API keys and email (`SMTP_`) settings.
Both are optional.

```bash
docker compose up -d --build     # backend on http://127.0.0.1:8000
cd frontend
npm install
npm run dev                      # website on http://localhost:5173
```

## Test

```bash
docker compose exec -T backend python -m pytest -q
cd frontend && npm run build
```

## Data and credits

- News: public RSS feeds and news APIs. Headlines belong to their publishers.
- Figures: World Bank (CC BY 4.0), UNDP Human Development Report (CC BY 3.0 IGO)
- Facts, sports, defence, cities and colleges: Wikidata and Wikipedia (CC BY-SA)
- Maps: Natural Earth; India state boundaries from DataMeet India (CC BY 4.0)
- Disasters: USGS and NASA EONET

## Before going live

- Replace news APIs whose free plans do not allow business use
- Confirm permission to show the NIRF and ICC rankings
- Serve `index.html` for `/rankings`, `/compare` and `/explore`

## Owner

**Shrinivas Sondur**
