# Strip coupon bonds in ascending order
    # Every coupon before maturity is discounted off zeros already known on teh curve
    # Final payment (coupon + face) is assumed to be the only unknown
    # Solve using sum[c_i*exp(df_i * t_i)] + (face + c_n*exp(df_n * n)) = Bond Price

from conventions import compounding, dates


def strip_bonds(curve, bonds):
    # Strip each bond in bonds in ascending order of maturity, bootstrapping curve in order
    for bond in sorted(bonds, key=lambda b: b.maturity):
        # Find price of individual coupon 
        coupon = bond.coupon_rate * bond.principal / bond.frequency

        # coupon payment dates strictly after the valuation date
        coupons = []
        for d in dates.coupon_schedule(bond.maturity, bond.frequency, curve.valuation):
            if d > curve.valuation:
                coupons.append(d)

        # known coupons discounted off zeros already solved
        pv_known = sum(coupon * curve.df_at(d) for d in coupons[:-1])

        # final payment (coupon + face) is the only unknown -> solve for final discount factor
            # Final CF = Price - PV(Known Coupons) -> e^-rate * t = (Price - PV(known)) / (Final Coupon Payment)
            # Where final coupon payment = single coupon + bond principal
        df_maturity = (bond.price - pv_known) / (coupon + bond.principal)

        # back out the zero R and add it to curve
        t = curve.time(bond.maturity)
        curve.add_node(t, compounding.zero_from_df(df_maturity, t))