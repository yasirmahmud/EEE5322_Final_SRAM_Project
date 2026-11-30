; Shared ViVA settings for report figures: large bold fonts, extra-thick traces.
foreach(k '("viva.vertMarker" "viva.refPointMarker" "viva.pointMarker" "viva.graphLabel" "viva.horizMarker" "viva.multiDeltaMarker" "viva.delayMarker")
  envSetVal(k "font" 'string "Default,24,-1,5,75,0,0,0,0,0"))
envSetVal("viva.axis" "font" 'string "Default,22,-1,5,75,0,0,0,0,0")
envSetVal("viva.traceLegend" "font" 'string "Default,20,-1,5,75,0,0,0,0,0")
envSetVal("viva.traceLegend" "printSaveImageFont" 'string "Default,20,-1,5,75,0,0,0,0,0")
envSetVal("viva.graph" "titleFont" 'string "Default,22,-1,5,75,0,0,0,0,0")
envSetVal("viva.graph" "subTitleFont" 'string "Default,20,-1,5,75,0,0,0,0,0")
envSetVal("viva.trace" "lineThickness" 'string "extraThick")
procedure(shot(win name w h)
  printf("IMG %s %L\n" name saveGraphImage(?window win ?fileName strcat("results/viva2/" name ".png") ?width w ?height h ?units "pixels")))
procedure(plotStrips(win groups)
  ; groups: list of (list(signal...) list(label...)) -> one strip each
  let((k) k=0
    foreach(g groups k=k+1
      awvPlotWaveform(win mapcar(lambda((s) v(s)) car(g)) ?expr cadr(g) ?lineThickness mapcar(lambda((s) "extraThick") car(g)) ?stripNumber mapcar(lambda((s) k) car(g))))))
