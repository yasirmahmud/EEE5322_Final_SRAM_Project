#!/bin/bash
# Print the actual Pegasus DRC summary and LVS comparison results for one cell.
c=$1; d=results/physical/$c
G=$'\e[1;32m'; Y=$'\e[1;33m'; N=$'\e[0m'
echo "${Y}[ece-lnx]\$ pegasus -drc -log drc.log drc.pvl                 # GPDK045 pvlDRC.rul, cell: $c${N}"
grep -E "Pegasus VERSION|Layout Primary Cell" $d/drc_summary.txt
grep -E "Total DRC RuleChecks|Total DRC Results" $d/drc_summary.txt | sed "s/.*/${G}&${N}/"
echo
echo "${Y}[ece-lnx]\$ pegasus -lvs -spice extracted.spice lvs.pvl     # layout vs. schematic netlist${N}"
grep -E "Top Cell|Run Result" $d/lvs_report.txt.cls | sed "s/MATCH/${G}MATCH${N}/"
awk '/CELL COMPARISON/{f=1} f&&/^ +\|/{print} f&&/^ +\+-/{if(++n==2)exit}' $d/lvs_report.txt.cls | grep -v "^ *| *| *$" | sed -e "s/^ \{26\}//" -e "s/MATCH/${G}MATCH${N}/"
awk '/^\|.*STATISTICS/{f=1;next} f&&/Original/{p=1} p{print} p&&/^Nets/{exit}' $d/lvs_report.txt.cls | grep -v "^===\|^---"
