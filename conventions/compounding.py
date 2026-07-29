# Continous compounding
from math import exp, log

# Discount factor for a continously compounded zero rate over t years
def df_from_zero(zero_rate, t):
    return exp(-zero_rate * t)

# Continously compounded zero rate implied by a discount factor at t years
def zero_from_df(df, t):
    return -log(df) / t