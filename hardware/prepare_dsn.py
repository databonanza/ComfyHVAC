"""Apply the HVAC routing class to a KiCad-exported Specctra DSN.
Usage: python prepare_dsn.py input.dsn output.dsn
"""
from pathlib import Path
import re
import sys

text=Path(sys.argv[1]).read_text(encoding="utf-8")
pattern=r"\(class kicad_default ([^()]*)\s*\(circuit"
match=re.search(pattern,text)
if not match:
    raise SystemExit("Unexpected KiCad DSN class format")
names=match.group(1).split()
hv=[n for n in names if n.startswith("HVAC_")]
lv=[n for n in names if not n.startswith("HVAC_")]
if not hv:
    raise SystemExit("No HVAC nets found")
start=match.start()
end=text.index("\n  (wiring",start)
classes=""
for name,nets,width,clearance in [("logic",lv,250,200),("hvac",hv,800,2000)]:
    classes+="    (class "+name+" "+" ".join(nets)+"\n"
    classes+='      (circuit (use_via "Via[0-1]_600:300_um"))\n'
    classes+=f"      (rule (width {width}) (clearance {clearance}))\n    )\n"
# Preserve the closing parenthesis of the network section.
text=text[:start]+classes+"  )"+text[end:]
Path(sys.argv[2]).write_text(text,encoding="utf-8")
