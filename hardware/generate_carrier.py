"""Generate the ComfyHVAC carrier design with KiCad's pcbnew Python module.
Run with KICAD_FOOTPRINT_DIR pointing at KiCad's footprints directory.
This creates an unrouted board and a Specctra DSN for external routing.
"""
import csv
import os
from pathlib import Path
import pcbnew as p

HERE = Path(__file__).resolve().parent
LIB = HERE / "ComfyHVAC.pretty"
LIB.mkdir(exist_ok=True)
STD = Path(os.environ["KICAD_FOOTPRINT_DIR"])
mm = p.FromMM
plugin = p.PCB_IO_MGR.FindPlugin(p.PCB_IO_MGR.KICAD_SEXP)

def vec(x, y):
    return p.VECTOR2I(mm(x), mm(y))

def line(fp, a, b, layer, width=0.12):
    s = p.PCB_SHAPE(fp)
    s.SetShape(p.SHAPE_T_SEGMENT)
    s.SetStart(vec(*a)); s.SetEnd(vec(*b))
    s.SetLayer(layer); s.SetWidth(mm(width)); fp.Add(s)

def custom(name, pins, holes, bounds):
    fp = p.FOOTPRINT(None)
    fp.SetFPID(p.LIB_ID("ComfyHVAC", name))
    fp.SetReference("REF**"); fp.SetValue(name)
    for number, x, y, drill in pins:
        pad = p.PAD(fp); pad.SetNumber(str(number))
        pad.SetAttribute(p.PAD_ATTRIB_PTH)
        pad.SetShape(p.PAD_SHAPE_RECT if str(number) == "1" else p.PAD_SHAPE_CIRCLE)
        pad.SetSize(vec(2.0, 2.0)); pad.SetDrillSize(vec(drill, drill))
        pad.SetLayerSet(p.PAD.PTHMask()); pad.SetPosition(vec(x, y)); fp.Add(pad)
    for x, y in holes:
        pad = p.PAD(fp); pad.SetNumber("")
        pad.SetAttribute(p.PAD_ATTRIB_NPTH); pad.SetShape(p.PAD_SHAPE_CIRCLE)
        pad.SetSize(vec(2.7, 2.7)); pad.SetDrillSize(vec(2.7, 2.7))
        pad.SetLayerSet(p.PAD.UnplatedHoleMask()); pad.SetPosition(vec(x,y)); fp.Add(pad)
    x1,y1,x2,y2 = bounds
    for a,b in [((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))]:
        line(fp,a,b,p.F_Fab,0.1)
    fp.Reference().SetPosition(vec((x1+x2)/2,y1-1.5))
    fp.Value().SetVisible(False)
    plugin.FootprintSave(str(LIB), fp)

pico = [(i,0,(i-1)*2.54,1.1) for i in range(1,21)]
pico += [(i,17.78,(40-i)*2.54,1.1) for i in range(21,41)]
custom("PicoW_Socket", pico, [], (-1.61,-1.37,19.39,49.63))
custom("DS3231_Adafruit3013", [(i, (i-1)*2.54,0,1.1) for i in range(1,5)],
       [(0,-12.7),(17.78,-12.7)], (-1.52,-13.7,19.8,1.5))
custom("SHT31_Adafruit_2857_QT", [(i,(i-1)*2.54,0,1.1) for i in range(1,5)],
       [(-2.54,-12.7),(17.78,-12.7)], (-5.08,-15.24,20.32,2.54))

board = p.BOARD()
board.SetFileName(str(HERE / "ComfyHVAC-carrier.kicad_pcb"))
nets = {}
connections = []
def net(name):
    if name not in nets:
        n=p.NETINFO_ITEM(board,name); board.Add(n); nets[name]=n
    return nets[name]
def add(ref, value, lib, name, x, y, angle, mapping):
    root=LIB if lib == "ComfyHVAC" else STD / (lib+".pretty")
    fp=plugin.FootprintLoad(str(root), name)
    if fp is None: raise ValueError((lib,name))
    fp.SetFPID(p.LIB_ID(lib,name)); fp.SetReference(ref); fp.SetValue(value)
    fp.SetPosition(vec(x,y)); fp.SetOrientationDegrees(angle)
    board.Add(fp)
    for pad in fp.Pads():
        number=pad.GetNumber()
        if number in mapping:
            pad.SetNet(net(mapping[number]))
            connections.append((mapping[number],ref,number))
    return fp

pmap={"1":"SDA","2":"SCL","3":"GND","4":"ENABLE","8":"GND","13":"GND",
      "18":"GND","23":"GND","28":"GND","33":"GND","38":"GND",
      "36":"3V3","39":"VSYS","27":"GPIO_W1","26":"GPIO_W2","25":"GPIO_Y1",
      "24":"GPIO_Y2","22":"GPIO_G","21":"GPIO_OB","20":"GPIO_AUX"}
add("U1","Pico W + 2x20 sockets","ComfyHVAC","PicoW_Socket",10,96,0,pmap)
for ref,name,lib,fp,x,y,m in [
 ("U2","DS3231 Adafruit 3013","ComfyHVAC","DS3231_Adafruit3013",75,115,["3V3","GND","SCL","SDA"]),
 ("U3","SHT31 Adafruit 2857 QT","ComfyHVAC","SHT31_Adafruit_2857_QT",120,140,["3V3","GND","SCL","SDA"])]:
    add(ref,name,lib,fp,x,y,0,{str(i+1):v for i,v in enumerate(m)})
term="TerminalBlock_Phoenix_MKDS-1,5-"
def terminal(ref,value,n,x,y,m):
    fp=term+str(n)+"-5.08_1x"+str(n).zfill(2)+"_P5.08mm_Horizontal"
    add(ref,value,"TerminalBlock_Phoenix",fp,x,y,0,{str(i+1):v for i,v in enumerate(m)})
signals=["W1","W2","Y1","Y2","G","OB","AUX"]
terminal("J1","HVAC",8,18,12,["HVAC_R_IN"]+["HVAC_"+s for s in signals])
terminal("J2","Isolated switch HVAC pole",2,80,12,["HVAC_R_IN","HVAC_R_SW"])
terminal("J3","Isolated switch logic pole",2,145,125,["3V3","ENABLE"])
terminal("J4","5V DC input",2,175,125,["DC_IN","GND"])
diode="D_DO-41_SOD81_P7.62mm_Horizontal"
res="R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
custom("MF_R135", [(1,0,0,0.9),(2,5.1,0,0.9)], [], (-2,-1.5,7.1,1.5))
add("F1","MF-R135","ComfyHVAC","MF_R135",165,115,0,{"1":"DC_IN","2":"DC_FUSED"})
add("D1","1N5819","Diode_THT",diode,165,105,0,{"1":"COIL_5V","2":"DC_FUSED"})
add("D2","1N5819","Diode_THT",diode,150,105,0,{"1":"VSYS","2":"DC_FUSED"})
add("R15","10k","Resistor_THT",res,143,115,0,{"1":"ENABLE","2":"GND"})
for i,s in enumerate(signals):
    x=22+24*i
    # G5LE-14 DC5 SPDT. Pad 1 common, 3 NO, 4 unused NC, 2/5 coil.
    relay = add("K"+str(i+1),"G5LE-14 DC5","Relay_THT","Relay_SPDT_Omron-G5LE-1",
        x,50,180,{"1":"HVAC_R_SW","3":"HVAC_"+s,"2":"COIL_5V","5":"DRIVE_"+s})
    relay.Reference().SetPosition(vec(x,28))
    add("D"+str(i+3),"1N4007","Diode_THT",diode,x,56,0,
        {"1":"COIL_5V","2":"DRIVE_"+s})
    add("Q"+str(i+1),"BC337-40","Package_TO_SOT_THT","TO-92_Inline",x,65,0,
        {"1":"DRIVE_"+s,"2":"BASE_"+s,"3":"GND"})
    add("R"+str(i+1),"390R","Resistor_THT",res,x,73,0,
        {"1":"GPIO_"+s,"2":"BASE_"+s})
    add("R"+str(i+8),"47k","Resistor_THT",res,x,79,0,
        {"1":"BASE_"+s,"2":"GND"})

# Bulk and high-frequency bypass use dedicated custom through-hole footprints.
def radial(name, pitch, diameter, drill):
    fp=p.FOOTPRINT(None); fp.SetFPID(p.LIB_ID("ComfyHVAC",name))
    fp.SetReference("REF**"); fp.SetValue(name)
    for n,x in [("1",0),("2",pitch)]:
        pad=p.PAD(fp); pad.SetNumber(n); pad.SetAttribute(p.PAD_ATTRIB_PTH)
        pad.SetShape(p.PAD_SHAPE_RECT if n=="1" else p.PAD_SHAPE_CIRCLE)
        pad.SetSize(vec(1.9,1.9)); pad.SetDrillSize(vec(drill,drill))
        pad.SetLayerSet(p.PAD.PTHMask()); pad.SetPosition(vec(x,0)); fp.Add(pad)
    fp.Reference().SetPosition(vec(pitch/2,-diameter/2-1.5)); fp.Value().SetVisible(False)
    line(fp,(-1,-diameter/2),(pitch+1,-diameter/2),p.F_Fab)
    p.FootprintSave(str(LIB),fp)
radial("C_Radial_6p3_P2p5",2.5,6.3,0.9)
radial("C_Radial_P2p54",2.54,4,0.9)
add("C1","100uF 25V","ComfyHVAC","C_Radial_6p3_P2p5",136,100,0,{"1":"COIL_5V","2":"GND"})
add("C2","100nF","ComfyHVAC","C_Radial_P2p54",130,100,0,{"1":"COIL_5V","2":"GND"})

for a,b in [((0,0),(195,0)),((195,0),(195,150)),((195,150),(0,150)),((0,150),(0,0))]:
    edge=p.PCB_SHAPE(); edge.SetShape(p.SHAPE_T_SEGMENT)
    edge.SetStart(vec(*a)); edge.SetEnd(vec(*b)); edge.SetLayer(p.Edge_Cuts)
    edge.SetWidth(mm(0.05)); board.Add(edge)
# Four non-plated mounting holes.
for i,(x,y) in enumerate([(4,4),(191,4),(4,146),(191,146)]):
    name="Mount_M3"
    if i==0:
        fp=p.FOOTPRINT(None); fp.SetFPID(p.LIB_ID("ComfyHVAC",name))
        fp.SetReference("REF**"); fp.SetValue(name); fp.Reference().SetVisible(False)
        pad=p.PAD(fp); pad.SetAttribute(p.PAD_ATTRIB_NPTH); pad.SetShape(p.PAD_SHAPE_CIRCLE)
        pad.SetSize(vec(3.2,3.2)); pad.SetDrillSize(vec(3.2,3.2))
        pad.SetLayerSet(p.PAD.UnplatedHoleMask()); fp.Add(pad)
        p.FootprintSave(str(LIB),fp)
    add("H"+str(i+1),"M3 NPTH","ComfyHVAC",name,x,y,0,{})

# Keep copper away from the Pico W antenna end. Verify against the module drawing.
zone=p.ZONE(board); zone.SetIsRuleArea(True); zone.SetLayerSet(p.LSET.AllCuMask())
zone.SetDoNotAllowTracks(True); zone.SetDoNotAllowVias(True)
zone.SetDoNotAllowZoneFills(True); zone.SetDoNotAllowPads(False)
outline=zone.Outline(); outline.NewOutline()
for x,y in [(12,136),(26,136),(26,150),(12,150)]: outline.Append(mm(x),mm(y))
board.Add(zone)
p.SaveBoard(str(HERE/"ComfyHVAC-carrier.kicad_pcb"),board)
with (HERE/"netlist.csv").open("w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["net","reference","pad"]); w.writerows(sorted(connections))
if os.environ.get("EXPORT_DSN"):
    p.ExportSpecctraDSN(board,str(Path(os.environ["EXPORT_DSN"]).resolve()))
