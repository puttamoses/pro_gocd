#!/bin/sh
set -e
mkdir -p /tmp/gocd-demo
tar -xzf app.tar.gz -C /tmp/gocd-demo
python3 /tmp/gocd-demo/app.py --check
