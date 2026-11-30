; Example timing in the style of the reference figure (write all addresses, then read all addresses).
; One ViVA window, one strip per signal; vertical markers bound the write (t1) and read (t2) cycles of bit Q12.
; Output: results/viva2/example.png (saved by ViVA, not modified).
load("scripts/viva_common.il")
RDY=0.645 WRY=0.564 DOY=0.905
openResults("results/array_example_scan/psf") selectResult('tran)
; ---- self-check of the run: all 24 storage nodes and DOUT at 37 ns of every cycle
let((bad q exp k) bad=0 k=0
  foreach(op list(0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47)
    for(a 0 23
      exp=if(op>=24 || a<=op then if(evenp(a) 1 0) else 0)
      q=value(v(sprintf(nil "Xchip.XMEM.Q%d_%d" a/6 mod(a 6))) op*50n+37n)
      when(((q>0.55) && exp==0) || ((q<0.55) && exp==1) bad=bad+1))
    when(op>=24
      q=value(v("DOUT") op*50n+37n)
      when(((q>0.55) && evenp(op-24)==nil) || ((q<0.55) && evenp(op-24)) bad=bad+1)))
  printf("CHECK mismatches %d\n" bad))
envSetVal("viva.rectGraph" "minStripHeight" 'string "10")
win=awvCreatePlotWindow()
hiResizeWindow(win list(0:0 2400:2200))
plotStrips(win list(list('("DIN") '("DIN")) list('("DOUT") '("DOUT")) list('("Xchip.XMEM.Q1_2") '("Q12")) list('("Xchip.XMEM.Q1_1") '("Q11"))
  list('("RD") '("RD")) list('("WR") '("WR")) list('("CLK1" "CLK2") '("CLK1" "CLK2"))
  list('("R1") '("R1")) list('("R0") '("R0")) list('("C2") '("C2")) list('("C1") '("C1")) list('("C0") '("C0"))))
awvSetDisplayMode(win "strip") awvSetXLimit(win list(0 2400n))
awvPlaceXMarker(win 400n ?label "t1: write 1 to Q12")  awvPlaceXMarker(win 450n ?label " ")
awvPlaceXMarker(win 1600n ?label "t2: read 1 from Q12") awvPlaceXMarker(win 1650n ?label " ")
awvPlaceXMarker(win 4000n ?label " ")   ; inactive marker outside the range so no intercept values are shown
foreach(l append(list(list(0.22 RDY "read disabled") list(0.70 RDY "read enabled") list(0.22 WRY "write enabled") list(0.70 WRY "write disabled")
                      list(0.22 DOY "read output (DOUT)") list(0.06 0.406 "select the bit") list(0.555 0.406 "select the bit"))
                 ; address of Q12 printed next to each address strip, right of the t1 and t2 cycles (R1 R0 C2 C1 C0 = 0 1 0 1 0)
                 foreach(mapcar x list(0.195 0.689) foreach(mapcar yb list(list(0.406 "0") list(0.326 "1") list(0.246 "0") list(0.165 "1") list(0.085 "0")) list(x car(yb) cadr(yb)))))
  foreach(m if(listp(car(l)) l list(l))
    printf("LBL %L\n" errset(awvPlaceWindowLabel(win list(car(m) cadr(m)) caddr(m) nil)))))
shot(win "example" 2400 2200)
exit()
