# Return accured interest and define the clean <-> cash price relationship
    # cash price = clean price + accured interest

from conventions import dates

# Given a bond, give current accured interest at now (valuation) date
from conventions import dates


def accrued_interest(bond, settlement):
    yf = dates.accrued_year_fraction(settlement, bond.maturity, bond.frequency)
    return bond.coupon_rate * bond.principal * yf


def clean_from_cash(cash_price, bond, settlement):
    return cash_price - accrued_interest(bond, settlement)


def cash_from_clean(clean_price, bond, settlement):
    return clean_price + accrued_interest(bond, settlement)