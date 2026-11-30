#!/bin/bash
# Compact view of the actual Pegasus DRC summary and LVS comparison for one cell.
c=$1; d=results/physical/$c
G=$'\e[1;32m'; Y=$'\e[1;33m'; C=$'\e[1;36m'; N=$'\e[0m'
echo "${Y}\$ pegasus -drc  ${C}${c}${N}   (GPDK045 pvlDRC.rul)"
grep -E "Total DRC RuleChecks|Total DRC Results" $d/drc_summary.txt | sed -e 's/  */ /g' -e "s/.*/  ${G}&${N}/"
echo "${Y}\$ pegasus -lvs  ${C}${c}${N}   (layout vs schematic)"
grep -E "Run Result" $d/lvs_report.txt.cls | sed -e 's/#*//' -e 's/  */ /g' -e "s/MATCH/${G}MATCH${N}/" -e 's/^/ /'
echo "  devices / nets          layout : schematic"
awk '/^\|.*STATISTICS/{f=1;next} f&&/Original/{p=1;next} p&&/^(Total|Nets|Pins| M[PN]\()/{split($0,a,"|"); n=a[1]; gsub(/^ +| +$/,"",n); v=(n=="Pins"||n=="Nets")?a[4]:a[2]; gsub(/^ +| +$/,"",v); if(v!=":") printf "    %-20s %s\n", n, v} p&&/^Nets/{exit}' $d/lvs_report.txt.cls
