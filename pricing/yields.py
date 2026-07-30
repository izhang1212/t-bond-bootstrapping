# Find bond yield and par yield, both continously compounded

from math import exp
from conventions import dates
from pricing import bond as bond_mod

# Bond yield: single rate y solving sum(c_i * exp(-y * t_i)) = price
    # No closed form, so guess until correct
def bond_yield(bond, price, valuation, guess=0.05, tol=1e-10, max_iter=100):
    flows = []
    for d, amount in bond_mod.cashflows(bond, valuation):
        flows.append((dates.time_to(valuation, d), amount))

    y = guess
    for _ in range(max_iter):
        value = 0.0
        deriv = 0.0
        for t, c in flows:
            value += c * exp(-y * t)
            deriv += -t * c * exp(-y * t)
        step = (value - price) / deriv
        y -= step
        if abs(step) < tol:
            break
    return y

# Par yield: The coupon rate that makes a bond of a given maturity price at par
    # The coupon c gives sum(c_i * exp(-r_i * t_i)) = price
    # Divide c by bond principal to get coupon rate
def par_yield(maturity, curve, frequency=2):
    dfs = []
    for d in dates.coupon_schedule(maturity, frequency, curve.valuation):
        if d > curve.valuation:
            dfs.append(curve.df_at(d))

    d_n = dfs[-1]

    total = 0.0
    for df in dfs:
        total += df

    return (1 - d_n) * frequency / total