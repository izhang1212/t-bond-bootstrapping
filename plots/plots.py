"""
Plot the bootstrapped zero curve, coloring the curve by the instrument that
determined each region: the short end up to the last bill node (bills) and the
long end out to the final bond (coupon bonds). Node markers match those colors.
"""

import matplotlib
matplotlib.use("Agg")          # write to file, no display needed
import matplotlib.pyplot as plt

BILL_COLOR = "#1f6feb"
BOND_COLOR = "#e8590c"


def plot_curve(curve, bills, bonds, out_path):
    bill_times = sorted(curve.time(b.maturity) for b in bills)
    bond_times = sorted(curve.time(b.maturity) for b in bonds)
    boundary = max(bill_times)                 # last bill node = the color split
    start, end = min(bill_times), max(bond_times)

    n = 400
    ts = [start + (end - start) * i / n for i in range(n + 1)]
    bill_ts = [t for t in ts if t <= boundary]
    bond_ts = [t for t in ts if t >= boundary]  # overlap at boundary joins the lines

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.plot(bill_ts, [curve.zero(t) * 100 for t in bill_ts],
            color=BILL_COLOR, lw=2.2, label="Bills (short end)")
    ax.plot(bond_ts, [curve.zero(t) * 100 for t in bond_ts],
            color=BOND_COLOR, lw=2.2, label="Coupon bonds (long end)")

    ax.scatter(bill_times, [curve.zero(t) * 100 for t in bill_times],
               color=BILL_COLOR, zorder=5, s=45)
    ax.scatter(bond_times, [curve.zero(t) * 100 for t in bond_times],
               color=BOND_COLOR, zorder=5, s=45)

    ax.set_xlabel("Maturity (years)")
    ax.set_ylabel("Continuously compounded zero rate (%)")
    ax.set_title("Treasury zero curve - bootstrapped from Hull Table 4.3")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)