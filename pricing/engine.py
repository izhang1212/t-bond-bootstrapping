# Price a bond

from pricing import price, yields

# Given a bond, report cash price, clean price, and yield
def price_report(bond, curve):
    cash = price.cash_price(bond, curve)
    return {
        "cash_price": cash,
        "clean_price": price.clean_price(bond, curve),
        "yield": yields.bond_yield(bond, cash, curve.valuation),
    }

# Build par yield curve for bond
def par_yield_curve(curve, maturities, frequency=2):
    result = []
    for m in maturities:
        result.append((m, yields.par_yield(m, curve, frequency)))
    return result