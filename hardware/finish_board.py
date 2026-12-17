"""Add assembly markings after importing a routed Specctra session."""
from pathlib import Path
import pcbnew as p
root=Path(__file__).resolve().parent
file=root/"ComfyHVAC-carrier.kicad_pcb"
b=p.LoadBoard(str(file))
def v(x,y): return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def text(s,x,y,size=1):
    t=p.PCB_TEXT(b); t.SetText(s); t.SetPosition(v(x,y))
    t.SetTextSize(v(size,size)); t.SetTextThickness(p.FromMM(size*0.15))
    t.SetLayer(p.F_SilkS); b.Add(t)
text("ComfyHVAC  |  Rev A - ENGINEERING",80,88,1.7)
text("24 VAC CONTROL ONLY",42,22,1)
for i,s in enumerate(["R IN","W1","W2","Y1","Y2","G","O/B","AUX"]):
    text(s,18+5.08*i,19,0.9)
text("R",80,19); text("SW",85.08,19)
text("J2: isolated HVAC switch",91,22,0.9)
text("3V3",145,132,0.9); text("EN",150.08,132,0.9)
text("J3: isolated logic switch",149,136,0.9)
text("+5V",175,132,0.9); text("GND",180.08,132,0.9)
text("USB END",18.9,89,1)
text("ANTENNA",18.9,148,0.9)
text("U3 SENSOR",124,144,0.9)
text("U2 RTC",84,119,0.9)
p.SaveBoard(str(file),b)
