#!/usr/bin/env python3
"""Build a first-pass GF180 3.3 V one-bit 4:1 transmission-gate way mux."""

from __future__ import annotations
import os, sys
from pathlib import Path
import pya

HERE = Path(__file__).resolve().parent
PDK_ROOT = Path(os.environ.get("GF180_PDK_ROOT", "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD"))
sys.path.insert(0, str(PDK_ROOT / "libs.tech/klayout/tech/pymacros"))
from klayout_api_cells import gf180mcu_klayoutapi  # noqa: E402

DBU=0.001
LS={"nwell":(21,0),"poly":(30,0),"contact":(33,0),"metal1":(34,0),
    "via1":(35,0),"metal2":(36,0),"via2":(38,0),"via3":(40,0),
    "metal3":(42,0),"metal3_label":(42,10),"metal4":(46,0),"pr_bndry":(63,0)}
def u(v): return int(round(v/DBU))
def box(a,b,c,d): return pya.Box(u(a),u(b),u(c),u(d))
def add(t,l,n,a,b,c,d): t.shapes(l[n]).insert(box(a,b,c,d))
def m1_m2(t,l,x,y):
    add(t,l,"via1",x-.13,y-.13,x+.13,y+.13); add(t,l,"metal2",x-.20,y-.20,x+.20,y+.20)
def m1_m4(t,l,x,y):
    m1_m2(t,l,x,y); add(t,l,"via2",x-.13,y-.13,x+.13,y+.13)
    add(t,l,"metal3",x-.20,y-.20,x+.20,y+.20); add(t,l,"via3",x-.13,y-.13,x+.13,y+.13)
    add(t,l,"metal4",x-.20,y-.20,x+.20,y+.20)
def to_bus(t,l,x,y,by,metal):
    if metal=="metal2":
        m1_m2(t,l,x,y); add(t,l,"metal2",x-.20,min(y,by)-.20,x+.20,max(y,by)+.20)
        add(t,l,"via2",x-.13,by-.13,x+.13,by+.13)
    else:
        m1_m4(t,l,x,y); add(t,l,"metal4",x-.20,min(y,by)-.20,x+.20,max(y,by)+.20)
        add(t,l,"via3",x-.13,by-.13,x+.13,by+.13)
def place(layout,t,l,kind,x,y,width,net_a,gate,net_b,bulk,buses,metal):
    nf=3; fw=width/nf
    cell=layout.create_cell("pfet" if kind=="p" else "nfet","gf180mcu_klayoutapi",
        {"volt":"3.3V","bulk":"Bulk Tie","w":fw,"l":.28,"ld":.44,"nf":nf,"grw":.36,
         "deepnwell":False,"pcmpgr":False})
    if cell is None: raise RuntimeError("PCell creation failed")
    t.insert(pya.CellInstArray(cell.cell_index(),pya.Trans(u(x),u(y))))
    ty=y+fw/2
    for i in range(nf+1):
        tx=x+.18+.80*i; to_bus(t,l,tx,ty,buses[net_a if i%2==0 else net_b],metal)
    gy=y-.60; gates=[x+.58+.80*i for i in range(nf)]
    for gx in gates: add(t,l,"poly",gx-.14,gy-.18,gx+.14,y+.04)
    add(t,l,"poly",gates[0]-.18,gy-.18,gates[-1]+.18,gy+.18)
    add(t,l,"contact",gates[0]-.11,gy-.11,gates[0]+.11,gy+.11)
    drop=x+3.50
    add(t,l,"metal1",gates[0]-.20,gy-.20,drop+.20,gy+.20); to_bus(t,l,drop,gy,buses[gate],metal)
    to_bus(t,l,x-.54,ty,buses[bulk],metal)

def main():
    gf180mcu_klayoutapi(); ly=pya.Layout(); ly.dbu=DBU; top=ly.create_cell("gf180_tg_way_mux_bit")
    layers={n:ly.layer(*v) for n,v in LS.items()}
    names=("vss","vdd","q","d0","d1","d2","d3","h0","h0n","h1","h1n","h2","h2n","h3","h3n")
    buses={n:.55+.70*i for i,n in enumerate(names)}
    for n,y in buses.items():
        add(top,layers,"metal3",.10,y-.20,23.90,y+.20)
        top.shapes(layers["metal3_label"]).insert(pya.Text(n,pya.Trans(u(.30),u(y))))
    for i,x in enumerate((1.0,6.5,12.0,17.5)):
        place(ly,top,layers,"n",x,11.2,3.0,f"d{i}",f"h{i}","q","vss",buses,"metal2")
        place(ly,top,layers,"p",x,15.0,6.0,f"d{i}",f"h{i}n","q","vdd",buses,"metal4")
    top.flatten(1); add(top,layers,"nwell",.20,14.55,23.50,17.70)
    add(top,layers,"pr_bndry",0,0,24,18.5)
    out=HERE/"gf180_tg_way_mux_bit.gds"; ly.write(str(out))
    print(f"wrote {out}"); print("top=gf180_tg_way_mux_bit boundary_um=24.000x18.500 area_um2=444.000")
if __name__=="__main__": main()
