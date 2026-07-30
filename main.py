"""
Build the curve, then write the zero-curve plot and the process figures to
output/. output/ is wiped and repopulated on every run.

Plot 2 picks a random coupon bond and shows it being bootstrapped against the
rates solved before it. Plots 3-5 price one bond off the finished curve; that
bond's coupon dates are deliberately off the Jan/Jul grid so the valuation falls
mid-period and accrued interest is non-zero (otherwise clean = cash).
"""

import os
import random
import shutil
from datetime import date

from bootstrapping.engine import build_curve
from bootstrapping.curve import ZeroCurve
from bootstrapping import bills, coupon_bonds
from pricing.bond import Bond
from plots import plots
from data import seed_data

OUTPUT_DIR = "output"


def reset_output():
    if os.path.isdir(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR)


def curve_before(chosen):
    """Rebuild the curve with every instrument that matures before `chosen`."""
    partial = ZeroCurve(seed_data.VALUATION)
    bills.add_bills(partial, seed_data.BILLS)

    earlier = []
    for b in seed_data.BONDS:
        if b.maturity < chosen.maturity:
            earlier.append(b)
    coupon_bonds.strip_bonds(partial, earlier)
    return partial


def main():
    reset_output()
    curve = build_curve()

    # 1. the finished zero curve
    plots.plot_curve(curve, seed_data.BILLS, seed_data.BONDS,
                     os.path.join(OUTPUT_DIR, "1.Zero_Curve.png"))

    # 2. bootstrapping process for a randomly chosen coupon bond
    chosen = random.choice(seed_data.BONDS)
    plots.plot_bootstrap_process(curve_before(chosen), chosen,
                                 os.path.join(OUTPUT_DIR, "2.Bootstrapping_Process.png"))

    # 3-5. pricing process for an off-grid bond (mid-period -> accrued != 0)
    priced = Bond(date(2029, 4, 1), 0.09, frequency=2, principal=100.0)
    plots.plot_pricing_rates(priced, curve,
                             os.path.join(OUTPUT_DIR, "3.Pricing_Zero_Rates.png"))
    plots.plot_pricing_discounting(priced, curve,
                                   os.path.join(OUTPUT_DIR, "4.Pricing_Discounting_To_Cash.png"))
    plots.plot_pricing_cash_clean(priced, curve,
                                  os.path.join(OUTPUT_DIR, "5.Accrued_And_Clean_Price.png"))

    print(f"chosen bond for bootstrap plot: {chosen.coupon_rate * 100:.0f}% maturing {chosen.maturity}")
    print("wrote 5 plots to", OUTPUT_DIR)
    for name in sorted(os.listdir(OUTPUT_DIR)):
        print("  ", name)


if __name__ == "__main__":
    main()