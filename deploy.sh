#!/bin/sh
# Deploys app.tar.gz, checks /health and rolls back if the check fails.
set -e
DIR="$HOME/xmas-app"; PORT="${PORT:-8000}"
mkdir -p "$DIR"
rm -rf "$DIR/new"; mkdir "$DIR/new"; tar -xzf app.tar.gz -C "$DIR/new"

stop() {
  if [ -f "$DIR/pid" ]; then kill "$(cat "$DIR/pid")" 2>/dev/null || true; rm "$DIR/pid"; sleep 1; fi
}
start() {
  PORT="$PORT" setsid nohup python3 "$DIR/current/app.py" > "$DIR/app.log" 2>&1 < /dev/null &
  echo $! > "$DIR/pid"; sleep 2
  kill -0 "$(cat "$DIR/pid")" 2>/dev/null && curl -fs "http://127.0.0.1:$PORT/health" > /dev/null
}

stop
rm -rf "$DIR/previous"; [ -d "$DIR/current" ] && mv "$DIR/current" "$DIR/previous"
mv "$DIR/new" "$DIR/current"
if start; then echo "Deployed on port $PORT"; exit 0; fi
echo "Health check failed"; cat "$DIR/app.log"; stop
if [ -d "$DIR/previous" ]; then rm -rf "$DIR/current"; mv "$DIR/previous" "$DIR/current"; start && echo "Rolled back"; fi
exit 1
