"""Portable quote drafts and reusable templates. No customer data is stored on the server."""
import json
import math
from copy import deepcopy
from io import BytesIO
from datetime import datetime, timezone
import pandas as pd

PRESETS = {
    "Custom": {"material":"Bleached Card","gsm":300,"cmyk":4,"outside":"None"},
    "Standard printed": {"material":"Bleached Card","gsm":300,"cmyk":4,"outside":"None"},
    "Premium matte": {"material":"Art Card","gsm":350,"cmyk":4,"outside":"Matte"},
    "Kraft / minimal": {"material":"Kraft Local","gsm":300,"cmyk":1,"outside":"None"},
    "Unprinted": {"material":"Bleached Card","gsm":300,"cmyk":0,"outside":"None"},
}

DEFAULTS = dict(client="",csr="",email="",phone="",job="",component="",material="Bleached Card",
    gsm=300.,sheet_l=0.,sheet_w=0.,print_l=0.,print_w=0.,up=1,quantity=1000,
    machine="Sheet Size",cmyk=4,pantone=0,metallic=0,inside="None",outside="None",
    corrugation="None",flute="L1",window="None",window_size=(0.,0.),foil=(0.,0.),
    uv=(0.,0.),emboss=(0.,0.),deboss=(0.,0.),making=0.,packing=0.,tape=0.,misc=0.,
    include_misc=True,markup=0.,custom_costs=[],notes="",box_style="",finished_size="",
    print_sheets_override=0,lamination_sheets_override=0)

def clean_inputs(raw):
    if not isinstance(raw,dict):
        raise ValueError("Invalid quote specifications.")
    d=deepcopy(DEFAULTS)
    for k in d:
        if k in raw:
            d[k]=raw[k]
    for k,v in DEFAULTS.items():
        if isinstance(v,bool):
            if not isinstance(d[k],bool):
                raise ValueError("Invalid boolean field: "+k)
        elif isinstance(v,(int,float)):
            x=d[k]
            if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<0:
                raise ValueError("Invalid numeric field: "+k)
            if isinstance(v,int) and x!=int(x):
                raise ValueError("Expected whole number: "+k)
            d[k]=type(v)(x)
        elif isinstance(v,tuple):
            x=d[k]
            if not isinstance(x,(list,tuple)) or len(x)!=2 or any(isinstance(i,bool) or not isinstance(i,(int,float)) or not math.isfinite(i) or i<0 for i in x):
                raise ValueError("Invalid dimensions: "+k)
            d[k]=tuple(float(i) for i in x)
        elif isinstance(v,str):
            if not isinstance(d[k],str) or len(d[k])>5000:
                raise ValueError("Invalid text field: "+k)
    if not isinstance(d["custom_costs"],list) or len(d["custom_costs"])>30:
        raise ValueError("Maximum 30 custom cost rows.")
    cleaned=[]
    for row in d["custom_costs"]:
        if not isinstance(row,dict):
            raise ValueError("Invalid custom cost.")
        name=row.get("Item","")
        category=row.get("Category","Material")
        basis=row.get("Basis","Per order")
        rate=row.get("Rate",0)
        if not isinstance(name,str) or len(name)>120 or category not in ("Material","Labour","Other") or basis not in ("Per box","Per order"):
            raise ValueError("Invalid custom cost definition.")
        if isinstance(rate,bool) or not isinstance(rate,(float,int)) or not math.isfinite(rate) or rate<0:
            raise ValueError("Custom rates must be non-negative numbers.")
        if name.strip():
            cleaned.append(dict(Item=name.strip(),Category=category,Basis=basis,Rate=float(rate)))
        elif rate:
            raise ValueError("Name every custom cost with a nonzero rate.")
    d["custom_costs"]=cleaned
    choices={"machine":["Print Size","Sheet Size"],"inside":["None","Matte","Gloss","Soft Touch","Aqueous Coating"],"outside":["None","Matte","Gloss","Soft Touch","Aqueous Coating"],"corrugation":["None","Single Side","Double Side"],"flute":["L1","E Flute","B Flute"],"window":["None","With PVC"]}
    for key,allowed in choices.items():
        if d[key] not in allowed:
            raise ValueError("Invalid selection: "+key)
    if d["quantity"]<1 or d["up"]<1 or d["cmyk"]>8:
        raise ValueError("Invalid quantity, up count or process color count.")
    return d

def draft_json(parts, rigid, markup, settings):
    return json.dumps({"version":1,"kind":"rigid" if rigid else "printed",
        "created":datetime.now(timezone.utc).isoformat(),"markup":float(markup),
        "settings":settings,"components":[p["inputs"] for p in parts]},indent=2,allow_nan=False,default=lambda x:x.item())

def read_draft(data,rigid):
    if len(data)>250000:
        raise ValueError("Draft too large.")
    obj=json.loads(data)
    if not isinstance(obj,dict) or obj.get("version")!=1 or obj.get("kind")!=("rigid" if rigid else "printed"):
        raise ValueError("Select a compatible printed or rigid box draft.")
    raw=obj.get("components")
    if not isinstance(raw,list) or not 1<=len(raw)<=30 or (not rigid and len(raw)!=1):
        raise ValueError("Invalid component count.")
    parts=[clean_inputs(x) for x in raw]
    if len({p["quantity"] for p in parts})!=1:
        raise ValueError("All components need the same quantity.")
    markup=obj.get("markup",0)
    if not isinstance(markup,(int,float)) or not math.isfinite(markup) or markup<0:
        raise ValueError("Invalid markup.")
    settings=obj.get("settings",{})
    if not isinstance(settings,dict):
        raise ValueError("Invalid quote settings.")
    return parts,float(markup),settings

def workbook(sheets):
    buffer=BytesIO()
    with pd.ExcelWriter(buffer,engine="openpyxl") as writer:
        for name,frame in sheets.items():
            # Avoid formula injection from user-supplied text.
            frame=frame.copy()
            for col in frame.columns:
                frame[col]=frame[col].map(lambda x:"'"+x if isinstance(x,str) and x.startswith(("=","+","-","@","\t","\r")) else x)
            frame.to_excel(writer,sheet_name=name[:31],index=False)
            ws=writer.sheets[name[:31]]
            ws.freeze_panes="A2"
            ws.auto_filter.ref=ws.dimensions
            from openpyxl.styles import Font,PatternFill
            for cell in ws[1]:
                cell.fill=PatternFill("solid",fgColor="0F766E")
                cell.font=Font(color="FFFFFF",bold=True)
            for cells in ws.columns:
                width=min(48,max(12,max(len(str(c.value or "")) for c in cells)+3))
                ws.column_dimensions[cells[0].column_letter].width=width
    return buffer.getvalue()
