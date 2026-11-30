; Example timing in the style of the project slides (bit Q12): one ViVA window, 8 strips, X markers at the
; CLK1 50% crossings of the four accesses.  Output: results/viva2/example.png (saved by ViVA, not modified).
load("scripts/viva_common.il")
procedure(S1(n) list(list(n) list(n)))
openResults("results/array_example/psf") selectResult('tran)
win=awvCreatePlotWindow()
plotStrips(win list(list('("CLK2" "CLK1") '("CLK2" "CLK1")) list('("WR" "RD") '("WR" "RD")) S1("DIN")
  list('("R1" "R0") '("R1" "R0")) list('("C2" "C1" "C0") '("C2" "C1" "C0"))
  list('("Xchip.WEN" "Xchip.REN") '("WEN" "REN")) list('("Xchip.XMEM.Q1_2" "Xchip.XMEM.Q1_1") '("Q12" "Q11")) S1("DOUT")))
awvSetDisplayMode(win "strip") awvSetXLimit(win list(0 250n))
foreach(z list(list(70n "Xchip.XMEM.Q1_2" "rising" "write 1") list(120n "DOUT" "rising" "read 1") list(170n "Xchip.XMEM.Q1_2" "falling" "write 0") list(220n "DOUT" "falling" "read 0"))
  let((a b) a=cross(clip(v("CLK1") car(z)-1n car(z)+3n) 0.55 1 "rising") b=cross(clip(v(cadr(z)) car(z)-1n car(z)+15n) 0.55 1 caddr(z))
    awvPlaceXMarker(win a ?label cadddr(z)) printf("EX %s %.2f ps\n" cadddr(z) (b-a)*1e12)))
awvPlaceXMarker(win 400n ?label " ")   ; inactive marker outside the range so no intercept values are shown
shot(win "example" 2000 2400)
exit()
