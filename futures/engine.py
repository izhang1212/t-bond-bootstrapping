# Process:
    # 1. Find the CTD bond from current settlement price
    # 2. Feed that bond into quoted futures price to find the quoted futures price of that bond

from futures.ctd import cheapest_to_deliver
from futures.conversion_factor import conversion_factor
from futures.futures_price import quoted_futures_price


def run(curve, deliverables, settlement_price, delivery_date):
    ctd = cheapest_to_deliver(deliverables, settlement_price, delivery_date)
    return {
        "ctd": ctd,
        "ctd_conversion_factor": conversion_factor(ctd, delivery_date),
        "theoretical_futures_price": quoted_futures_price(ctd, ctd.price, curve, delivery_date),
    }