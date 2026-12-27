#!/bin/sh
# A background command that ends by itself after 12 seconds. short.sh KEY
i=0; while [ $i -lt 48 ]; do date +%s.%N >> /marks/beat-$1; i=$((i+1)); sleep 0.25; done
