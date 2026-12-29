#!/usr/bin/env python3
"""Plot a telemetry CSV exported by the scheduler itself.

This does not re-implement the plant or the controller. It reads the CSV that
`./build/rtos_scheduler --csv ...` wrote, so the picture is the run, not a
second model of it. The default run is a simulation of the thermal plant in
src/thermal_model.c, not captured hardware data.

    make
    ./build/rtos_scheduler --duration 16000 --csv docs/figures/telemetry.csv --quiet
    python3 tools/plot_telemetry.py            # needs matplotlib

Thresholds and the burst window below are the defaults printed by that run
(30/50/75 C, burst x6 from 6.0 s to 9.5 s); pass --no-annotations if you
exported a run with different options.
"""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", type=Path, default=ROOT / "docs/figures/telemetry.csv")
    ap.add_argument("--out", type=Path, default=ROOT / "docs/figures/thermal_run.png")
    ap.add_argument("--no-annotations", action="store_true")
    args = ap.parse_args()

    rows = list(csv.DictReader(args.csv.open()))
    if not rows:
        raise SystemExit(f"no rows in {args.csv}")
    t = [int(r["elapsed_ms"]) / 1000.0 for r in rows]
    raw = [float(r["raw_c"]) for r in rows]
    filt = [float(r["filtered_c"]) for r in rows]
    duty = [float(r["duty_pct"]) for r in rows]

    fig, (ax, ax2) = plt.subplots(2, 1, sharex=True, figsize=(9, 5.2),
                                  gridspec_kw={"height_ratios": [3, 1.4]})
    if not args.no_annotations:
        ax.axvspan(6.0, 9.5, color="orange", alpha=0.12)
        ax.text(7.75, max(raw) - 2, "workload burst x6\n(6.0 to 9.5 s)",
                ha="center", va="top", fontsize=8, color="#7a4a00")
        for y, label in [(30, "LOW 30 C"), (50, "HIGH 50 C"), (75, "critical 75 C")]:
            ax.axhline(y, color="0.6", lw=0.8, ls="--")
            ax.text(t[-1], y + 0.7, label, ha="right", fontsize=8, color="0.35")
    ax.plot(t, raw, lw=0.9, color="0.65", label="raw sensor sample")
    ax.plot(t, filt, lw=1.8, color="#1f4e79", label="EMA filtered (alpha 0.35)")
    ax.set_ylabel("temperature (C)")
    ax.set_title("Default run, simulated thermal plant (not hardware data)\n"
                 f"peak filtered {max(filt):.1f} C, {len(rows)} samples at 200 ms",
                 fontsize=10, loc="left")
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=8, loc="upper left")

    ax2.step(t, duty, where="post", color="#c55a11", lw=1.8)
    ax2.set_yticks([0, 40, 70, 100])
    ax2.set_ylim(-8, 112)
    ax2.set_ylabel("fan duty (%)")
    ax2.set_xlabel("time (s)")
    ax2.grid(alpha=0.25)

    fig.tight_layout()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=180)
    print(f"wrote {args.out} from {len(rows)} rows, peak filtered {max(filt):.2f} C")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
