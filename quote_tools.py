"""Quote tools independent of the Streamlit interface."""
import math
from copy import deepcopy
import pandas as pd
from box_pricing import estimate, totals

def fit_blanks(sheet_l,sheet_w,blank_l,blank_w,gap=0,edge=0):
    """Simple rectangular grid; no mixed rotations, gripper or die geometry."""
    if min(sheet_l,sheet_w,blank_l,blank_w)<=0 or min(gap,edge)<0:
        raise ValueError("Enter positive sheet and blank sizes and non-negative allowances.")
    l,w=sheet_l-2*edge,sheet_w-2*edge
    if min(l,w)<=0:
        raise ValueError("Edge allowance exceeds the sheet.")
    normal=max(0,math.floor((l+gap)/(blank_l+gap)))*max(0,math.floor((w+gap)/(blank_w+gap)))
    rotated=max(0,math.floor((l+gap)/(blank_w+gap)))*max(0,math.floor((w+gap)/(blank_l+gap)))
    return normal,rotated

def compare_quantities(parts, quantities, markup, rigid=False):
    """Recalculate using the captured machine rates; manual job totals remain fixed."""
    rows=[]
    for q in sorted(set(quantities)):
        if q<1:
            raise ValueError("Quantities must be positive.")
        recalculated=[]
        for p in parts:
            d=deepcopy(p["inputs"])
            d["quantity"]=q
            # The captured row preserves the original rate and machine selection.
            recalculated.append(estimate(d,pd.DataFrame([p["machine"]]),rigid))
        _,_,_,cost,price=totals(recalculated,markup)
        rows.append({"Quantity":q,"Cost / box":cost/q,"Selling / box":price/q,"Total selling":price})
    return pd.DataFrame(rows)

def selling_summary(parts, markup, extras=0, discount=0, tax=0):
    if extras<0 or not 0<=discount<=100 or not 0<=tax<=100:
        raise ValueError("Invalid additional charge or discount.")
    _,_,_,cost,price=totals(parts,markup)
    selling=price*(1-discount/100)+extras
    # Extra charges are pass-through: equal cost and revenue; no extra markup.
    landed_cost=cost+extras
    profit=selling-landed_cost
    tax_amount=selling*tax/100
    return {"manufacturing":cost,"selling":selling,"tax":tax_amount,"invoice":selling+tax_amount,"invoice_unit":(selling+tax_amount)/parts[0]["quantity"],"cost":landed_cost,
            "profit":profit,"margin":profit/selling*100 if selling else 0,
            "unit":selling/parts[0]["quantity"]}
