# Daycount conventions, each returning a year fraction 
from datetime import date

# Actual/360; used by T-bill MM / Discount rate quote convention
def act_360(d1, d2):
    return (d2 - d1).days / 360.0

# Actaul/365 Fixed; discounting time axis for curve
def act_365f(d1, d2):
    return (d2 - d1).days / 365.0

# Actual/Actual year fraction (accured interest within one coupon period)
def act_act_icma(settlement, period_start, period_end, frequency):
    # now -> period end / total period time = accured interest time
    period_fraction = (settlement - period_start).days / (period_end - period_start).days
    return period_fraction / frequency

# 30/360; used by corporate/agency bonds
def thirty_360(d1, d2):
    d1d = min(d1.day, 30)
    d2d = 30 if (d1d == 30 and d2.day == 31) else d2.day
    return (360 * (d2.year - d1.year)
            + 30 * (d2.month - d1.month)
            + (d2d - d1d)) / 360.0