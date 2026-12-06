#!/usr/bin/env bash
set -euo pipefail

cd -- "$1"
image="$2"
if [[ ! "$image" =~ ^ghcr\.io/[a-z0-9_-]+/sport_bot@sha256:[a-f0-9]{64}$ ]]; then
    echo "Expected an immutable sport_bot image reference." >&2
    exit 1
fi

exec 9>.deploy.lock
flock 9
export SPORT_BOT_IMAGE="$image"
previous="$(docker compose ps --all --quiet bot)"
if [[ -n "$previous" ]]; then
    previous="$(docker inspect --format '{{.Config.Image}}' "$previous")"
fi

docker compose pull bot
if docker compose up -d --wait --wait-timeout 90 bot; then
    id="$(docker compose ps --quiet bot)"
    sleep 10
    if [[ "$(docker inspect --format '{{.State.Health.Status}} {{.RestartCount}}' "$id")" == "healthy 0" ]]; then
        echo "Deployed $image"
        exit 0
    fi
fi

echo "Deployment failed for $image. Restoring the previous service state." >&2
if [[ -n "$previous" && "$previous" != "$image" ]]; then
    SPORT_BOT_IMAGE="$previous" docker compose up -d --pull never --wait --wait-timeout 90 bot
elif [[ -z "$previous" ]]; then
    docker compose stop bot
fi
exit 1
