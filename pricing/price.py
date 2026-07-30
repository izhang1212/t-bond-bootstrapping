# Price the bond and give its cash & clean price
from pricing import bond as bond_mod
from pricing import accrued

# PV of the bond's cashflows off the curve = cash price
def cash_price(bond, curve):
    # Get array of bond's cashflows given a valuatoin date
    cashflows = bond_mod.cashflows(bond, curve.valuation)

    # For each cashflow, add discounted amount (using zero curve) to total to get price
        # bond price = sum(cashflows * discount)
    total = 0.0
    for d, amount in cashflows:
        total += amount * curve.df_at(d)
    return total

# Clean (quoted) price = cash price of the bond - accrued interest
def clean_price(bond, curve):
    return cash_price(bond, curve) - accrued.accrued_interest(bond, curve.valuation)