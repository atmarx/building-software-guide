#!/bin/bash
set -euo pipefail

cd /opt/projects/building-software-guide
mkdir -p caddy

mv _staged/docker-compose.production.yml ./docker-compose.production.yml
mv _staged/building-software-guide.caddy ./caddy/building-software-guide.caddy

docker compose -f docker-compose.production.yml pull
docker compose -f docker-compose.production.yml up -d --remove-orphans

cp caddy/building-software-guide.caddy /opt/caddy-stack/sites/
docker exec caddy caddy reload --config /etc/caddy/Caddyfile

docker image prune -f
echo "Production deployment complete"
