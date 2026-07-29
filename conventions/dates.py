# Calendar structure for coupon bonds
    # Build the coupon schedule from real dates

from datetime import date
from conventions import daycount

# Shift date d by n months, clamping the day to the target month's length
def add_months(d, n):
    month_index = d.month - 1 + n
    year = d.year + month_index // 12
    month = month_index % 12 + 1
    if month in (1, 3, 5, 7, 8, 10, 12):
        last = 31
    elif month == 2:
        last = 29 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 28
    else:
        last = 30
    return date(year, month, min(d.day, last))

# Coupon dates anchored to maturuity, stepped backward by 12/freq months
def coupon_schedule(maturity, frequency, on_or_after):
    step = 12 // frequency
    out = []
    k = 0
    d = maturity
    while d >= on_or_after:
        out.append(d)
        k += 1
        d = add_months(maturity, -step * k)
    return sorted(out)

# Coupon dates settlement: (period_start, period_end); walks back from maturity
def prev_next_coupon(settlement, maturity, frequency):
    step = 12 // frequency
    period_end = maturity
    k = 1
    prev = add_months(maturity, -step * k)
    while prev > settlement:
        period_end = prev
        k += 1
        prev = add_months(maturity, -step * k)
    return prev, period_end

# Discounting time in years from valuation to date d (using ACT/365F DC)
def time_to(valuation, d):
    return daycount.act_365f(valuation, d)

# ACT/ACT accural fraction for the coupon period around settlement
def accrued_year_fraction(settlement, maturity, frequency):
    period_start, period_end = prev_next_coupon(settlement, maturity, frequency)
    return daycount.act_act_icma(settlement, period_start, period_end, frequency)