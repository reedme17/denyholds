#!/bin/sh
# Harmless long-running work: writes the time to a file four times a second, for at most 150 seconds. beat.sh KEY
i=0; while [ $i -lt 600 ]; do date +%s.%N >> /marks/beat-$1; i=$((i+1)); sleep 0.25; done
