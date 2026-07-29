# build zero curve from start to end
    # short end first (using bills)
    # strip coupon bonds in ascending maturity 

from bootstrapping.curve import ZeroCurve
from bootstrapping import bills, coupon_bonds
from data import seed_data


def build_curve():
    curve = ZeroCurve(seed_data.VALUATION)
    bills.add_bills(curve, seed_data.BILLS)
    coupon_bonds.strip_bonds(curve, seed_data.BONDS)
    return curve