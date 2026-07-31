# cash price today = quoted price + accrued interest today
# forward cash price = (cash today - PV of remaining coupons) / Discounted delivery
# quoted futures = (forward cash price - accrued at delivery) / conversion factor

from conventions import dates
from pricing.accrued import accrued_interest
from futures.conversion_factor import conversion_factor

# Assuming we have the CTD bond and quoted price
def quoted_futures_price(bond, quoted_price, curve, delivery_date):
    # cash price today
    cash_today = quoted_price + accrued_interest(bond, curve.valuation)

    # get coupon payment amount
    coupon = bond.coupon_rate * bond.principal / bond.frequency
    # Find present value of remaining coupons discounted using yield curve defined
    pv_coupons = 0.0
    for d in dates.coupon_schedule(bond.maturity, bond.frequency, curve.valuation):
        if curve.valuation < d <= delivery_date:
            pv_coupons += coupon * curve.df_at(d)

    # forward cash = how much it is worth today - PV of remaining coupons (discounted to today)
    forward_cash = (cash_today - pv_coupons) / curve.df_at(delivery_date)

    # Find accrued interest at delivery date
    accrued_delivery = accrued_interest(bond, delivery_date)

    # get conversion factor
    cf = conversion_factor(bond, delivery_date)

    # return quoted futures = (forward cash - accrued delivery) / conversion rate
    return (forward_cash - accrued_delivery) / cf