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

from pricing.accrued import accrued_interest
from conventions import dates
from futures.conversion_factor import conversion_factor
from futures import engine as futures_engine


def print_futures(curve):
    delivery = seed_data.DELIVERY_DATE
    settle = seed_data.SETTLEMENT_FUTURES_PRICE

    print(f"\nBond futures contract  (delivery {delivery}, settlement price {settle:.2f})")
    print("deliverable set:")
    print(f"  {'bond':>16}  {'quoted':>7}  {'conv.factor':>11}  {'delivery cost':>13}")
    for b in seed_data.DELIVERABLES:
        cf = conversion_factor(b, delivery)
        cost = b.price - settle * cf
        label = f"{b.coupon_rate * 100:.0f}% {b.maturity}"
        print(f"  {label:>16}  {b.price:7.2f}  {cf:11.4f}  {cost:13.3f}")

    result = futures_engine.run(curve, seed_data.DELIVERABLES, settle, delivery)
    ctd = result["ctd"]

    # breakdown of the futures-price flow for the CTD (Hull Example 6.2)
    cash_today = ctd.price + accrued_interest(ctd, curve.valuation)
    coupon = ctd.coupon_rate * ctd.principal / ctd.frequency
    pv_coupons = 0.0
    for d in dates.coupon_schedule(ctd.maturity, ctd.frequency, curve.valuation):
        if curve.valuation < d <= delivery:
            pv_coupons += coupon * curve.df_at(d)
    forward_cash = (cash_today - pv_coupons) / curve.df_at(delivery)
    accrued_delivery = accrued_interest(ctd, delivery)
    cf = result["ctd_conversion_factor"]

    print(f"\ncheapest-to-deliver: {ctd.coupon_rate * 100:.0f}% maturing {ctd.maturity}")
    print("futures price flow:")
    print(f"  cash price today          = {cash_today:10.4f}")
    print(f"  - PV coupons pre-delivery = {pv_coupons:10.4f}")
    print(f"  forward cash price        = {forward_cash:10.4f}")
    print(f"  - accrued at delivery     = {accrued_delivery:10.4f}")
    print(f"  quoted (before cf)        = {forward_cash - accrued_delivery:10.4f}")
    print(f"  / conversion factor       = {cf:10.4f}")
    print(f"  theoretical futures price = {result['theoretical_futures_price']:10.4f}")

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

    # 6-8. bond futures: CTD selection, its conversion factor, then the futures price
    delivery = seed_data.DELIVERY_DATE
    settle = seed_data.SETTLEMENT_FUTURES_PRICE
    futures_result = futures_engine.run(curve, seed_data.DELIVERABLES, settle, delivery)
    ctd = futures_result["ctd"]

    plots.plot_ctd_selection(seed_data.DELIVERABLES, settle, delivery,
                             os.path.join(OUTPUT_DIR, "6.CTD_Selection.png"))
    plots.plot_conversion_factor(ctd, delivery,
                                 os.path.join(OUTPUT_DIR, "7.Conversion_Factor.png"))
    plots.plot_futures_price(ctd, ctd.price, curve, delivery,
                             os.path.join(OUTPUT_DIR, "8.Futures_Price.png"))

    print(f"chosen bond for bootstrap plot: {chosen.coupon_rate * 100:.0f}% maturing {chosen.maturity}")
    print(f"wrote {len(os.listdir(OUTPUT_DIR))} plots to", OUTPUT_DIR)
    for name in sorted(os.listdir(OUTPUT_DIR)):
        print("  ", name)

    print_futures(curve)

if __name__ == "__main__":
    main()