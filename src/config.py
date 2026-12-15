# Fetcher settings

# URLS
JUST_JOIN_URL = "https://justjoin.it/job-offers/remote?"
DJINNI_URL = "https://djinni.co/jobs/rss/?employment=remote"
DJINNI_INTERVAL_HOURS = 1
NO_FLUFF_URL = "https://nofluffjobs.com/pl/praca-zdalna/"
PRACUJ_URL = "https://www.pracuj.pl/praca/praca%20zdalna;wm,home-office"
DOU_URL = "https://jobs.dou.ua/vacancies/?remote&"
BULLDOG_URL = "https://bulldogjob.com/companies/jobs/s/city,Remote/"
ROBOTA_UA_URL = "https://robota.ua/zapros/ukraine/params;scheduleIds=3"


# Jooble API settings

JOOBLE_KEYWORDS = ""
JOOBLE_LOCATION = "remote"

# radius = search distance in km from 'location'
# 0 = exact location only, larger values = wider area
JOOBLE_RADIUS = 1000

JOOBLE_MIN_SALARY = 0

# "1" = strict (exact match), "2" = default, "3" = fuzzy
JOOBLE_SEARCH_MODE = 1

# limits jobs to those posted in the last N days.
# example: JOOBLE_DATE=7 → jobs from the last week only.
# empty = no limit
JOOBLE_DATE = None


# Headless mode

# use True or False
JUST_JOIN_HEADLESS = True
NO_FLUFF_HEADLESS = True
PRACUJ_HEADLESS = True
DOU_HEADLESS = True
BULLDOG_HEADLESS = True
ROBOTA_UA_HEADLESS = False


# Fetching limitations

JUST_JOIN_MAX_JOBS = 1000
DJINNI_MAX_JOBS = 1000
NO_FLUFF_MAX_JOBS = 500
PRACUJ_MAX_JOBS = 500
DOU_MAX_JOBS = 1000
BULLDOG_MAX_JOBS = 1000
ROBOTA_UA_MAX_JOBS = 500
JOOBLE_MAX_JOBS = 1000


# Filtration settings

# set a job threshold to not show vacancies under this score
SCORE_THRESHOLD = 0


# Archiving settings

# Number of days after which a job should be archived if not seen
JOB_ARCHIVE_DAYS = 7

# Number of days after which an archived job can be deleted
ARCHIVE_LIFETIME_DAYS = 30
