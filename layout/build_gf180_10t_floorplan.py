import pya

layout = pya.Layout()
layout.dbu = 0.001
top = layout.create_cell("gf180_sram10t_2r_floorplan")

layers = {
    "nwell": layout.layer(21, 0),
    "active": layout.layer(22, 0),
    "poly": layout.layer(30, 0),
    "metal1": layout.layer(34, 0),
    "text": layout.layer(255, 0),
}

def rect(layer, x1, y1, x2, y2):
    top.shapes(layers[layer]).insert(pya.Box(int(x1*1000), int(y1*1000), int(x2*1000), int(y2*1000)))
def label(txt, x, y):
    top.shapes(layers["text"]).insert(pya.Text(txt, pya.Trans(pya.Point(int(x*1000), int(y*1000)))))

# 12 um x 8 um compact first-placement template: PMOS on top, NMOS/read stacks below.
rect("nwell", 0.2, 4.7, 11.8, 7.8)
rect("metal1", 0.2, 7.55, 11.8, 7.8); label("VDD", 0.3, 7.6)
rect("metal1", 0.2, 0.2, 11.8, 0.45); label("VSS", 0.3, 0.25)

# Shared active fingers. Poly stripes crossing active represent the 10 transistor gates.
for x in (0.8, 2.2, 3.6, 5.0): rect("active", x, 5.2, x+0.9, 6.5)
for x in (0.8, 2.2, 3.6, 5.0, 6.6, 7.8, 9.0, 10.2): rect("active", x, 1.0, x+0.7, 3.7)
for x in (1.1, 2.5, 3.9, 5.3, 6.9, 8.1, 9.3, 10.5): rect("poly", x, 0.7, x+0.18, 6.9)

# M1 ports/route reservations.
for y, name in ((6.9,"BL"),(6.45,"BR"),(4.4,"WL"),(3.9,"RBL0"),(3.45,"RWL0"),(0.8,"RBL1"),(0.5,"RWL1")):
    rect("metal1", 0.2, y, 11.8, y+0.18); label(name, 0.3, y+0.02)
label("6T LATCH", 1.0, 4.9); label("WRITE", 5.8, 4.9); label("READ0", 8.0, 4.9); label("READ1", 9.8, 4.9)
label("GF180 10T 2R SRAM — initial compact placement floorplan", 0.3, 8.05)
layout.write("/home/srimanth/cache_tile/layout/gf180_10t_dualread_floorplan.gds")
