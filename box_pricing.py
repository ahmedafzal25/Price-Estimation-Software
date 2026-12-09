"""Cost calculation adapter: original formulas and rate tables, explicit totals."""
from pathlib import Path
import math
import pandas as pd
import function_file as f

ROOT = Path(__file__).resolve().parent

def rates(shipping=False):
    preferred = ROOT / ("Shiping_Rate.csv" if shipping else "Rate.csv")
    fallback = ROOT / ("Shiping_rate.csv" if shipping else "rate_.csv")
    return pd.read_csv(preferred if preferred.exists() else fallback)

def estimate(d, rate_table, rigid=False):
    q = d["quantity"]
    for k in ("gsm", "sheet_w", "sheet_l", "print_w", "print_l", "quantity", "up"):
        if not math.isfinite(d[k]) or d[k] <= 0:
            raise ValueError("Enter positive stock weight, sheet and print dimensions, quantity and boxes per sheet.")
    for label in ("foil", "emboss", "deboss", "uv"):
        l, w = d[label]
        if (l or w) and min(l,w) < 1:
            raise ValueError(label.title() + ": enter both dimensions at least 1 inch, or leave both at zero.")
    lookup = rate_table.copy()
    # Legacy selector names its third machine 25x36 while bundled rates name it 20x29.
    if "25x36" not in lookup.Machine_size.values and "20x29" in lookup.Machine_size.values:
        lookup.loc[lookup.Machine_size == "20x29", "Machine_size"] = "25x36"
    w,l = (d["print_w"],d["print_l"]) if d["machine"] == "Print Size" else (d["sheet_w"],d["sheet_l"])
    row = f.find_machine_size(w,l,lookup)
    if row is None or len(row) != 1:
        raise ValueError("No matching machine rate for these dimensions.")
    machine = rate_table.loc[[row.index[0]]]
    if d["material"] not in machine.columns:
        raise ValueError("Material rate is missing.")
    if not all(math.isfinite(float(v)) and float(v)>=0 for v in machine.iloc[0,1:]):
        raise ValueError("Invalid rate table. Contact an administrator.")
    ps = d.get("print_sheets_override",0) or f.Print_Sheet_calculator(q/d["up"])
    ls = d.get("lamination_sheets_override",0) or f.Lamination_sheets_calculator(q/d["up"])
    if ps < q/d["up"] or ls < q/d["up"]:
        raise ValueError("Production sheet counts cannot be lower than the net required sheets.")
    if ps > 39719 or q > 39719:
        raise ValueError("Quantity exceeds the existing pricing tiers; an approved high-volume rate is required.")
    c,p,m = f.Printing_Calculator(machine,d["cmyk"],d["pantone"],d["metallic"],ps)
    out,ins = f.Lamination_price_calculator(d["print_w"],d["print_l"],ls,d["inside"],d["outside"],machine)
    material = {
        "CTP plates": f.CTP_Plates_price(machine,d["cmyk"],d["pantone"],d["metallic"]),
        "Paper / board": f.paper_material(d["sheet_w"],d["sheet_l"],d["gsm"],ps,d["material"],machine),
        "Die making": f.Die_making_price(machine),
        "Foil block": f.foil_block_price(*d["foil"],machine),
        "Emboss block": f.EmbossBlock_price(*d["emboss"],machine),
        "Deboss block": f.DebossBlock_price(*d["deboss"],machine),
        "Double-sided tape": d["tape"],
    }
    labour = {
        "CMYK printing": c, "Pantone printing": p, "Metallic printing": m,
        "Inside lamination": ins, "Outside lamination": out,
        "Die cutting": f.Die_cut_price(ps,machine),
        "Pasting": f.Pasting_Calculator(machine,q),
        "Spot UV": f.UV_price(*d["uv"],ps,machine),
        "Foiling": f.foil_price(*d["foil"],ls,machine),
        "Embossing": f.embosing_price(*d["emboss"],machine,ps),
        "Debossing": f.debosing_price(*d["deboss"],machine,ps),
        "Packing": d["packing"], "Rigid making": d["making"]*q,
    }
    if not rigid:
        material["Corrugation"] = f.carrugation_price_Material(d["flute"],d["sheet_w"],d["sheet_l"],ls,machine,d["corrugation"])
        labour["Corrugation pasting"] = f.corgation_price(d["sheet_w"],d["sheet_l"],d["corrugation"],ls,machine)
        l,w = d["window_size"]
        if d["window"] == "With PVC":
            if min(l,w)<=0 or (54//l)*(24//w)<1:
                raise ValueError("PVC window must fit the existing 54 x 24 stock sheet.")
            material["PVC window"] = f.PVC(l,w,ls,machine)
        else:
            material["PVC window"] = 0
    misc = d["misc"] if d["include_misc"] else 0
    for i,row in enumerate(d.get("custom_costs",[]),1):
        value=row["Rate"]*(q if row["Basis"]=="Per box" else 1)
        label=f"Custom {i}: {row['Item']}"
        if row["Category"]=="Material":
            material[label]=value
        elif row["Category"]=="Labour":
            labour[label]=value
        else:
            misc+=value
    return dict(inputs=d.copy(), machine=machine.iloc[0].to_dict(), print_sheets=ps,
                lamination_sheets=ls, material=material, labour=labour, misc=misc, quantity=q)

def totals(parts, markup):
    material = sum(sum(p["material"].values()) for p in parts)
    labour = sum(sum(p["labour"].values()) for p in parts)
    misc = sum(p["misc"] for p in parts)
    cost = material+labour+misc
    return material,labour,misc,cost,cost*(1+markup/100)
