# 10T dual-read cell characterization plan

The initial matrix is 27 pre-layout points:

* SS at -25 C, TT at 25 C, FF at 125 C
* VDD = 1.62 V, 1.80 V, 1.98 V
* RC-typical, R-max, and C-max estimated loads

The measured quantities are read delay and swing for both read ports, read
disturb on Q/QB, write time, hold/read/write margins, and leakage. After the
Magic layout is extracted, the estimated loads are replaced by extracted
RC and coupling capacitance. Monte Carlo is then run at the critical points
with global process and local mismatch enabled.

Generate the sweep manifest with:

```sh
python3 run_characterization.py
```
