#!/usr/bin/env python3
"""Build a physical GF180 four-way, dual-read 64x64 local-tile floorplan.

This is an assembly GDS made only from real transistor-level cells.  It is a
placement/floorplan milestone: the subcells listed in STATUS.md are signed
off, while top-level bitline, sense, tag, write, and way-mux routing remains
to be completed before top-level LVS or extracted timing can be claimed.
"""

from pathlib import Path
import pya


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DBU = .001
OUT = HERE / "gf180_cache_4way_2r_local_tile_floorplan.gds"


def u(v):
    return int(round(v/DBU))


def import_gds(layout, path):
    layout.read(str(path))


def array(top, cell, x, y, dx, dy, nx, ny):
    top.insert(pya.CellInstArray(
        cell.cell_index(), pya.Trans(u(x), u(y)),
        pya.Vector(u(dx), 0), pya.Vector(0, u(dy)), nx, ny))


def build_way(layout, bitcell, sa, precharge, segments):
    name = "gf180_cache_way_64x64_2r_floorplan"
    top = layout.create_cell(name)
    # Port-0 decoder below and port-1 decoder above.  Each decoder is four
    # replicated 16-row segments, preserving short local predecode trunks.
    for port_y in (0.0, 1160.0):
        for seg, cell in enumerate(segments):
            top.insert(pya.CellInstArray(cell.cell_index(),
                                        pya.Trans(u(5.0+190.0*seg), u(port_y))))

    array_x, array_y = 156.0, 480.0
    array(top, bitcell, array_x, array_y, 7.0, 9.28, 64, 64)

    # One 7 um-pitch precharge device per bitline and read port.
    array(top, precharge, array_x, 470.0, 7.0, 0.0, 64, 1)
    array(top, precharge, array_x, 1075.0, 7.0, 0.0, 64, 1)

    # 64 sense amplifiers per port, folded into four rows of sixteen so the
    # periphery stays within the 448 um data-array width.
    sa_x = 196.0
    array(top, sa, sa_x, 400.0, 24.0, 15.0, 16, 4)
    array(top, sa, sa_x, 1085.0, 24.0, 15.0, 16, 4)

    return top


def main():
    layout = pya.Layout()
    layout.dbu = DBU
    import_gds(layout, ROOT / "layout/gf180_10t_dualread_compact.gds")
    import_gds(layout, ROOT / "sense_amp/layout/gf180_se_latch_sa_compact.gds")
    import_gds(layout, ROOT / "periphery/layout/gf180_rbl_precharge.gds")
    import_gds(layout, ROOT / "periphery/layout/gf180_tg_way_mux_bit.gds")
    import_gds(layout, ROOT / "periphery/layout/gf180_cache_decoder16_segments.gds")

    bitcell = layout.cell("gf180_sram10t_2r_compact")
    sa = layout.cell("gf180_se_latch_sa_compact")
    precharge = layout.cell("gf180_rbl_precharge")
    mux = layout.cell("gf180_tg_way_mux_bit")
    segments = [layout.cell(f"gf180_cache_decoder16_seg{i}") for i in range(4)]
    if any(cell is None for cell in [bitcell, sa, precharge, mux, *segments]):
        raise RuntimeError("one or more signed-off physical leaf cells are missing")

    way = build_way(layout, bitcell, sa, precharge, segments)
    top = layout.create_cell("gf180_cache_4way_2r_local_tile_floorplan")
    # Symmetric 2x2 way placement limits the distance from any sensed way to
    # the central mux region compared with a four-way linear arrangement.
    for x, y in ((0, 100), (800, 100), (0, 1680), (800, 1680)):
        top.insert(pya.CellInstArray(way.cell_index(), pya.Trans(u(x), u(y))))

    # Two 64-bit post-sense mux banks.  Each is four rows of sixteen bit-slices.
    array(top, mux, 588.0, 10.0, 24.2, 19.0, 16, 4)
    array(top, mux, 588.0, 3260.0, 24.2, 19.0, 16, 4)

    boundary = layout.layer(63, 0)
    top.shapes(boundary).insert(pya.Box(0, 0, u(1570.0), u(3335.0)))
    layout.write(str(OUT))
    print(f"wrote {OUT}")
    print("top=gf180_cache_4way_2r_local_tile_floorplan")
    print("boundary_um=1570.000x3335.000 area_mm2=5.235950")
    print("data_capacity_bytes=2048 ways=4 read_ports=2 data_width_bits=64 rows=64")


if __name__ == "__main__":
    main()
