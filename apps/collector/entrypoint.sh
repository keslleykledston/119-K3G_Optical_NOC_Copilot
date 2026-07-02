#!/usr/bin/env bash
set -euo pipefail
# Hot-deploy bootstrap: ensure cryptography is present (db encryption).
pip install -q 'cryptography>=42.0.0' 2>/dev/null || true
exec python -m collector.main
