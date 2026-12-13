#!/usr/bin/env bash
set -e                                   # stop on any error
cd ~/projects/job-notifier
git pull
docker build -t job-notifier .
docker rm -f job-notifier 2>/dev/null || true   # remove old bot
docker run -d --name job-notifier --restart unless-stopped \
  --env-file .env -p 8000:8000 job-notifier     # start new bot
docker image prune -f --filter "label=app=job-notifier"   # delete old images
sleep 5                                  # let the bot start
docker logs --tail 20 job-notifier       # show if it started OK
