"""User-facing printed and rigid box quote builder."""
import pandas as pd
import math
from copy import deepcopy
from quote_workspace import DEFAULTS, PRESETS, clean_inputs, draft_json, read_draft, workbook
from quote_form import inputs
from quote_tools import fit_blanks, compare_quantities, selling_summary
import streamlit as st
from box_pricing import estimate, rates, totals
from ui_common import money, number

def results(parts,markup,prefix):
    material,labour,misc,cost,price = totals(parts,markup)
    qty = parts[0]["quantity"]
    st.subheader("Estimate summary")
    a,b = st.columns(2)
    a.metric("Manufacturing cost / box",money(cost/qty))
    b.metric("Selling price / box",money(price/qty))
    st.metric("Total selling price",money(price),help="Before any quote-specific discounts, taxes or extra charges.")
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
    st.caption("Foam and shipping are separate unless explicitly included below.")
    with st.expander("Customer quote & profit calculator",expanded=True):
        st.caption("Discount applies to the box selling price. Additional charges are passed through at cost.")
        x,y=st.columns(2)
        extras=x.number_input("Extra charges (total)",min_value=0.0,key=prefix+"_extras")
        discount=y.number_input("Discount (%)",min_value=0.0,max_value=100.0,key=prefix+"_discount")
        x,y=st.columns(2)
        tax=x.number_input("Tax (%)",min_value=0.0,max_value=100.0,key=prefix+"_tax")
        currency=y.text_input("Currency label (no conversion)",value="PKR",max_chars=12,key=prefix+"_currency")
        method=st.radio("Price adjustment",["Use calculated markup","Custom markup","Target gross margin"],horizontal=True,key=prefix+"_price_method")
        final_markup=markup
        if method=="Custom markup":
            final_markup=st.number_input("Custom markup (%)",min_value=0.,value=float(markup),key=prefix+"_final_markup")
        elif method=="Target gross margin":
            margin=st.number_input("Target margin before discount (%)",min_value=0.,max_value=99.,value=float(min(99,100*markup/(100+markup))),key=prefix+"_target_margin")
            final_markup=100*margin/(100-margin)
        shipping=st.session_state.get("shipping_quote",{})
        foam=st.session_state.get("foam_results",[])
        shipping_charge=shipping.get("Shipping cost",0) if shipping and st.checkbox("Include last shipping estimate",key=prefix+"_include_shipping",help="Confirm this shipping estimate belongs to the current job.") else 0
        foam_charge=sum(f["Total"] for f in foam) if foam and st.checkbox("Include current foam estimate",key=prefix+"_include_foam",help="Confirm insert quantities match this order.") else 0
        charges=extras+shipping_charge+foam_charge
        q=selling_summary(parts,final_markup,charges,discount,tax)
        x,y=st.columns(2)
        x.metric("Final customer total",currency+" "+money(q["invoice"]))
        y.metric("Final price / box",money(q["invoice_unit"]))
        x,y=st.columns(2)
        x.metric("Estimated profit",money(q["profit"]))
        y.metric("Gross margin",f"{q['margin']:.1f}%")
        if q["profit"]<0:
            st.warning("This quote is below cost.")
        with st.expander("Customize customer quotation"):
            company=st.text_input("Company name",value="Packaging",key=prefix+"_company")
            terms=st.text_area("Quotation terms",value="Subject to confirmation of artwork, dimensions and production specifications.",key=prefix+"_terms")
        customer=parts[0]["inputs"]
        specs="\n".join(f"{p['inputs']['component'] or 'Component'}: {p['inputs']['material']}, {p['inputs']['gsm']:g} GSM, {p['inputs']['cmyk']} process colors, outside {p['inputs']['outside']} lamination" for p in parts)
        info=[("Company",company),("Client",customer.get("client","")),("Reference",customer.get("job","")),
            ("Product",customer.get("box_style","")),("Finished size",customer.get("finished_size","")),
            ("Quantity",qty),("Specifications",specs),("Currency",currency),("Subtotal",round(q["selling"],2)),
            ("Additional charges included",round(charges,2)),("Discount (%)",discount),("Tax",round(q["tax"],2)),
            ("Grand total",round(q["invoice"],2)),("Unit price incl. tax",round(q["invoice_unit"],2)),
            ("Notes",customer.get("notes","")),("Terms",terms)]
        quote="PACKAGING QUOTATION\n"+"\n".join(f"{k}: {v}" for k,v in info)
        st.download_button("Download customer quotation",quote,file_name="customer_quote.txt",mime="text/plain",key=prefix+"_customer")
        st.download_button("Download customer Excel quotation",workbook({"Quotation":pd.DataFrame(info,columns=["Quotation","Value"])}),file_name="customer_quote.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",key=prefix+"_customer_xlsx")
        settings={"extras":charges,"discount":discount,"tax":tax,"currency":currency,"company":company,"terms":terms}
        st.download_button("Save editable quote draft",draft_json(parts,prefix=="rigid",final_markup,settings),file_name=prefix+"_draft.json",mime="application/json",key=prefix+"_draft")
        name=st.text_input("Reusable template name",placeholder="e.g. Standard cosmetic carton",key=prefix+"_template_name")
        if st.button("Save as custom template",key=prefix+"_save_template"):
            if not name.strip() or name.strip() in PRESETS or name.strip()=="Loaded quote":
                st.warning("Enter a unique custom template name.")
            else:
                templates=st.session_state.setdefault(prefix+"_templates",{})
                template=deepcopy(parts[0]["inputs"])
                for field in ("client","email","phone","job","csr","notes"):
                    template[field]=""
                templates[name.strip()[:100]]=template
                st.toast("Template saved for this session.")
                st.rerun()
    with st.expander("Internal estimate & production details"):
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
        st.download_button("Download internal Excel estimate",workbook({"Summary":summary,"Cost breakdown":frame,"Production":pd.DataFrame(production)}),file_name="internal_estimate.xlsx",mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",key=prefix+"_excel")
    with st.expander("Compare order quantities"):
        st.caption("Uses the same specifications and saved machine rates. Manual packing, tape and miscellaneous totals remain fixed; review them before quoting.")
        raw=st.text_input("Quantities, separated by commas",value="250, 500, 1000, 2500, 5000",key=prefix+"_compare")
        if st.button("Compare prices",key=prefix+"_compare_btn"):
            try:
                quantities=[int(x.strip()) for x in raw.split(",") if x.strip()]
                if not quantities or len(quantities)>12:
                    raise ValueError("Enter 1 to 12 quantities.")
                st.session_state[prefix+"_comparison"]=compare_quantities(parts,quantities,markup,prefix=="rigid")
            except (ValueError,KeyError,TypeError) as exc:
                st.session_state.pop(prefix+"_comparison",None)
                st.error(str(exc))
        if prefix+"_comparison" in st.session_state:
            st.dataframe(st.session_state[prefix+"_comparison"],hide_index=True,use_container_width=True)
            st.download_button("Download comparison",st.session_state[prefix+"_comparison"].to_csv(index=False),file_name="quantity_comparison.csv",mime="text/csv",key=prefix+"_compare_csv")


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
        for suffix in ("_comparison","_extras","_discount","_compare","_tax","_loaded","_include_shipping","_include_foam","_price_method","_final_markup","_target_margin"):
            st.session_state.pop(prefix+suffix,None)
        st.session_state[prefix+"_saved_markup"] = 0
        st.session_state[prefix+"_preset"]="Custom"
        st.session_state[generation_key] += 1
        st.rerun()
    with st.expander("Open a saved quote draft"):
        uploaded=st.file_uploader("Upload quote draft (.json)",type=["json"],key=prefix+"_upload")
        if st.button("Open draft",disabled=uploaded is None,key=prefix+"_open"):
            try:
                specs,markup,settings=read_draft(uploaded.getvalue(),rigid)
                parts=[estimate(d,rates(),rigid) for d in specs]
                st.session_state[key]=parts
                st.session_state[prefix+"_saved_markup"]=markup
                st.session_state.pop(prefix+"_editing",None)
                st.session_state[prefix+"_loaded"]={**specs[0],"markup":markup}
                for field in ("extras","discount","tax","currency","company","terms"):
                    if field in settings:
                        value=settings[field]
                        if field in ("extras","discount","tax"):
                            if not isinstance(value,(float,int)) or not math.isfinite(value) or value<0 or (field!="extras" and value>100):
                                continue
                            value=float(value)
                        elif not isinstance(value,str) or len(value)>5000:
                            continue
                        st.session_state[prefix+"_"+field]=value[:12] if field=="currency" else value
                st.session_state[prefix+"_preset"]="Loaded quote"
                st.session_state[prefix+"_price_method"]="Use calculated markup"
                st.session_state[prefix+"_include_shipping"]=False
                st.session_state[prefix+"_include_foam"]=False
                st.session_state[generation_key]+=1
                st.session_state.pop(prefix+"_comparison",None)
                st.rerun()
            except (ValueError,TypeError,KeyError,IndexError,OSError) as exc:
                st.error("Could not open draft: "+str(exc))
        st.caption("Drafts store specifications, not frozen prices. Opening recalculates using current rates.")
    if st.session_state[key]:
        previous=st.session_state[key]
        col_a,col_b=st.columns([3,2])
        edit_idx=col_a.selectbox("Existing component",range(len(previous)),format_func=lambda i:previous[i]["inputs"]["component"] or f"Component {i+1}",key=prefix+"_edit_index_"+str(len(previous))) if rigid else 0
        if col_b.button("Edit existing specifications",key=prefix+"_edit_existing"):
            st.session_state[prefix+"_loaded"]={**deepcopy(previous[edit_idx]["inputs"]),"markup":st.session_state[prefix+"_saved_markup"]}
            st.session_state[prefix+"_editing"]=edit_idx
            st.session_state[prefix+"_preset"]="Loaded quote"
            st.session_state[generation_key]+=1
            st.rerun()
    a,b = st.columns([1,1])
    mode = a.radio("Quote mode",["Quick quote","Advanced"],horizontal=True,key=prefix+"_mode")
    presets={**PRESETS,**st.session_state.get(prefix+"_templates",{})}
    if prefix+"_loaded" in st.session_state:
        presets["Loaded quote"]=st.session_state[prefix+"_loaded"]
    preset = b.selectbox("Starting template",list(presets),key=prefix+"_preset")
    if prefix+"_editing" in st.session_state:
        st.info("Editing an existing component. Submit to replace it instead of adding another.")
        if st.button("Cancel edit",key=prefix+"_cancel_edit"):
            st.session_state.pop(prefix+"_editing",None)
            st.session_state[prefix+"_preset"]="Custom"
            st.rerun()
    st.caption("Choose a template, enter the sheet size and order quantity, then calculate. All starting values are editable.")
    left,right = st.columns([3,2],gap="large")
    with left:
        d,submitted = inputs(prefix+"_"+str(st.session_state[generation_key])+"_"+mode+"_"+preset,rigid,mode=="Quick quote",presets[preset],editing=prefix+"_editing" in st.session_state)
    with right:
        if submitted:
            try:
                d=clean_inputs(d)
                part = estimate(d,rates(),rigid)
                old = st.session_state[key]
                if rigid and old and part["quantity"] != old[0]["quantity"]:
                    raise ValueError("All rigid components must use the same quantity.")
                editing=st.session_state.get(prefix+"_editing")
                if rigid and editing is not None and 0<=editing<len(old):
                    updated=list(old)
                    updated[editing]=part
                    st.session_state[key]=updated
                else:
                    st.session_state[key] = old+[part] if rigid else [part]
                st.session_state.pop(prefix+"_editing",None)
                st.session_state.pop(prefix+"_comparison",None)
                st.session_state[prefix+"_saved_markup"] = d["markup"]
                st.toast("Estimate updated." if editing is not None else ("Component added." if rigid else "Estimate calculated."))
                st.rerun()
            except (ValueError,KeyError,IndexError,TypeError,OSError) as exc:
                st.error("Estimate not updated: "+str(exc))
        parts = st.session_state[key]
        if parts:
            if rigid:
                st.write(f"**{len(parts)} component(s) included**")
                if st.button("Remove last component",key=prefix+"_remove"):
                    st.session_state[key] = parts[:-1]
                    st.session_state.pop(prefix+"_editing",None)
                    st.session_state.pop(prefix+"_comparison",None)
                    st.session_state[prefix+"_saved_markup"] = parts[-2]["inputs"]["markup"] if len(parts)>1 else 0
                    st.rerun()
            st.caption("Based on the last submitted specifications.")
            results(parts,st.session_state[prefix+"_saved_markup"],prefix)
        else:
            st.subheader("Your quote summary")
            st.write("Enter the production specifications and select Calculate estimate.")
            st.caption("No estimate yet.")

    with st.expander("Sheet layout assistant — find boxes per sheet"):
        st.caption("Enter flat dieline bounding dimensions, not assembled box dimensions. This is a rectangular grid estimate only; verify gripper, bleed and die layout.")
        a,b,c = st.columns(3)
        sl=a.number_input("Stock sheet length (in)",min_value=0.0,key=prefix+"_layout_sl")
        sw=b.number_input("Stock sheet width (in)",min_value=0.0,key=prefix+"_layout_sw")
        gap=c.number_input("Gap between blanks (in)",min_value=0.0,key=prefix+"_layout_gap")
        a,b,c=st.columns(3)
        bl=a.number_input("Flat blank length (in)",min_value=0.0,key=prefix+"_layout_bl")
        bw=b.number_input("Flat blank width (in)",min_value=0.0,key=prefix+"_layout_bw")
        edge=c.number_input("Edge allowance per side (in)",min_value=0.0,key=prefix+"_layout_edge")
        if min(sl,sw,bl,bw)>0:
            try:
                normal,rotated=fit_blanks(sl,sw,bl,bw,gap,edge)
                a,b,c=st.columns(3)
                a.metric("Normal layout",normal)
                b.metric("Rotated layout",rotated)
                c.metric("Suggested up count",max(normal,rotated))
                st.caption("Enter this count manually in the quote after confirming production feasibility.")
            except ValueError as exc:
                st.error(str(exc))
