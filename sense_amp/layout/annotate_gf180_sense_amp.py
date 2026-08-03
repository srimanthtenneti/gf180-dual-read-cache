#!/usr/bin/env python3
"""Create presentation-only labeled views of the signoff GDS renders."""

from pathlib import Path

import matplotlib.pyplot as plt


HERE = Path(__file__).resolve().parent


def annotate_compact_sense_amp() -> None:
    image = plt.imread(HERE / "gf180_se_latch_sa_compact.png")
    height, width = image.shape[:2]
    fig, ax = plt.subplots(figsize=(17, 12), constrained_layout=True)
    ax.imshow(image)
    ax.set_title(
        "GF180 compact folded regenerative latch sense amplifier\n"
        "Final GDS view — 23.0 µm × 14.0 µm, 322.0 µm² (61.9% area recovery)",
        fontsize=18,
        pad=12,
    )
    bus_names = (
        "ntail (internal)", "snb (internal)", "sn (internal)", "dout_b",
        "dout", "sen", "rbl_ref", "rbl", "vdd", "vss",
    )
    y_top = 0.455 * height
    y_bottom = 0.795 * height
    for index, name in enumerate(bus_names):
        y = y_top + index * (y_bottom - y_top) / (len(bus_names) - 1)
        ax.text(
            0.020 * width,
            y,
            name,
            ha="left",
            va="center",
            fontsize=9,
            color="black",
            bbox={"boxstyle": "round,pad=0.18", "fc": "white", "ec": "#444", "alpha": 0.92},
        )
    ax.text(
        0.50 * width,
        0.055 * height,
        "two-finger PMOS row / common VDD n-well / M4 vertical drops",
        ha="center",
        fontsize=11,
        bbox={"boxstyle": "round,pad=0.3", "fc": "white", "ec": "#333", "alpha": 0.94},
    )
    ax.text(
        0.50 * width,
        0.300 * height,
        "NMOS row / six-finger 12 µm tail / M2 vertical drops",
        ha="center",
        fontsize=11,
        bbox={"boxstyle": "round,pad=0.3", "fc": "white", "ec": "#333", "alpha": 0.94},
    )
    ax.axis("off")
    output = HERE / "gf180_se_latch_sa_compact_annotated.png"
    fig.savefig(output, dpi=180, facecolor="white")
    plt.close(fig)
    print(f"wrote {output}")


def annotate_sense_amp() -> None:
    image = plt.imread(HERE / "gf180_se_latch_sa.png")
    height, width = image.shape[:2]
    fig, ax = plt.subplots(figsize=(18, 11.2), constrained_layout=True)
    ax.imshow(image)
    ax.set_title(
        "GF180 3.3 V single-ended regenerative latch sense amplifier\n"
        "Final GDS view — 11 transistors, 38.4 µm × 22.0 µm",
        fontsize=18,
        pad=12,
    )

    # KLayout's rasterizer preserves the ten evenly spaced M3 buses.  Labels
    # are presentation overlays only and never enter the signoff database.
    bus_names = (
        "ntail (internal)", "snb (internal)", "sn (internal)", "dout_b",
        "dout", "sen", "rbl_ref", "rbl", "vdd", "vss",
    )
    y_top = 0.624 * height
    y_bottom = 0.907 * height
    for index, name in enumerate(bus_names):
        y = y_top + index * (y_bottom - y_top) / (len(bus_names) - 1)
        ax.text(
            0.015 * width,
            y,
            name,
            ha="left",
            va="center",
            fontsize=9,
            color="black",
            bbox={"boxstyle": "round,pad=0.18", "fc": "white", "ec": "#444", "alpha": 0.92},
        )

    ax.text(
        0.50 * width,
        0.025 * height,
        "device order, left → right: output N/P  |  data sampler  |  latch N/P  |  tail  |  latch P/N  |  reference sampler  |  output P/N",
        ha="center",
        va="top",
        fontsize=11,
        color="black",
        bbox={"boxstyle": "round,pad=0.35", "fc": "white", "ec": "#333", "alpha": 0.94},
    )
    ax.axis("off")
    output = HERE / "gf180_se_latch_sa_annotated.png"
    fig.savefig(output, dpi=180, facecolor="white")
    plt.close(fig)
    print(f"wrote {output}")


def annotate_reference() -> None:
    image = plt.imread(HERE / "gf180_tracking_rbl_ref.png")
    height, width = image.shape[:2]
    fig, ax = plt.subplots(figsize=(12, 10), constrained_layout=True)
    ax.imshow(image)
    ax.set_title(
        "GF180 PVT-tracking replica read-bitline reference\n"
        "Final GDS view — 2 transistors, 8.5 µm × 7.0 µm",
        fontsize=17,
        pad=12,
    )
    bus_names = ("nref (internal)", "rbl_ref", "rwl", "vdd", "vss")
    y_top = 0.438 * height
    y_bottom = 0.875 * height
    for index, name in enumerate(bus_names):
        y = y_top + index * (y_bottom - y_top) / (len(bus_names) - 1)
        ax.text(
            0.025 * width,
            y,
            name,
            ha="left",
            va="center",
            fontsize=10,
            color="black",
            bbox={"boxstyle": "round,pad=0.2", "fc": "white", "ec": "#444", "alpha": 0.92},
        )
    ax.axis("off")
    output = HERE / "gf180_tracking_rbl_ref_annotated.png"
    fig.savefig(output, dpi=180, facecolor="white")
    plt.close(fig)
    print(f"wrote {output}")


annotate_compact_sense_amp()
annotate_sense_amp()
annotate_reference()
