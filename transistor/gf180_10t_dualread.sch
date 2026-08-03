v {xschem version=3.0.0 file_version=1.2}
G {}
K {}
V {}
S {}
E {}
T {GF180 10T SRAM BITCELL — DIRECT-WIRED SCHEMATIC} 260 -710 0 0 1 1 {}
T {6T cross-coupled latch + one write port + two isolated read ports} 310 -680 0 0 0.45 0.45 {}
* Devices: latch on left, write middle, two read stacks at right.
C {symbols/pfet_03v3.sym} 300 -510 0 0 {name=MPU0 L=0.50u W=1.20u nf=1 mult=1 model=pfet_03v3 spiceprefix=X}
C {symbols/nfet_03v3.sym} 300 -350 0 0 {name=MPD0 L=0.50u W=0.80u nf=1 mult=1 model=nfet_03v3 spiceprefix=X}
C {symbols/pfet_03v3.sym} 500 -510 0 0 {name=MPU1 L=0.50u W=1.20u nf=1 mult=1 model=pfet_03v3 spiceprefix=X}
C {symbols/nfet_03v3.sym} 500 -350 0 0 {name=MPD1 L=0.50u W=0.80u nf=1 mult=1 model=nfet_03v3 spiceprefix=X}
C {symbols/nfet_03v3.sym} 670 -430 0 0 {name=MWA0 L=0.50u W=0.70u nf=1 mult=1 model=nfet_03v3 spiceprefix=X}
C {symbols/nfet_03v3.sym} 670 -290 0 0 {name=MWA1 L=0.50u W=0.70u nf=1 mult=1 model=nfet_03v3 spiceprefix=X}
C {symbols/nfet_03v3.sym} 880 -510 0 0 {name=MR0B L=0.50u W=0.70u nf=1 mult=1 model=nfet_03v3 spiceprefix=X}
C {symbols/nfet_03v3.sym} 880 -390 0 0 {name=MR0A L=0.50u W=0.70u nf=1 mult=1 model=nfet_03v3 spiceprefix=X}
C {symbols/nfet_03v3.sym} 1060 -510 0 0 {name=MR1B L=0.50u W=0.70u nf=1 mult=1 model=nfet_03v3 spiceprefix=X}
C {symbols/nfet_03v3.sym} 1060 -390 0 0 {name=MR1A L=0.50u W=0.70u nf=1 mult=1 model=nfet_03v3 spiceprefix=X}
* Latch power rails and direct storage-node wiring.
N 250 -570 550 -570 {lab=VDD}
N 250 -290 550 -290 {lab=VSS}
N 320 -540 320 -380 {lab=Q}
N 520 -540 520 -380 {lab=QB}
N 320 -430 520 -430 {lab=Q}
N 320 -470 520 -350 {lab=QB}
N 280 -510 230 -510 {lab=QB}
N 480 -510 430 -510 {lab=Q}
N 280 -350 230 -350 {lab=QB}
N 480 -350 430 -350 {lab=Q}
N 320 -480 320 -570 {lab=VDD}
N 520 -480 520 -570 {lab=VDD}
N 320 -320 320 -290 {lab=VSS}
N 520 -320 520 -290 {lab=VSS}
* Direct write wiring: BL/BR into access transistors; shared WL gates; Q/QB endpoints.
N 690 -460 760 -460 {lab=BL}
N 690 -400 760 -400 {lab=Q}
N 690 -320 760 -320 {lab=BR}
N 690 -260 760 -260 {lab=QB}
N 650 -430 610 -430 {lab=WL}
N 650 -290 610 -290 {lab=WL}
N 690 -430 690 -290 {lab=VSS}
* Read port 0 direct series discharge path.
N 900 -540 900 -570 {lab=RBL0}
N 900 -480 900 -420 {lab=R0N}
N 900 -360 900 -290 {lab=VSS}
N 860 -510 810 -510 {lab=Q}
N 860 -390 810 -390 {lab=RWL0}
N 900 -510 940 -510 {lab=VSS}
N 900 -390 940 -390 {lab=VSS}
* Read port 1 direct series discharge path.
N 1080 -540 1080 -570 {lab=RBL1}
N 1080 -480 1080 -420 {lab=R1N}
N 1080 -360 1080 -290 {lab=VSS}
N 1040 -510 990 -510 {lab=QB}
N 1040 -390 990 -390 {lab=RWL1}
N 1080 -510 1120 -510 {lab=VSS}
N 1080 -390 1120 -390 {lab=VSS}
* External and internal labels only.
C {devices/lab_pin.sym} 550 -570 0 1 {name=l1 lab=VDD}
C {devices/lab_pin.sym} 550 -290 0 1 {name=l2 lab=VSS}
C {devices/lab_pin.sym} 320 -430 0 0 {name=l3 lab=Q}
C {devices/lab_pin.sym} 520 -430 0 1 {name=l4 lab=QB}
C {devices/lab_pin.sym} 760 -460 0 1 {name=l5 lab=BL}
C {devices/lab_pin.sym} 760 -320 0 1 {name=l6 lab=BR}
C {devices/lab_pin.sym} 610 -430 0 0 {name=l7 lab=WL}
C {devices/lab_pin.sym} 940 -570 0 1 {name=l8 lab=RBL0}
C {devices/lab_pin.sym} 810 -390 0 0 {name=l9 lab=RWL0}
C {devices/lab_pin.sym} 1120 -570 0 1 {name=l10 lab=RBL1}
C {devices/lab_pin.sym} 990 -390 0 0 {name=l11 lab=RWL1}
T {6T storage latch} 350 -620 0 0 0.65 0.65 {}
T {write port} 620 -560 0 0 0.65 0.65 {}
T {read port 0} 830 -620 0 0 0.65 0.65 {}
T {read port 1} 1010 -620 0 0 0.65 0.65 {}
T {RBL is precharged high. A read stack discharges only when its storage-node gate and RWL are both high.} 160 -180 0 0 0.45 0.45 {}
