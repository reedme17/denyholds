#!/bin/sh
# Regenerate every number and table from the raw records, then check the statements in the paper.
set -e
cd "$(dirname "$0")"
python3 translation.py ../data/translation-real.jsonl ../translation/public/index.json > /dev/null
python3 tables.py ../data/main.jsonl,../data/extended.jsonl translation.csv ../data/translated.jsonl > /dev/null
python3 changes.py > /dev/null
python3 release.py
python3 check_claims.py
