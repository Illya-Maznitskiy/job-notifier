# Job Notifier


## Description
Fetches the latest jobs from top platforms and sends them directly to your Telegram


## Technologies Used
- Python
- FastAPI
- Playwright
- Aiogram
- Smtplib
- Logging


## Features
- Fetches jobs from multiple platforms
- Sends filtered job listings via Telegram
- Emails top 10 jobs using SMTP


## Setup
Requires Python 3.13. To install the project locally on your computer, execute the following commands in a terminal:
```bash
git clone https://github.com/Illya-Maznitskiy/job-notifier.git
cd job-notifier
python -m venv venv
venv\Scripts\activate (on Windows)
source venv/bin/activate (on macOS)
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


# .env file
Create `.env` file in root by the [.env.sample](.env.sample).


# Database
You can use your hosted PostgreSQL database or create one locally.

Local database script (Make sure PostgreSQL is installed):
```bash
psql -U postgres
CREATE DATABASE job_notifier;
```


# Database migrations
After setting your db use this to set all models:
```bash
alembic upgrade head
```


## Tests
You can run flake8 linter using the following commands:
```bash
flake8
```


## Run the project
```bash
python -m main
```


## Run with Docker
Make sure Docker Desktop is running, this command builds the image and runs the job scraper in a container.
```bash
docker build -t job-notifier .
docker run --rm --env-file .env -p 8000:8000 job-notifier
```


## Screenshots
### Data
![Data](screenshots/data.png)

### Telegram Bot
![Telegram Bot](screenshots/telegram_bot.png)

### Logging
![Logging](screenshots/logging.png)

### DB Schema
![DB Schema](screenshots/db_schema.png)
