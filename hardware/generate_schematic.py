"""Generate an editable, label-connected KiCad schematic from the carrier PCB.
Run with KiCad Python (pcbnew). The PCB remains the source of pin assignments.
"""
from pathlib import Path
import json
import uuid
import pcbnew as p

root=Path(__file__).resolve().parent
board=p.LoadBoard(str(root/"ComfyHVAC-carrier.kicad_pcb"))
def uid(s): return str(uuid.uuid5(uuid.NAMESPACE_URL,"comfyhvac/carrier/"+s))
def q(s): return json.dumps(str(s),ensure_ascii=False)
root_id=uid("sheet")
symbols=[]; instances=[]; wires=[]; labels=[]; ncs=[]; library=[]
fps=sorted(board.GetFootprints(),key=lambda f:(f.GetReference()[0],int(f.GetReference()[1:])))
def number_order(ref, pads):
    nums=sorted(pads,key=lambda x:int(x))
    if ref=="U1": return [str(i) for i in range(1,21)],[str(i) for i in range(40,20,-1)]
    if ref.startswith("K"): return ["2","5"],["1","3","4"]
    if ref.startswith("Q"): return ["2"],["1","3"]
    if len(nums)<=2: return nums[:1],nums[1:]
    n=(len(nums)+1)//2
    return nums[:n],nums[n:]
def pin_name(ref,n):
    if ref.startswith("K"): return {"1":"COM","2":"COIL","3":"NO","4":"NC","5":"COIL"}[n]
    if ref.startswith("Q"): return {"1":"C","2":"B","3":"E"}[n]
    if ref.startswith("D"): return {"1":"K","2":"A"}[n]
    if ref=="U1": return "P"+n
    return n
for idx,fp in enumerate(fps):
    ref=fp.GetReference(); val=fp.GetValue()
    pads={pad.GetNumber():("" if pad.GetNetname().startswith("unconnected-") else pad.GetNetname())
          for pad in fp.Pads() if pad.GetNumber()}
    left,right=number_order(ref,pads)
    if ref.startswith("H"): left,right=[],[]
    count=max(len(left),len(right),1)
    height=(count+1)*2.54
    # 6 columns, 8 rows on A0. Each symbol is connected through named global labels.
    col,row=idx%6,idx//6
    x=100+col*195; y=57+row*91
    if y+height/2>825: raise ValueError("Sheet overflow")
    name=ref
    libid="ComfyHVAC:"+name
    props='(property "Reference" '+q(ref[0])+' (at 0 '+str(height/2+2.54)+' 0) (effects (font (size 1.27 1.27))))'
    props+=' (property "Value" '+q(val)+' (at 0 '+str(-height/2-2.54)+' 0) (effects (font (size 1.0 1.0))))'
    pin_defs=[]
    for side,nums in [(-1,left),(1,right)]:
        for j,n in enumerate(nums):
            py=round((len(nums)-1)*1.27-j*2.54,3)
            px=side*20.32
            angle=0 if side<0 else 180
            pin_defs.append('(pin passive line (at %s %s %s) (length 2.54) (name %s (effects (font (size 0.9 0.9)))) (number %s (effects (font (size 0.9 0.9)))))' % (px,py,angle,q(pin_name(ref,n)),q(n)))
            sx=round(x+px,3); sy=round(y-py,3)
            net=pads.get(n,"")
            if not net:
                ncs.append(f'(no_connect (at {sx} {sy}) (uuid {uid(ref+"/nc/"+n)}))')
            else:
                ex=round(sx+side*5.08,3)
                wires.append(f'(wire (pts (xy {sx} {sy}) (xy {ex} {sy})) (stroke (width 0) (type default)) (uuid {uid(ref+"/wire/"+n)}))')
                labels.append(f'(global_label {q(net)} (shape bidirectional) (at {ex} {sy} {180 if side<0 else 0}) (effects (font (size 0.9 0.9))) (uuid {uid(ref+"/label/"+n)}))')
    symbol='(symbol '+q(name)+' (pin_names (offset 0.7)) (in_bom yes) (on_board yes) '+props
    symbol+=f' (symbol {q(name+"_0_1")} (rectangle (start -17.78 {height/2}) (end 17.78 {-height/2}) (stroke (width 0.254) (type default)) (fill (type background))))'
    symbol+=' (symbol '+q(name+"_1_1")+' '+' '.join(pin_defs)+'))'
    library.append(symbol)
    embedded=symbol.replace('(symbol '+q(name),'(symbol '+q(libid),1)
    symbols.append(embedded)
    fpname=fp.GetFPIDAsString()
    inst=f'(symbol (lib_id {q(libid)}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(ref)}))'
    # Put the properties and instance records inside the symbol.
    inst=inst[:-1]+f' (property "Reference" {q(ref)} (at {x} {y-height/2-2.54} 0) (effects (font (size 1.27 1.27))))'
    inst+=f' (property "Value" {q(val)} (at {x} {y+height/2+2.54} 0) (effects (font (size 1.0 1.0))))'
    inst+=f' (property "Footprint" {q(fpname)} (at {x} {y} 0) (effects (font (size 1 1)) (hide yes)))'
    for n in pads: inst+=f' (pin {q(n)} (uuid {uid(ref+"/pin/"+n)}))'
    inst+=f' (instances (project "ComfyHVAC-carrier" (path "/{root_id}" (reference {q(ref)}) (unit 1)))))'
    instances.append(inst)
(root/"ComfyHVAC.kicad_sym").write_text('(kicad_symbol_lib (version 20241209) (generator comfyhvac)\n'+'\n'.join(library)+'\n)\n',encoding="utf-8")
(root/"ComfyHVAC-carrier.kicad_sch").write_text(
    '(kicad_sch (version 20250114) (generator comfyhvac) (uuid '+root_id+') (paper "A0") '
    '(title_block (title "ComfyHVAC carrier - Rev A engineering prototype"))\n'
    '(lib_symbols\n'+'\n'.join(symbols)+'\n)\n'+'\n'.join(wires+labels+ncs+instances)+'\n)\n',
    encoding="utf-8")
