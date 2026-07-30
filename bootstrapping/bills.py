# Treasury Bills (used for short end of the curve) are zero-coupon
    # each price gives its discount factor directly

from conventions import compounding

# For each bill, add node to curve using t = bond maturity and df = bill price / bill face for direct rate
def add_bills(curve, bills):
    for bill in bills:
        t = curve.time(bill.maturity)
        df = bill.price / bill.principal
        curve.add_node(t, compounding.zero_from_df(df, t))