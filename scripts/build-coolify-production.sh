#!/bin/sh
set -eu

for service in production-api production-web production-lesson-index production-homework production-pdf production-hackathon; do
    docker compose --file docker-compose.coolify.production.yml --profile production-workers build "$service"
done
