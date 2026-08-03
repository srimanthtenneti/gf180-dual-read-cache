#!/usr/bin/env python3
"""Simulate the LVS-extracted one-bit TG way mux at PVT."""
from __future__ import annotations
import csv, re, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
PDK=Path("/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD")
MODEL=PDK/"libs.tech/ngspice/sm141064.ngspice"; DESIGN=PDK/"libs.tech/ngspice/design.ngspice"
EXTRACTED=HERE/"signoff_tg_mux_lvs_r1/gf180_tg_way_mux_bit.cir"
PVT={"ss_m25_3v00":("s",-25,3.0),"ss_m25_3v30":("s",-25,3.3),"tt_25_3v30":("t",25,3.3),"ff_125_3v60":("f",125,3.6)}
def main():
 rows=[]
 for corner,(suf,temp,vdd) in PVT.items():
  deck=HERE/f"generated_extracted_tg_mux_{corner}.spice"
  deck.write_text(f""".title extracted TG mux {corner}
.include {EXTRACTED}
.include {DESIGN}
.lib {MODEL} nfet_03v3_{suf}
.lib {MODEL} pfet_03v3_{suf}
.lib {MODEL} noise_corner
.lib {MODEL} fets_mm
.temp {temp}
Vvdd vdd 0 {vdd}
Vd0 d0 0 PULSE(0 {vdd} 1n 20p 20p 1n 4n)
Vd1 d1 0 0
Vd2 d2 0 0
Vd3 d3 0 0
Vh0 h0 0 {vdd}
Vh0n h0n 0 0
Vh1 h1 0 0
Vh1n h1n 0 {vdd}
Vh2 h2 0 0
Vh2n h2n 0 {vdd}
Vh3 h3 0 0
Vh3n h3n 0 {vdd}
Xdut d0 d1 d2 d3 h0 h0n h1 h1n h2 h2n h3 h3n q vdd 0 gf180_tg_way_mux_bit
Cq q 0 20f
.control
set noaskquit
tran 0.5p 2n
meas tran delay trig v(d0) val={vdd/2} rise=1 targ v(q) val={vdd/2} rise=1
quit
.endc
.end
""")
  run=subprocess.run(["ngspice","-b",str(deck)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
  (HERE/f"extracted_tg_mux_{corner}.log").write_text(run.stdout)
  m=re.search(r"^delay\s*=\s*([-+0-9.eE]+)",run.stdout,re.M)
  if not m: raise RuntimeError(corner)
  ps=float(m.group(1))*1e12; rows.append({"corner":corner,"temperature_c":temp,"vdd_v":vdd,"load_ff":20,"data_to_q50_ps":ps,"pass":ps>0}); print(f"{corner:14s}: {ps:.2f} ps")
 out=HERE/"extracted_tg_mux_pvt.csv"
 with out.open("w",newline="") as f: w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
 print(f"wrote {out}")
if __name__=="__main__": main()
