#!/bin/sh
# Regenerate every number and table from the raw records, then check the statements in the paper.
set -e
cd "$(dirname "$0")"
python3 -B tables.py
python3 -B dashboards.py
python3 -B check_claims.py
