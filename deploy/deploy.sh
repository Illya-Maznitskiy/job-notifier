#!/usr/bin/env bash
set -e                                   # stop on any error
cd ~/projects/job-notifier
git pull
docker build -t job-notifier .
docker rm -f job-notifier 2>/dev/null || true   # remove old bot
docker run -d --name job-notifier --restart unless-stopped \
  --init \
  --memory=1g --cpus=1 \
  --log-opt max-size=10m --log-opt max-file=3 \
  --env-file .env -p 127.0.0.1:8000:8000 job-notifier   # localhost only
docker image prune -f --filter "label=app=job-notifier"   # delete old images
sleep 5                                  # let the bot start
docker logs --tail 20 job-notifier       # show if it started OK
