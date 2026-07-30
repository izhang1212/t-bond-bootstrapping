# Return bond's cashflows

from dataclasses import dataclass
from datetime import date
from conventions import dates

@dataclass
class Bond:
    maturity: date
    coupon_rate: float      # annual, decimal
    frequency: int = 2      # coupons per year (semiannual)
    principal: float = 100.0

# (date, amount) for each payment after valuation date
def cashflows(bond, valuation):
    # Find coupon amount given coupon rate and freq
    coupon = bond.coupon_rate * bond.principal / bond.frequency

    # for each payment date after valuation, add to schedule
    schedule = []
    for d in dates.coupon_schedule(bond.maturity, bond.frequency, valuation):
        if d > valuation:
            schedule.append(d)

    # for each payment date, add (day, coupon payment)
    cashflows = []
    for d in schedule:
        cashflows.append((d, coupon))

    # Alter last coupon payment to include (coupon + principal)
    last_date, last_amount = cashflows[-1]
    cashflows[-1] = (last_date, last_amount + bond.principal)     # principal at maturity

    return cashflows