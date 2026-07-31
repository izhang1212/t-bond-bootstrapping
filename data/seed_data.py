# Synthetic Treasury quotes for bootstrapping, on real dates 

from dataclasses import dataclass
from datetime import date


@dataclass
class Bill:
    maturity: date
    price: float          # clean, per `face`
    principal: float = 100.0


@dataclass
class CouponBond:
    maturity: date
    coupon_rate: float    # annual, decimal
    price: float          # clean quote, per `face`
    frequency: int = 2    # semiannual
    principal: float = 100.0

# --- Bond futures contract (Hull Ch 6) ---
# A deliverable is a bond plus its quoted clean price -> reuse CouponBond.
# Conversion factors are computed (futures/conversion_factor.py), not stored.
DELIVERY_DATE = date(2026, 9, 28)          # ~270 days out, mid coupon period
SETTLEMENT_FUTURES_PRICE = 100.00          # the one quoted futures price we are handed

DELIVERABLES = [
    CouponBond(date(2041, 7, 1), 0.12, 118.00),
    CouponBond(date(2042, 1, 1), 0.08, 88.00),
    CouponBond(date(2040, 1, 1), 0.10, 102.00),
]

VALUATION = date(2026, 1, 1)

# Short end: zero-coupon bills (<= 1 year), matching the real bill tenors.
BILLS = [
    Bill(date(2026, 2, 1), 99.16),   # ~1 month
    Bill(date(2026, 3, 1), 98.36),   # ~2 months
    Bill(date(2026, 4, 1), 97.50),   # 3 months   
    Bill(date(2026, 7, 1), 94.90),   # 6 months   
    Bill(date(2026, 10, 1), 92.40),   # 9 months   
    Bill(date(2027, 1, 1), 90.00),   # 1 year     
]

# Coupon bonds, semiannual, one every 6 months from 1.5y to 5y.
BONDS = [
    CouponBond(date(2027, 7, 1), 0.08, 96.00),    # 1.5y  (Hull)
    CouponBond(date(2028, 1, 1), 0.12, 101.60),   # 2.0y  (Hull)
    CouponBond(date(2028, 7, 1), 0.11, 99.75),    # 2.5y
    CouponBond(date(2029, 1, 1), 0.11, 99.55),    # 3.0y
    CouponBond(date(2029, 7, 1), 0.11, 99.34),    # 3.5y
    CouponBond(date(2030, 1, 1), 0.11, 99.12),    # 4.0y
    CouponBond(date(2030, 7, 1), 0.11, 98.90),    # 4.5y
    CouponBond(date(2031, 1, 1), 0.11, 98.68),    # 5.0y
]