# Sky130 transistor-level 10T dual-read cell

`sky130_10t_dualread.spice` is the first physical primitive for the cache tile: a 6T storage core, one write port, and two isolated read ports. The device sizes are initial starting points, not final signoff values. The next step is a Magic layout with explicit SKY130A layers, followed by standalone DRC/LVS and extracted read/write stability tests.
