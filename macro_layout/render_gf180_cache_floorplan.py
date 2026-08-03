#!/usr/bin/env python3
"""Render the GF180 four-way local-cache floorplan using the PDK palette."""

from pathlib import Path
import pya


HERE = Path(__file__).resolve().parent
GDS = HERE / "gf180_cache_4way_2r_local_tile_floorplan.gds"
PNG = HERE / "gf180_cache_4way_2r_local_tile_floorplan.png"
LYP = Path(
    "/home/srimanth/.volare/volare/ciel/gf180mcu/versions/"
    "78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD/"
    "libs.tech/klayout/tech/gf180mcu.lyp"
)
app = pya.Application.instance()
window = app.main_window()
window.load_layout(str(GDS), 0)
view = window.current_view()
view.load_layer_props(str(LYP))
for layer_prop in view.each_layer():
    if layer_prop.source_layer == 63:
        layer_prop.visible = False
view.max_hier()
view.zoom_fit()
view.save_image(str(PNG), 2200, 3000)
print(f"wrote {PNG}")
app.exit(0)
