"""Compact quote form with editable defaults and expandable production settings."""
import pandas as pd
import streamlit as st
from copy import deepcopy
from quote_workspace import DEFAULTS
from box_pricing import rates
from ui_common import number

MATERIALS=["Bleached Card","Bleached Card Pasted","Bux Board","Bux Board Pasted","Art Card","Grey Board","Kraft Local","Kraft Imported","Morocco","Art Paper","Rigid Box"]
LAM=["None","Matte","Gloss","Soft Touch","Aqueous Coating"]

def inputs(prefix,rigid,quick=False,defaults=None,editing=False):
    v=deepcopy(DEFAULTS)
    v.update(defaults or {})
    d={}
    materials=MATERIALS+[c for c in rates().columns if c.startswith("Material: ")]
    def n(label,field,c=st,integer=False,minimum=0,help=None):
        d[field]=number(label,prefix+"_"+field,c,integer,v[field],minimum,help)
    def select(label,field,options,c=st,formatter=None):
        options=list(options)
        if v[field] not in options:
            v[field]=options[0]
        kwargs={"format_func":formatter} if formatter else {}
        d[field]=c.selectbox(label,options,index=options.index(v[field]),key=prefix+"_"+field,**kwargs)
    def txt(label,field,c=st,placeholder=None):
        d[field]=c.text_input(label,value=v[field],key=prefix+"_"+field,placeholder=placeholder)
    def pair(label,field):
        a,b=st.columns(2)
        d[field]=(number(label+" length (in)",prefix+"_"+field+"_l",a,default=v[field][0]),
                  number(label+" width (in)",prefix+"_"+field+"_w",b,default=v[field][1]))
    with st.form(prefix+"_form"):
        st.subheader("1. Box specifications")
        a,b=st.columns(2)
        txt("Box style / product","box_style",a,"e.g. tuck-end, mailer")
        n("Order quantity","quantity",b,True,1)
        txt("Finished box dimensions (optional)","finished_size",placeholder="e.g. 6 × 4 × 2 in")
        if rigid:
            txt("Component name","component",placeholder="Lid, base, wrap…")
        else:
            d["component"]="Printed box"
        a,b=st.columns(2)
        select("Material / stock","material",materials,a,lambda x:x.removeprefix("Material: "))
        n("GSM (stock weight)","gsm",b)
        st.caption("Production sheet dimensions in inches — not assembled box dimensions.")
        a,b=st.columns(2)
        n("Sheet length (in)","sheet_l",a)
        n("Sheet width (in)","sheet_w",b)
        n("Boxes per sheet (up)","up",integer=True,minimum=1,help="Use the sheet layout assistant if needed.")
        if quick:
            with st.expander("Optional separate print dimensions"):
                separate=st.checkbox("Print size differs from sheet size",value=bool(v["print_l"] and v["print_w"] and (v["print_l"],v["print_w"])!=(v["sheet_l"],v["sheet_w"])),key=prefix+"_separate")
                a,b=st.columns(2)
                n("Print length (in)","print_l",a)
                n("Print width (in)","print_w",b)
                select("Select machine by","machine",["Print Size","Sheet Size"])
            if not separate:
                d["print_l"],d["print_w"]=d["sheet_l"],d["sheet_w"]
                d["machine"]="Sheet Size"
        else:
            a,b=st.columns(2)
            n("Print length (in)","print_l",a)
            n("Print width (in)","print_w",b)
            select("Select machine by","machine",["Print Size","Sheet Size"])
        st.subheader("2. Print & finish")
        a,b=st.columns(2)
        select("Process colors","cmyk",range(9),a,lambda x:"Unprinted" if x==0 else ("Full color (CMYK)" if x==4 else str(x)+" colors"))
        select("Outside lamination","outside",LAM,b)
        with st.expander("Other inks & inside lamination",expanded=not quick):
            a,b=st.columns(2)
            n("Pantone colors","pantone",a,True)
            n("Metallic colors","metallic",b,True)
            select("Inside lamination","inside",LAM)
        with st.expander("Foil, emboss, deboss & spot UV",expanded=any(any(v[k]) for k in ("foil","uv","emboss","deboss"))):
            st.caption("Leave both dimensions at zero to skip a finish.")
            for label,field in [("Foil","foil"),("Spot UV","uv"),("Emboss","emboss"),("Deboss","deboss")]:
                pair(label,field)
        if not rigid:
            with st.expander("Corrugation & PVC window",expanded=v["corrugation"]!="None" or v["window"]!="None"):
                a,b=st.columns(2)
                select("Corrugation pasting","corrugation",["None","Single Side","Double Side"],a)
                select("Corrugation stock","flute",["L1","E Flute","B Flute"],b)
                select("Window die-cut","window",["None","With PVC"])
                pair("PVC window","window_size")
        st.subheader("3. Price & quotation")
        a,b=st.columns(2)
        n("Profit markup on cost (%)","markup",a,help="25% markup means selling at 1.25 × cost.")
        st.caption("Gross margin and discounts can be adjusted in the quote summary.")
        with st.expander("Assembly, tape, packing & miscellaneous",expanded=not quick):
            a,b=st.columns(2)
            n("Rigid making per box","making",a)
            n("Packing (total)","packing",b)
            a,b=st.columns(2)
            n("Tape (total)","tape",a)
            n("Miscellaneous (total)","misc",b)
            d["include_misc"]=st.checkbox("Include miscellaneous in manufacturing cost",value=v["include_misc"],key=prefix+"_include_misc")
        with st.expander("Custom cost items — add anything",expanded=bool(v["custom_costs"])):
            st.caption("Examples: ribbon, magnets, handles, tooling, artwork, design or overhead. These costs receive your chosen markup.")
            frame=pd.DataFrame(v["custom_costs"],columns=["Item","Category","Basis","Rate"])
            if frame.empty:
                frame=pd.DataFrame({"Item":[""],"Category":["Material"],"Basis":["Per order"],"Rate":[0.]})
            edited=st.data_editor(frame,num_rows="dynamic",hide_index=True,use_container_width=True,key=prefix+"_custom",
                column_config={"Item":st.column_config.TextColumn(),
                    "Category":st.column_config.SelectboxColumn(options=["Material","Labour","Other"],default="Material",required=True),
                    "Basis":st.column_config.SelectboxColumn(options=["Per order","Per box"],default="Per order",required=True),
                    "Rate":st.column_config.NumberColumn(min_value=0.,default=0.,format="%.2f",required=True)})
            d["custom_costs"]=edited.dropna(how="all").fillna({"Item":"","Category":"Material","Basis":"Per order","Rate":0}).to_dict("records")
        with st.expander("Production sheet overrides (advanced)"):
            st.caption("Zero uses original wastage schedule. Enter approved gross sheet counts to override.")
            a,b=st.columns(2)
            n("Print sheets override","print_sheets_override",a,True)
            n("Lamination sheets override","lamination_sheets_override",b,True)
        with st.expander("Customer & job details",expanded=not quick):
            a,b=st.columns(2)
            txt("Client name","client",a)
            txt("CSR / estimator","csr",b)
            a,b=st.columns(2)
            txt("Email","email",a)
            txt("Phone","phone",b)
            txt("Job / quote reference","job")
            d["notes"]=st.text_area("Notes / special instructions",value=v["notes"],key=prefix+"_notes")
        submitted=st.form_submit_button("Update component" if rigid and editing else ("Add component" if rigid else "Calculate estimate"),type="primary",use_container_width=True)
    return d,submitted
