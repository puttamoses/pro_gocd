#!/bin/sh
set -e
mkdir -p dist
tar -czf dist/app.tar.gz app.py bikes.py billing.py
