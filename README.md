# t-bond-bootstrapping 

## Overview

**Inspiration**: Hull's *Options, Futures, and Other Derivatives* — Chapter 4's worked examples on bootstrapping a Treasury zero curve and pricing a bond off it, and Chapter 6's bond futures example. The one deliberate departure from the book: Hull's futures-price example discounts off a single flat assumed rate, since at that point in the book no curve has been built yet. Here, the curve *has* been built (Chapter 4's own result), so the futures-price step discounts real coupon cash flows off it instead of assuming a flat rate — the futures price responds to whatever curve the bills and bonds actually produce, not a fixed number.

**Goal**: Learn fixed-income math and concepts (bootstrapping, bond pricing, quoted futures)via Hull book, and then implement what I learned in an end-to-end program so each concept can be understood well enough to produce actaul numbers for given inputs.

**Process**: An end-to-end bond pipeline, each stage feeding the next:

1. Raw synthetic Treasury quotes
2. Bootstrapped zero curve
3. Pricing an arbitrary bond off that curve
4. Valuing a bond futures contract on top of it

Every stage is also rendered as a step-by-step "process" plot — known inputs, Hull's formula, the plugged-in numbers, the result — the way the textbook walks through a worked example, so the math is visible, not just the final number. Nothing in the plots is hardcoded: change a price or add a bond and every downstream number and plot updates with it.

## Sections

### Curve Stripping / Bootstrapping

Builds a continuously-compounded zero curve from synthetic Treasury quotes, following Hull's bootstrap method: work outward from the shortest maturity, so that every rate needed to price the next instrument has already been solved on the curve. Between solved nodes the curve interpolates linearly on the zero rate; beyond either end it's held flat.

**T-Bills**: Zero-coupon, so no bootstrapping algebra is needed — each bill's price directly gives its discount factor (`price / principal`), and the continuously compounded zero rate is backed out with `-ln(df) / t`.

**T-Bonds**: Coupon bonds are stripped in ascending order of maturity. Every coupon before maturity is discounted off zero rates already on the curve; the final payment (coupon + principal) is the only unknown, so its discount factor is solved directly from `price = PV(known coupons) + (final coupon + principal) * DF`, and the zero rate follows from that discount factor.

### Pricing

Once the curve exists, any bond — not just the ones used to build it — can be priced off it.

**Cash & clean price**: Every remaining cash flow is discounted off the curve and summed to a cash (dirty) price; subtracting accrued interest gives the clean (quoted) price — the one actually seen in market quotes.

**Accrued interest**: A bond is usually bought mid-coupon-period, so part of the next coupon has already been earned by the seller. Accrued interest is that earned-but-unpaid slice — coupon payment × (days since the last coupon / days in the current coupon period) — using the ACT/ACT ICMA day-count convention.

**Yield**: A bond's continuously-compounded yield can also be solved for (Newton-Raphson on the single rate that reproduces its price), along with the par yield for a given maturity — the coupon rate that would make a bond of that maturity trade at par off the curve.

### Bond Futures

Hull Chapter 6. Three pieces, each feeding the next:

**Cheapest-to-deliver (CTD)**: For every bond in the "deliverable" set, cost of delivery = quoted price − settlement price × conversion factor. Accrued interest cancels out of this comparison (it's embedded on both sides). We find the conversion factor of each bond in the set, and we return whichever bond minimizes that cost.

**Conversion factor**: The CME's standardized comparison: reprice the bond as if it yielded a flat 6% (not off our curve), subtract accrued interest, divide by principal. Deliberately a simplification of the exchange's own rule (no yield curve, no rounding of maturity to the nearest quarter-year).

**Futures price**: Hull's six-step flow, but using the bootstrapped curve in place of Hull's flat assumed rate: cash price today (quoted + accrued) → subtract the PV of coupons paid before delivery → divide by the delivery discount factor for the forward cash price → subtract accrued interest at delivery → divide by the CTD's conversion factor for the theoretical quoted futures price.

## Output

1. **Zero curve** — the full bootstrapped curve, bills and bonds on one chart.
2. **Bootstrapping process** — one coupon bond (chosen at random each run) stripped step by step: known rates, the pricing equation, and the solved zero rate.
3. **Pricing: zero rates** — a priced bond's cash flows and the zero rate read off the curve for each.
4. **Pricing: discounting to cash** — those cash flows discounted and summed to a cash price.
5. **Pricing: accrued & clean price** — accrued interest and the resulting clean price.
6. **CTD selection** — the deliverable set's delivery costs and the cheapest-to-deliver bond.
7. **Conversion factor** — the CTD's conversion factor derived from Hull's flat-6% valuation.
8. **Futures price** — the full six-step flow to the theoretical quoted futures price.