#!/bin/bash
# Run inside xvfb: show each cell's Pegasus results in an xterm and capture it.
cd "$(dirname "$0")/.."
out=results/drclvs_shots; mkdir -p $out
for c in "$@"; do
  xterm -geometry 104x24+0+0 -fa 'DejaVu Sans Mono' -fs 10 -bg '#14181d' -fg '#dcdcdc' -bw 0 -b 6 \
     -e bash -c "bash scripts/drclvs_show.sh $c; sleep 4" &
  pid=$!; sleep 2.5
  import -window root $out/raw.png
  convert $out/raw.png -bordercolor black -border 1 -trim +repage $out/$c.png
  wait $pid
done
rm -f $out/raw.png
