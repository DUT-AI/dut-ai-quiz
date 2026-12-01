#!/bin/sh
set -eu

docker compose --file docker-compose.coolify.production.yml --profile production-workers --parallel 2 build
