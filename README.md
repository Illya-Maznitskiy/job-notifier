# Job Notifier

[![Uptime](https://img.shields.io/uptimerobot/status/m805073265-929af88bcfa99492f67104a0)](https://stats.uptimerobot.com/cNFiyhIhjt/805073265)
[![Uptime 30d](https://img.shields.io/uptimerobot/ratio/30/m805073265-929af88bcfa99492f67104a0)](https://stats.uptimerobot.com/cNFiyhIhjt/805073265)

## Description
Fetches the latest jobs from top platforms and sends them directly to your Telegram

👉 Try the bot: [@Quick_Jobs_Bot](https://t.me/Quick_Jobs_Bot)

<img src="screenshots/telegram_bot.png" alt="Telegram Bot" width="600">


## Technologies Used
- Python
- FastAPI
- Playwright
- Aiogram
- PostgreSQL
- SQLAlchemy
- Alembic
- Docker


## Features
- Fetches jobs from multiple platforms
- Sends filtered job listings via Telegram
- Scores jobs by your weighted keywords


## Architecture
```mermaid
flowchart LR
    subgraph Sources
        DJ[Djinni RSS]
        WEB[DOU, JustJoin, NoFluff,<br/>Pracuj, Bulldog]
        JO[Jooble API]
    end

    subgraph Server["Home server · Docker"]
        APP["FastAPI app<br/>(one asyncio loop)"]
        FETCH[Fetch loops]
        BOT[Aiogram bot]
        SCH[Daily notifications<br/>10:00 UTC]
    end

    DB[(PostgreSQL<br/>Neon)]
    TG([Telegram users])
    S3[(AWS S3<br/>backups)]
    UR[UptimeRobot]
    GH[GitHub Actions]

    DJ -- hourly --> FETCH
    WEB -- every 12 h --> FETCH
    JO -- every 12 h --> FETCH
    FETCH --> DB
    FETCH --- APP
    DB <--> BOT
    DB --> SCH
    APP --- BOT
    APP --- SCH
    BOT <--> TG
    SCH --> TG
    UR -- /healthz via Cloudflare Tunnel --> APP
    DB -- daily pg_dump --> GH
    GH --> S3
```

- **One process:** FastAPI starts the bot, fetch loops and scheduler as asyncio tasks.
- **Scoring:** jobs are ranked by each user's weighted keywords.
- **Monitoring:** `/healthz` returns 503 if the bot or DB is down.
- **Backups:** GitHub Actions dumps the DB daily to S3.


## Setup
Requires Python 3.13.
```bash
git clone https://github.com/Illya-Maznitskiy/job-notifier.git
cd job-notifier
python -m venv venv
venv\Scripts\activate (on Windows)
source venv/bin/activate (on macOS/Linux)
pip install -r requirements.txt
```

Or with [uv](https://docs.astral.sh/uv/getting-started/installation/):
```bash
uv venv --python 3.13
source .venv/bin/activate   # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
```

Then install the browser for scrapers:
```bash
playwright install chromium
```


## .env file
Create `.env` file in root by the [.env.sample](.env.sample).


## Database
You can use your hosted PostgreSQL database or create one locally.

Local database script (Make sure PostgreSQL is installed):
```bash
psql -U postgres
CREATE DATABASE job_notifier;
```


## Database migrations
After setting your db use this to set all models:
```bash
alembic upgrade head
```


## Tests
Run the linter and tests:
```bash
flake8
pytest
```


## Run the project
```bash
python -m main
```


## Run with Docker
Make sure Docker is running:
```bash
docker build -t job-notifier .
docker run --rm --env-file .env -p 8000:8000 job-notifier
```


## DB Schema
![DB Schema](screenshots/db_schema.png)
