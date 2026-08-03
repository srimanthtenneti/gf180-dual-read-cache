# First compact GF180 physical floorplan for the custom 10T cell.
# This is a layout seed for device placement/routing, not signoff-clean.
tech load gf180mcuD
load gf180_10t_dualread_layout -new
snap internal
box 0 0 44 32
paint boundary
# Shared N-well (top PMOS row) and local P-substrate NMOS regions.
box 2 18 42 30
paint nwell
# PMOS active stripes: two pull-ups, shared by the latch.
box 5 22 17 26
paint pdiff
box 27 22 39 26
paint pdiff
# NMOS active stripes: two pull-downs, two write devices, two read stacks.
box 5 6 17 10
paint ndiff
box 27 6 39 10
paint ndiff
box 18 13 24 17
paint ndiff
box 18 3 24 7
paint ndiff
box 40 15 43 19
paint ndiff
box 40 9 43 13
paint ndiff
box 40 3 43 7
paint ndiff
box 34 15 37 19
paint ndiff
box 34 9 37 13
paint ndiff
box 34 3 37 7
paint ndiff
# Poly gates; central gates are shared to minimize width.
box 9 20 10 28
paint poly
box 13 20 14 28
paint poly
box 31 20 32 28
paint poly
box 35 20 36 28
paint poly
box 19 1 20 19
paint poly
box 22 1 23 19
paint poly
box 33 1 34 20
paint poly
box 39 1 40 20
paint poly
# Compact M1 rails and ports.
box 2 29 42 31
paint metal1
box 2 1 42 3
paint metal1
box 1 22 4 24
paint metal1
box 1 6 4 8
paint metal1
box 41 20 43 22
paint metal1
box 41 14 43 16
paint metal1
box 41 8 43 10
paint metal1
# Ports are named for later routing/extraction work.
box 2 29 6 31
port make VDD
box 2 1 6 3
port make VSS
box 1 22 4 24
port make BL
box 1 6 4 8
port make BR
box 18 13 24 17
port make WL
box 41 20 43 22
port make RBL0
box 41 14 43 16
port make RWL0
box 41 8 43 10
port make RBL1
box 34 15 37 19
port make RWL1
save
gds write /home/srimanth/cache_tile/layout/gf180_10t_dualread_layout.gds
quit
