"""
Plots written to output/. Plot 1 is the bootstrapped zero curve; plots 2-5 are
"process" cards that walk through the math of one step: a real table of known
values, Hull's formula (general, then plugged in), and a highlighted result -
in that order, top to bottom, on a single rounded card.

Plot 2 shows a randomly chosen coupon bond being stripped: the zero rates
known up to that point (plus the new one being solved for, highlighted), the
pricing equation, and the solved zero R. Plots 3-5 show a bond being priced
off the finished curve: cash flows and zero rates, Hull's discounting sum
collapsed to a cash price, then the accrued-interest formula and the clean
price.

Long coupon/cash-flow lists are truncated to a first-few / ... / last-few
preview rather than enumerated in full - the point is the method, not a
transcript of every payment. Every card sizes itself to its own content, and
every number comes from whatever curve/bond the caller passes in.
"""

import random
import re
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["mathtext.fontset"] = "cm"

from conventions import compounding, dates
from pricing.bond import cashflows
from pricing.accrued import accrued_interest
from futures.conversion_factor import conversion_factor, STANDARD_YIELD

BILL_COLOR = "#1f6feb"
BOND_COLOR = "#e8590c"

HEADER_BG = "#d98a3d"
ACCENT = "#c9772f"
HILITE_BG = "#f3ddb8"
ROW_BG1 = "#ffffff"
ROW_BG2 = "#faf7f2"
CARD_BG = "#fbfaf8"
CARD_EC = "#e6e0d6"
GRID_EC = "#eee8de"
TEXT_DARK = "#2f2f2f"
TITLE_COLOR = "#3a3a3a"
NOTE_COLOR = "#8a8072"

FONT = 11
TITLE_FONT = 13
FORMULA_FONT = 16
RESULT_FONT = 21
NOTE_FONT = 11.5
LINE_MULT = 1.55
ROW_H = 0.40
ARROW_H = 0.5
CARD_PAD = 0.35
OUTER_MARGIN = 0.3
HEAD_GAP = 0.5
LINE_GAP = 0.22
CHAR_W = 0.1
PILL_PAD_H = 0.24
PILL_SCALE = 1.15
PILL_FIXED_PAD = 0.7
NOTE_WRAP = 78


# ---------------------------------------------------------------- helpers -----

def _visual_len(line):
    """Approximate rendered width of a line that may contain mathtext.
    Multi-line strings (wrapped notes) are sized by their widest line."""
    best = 0
    for part in line.split("\n"):
        s = re.sub(r"\\[a-zA-Z]+", "X", part)
        s = s.replace("{", "").replace("}", "").replace("$", "")
        best = max(best, len(s))
    return best


def _visual_width_in(line, fontsize):
    return _visual_len(line) * CHAR_W * (fontsize / FONT)


def _line_height(line, fontsize=FORMULA_FONT):
    n_lines = line.count("\n") + 1
    h = n_lines * fontsize * LINE_MULT / 72
    h += 0.45 * (fontsize / FORMULA_FONT) * (line.count("\\dfrac") + line.count("\\frac"))
    return h


def _note(text):
    """A plain-language caveat line: wrapped, smaller, italic, muted - visually
    distinct from the numbered formula steps around it."""
    return (textwrap.fill(text, width=NOTE_WRAP), "note")


def _truncate_rows(rows, keep_first=2, keep_last=1, threshold=6):
    """Long tables/term-lists become first-few / ... / last-few, the way a
    textbook would show a worked example rather than every payment."""
    n = len(rows)
    if n <= threshold:
        return list(rows), [False] * n
    ncols = len(rows[0])
    display = rows[:keep_first] + [["..."] * ncols] + rows[-keep_last:]
    mask = [False] * keep_first + [True] + [False] * keep_last
    return display, mask


def _truncate_spread(rows, each=2, threshold=6):
    """Long tables become a spread instead of a plain first/last preview:
    a couple of rows from the start, a couple from the middle, a couple
    from the end, so the reader sees the short end, the belly, and the
    long end of the schedule rather than just its two extremes."""
    n = len(rows)
    if n <= threshold:
        return list(rows), [False] * n
    ncols = len(rows[0])
    ellipsis_row = ["..."] * ncols
    mid_start = (n - each) // 2
    first, mid, last = rows[:each], rows[mid_start:mid_start + each], rows[-each:]
    display = first + [ellipsis_row] + mid + [ellipsis_row] + last
    mask = [False] * each + [True] + [False] * each + [True] + [False] * each
    return display, mask


def _draw_arrow(ax, x, y_top, y_bottom):
    ax.annotate("", xy=(x, y_bottom), xytext=(x, y_top),
                arrowprops=dict(arrowstyle="-|>", color=ACCENT, lw=2.2))


def _draw_table(ax, x0, y0, w, h, fig_w, fig_h, headers, rows, ell_mask, hi_mask, col_weights):
    bbox = [x0 / fig_w, y0 / fig_h, w / fig_w, h / fig_h]
    tbl = ax.table(cellText=rows, colLabels=headers, cellLoc="center",
                    bbox=bbox, colWidths=col_weights)
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(FONT)
    for (r, _c), cell in tbl.get_celld().items():
        cell.set_edgecolor(GRID_EC)
        cell.set_linewidth(0.8)
        if r == 0:
            cell.set_facecolor(HEADER_BG)
            cell.set_text_props(color="white", fontweight="bold")
        else:
            i = r - 1
            if ell_mask[i]:
                cell.set_facecolor(ROW_BG1)
                cell.set_text_props(color="#a49c8f")
            elif hi_mask[i]:
                cell.set_facecolor(HILITE_BG)
                cell.set_text_props(color=ACCENT, fontweight="bold")
            else:
                cell.set_facecolor(ROW_BG1 if i % 2 == 0 else ROW_BG2)
                cell.set_text_props(color=TEXT_DARK)
    return tbl


def _col_weights(headers, rows):
    n = len(headers)
    widths = []
    for c in range(n):
        w = len(str(headers[c]))
        for row in rows:
            w = max(w, len(str(row[c])))
        widths.append(w + 3)
    total = sum(widths)
    return [w / total for w in widths]


def _process_card(heading, out_path, headers, rows, extra_row=None,
                   highlight_final=False, formula_lines=None, result_text=None,
                   spread=False, highlight_mask=None):
    """A single rounded card: table -> (arrow) -> formula lines -> (arrow) ->
    highlighted result pill. Height and width are both derived from the
    actual content, so nothing overflows and nothing sits in dead space.

    highlight_mask: when the caller has already finalized exactly which rows
    to display (e.g. a hand-picked subset plus its own "..." row), pass a
    bool per row here and rows is used as-is, bypassing the automatic
    first/last truncation and extra_row/highlight_final logic below."""
    if highlight_mask is not None:
        disp_rows = [list(r) for r in rows]
        hi_mask = list(highlight_mask)
        ell_mask = [all(c == "..." for c in r) for r in disp_rows]
    else:
        if spread:
            disp_rows, ell_mask = _truncate_spread(rows)
        else:
            disp_rows, ell_mask = _truncate_rows(rows)
        hi_mask = [False] * len(disp_rows)
        if extra_row is not None:
            disp_rows = disp_rows + [list(extra_row)]
            ell_mask = ell_mask + [False]
            hi_mask = hi_mask + [True]
        elif highlight_final:
            hi_mask[-1] = True

    col_weights = _col_weights(headers, disp_rows)
    table_h = (len(disp_rows) + 1) * ROW_H

    # formula_lines entries are either a plain string (a formula step, rendered
    # big and bold-adjacent) or a (text, "note") tuple from _note() (a smaller,
    # muted, wrapped caveat) - normalize to (text, kind) pairs up front.
    raw_lines = formula_lines or []
    formula_lines = [l if isinstance(l, tuple) else (l, "formula") for l in raw_lines]

    def _fs(kind):
        return NOTE_FONT if kind == "note" else FORMULA_FONT

    formula_h = sum(_line_height(text, _fs(kind)) + LINE_GAP for text, kind in formula_lines)

    result_h = (RESULT_FONT * LINE_MULT / 72 + 2 * PILL_PAD_H) if result_text else 0.0

    n_arrows = 0
    if formula_lines or result_text:
        n_arrows += 1
    if formula_lines and result_text:
        n_arrows += 1

    content_h = table_h + formula_h + result_h + ARROW_H * n_arrows
    total_h = OUTER_MARGIN + HEAD_GAP + 2 * CARD_PAD + content_h + OUTER_MARGIN

    table_chars = sum(len(str(c)) for c in headers) + 3 * len(headers)
    table_w = table_chars * CHAR_W
    formula_w = max([_visual_width_in(text, _fs(kind)) for text, kind in formula_lines], default=0)
    # the pill itself is padded beyond the bare text (see PILL_SCALE/PILL_FIXED_PAD
    # below) - reserve that same padding here so a long plain-text result can't
    # render wider than the card that's supposed to contain it.
    result_w = (_visual_width_in(result_text, RESULT_FONT) * PILL_SCALE + PILL_FIXED_PAD
                if result_text else 0)
    heading_w = _visual_width_in(heading, TITLE_FONT)
    content_w = max(table_w, formula_w, result_w, heading_w)
    fig_w = max(6.3, min(13.0, content_w + 2 * CARD_PAD + 2 * OUTER_MARGIN))

    fig = plt.figure(figsize=(fig_w, total_h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.set_xlim(0, fig_w)
    ax.set_ylim(0, total_h)

    y = total_h - OUTER_MARGIN
    ax.text(fig_w / 2, y, heading, ha="center", va="top",
             fontsize=TITLE_FONT, fontweight="medium", color=TITLE_COLOR)
    y -= HEAD_GAP

    card_top = y
    card_bottom = OUTER_MARGIN
    card = FancyBboxPatch((OUTER_MARGIN, card_bottom),
                           fig_w - 2 * OUTER_MARGIN, card_top - card_bottom,
                           boxstyle="round,pad=0,rounding_size=0.18",
                           fc=CARD_BG, ec=CARD_EC, lw=1.3, zorder=0)
    ax.add_patch(card)

    cursor = card_top - CARD_PAD
    table_bottom = cursor - table_h
    _draw_table(ax, OUTER_MARGIN + CARD_PAD, table_bottom,
                fig_w - 2 * OUTER_MARGIN - 2 * CARD_PAD, table_h,
                fig_w, total_h, headers, disp_rows, ell_mask, hi_mask, col_weights)
    cursor = table_bottom

    if formula_lines or result_text:
        _draw_arrow(ax, fig_w / 2, cursor - 0.06, cursor - ARROW_H + 0.06)
        cursor -= ARROW_H

    for text, kind in formula_lines:
        fs = _fs(kind)
        h = _line_height(text, fs)
        style = dict(fontsize=fs)
        if kind == "note":
            style.update(color=NOTE_COLOR, fontstyle="italic")
        ax.text(fig_w / 2, cursor - h / 2, text, ha="center", va="center", **style)
        cursor -= h + LINE_GAP

    if result_text and formula_lines:
        _draw_arrow(ax, fig_w / 2, cursor - 0.06, cursor - ARROW_H + 0.06)
        cursor -= ARROW_H

    if result_text:
        pill_w = _visual_width_in(result_text, RESULT_FONT) * PILL_SCALE + PILL_FIXED_PAD
        pill = FancyBboxPatch((fig_w / 2 - pill_w / 2, cursor - result_h),
                               pill_w, result_h,
                               boxstyle="round,pad=0,rounding_size=0.14",
                               fc=HILITE_BG, ec=HILITE_BG, lw=0, zorder=1)
        ax.add_patch(pill)
        ax.text(fig_w / 2, cursor - result_h / 2, result_text, ha="center", va="center",
                 fontsize=RESULT_FONT, color=ACCENT, fontweight="bold", zorder=2)

    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------- 1. zero curve --------

def plot_curve(curve, bills, bonds, out_path):
    bill_times = sorted(curve.time(b.maturity) for b in bills)
    bond_times = sorted(curve.time(b.maturity) for b in bonds)
    boundary = max(bill_times)
    start, end = min(bill_times), max(bond_times)

    ts = []
    for i in range(401):
        ts.append(start + (end - start) * i / 400)

    bill_ts, bond_ts = [], []
    for t in ts:
        if t <= boundary:
            bill_ts.append(t)
        if t >= boundary:
            bond_ts.append(t)

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.plot(bill_ts, [curve.zero(t) * 100 for t in bill_ts],
            color=BILL_COLOR, lw=2.2, label="Bills (short end)")
    ax.plot(bond_ts, [curve.zero(t) * 100 for t in bond_ts],
            color=BOND_COLOR, lw=2.2, label="Coupon bonds (long end)")
    ax.scatter(bill_times, [curve.zero(t) * 100 for t in bill_times],
               color=BILL_COLOR, zorder=5, s=45)
    ax.scatter(bond_times, [curve.zero(t) * 100 for t in bond_times],
               color=BOND_COLOR, zorder=5, s=45)
    ax.set_xlabel("Maturity (years)")
    ax.set_ylabel("Continuously compounded zero rate (%)")
    ax.set_title("Treasury zero curve - bootstrapped from Hull Table 4.3 (+ extension)")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


# ----------------------------------------------- 2. bootstrapping process -----

def plot_bootstrap_process(curve_before, bond, out_path):
    coupon = bond.coupon_rate * bond.principal / bond.frequency
    face = bond.principal

    rows = []
    for t, z in curve_before.nodes():
        rows.append([f"{t:.3f}", f"{z * 100:.4f}%", f"{curve_before.df(t):.4f}"])

    cfs = []
    for d in dates.coupon_schedule(bond.maturity, bond.frequency, curve_before.valuation):
        if d > curve_before.valuation:
            cfs.append(d)
    interior, final = cfs[:-1], cfs[-1]

    pv_known = 0.0
    terms = []
    for d in interior:
        t = curve_before.time(d)
        r = curve_before.zero(t)
        pv_known += coupon * curve_before.df(t)
        terms.append(f"{coupon:.2f}e^{{-{r:.4f}\\,\\times\\,{t:.2f}}}")

    t_final = curve_before.time(final)
    df_final = (bond.price - pv_known) / (coupon + face)
    R = compounding.zero_from_df(df_final, t_final)

    shown_terms, _ = _truncate_rows([[t] for t in terms], keep_first=2, keep_last=1, threshold=4)
    shown_terms = [t[0] for t in shown_terms]
    shown_terms.append(f"{coupon + face:.2f}e^{{-R\\,\\times\\,{t_final:.2f}}}")
    eq_line = ("$" + " \\;+\\; ".join(shown_terms).replace("...", "\\cdots")
               + f" \\;=\\; {bond.price:.2f}$")

    reduces_line = f"$\\Rightarrow\\;\\; e^{{-{t_final:.2f}R}} \\;=\\; {df_final:.5f}$"
    solve_line = (f"$\\Rightarrow\\;\\; R \\;=\\; -\\dfrac{{\\ln({df_final:.5f})}}{{{t_final:.2f}}}"
                  f" \\;=\\; {R * 100:.3f}\\%$")

    heading = (f"Bootstrapping the {bond.coupon_rate * 100:.0f}% bond maturing "
               f"{bond.maturity}  (price {bond.price:.2f})")
    extra_row = [f"{t_final:.3f}", f"{R * 100:.4f}%", f"{df_final:.4f}"]
    _process_card(heading, out_path,
                  headers=["Maturity", "Zero %", "DF"], rows=rows, extra_row=extra_row,
                  formula_lines=[eq_line, reduces_line, solve_line],
                  result_text=f"$R({t_final:.2f}) \\;=\\; {R * 100:.3f}\\%$")


# ------------------------------------------------ 3-5. pricing process --------

def plot_pricing_rates(bond, curve, out_path):
    rows = []
    for d, amount in cashflows(bond, curve.valuation):
        t = curve.time(d)
        rows.append([str(d), f"{t:.3f}", f"{amount:.2f}", f"{curve.zero(t) * 100:.4f}%"])

    heading = (f"Pricing inputs: {bond.coupon_rate * 100:.0f}% bond maturing "
               f"{bond.maturity}")
    _process_card(heading, out_path,
                  headers=["Cashflow date", "t (yrs)", "Amount", "Zero %"], rows=rows,
                  spread=True)


def plot_pricing_discounting(bond, curve, out_path):
    rows = []
    pv_strs = []
    cash = 0.0
    for d, amount in cashflows(bond, curve.valuation):
        t = curve.time(d)
        df = curve.df(t)
        pv = amount * df
        cash += pv
        rows.append([f"{t:.3f}", f"{amount:.2f}", f"{df:.4f}", f"{pv:.4f}"])
        pv_strs.append(f"{pv:.2f}")

    shown_pv, _ = _truncate_rows([[s] for s in pv_strs], keep_first=2, keep_last=1, threshold=4)
    shown_pv = [s[0] for s in shown_pv]
    sum_line = ("$" + " \\;+\\; ".join(shown_pv).replace("...", "\\cdots")
                + f" \\;=\\; {cash:.4f}$")

    heading = "Discounting the cash flows off the curve"
    _process_card(heading, out_path,
                  headers=["t (yrs)", "Amount", "DF", "PV"], rows=rows, highlight_final=True,
                  formula_lines=["$P \\;=\\; \\sum_i CF_i\\, e^{-z_i t_i}$", sum_line],
                  result_text=f"$P_{{cash}} \\;=\\; {cash:.4f}$")


def plot_pricing_cash_clean(bond, curve, out_path):
    cash = 0.0
    for d, amount in cashflows(bond, curve.valuation):
        cash += amount * curve.df_at(d)

    ps, pe = dates.prev_next_coupon(curve.valuation, bond.maturity, bond.frequency)
    days_acc = (curve.valuation - ps).days
    period = (pe - ps).days
    cpp = bond.coupon_rate * bond.principal / bond.frequency
    accrued = cpp * days_acc / period
    clean = cash - accrued

    rows = [
        ["Coupon Payment", f"{cpp:.2f}"],
        ["Days Since Last Coupon", f"{days_acc}"],
        ["Days in Coupon Period", f"{period}"],
        ["Cash (Dirty) Price", f"{cash:.4f}"],
    ]

    formula_lines = [
        ("$\\mathrm{Accrued\\ Interest} \\;=\\; \\mathrm{Coupon\\ Payment} \\;\\times\\; "
         "\\dfrac{\\mathrm{Days\\ Since\\ Last\\ Coupon}}{\\mathrm{Days\\ in\\ Coupon\\ Period}}$"),
        (f"$\\mathrm{{Accrued\\ Interest}} \\;=\\; {cpp:.2f} \\;\\times\\; "
         f"\\dfrac{{{days_acc}}}{{{period}}} \\;=\\; {accrued:.4f}$"),
        (f"$\\mathrm{{Clean\\ Price}} \\;=\\; \\mathrm{{Cash\\ Price}} \\;-\\; \\mathrm{{Accrued\\ Interest}}"
         f" \\;=\\; {cash:.4f} \\;-\\; {accrued:.4f} \\;=\\; {clean:.4f}$"),
    ]

    heading = "Cash price -> clean (quoted) price"
    _process_card(heading, out_path,
                  headers=["Quantity", "Value"], rows=rows,
                  formula_lines=formula_lines,
                  result_text=f"$\\mathrm{{Clean\\ Price}} \\;=\\; {clean:.4f}$")


# --------------------------------------------------- 6-8. futures process -----

def _accrued_fragment(coupon, days, period):
    """The (days/period)*coupon accrued fragment used in Hull's own example -
    collapses to a clean '0.00' rather than a fraction when nothing has
    accrued yet (e.g. valuation falls exactly on a coupon date)."""
    value = coupon * days / period
    if days == 0:
        return "0.00", value
    return f"\\dfrac{{{days}}}{{{period}}}\\times {coupon:.2f}", value


def plot_ctd_selection(deliverables, settlement_price, delivery_date, out_path):
    computed = []
    for b in deliverables:
        cf = conversion_factor(b, delivery_date)
        cost = b.price - settlement_price * cf
        computed.append((b, cf, cost))
    ctd_bond, _, ctd_cost = min(computed, key=lambda x: x[2])

    # More than 3 deliverables: show the CTD plus two other randomly chosen
    # bonds (three real rows total), then a "..." row for the rest - the CTD
    # itself always has to be one of the three shown.
    if len(computed) > 3:
        others = [c for c in computed if c[0] is not ctd_bond]
        chosen_ids = {id(ctd_bond)} | {id(c[0]) for c in random.sample(others, 2)}
        chosen = [c for c in computed if id(c[0]) in chosen_ids]
        show_ellipsis = True
    else:
        chosen = computed
        show_ellipsis = False

    rows, highlight_mask = [], []
    for b, cf, cost in chosen:
        rows.append([f"{b.coupon_rate * 100:.0f}% {b.maturity}", f"{b.price:.2f}",
                     f"{cf:.4f}", f"{cost:.2f}"])
        highlight_mask.append(b is ctd_bond)
    if show_ellipsis:
        rows.append(["...", "...", "...", "..."])
        highlight_mask.append(False)

    def _cost_line(b, cf, cost):
        return (f"{b.price:.2f} \\;-\\; \\left({settlement_price:.2f} \\times {cf:.4f}\\right)"
                f" \\;=\\; {cost:.2f}")

    cost_lines = [f"${_cost_line(b, cf, cost)}$" for b, cf, cost in chosen]

    formula_lines = [
        ("$\\mathrm{Cost} \\;=\\; \\mathrm{Quoted\\ Price} \\;-\\; "
         "\\left(\\mathrm{Settlement} \\times \\mathrm{Conversion\\ Factor}\\right)$"),
        *cost_lines,
    ]

    heading = (f"Cheapest-to-deliver selection  (delivery {delivery_date}, "
               f"settlement {settlement_price:.2f})")
    _process_card(heading, out_path,
                  headers=["Bond", "Quoted", "Conv. Factor", "Cost"], rows=rows,
                  highlight_mask=highlight_mask,
                  formula_lines=formula_lines,
                  result_text=(f"CTD = {ctd_bond.coupon_rate * 100:.0f}% bond maturing "
                               f"{ctd_bond.maturity}  (cost {ctd_cost:.2f})"))


def plot_conversion_factor(bond, delivery_date, out_path):
    m = bond.frequency
    y = STANDARD_YIELD / m
    coupon = bond.coupon_rate * bond.principal / m

    coupon_dates = []
    for d in dates.coupon_schedule(bond.maturity, m, delivery_date):
        if d > delivery_date:
            coupon_dates.append(d)
    n = len(coupon_dates)

    terms = []
    price = 0.0
    for i in range(1, n + 1):
        price += coupon * (1 + y) ** (-i)
        terms.append(f"{coupon:.2f}\\times({1 + y:.4f})^{{-{i}}}")
    disc_n = (1 + y) ** (-n)
    price += bond.principal * disc_n
    terms.append(f"{bond.principal:.2f}\\times({1 + y:.4f})^{{-{n}}}")

    accrued = accrued_interest(bond, delivery_date)
    clean = price - accrued
    cf = clean / bond.principal

    shown, _ = _truncate_rows([[t] for t in terms], keep_first=2, keep_last=1, threshold=4)
    shown = [t[0] for t in shown]
    sum_line = ("$" + " \\;+\\; ".join(shown).replace("...", "\\cdots")
                + f" \\;=\\; {price:.4f}$")

    rows = [
        ["Coupon Rate", f"{bond.coupon_rate * 100:.2f}%"],
        ["Coupon Payment (per period)", f"{coupon:.4f}"],
        ["Whole Semiannual Periods to Maturity", f"{n}"],
        ["Flat Notional Yield (Annual)", f"{STANDARD_YIELD * 100:.1f}%"],
    ]

    formula_lines = [
        "$\\mathrm{Price} \\;=\\; \\sum_{i=1}^{n} \\mathrm{Coupon}\\times(1+y)^{-i} \\;+\\; \\mathrm{Principal}\\times(1+y)^{-n}$",
        sum_line,
        "$\\Rightarrow\\;\\; \\mathrm{Price} \\;=\\; \\mathrm{Coupon}\\times\\dfrac{1-(1+y)^{-n}}{y} \\;+\\; \\mathrm{Principal}\\times(1+y)^{-n}$",
        (f"$\\mathrm{{Price}} \\;=\\; {coupon:.2f}\\times\\dfrac{{1-({1 + y:.4f})^{{-{n}}}}}{{{y:.4f}}} "
         f"\\;+\\; {bond.principal:.2f}\\times({1 + y:.4f})^{{-{n}}} \\;=\\; {price:.4f}$"),
        (f"$\\mathrm{{Clean\\ Price}} \\;=\\; \\mathrm{{Price}} \\;-\\; \\mathrm{{Accrued}}"
         f" \\;=\\; {price:.4f} \\;-\\; {accrued:.4f} \\;=\\; {clean:.4f}$"),
        (f"$\\mathrm{{Conversion\\ Factor}} \\;=\\; \\dfrac{{\\mathrm{{Clean\\ Price}}}}{{\\mathrm{{Principal}}}}"
         f" \\;=\\; \\dfrac{{{clean:.4f}}}{{{bond.principal:.2f}}} \\;=\\; {cf:.4f}$"),
    ]

    heading = (f"Conversion factor: {bond.coupon_rate * 100:.0f}% bond maturing {bond.maturity}"
               f"  (delivery {delivery_date})")
    _process_card(heading, out_path,
                  headers=["Quantity", "Value"], rows=rows,
                  formula_lines=formula_lines,
                  result_text=f"$\\mathrm{{Conversion\\ Factor}} \\;=\\; {cf:.4f}$")


def plot_futures_price(bond, quoted_price, curve, delivery_date, out_path):
    coupon = bond.coupon_rate * bond.principal / bond.frequency

    # step 1: cash price today
    ps0, pe0 = dates.prev_next_coupon(curve.valuation, bond.maturity, bond.frequency)
    days0, period0 = (curve.valuation - ps0).days, (pe0 - ps0).days
    frag0, accrued_today = _accrued_fragment(coupon, days0, period0)
    cash_today = quoted_price + accrued_today

    # step 2: PV of coupons paid before delivery
    pre_delivery = []
    for d in dates.coupon_schedule(bond.maturity, bond.frequency, curve.valuation):
        if curve.valuation < d <= delivery_date:
            pre_delivery.append(d)
    pv_coupons = 0.0
    pv_terms = []
    for d in pre_delivery:
        df = curve.df_at(d)
        pv_coupons += coupon * df
        pv_terms.append(f"{coupon:.2f}\\times{df:.4f}")

    # step 3: forward cash price
    df_delivery = curve.df_at(delivery_date)
    forward_cash = (cash_today - pv_coupons) / df_delivery

    # step 4: accrued interest at delivery
    ps1, pe1 = dates.prev_next_coupon(delivery_date, bond.maturity, bond.frequency)
    days1, period1 = (delivery_date - ps1).days, (pe1 - ps1).days
    frag1, accrued_delivery = _accrued_fragment(coupon, days1, period1)

    # step 5: quoted futures before the conversion factor
    quoted_before_cf = forward_cash - accrued_delivery

    # step 6: divide by the CTD's conversion factor
    cf = conversion_factor(bond, delivery_date)
    theoretical_futures = quoted_before_cf / cf

    if pv_terms:
        shown, _ = _truncate_rows([[t] for t in pv_terms], keep_first=2, keep_last=1, threshold=4)
        pv_expr = " \\;+\\; ".join(t[0] for t in shown).replace("...", "\\cdots")
        step2_line = f"$\\mathrm{{PV\\ Coupons\\ Before\\ Delivery}} \\;=\\; {pv_expr} \\;=\\; {pv_coupons:.4f}$"
    else:
        step2_line = ("$\\mathrm{PV\\ Coupons\\ Before\\ Delivery} \\;=\\; 0.0000$"
                       " $\\mathrm{(no\\ coupons\\ fall\\ before\\ delivery)}$")

    rows = [
        ["Deliverable Bond", f"{bond.coupon_rate * 100:.0f}% {bond.maturity}"],
        ["Quoted Price", f"{quoted_price:.2f}"],
        ["Valuation Date", str(curve.valuation)],
        ["Delivery Date", str(delivery_date)],
    ]

    formula_lines = [
        (f"$\\mathrm{{Cash\\ Price\\ Today}} \\;=\\; \\mathrm{{Quoted}} \\;+\\; \\mathrm{{Accrued\\ Today}}"
         f" \\;=\\; {quoted_price:.2f} \\;+\\; {frag0} \\;=\\; {cash_today:.4f}$"),
        step2_line,
        "$\\mathrm{Forward\\ Cash\\ Price} \\;=\\; \\dfrac{\\mathrm{Cash\\ Today} \\;-\\; \\mathrm{PV\\ Coupons}}{DF(\\mathrm{Delivery})}$",
        (f"$\\mathrm{{Forward\\ Cash\\ Price}} \\;=\\; \\dfrac{{{cash_today:.4f} \\;-\\; {pv_coupons:.4f}}}{{{df_delivery:.4f}}}"
         f" \\;=\\; {forward_cash:.4f}$"),
        (f"$\\mathrm{{Accrued\\ at\\ Delivery}} \\;=\\; {frag1} \\;=\\; {accrued_delivery:.4f}$"),
        (f"$\\mathrm{{Quoted\\ Futures\\ (Before\\ CF)}} \\;=\\; \\mathrm{{Forward\\ Cash}} \\;-\\; \\mathrm{{Accrued\\ at\\ Delivery}}"
         f" \\;=\\; {forward_cash:.4f} \\;-\\; {accrued_delivery:.4f} \\;=\\; {quoted_before_cf:.4f}$"),
        (f"$\\mathrm{{Theoretical\\ Futures\\ Price}} \\;=\\; \\dfrac{{\\mathrm{{Quoted\\ Futures}}}}{{\\mathrm{{Conversion\\ Factor}}}}"
         f" \\;=\\; \\dfrac{{{quoted_before_cf:.4f}}}{{{cf:.4f}}} \\;=\\; {theoretical_futures:.4f}$"),
    ]

    heading = (f"Futures price: {bond.coupon_rate * 100:.0f}% bond maturing {bond.maturity}"
               f"  (delivery {delivery_date})")
    _process_card(heading, out_path,
                  headers=["Quantity", "Value"], rows=rows,
                  formula_lines=formula_lines,
                  result_text=f"$\\mathrm{{Theoretical\\ Futures\\ Price}} \\;=\\; {theoretical_futures:.4f}$")
