"""User-facing printed and rigid box quote builder."""
import pandas as pd
import streamlit as st
from box_pricing import estimate, rates, totals
from ui_common import money, number

MATERIALS = ["Bleached Card","Bleached Card Pasted","Bux Board","Bux Board Pasted",
             "Art Card","Grey Board","Kraft Local","Kraft Imported","Morocco","Art Paper","Rigid Box"]
LAM = ["None","Matte","Gloss","Soft Touch","Aqueous Coating"]

def pair(label,key):
    a,b = st.columns(2)
    return (number(label+" length (in)",key+"_l",a),number(label+" width (in)",key+"_w",b))

def inputs(prefix,rigid):
    d = {}
    def n(label,field,c=st,integer=False,default=0,minimum=0,help=None):
        d[field] = number(label,prefix+"_"+field,c,integer,default,minimum,help)
    with st.form(prefix+"_form"):
        st.subheader("1. Customer & job")
        a,b = st.columns(2)
        d["client"] = a.text_input("Client name")
        d["csr"] = b.text_input("CSR / estimator")
        with st.expander("Contact information"):
            a,b = st.columns(2)
            d["email"] = a.text_input("Email")
            d["phone"] = b.text_input("Phone")
        d["component"] = st.text_input("Component name",placeholder="Lid, base, wrap...") if rigid else "Printed box"
        st.subheader("2. Stock, size & quantity")
        st.caption("Use flat sheet and print dimensions, not the assembled box size.")
        a,b = st.columns(2)
        d["material"] = a.selectbox("Material / stock",MATERIALS)
        n("GSM (grams per square metre)","gsm",b)
        d["sheet_l"],d["sheet_w"] = pair("Sheet",prefix+"_sheet")
        d["print_l"],d["print_w"] = pair("Print",prefix+"_print")
        a,b,c = st.columns(3)
        d["machine"] = a.selectbox("Select machine by",["Print Size","Sheet Size"])
        n("Boxes per sheet (up)","up",b,True,1,1,"Box blanks produced from one sheet.")
        n("Required boxes","quantity",c,True,1,1)
        st.subheader("3. Printing & lamination")
        a,b,c = st.columns(3)
        d["cmyk"] = a.selectbox("Process / CMYK colors",list(range(9)))
        n("Pantone colors","pantone",b,True)
        n("Metallic colors","metallic",c,True)
        a,b = st.columns(2)
        d["inside"] = a.selectbox("Inside lamination",LAM)
        d["outside"] = b.selectbox("Outside lamination",LAM)
        st.subheader("4. Optional finishing")
        st.caption("Expand only the processes you need; leave unused sizes at zero.")
        if not rigid:
            with st.expander("Corrugation & PVC window"):
                a,b = st.columns(2)
                d["corrugation"] = a.selectbox("Corrugation pasting",["None","Single Side","Double Side"])
                d["flute"] = b.selectbox("Corrugation stock",["L1","E Flute","B Flute"])
                d["window"] = st.selectbox("Window die-cut",["None","With PVC"])
                d["window_size"] = pair("PVC window",prefix+"_window")
        with st.expander("Foiling & spot UV"):
            d["foil"] = pair("Foil",prefix+"_foil")
            d["uv"] = pair("Spot UV",prefix+"_uv")
        with st.expander("Embossing & debossing"):
            d["emboss"] = pair("Emboss",prefix+"_emboss")
            d["deboss"] = pair("Deboss",prefix+"_deboss")
        st.subheader("5. Assembly, extras & profit")
        with st.expander("Assembly, packing, tape & miscellaneous"):
            a,b = st.columns(2)
            n("Rigid making per box","making",a)
            n("Packing (total)","packing",b)
            a,b = st.columns(2)
            n("Tape (total)","tape",a)
            n("Miscellaneous (total)","misc",b)
            d["include_misc"] = st.checkbox("Include miscellaneous in price",help="The original calculator displayed this amount without adding it. Enable to include it.")
        n("Profit markup on cost (%)","markup",help="Selling price = cost × (1 + markup / 100).")
        submitted = st.form_submit_button("Add component" if rigid else "Calculate estimate",type="primary",use_container_width=True)
    return d,submitted

def results(parts,markup,prefix):
    material,labour,misc,cost,price = totals(parts,markup)
    qty = parts[0]["quantity"]
    st.subheader("Estimate summary")
    a,b = st.columns(2)
    a.metric("Manufacturing cost / box",money(cost/qty))
    b.metric("Selling price / box",money(price/qty))
    st.metric("Total selling price",money(price))
    a,b = st.columns(2)
    a.metric("Material cost",money(material))
    b.metric("Labour cost",money(labour))
    st.caption(f"{qty:,} finished boxes · {markup:g}% markup · Currency follows rate table.")
    st.write(f"Production cost: **{money(cost)}** · Markup: **{money(price-cost)}**")
    rows = []
    production = []
    for i,p in enumerate(parts,1):
        name = p["inputs"]["component"] or f"Component {i}"
        for category in ("material","labour"):
            for item,value in p[category].items():
                rows.append(dict(Component=name,Category=category.title(),Item=item,Amount=value))
        rows.append(dict(Component=name,Category="Additional",Item="Miscellaneous included",Amount=p["misc"]))
        production.append({"Component":name,"Machine":p["machine"]["Machine_size"],
                           "Print sheets":p["print_sheets"],"Lamination sheets":p["lamination_sheets"]})
    frame = pd.DataFrame(rows)
    a,b,c = st.tabs(["Cost breakdown","Production","Quote inputs"])
    with a:
        st.dataframe(frame,hide_index=True,use_container_width=True,
                     column_config={"Amount":st.column_config.NumberColumn(format="%.2f")})
    with b:
        st.dataframe(pd.DataFrame(production),hide_index=True,use_container_width=True)
        if any(p["machine"]["Machine_size"] == "20x29" for p in parts):
            st.warning("Legacy 25x36 selector uses the existing 20x29 rate row. Confirm with production before quoting.")
        with st.expander("Machine rates used"):
            for p in parts:
                st.dataframe(pd.DataFrame([p["machine"]]),hide_index=True,use_container_width=True)
    with c:
        for p in parts:
            st.dataframe(pd.DataFrame({"Field":list(p["inputs"]),"Value":[str(v) for v in p["inputs"].values()]}),
                         hide_index=True,use_container_width=True)
            if p["inputs"]["misc"] and not p["inputs"]["include_misc"]:
                st.warning("Entered miscellaneous costs are excluded from the selling price.")
    summary = pd.DataFrame([{"Category":"Summary","Item":k,"Amount":v} for k,v in
        [("Production total",cost),("Markup",price-cost),("Selling total",price),
         ("Selling price per box",price/qty),("Finished boxes",qty)]])
    st.download_button("Download estimate CSV",pd.concat([frame,summary],ignore_index=True).to_csv(index=False),
                       file_name=prefix+"_estimate.csv",mime="text/csv")
    st.caption("Foam and shipping are estimated separately.")

def show_box(rigid=False):
    prefix = "rigid" if rigid else "printed"
    key = prefix+"_parts"
    st.session_state.setdefault(key,[])
    st.session_state.setdefault(prefix+"_saved_markup",0)
    st.title("Rigid box estimator" if rigid else "Custom printed box estimator")
    st.caption("Create a manufacturing estimate and selling price from your production specifications.")
    if rigid:
        st.info("Add the lid, base, wrap or other parts separately with the same finished-box quantity. All component costs are combined.")
    generation_key = prefix+"_generation"
    st.session_state.setdefault(generation_key,0)
    if st.button("Start new estimate",key=prefix+"_reset"):
        st.session_state[key] = []
        st.session_state[prefix+"_saved_markup"] = 0
        st.session_state[generation_key] += 1
        st.rerun()
    left,right = st.columns([3,2],gap="large")
    with left:
        d,submitted = inputs(prefix+"_"+str(st.session_state[generation_key]),rigid)
    with right:
        if submitted:
            try:
                part = estimate(d,rates(),rigid)
                old = st.session_state[key]
                if rigid and old and part["quantity"] != old[0]["quantity"]:
                    raise ValueError("All rigid components must use the same quantity.")
                st.session_state[key] = old+[part] if rigid else [part]
                st.session_state[prefix+"_saved_markup"] = d["markup"]
                st.success("Component added." if rigid else "Estimate calculated.")
            except (ValueError,KeyError,IndexError,TypeError,OSError) as exc:
                st.error("Estimate not updated: "+str(exc))
        parts = st.session_state[key]
        if parts:
            if rigid:
                st.write(f"**{len(parts)} component(s) included**")
                if st.button("Remove last component",key=prefix+"_remove"):
                    st.session_state[key] = parts[:-1]
                    st.session_state[prefix+"_saved_markup"] = parts[-2]["inputs"]["markup"] if len(parts)>1 else 0
                    st.rerun()
            st.caption("Based on the last submitted specifications.")
            results(parts,st.session_state[prefix+"_saved_markup"],prefix)
        else:
            st.subheader("Your quote summary")
            st.write("Enter the production specifications and select Calculate estimate.")
            st.caption("No estimate yet.")
