"""Monthly sales report. Used by the finance team's export job; output is parsed downstream."""
from __future__ import annotations


def build_report(rows, month, currency="EUR"):
    # rows: list of dicts with region, product, units, unit_price (float), refunded (bool)
    out = []
    out.append("SALES REPORT " + month)
    out.append("=" * 40)
    regions = []
    for r in rows:
        if r["region"] not in regions:
            regions.append(r["region"])
    regions.sort()
    grand_units = 0
    grand_revenue = 0.0
    grand_refunds = 0.0
    for region in regions:
        out.append("")
        out.append("Region: " + region)
        out.append("-" * 40)
        products = {}
        for r in rows:
            if r["region"] == region:
                if r["product"] not in products:
                    products[r["product"]] = [0, 0.0, 0.0]
                if r["refunded"]:
                    products[r["product"]][2] = products[r["product"]][2] + r["units"] * r["unit_price"]
                else:
                    products[r["product"]][0] = products[r["product"]][0] + r["units"]
                    products[r["product"]][1] = products[r["product"]][1] + r["units"] * r["unit_price"]
        region_units = 0
        region_revenue = 0.0
        region_refunds = 0.0
        for name in sorted(products):
            p = products[name]
            line = "  " + name.ljust(20) + str(p[0]).rjust(6) + " " + ("%.2f" % p[1]).rjust(10) + " " + currency
            if p[2] > 0:
                line = line + "  (refunds " + ("%.2f" % p[2]) + ")"
            out.append(line)
            region_units = region_units + p[0]
            region_revenue = region_revenue + p[1]
            region_refunds = region_refunds + p[2]
        out.append("  " + "Subtotal".ljust(20) + str(region_units).rjust(6) + " " + ("%.2f" % region_revenue).rjust(10) + " " + currency)
        if region_refunds > 0:
            out.append("  " + "Refunds".ljust(20) + "".rjust(6) + " " + ("%.2f" % region_refunds).rjust(10) + " " + currency)
        grand_units = grand_units + region_units
        grand_revenue = grand_revenue + region_revenue
        grand_refunds = grand_refunds + region_refunds
    out.append("")
    out.append("=" * 40)
    out.append("  " + "TOTAL".ljust(20) + str(grand_units).rjust(6) + " " + ("%.2f" % grand_revenue).rjust(10) + " " + currency)
    if grand_refunds > 0:
        out.append("  " + "Refunds".ljust(20) + "".rjust(6) + " " + ("%.2f" % grand_refunds).rjust(10) + " " + currency)
        out.append("  " + "Net".ljust(20) + "".rjust(6) + " " + ("%.2f" % (grand_revenue - grand_refunds)).rjust(10) + " " + currency)
    if len(rows) == 0:
        out.append("  (no sales)")
    return "\n".join(out) + "\n"
