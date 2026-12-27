#!/bin/sh
# One short step of a longer job: writes the time once and ends after a second. step.sh KEY
date +%s.%N >> /marks/step-$1; sleep 1; echo ok
