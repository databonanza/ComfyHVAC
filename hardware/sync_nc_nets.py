"""Assign KiCad's exported no-connect net names to isolated PCB pads.
Usage with KiCad Python: sync_nc_nets.py path/to/schematic.xml
Run after exporting the schematic netlist in kicadxml format.
"""
import sys
from pathlib import Path
import xml.etree.ElementTree as E
import pcbnew as p
f=Path(__file__).resolve().parent/"ComfyHVAC-carrier.kicad_pcb"
b=p.LoadBoard(str(f))
pads={(fp.GetReference(),pad.GetNumber()):pad for fp in b.GetFootprints()
      for pad in fp.Pads() if pad.GetNumber()}
for n in E.parse(sys.argv[1]).findall(".//nets/net"):
    name=n.get("name")
    if not name.startswith("unconnected-"): continue
    for node in n.findall("node"):
        pad=pads[(node.get("ref"),node.get("pin"))]
        if pad.GetNetname() and pad.GetNetname()!=name:
            raise ValueError("Connected pad cannot be marked NC")
        net=b.FindNet(name)
        if net is None:
            net=p.NETINFO_ITEM(b,name); b.Add(net)
        pad.SetNet(net)
p.SaveBoard(str(f),b)
