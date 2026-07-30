# Return accured interest and define the clean <-> cash price relationship
    # cash price = clean price + accured interest

from conventions import dates

# Given a bond, give current accured interest at now (valuation) date
def accrued_interest(bond, valuation):
    yf = dates.accrued_year_fraction(valuation, bond.maturity, bond.frequency)
    return bond.coupon_rate * bond.face * yf

# Return clean price given cash price
def clean_from_cash(cash_price, bond, valuation):
    return cash_price - accrued_interest(bond, valuation)

# Return cash price from clean price
def cash_from_clean(clean_price, bond, valuation):
    return clean_price + accrued_interest(bond, valuation)