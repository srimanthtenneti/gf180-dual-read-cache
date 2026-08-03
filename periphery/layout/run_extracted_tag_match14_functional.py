#!/usr/bin/env python3
"""Run match, one-bit mismatch, and invalid tests on the LVS-extracted tag leaf."""

from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
PDK = Path("/home/srimanth/.volare/volare/ciel/gf180mcu/versions/78f0ccbb45a0d560890540a1ebc5ccf4d8370c70/gf180mcuD")
EXTRACTED = HERE / "signoff_tag_match14_lvs/gf180_cache_tag_match14.cir"
DECK = HERE / "generated_extracted_tag_match14_functional.spice"
LOG = HERE / "extracted_tag_match14_functional.log"
DATA = HERE / "extracted_tag_match14_functional.dat"


def extracted_pins():
    text = EXTRACTED.read_text().splitlines()
    tokens = []
    active = False
    for line in text:
        if line.upper().startswith(".SUBCKT GF180_CACHE_TAG_MATCH14"):
            tokens.extend(line.split()[2:])
            active = True
        elif active and line.startswith("+"):
            tokens.extend(line[1:].split())
        elif active:
            break
    return tokens


def main():
    pins = extracted_pins()
    pattern = 0x2A5A
    lines = [
        ".title Extracted GF180 tag comparator functional test: SS -25C 3.3V",
        f".include {EXTRACTED}",
        f".include {PDK}/libs.tech/ngspice/design.ngspice",
        f".lib {PDK}/libs.tech/ngspice/sm141064.ngspice nfet_03v3_s",
        f".lib {PDK}/libs.tech/ngspice/sm141064.ngspice pfet_03v3_s",
        f".lib {PDK}/libs.tech/ngspice/sm141064.ngspice noise_corner",
        ".temp -25", "Vvdd vdd 0 3.3",
        "Vpch pch_n 0 PWL(0 0 .35n 0 .40n 3.3 1.20n 3.3 1.25n 0 1.65n 0 1.70n 3.3 2.50n 3.3 2.55n 0 2.95n 0 3.00n 3.3 3.8n 3.3)",
        "Veval eval 0 PWL(0 0 .45n 0 .50n 3.3 1.15n 3.3 1.20n 0 1.75n 0 1.80n 3.3 2.45n 3.3 2.50n 0 3.05n 0 3.10n 3.3 3.75n 3.3 3.8n 0)",
        "Vvalid valid_n 0 PWL(0 0 2.80n 0 2.85n 3.3 3.8n 3.3)",
    ]
    for bit in range(14):
        value = (pattern >> bit) & 1
        lines.append(f"Vst{bit} st{bit} 0 {3.3 if value else 0}")
        lines.append(f"Vstb{bit} stb{bit} 0 {0 if value else 3.3}")
        if bit == 0:
            q0 = 3.3 if value else 0
            q1 = 0 if value else 3.3
            lines.append(f"Vq{bit} q{bit} 0 PWL(0 {q0} 1.45n {q0} 1.50n {q1} 3.8n {q1})")
            lines.append(f"Vqb{bit} qb{bit} 0 PWL(0 {q1} 1.45n {q1} 1.50n {q0} 3.8n {q0})")
        else:
            lines.append(f"Vq{bit} q{bit} 0 {3.3 if value else 0}")
            lines.append(f"Vqb{bit} qb{bit} 0 {0 if value else 3.3}")
    lines += [
        "Xtag " + " ".join("0" if pin == "vss" else pin for pin in pins)
        + " gf180_cache_tag_match14",
        "Chit hit 0 40f", "Chitn hit_n 0 40f",
        ".control", "set noaskquit", "tran 0.5p 3.8n",
        "meas tran match_hit find v(hit) at=1.00n",
        "meas tran mismatch_hit find v(hit) at=2.43n",
        "meas tran invalid_hit find v(hit) at=3.60n",
        "meas tran mismatch_delay trig v(eval) val=1.65 rise=2 targ v(hit) val=1.65 fall=1",
        f"wrdata {DATA} time v(pch_n) v(eval) v(valid_n) v(hit) v(hit_n)",
        "quit", ".endc", ".end",
    ]
    DECK.write_text("\n".join(lines) + "\n")
    result = subprocess.run(["ngspice", "-b", "-o", str(LOG), str(DECK)], check=False)
    text = LOG.read_text()
    print(text)
    required = {
        name: float(value)
        for name, value in re.findall(r"(match_hit|mismatch_hit|invalid_hit|mismatch_delay)\s*=\s*([-+0-9.eE]+)", text)
    }
    passed = (result.returncode == 0 and required.get("match_hit", 0) > 2.97
              and required.get("mismatch_hit", 3.3) < .33
              and required.get("invalid_hit", 3.3) < .33
              and required.get("mismatch_delay", 1) > 0)
    print(f"functional_pass={passed} measurements={required}")
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
