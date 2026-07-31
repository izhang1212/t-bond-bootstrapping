# Given a list of deliverable bonds, find the cheapest-to-deliver bond so that
    # cost of delivery = quoted price - (most recent settlement price * conversion rate)
# is minimized

from futures.conversion_factor import conversion_factor

# Iterate over each bond, and update the one with the lowest cost to deliver
def cheapest_to_deliver(deliverables, settlement_price, delivery_date):
    best = None
    best_cost = None
    for bond in deliverables:
        # get conversion rate of each bond
        cf = conversion_factor(bond, delivery_date)
        cost = bond.price - settlement_price * cf
        if best_cost is None or cost < best_cost:
            best = bond
            best_cost = cost
    return best