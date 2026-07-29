"""
Build the curve from seed data, print the bootstrapped nodes, and write the
zero-curve plot to output/. output/ is wiped and repopulated on every run, so it
only ever holds the current run's artifacts.
"""

import os
import shutil

from bootstrapping.engine import build_curve
from plots import plots
from data import seed_data

OUTPUT_DIR = "output"


def reset_output():
    if os.path.isdir(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR)


def main():
    reset_output()
    curve = build_curve()

    print("Bootstrapped zero curve (ACT/365F axis):")
    print(f"{'maturity':>12}  {'t (yrs)':>8}  {'zero %':>8}")
    for inst in seed_data.BILLS + seed_data.BONDS:
        t = curve.time(inst.maturity)
        print(f"{inst.maturity!s:>12}  {t:8.4f}  {curve.zero(t) * 100:8.4f}")

    out_path = os.path.join(OUTPUT_DIR, "zero_curve.png")
    plots.plot_curve(curve, seed_data.BILLS, seed_data.BONDS, out_path)
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()