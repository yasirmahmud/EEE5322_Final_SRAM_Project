#!/bin/bash
# x_capture.sh outdir title... : capture each named X window unmodified
out=$1; shift; sleep 20
for t in "$@"; do id=$(xwininfo -root -tree | grep "\"$t\"" | head -1 | awk '{print $1}'); import -window "$id" "$out/$(echo $t | tr ' ' '_').png"; done
