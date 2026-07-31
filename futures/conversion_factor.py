# Calcuate conversion factor of a given bond
    # Assume all bonds are discounted at a flat 6% yield to give baseline comparison

from conventions import dates
from pricing.accrued import accrued_interest

# Set constant standard yield applied to all bonds
STANDARD_YIELD = 0.06

#
def conversion_factor(bond, reference_date):
    m = bond.frequency
    period_rate = STANDARD_YIELD / m
    # single coupon payment
    coupon = bond.coupon_rate * bond.principal / m

    # get number of remaining coupon dates
    coupon_dates = []
    for d in dates.coupon_schedule(bond.maturity, m, reference_date):
        if d > reference_date:
            coupon_dates.append(d)
    n = len(coupon_dates)

    # 
    price = 0.0
    for i in range(1, n + 1):
        price += coupon * (1 + period_rate) ** (-i)
    price += bond.principal * (1 + period_rate) ** (-n)

    # get accrued interest
    accrued = accrued_interest(bond, reference_date)

    # return
    return (price - accrued) / bond.principal