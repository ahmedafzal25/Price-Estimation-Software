import math
import pandas as pd
import streamlit as st
from ui_common import start, money
from box_pricing import ROOT

start("Foam inserts")
st.title("Foam insert estimator")
st.caption("Calculate stock usage and cutting, pasting and material costs.")
table = pd.read_csv(ROOT/"foam.csv")
st.session_state.setdefault("foam_results",[])
a,b = st.columns([3,2],gap="large")
with a:
    material = st.selectbox("Foam material",table["foam"].unique())
    available = table[table["foam"]==material]
    thickness = st.selectbox("Stock thickness (rate table units)",available["thickness"].tolist())
    stock = available[available["thickness"]==thickness].iloc[0]
    st.caption(f"Stock: {stock['dim']} · Price per sheet: {money(stock['price'])}")
    with st.form("foam_form"):
        st.caption("Use the same dimensional units as the existing foam stock table.")
        x,y,z = st.columns(3)
        length = x.number_input("Insert length",min_value=0.0)
        width = y.number_input("Insert width",min_value=0.0)
        height = z.number_input("Insert height",min_value=0.0)
        x,y,z = st.columns(3)
        qty = x.number_input("Required inserts",min_value=1,step=1)
        pasting = y.number_input("Pasting (total)",min_value=0.0)
        laser = z.number_input("Laser cutting (total)",min_value=0.0)
        submitted = st.form_submit_button("Add insert calculation",type="primary",use_container_width=True)
    if submitted:
        if min(length,width,height)<=0:
            st.error("Enter positive insert dimensions.")
        else:
            sheet_l,sheet_w = map(float,stock["dim"].split("x"))
            slices = int((sheet_w//width)*(sheet_l//length)*(thickness//height))
            if slices<1:
                st.error("Insert does not fit the stock using the existing cutting orientation.")
            elif stock["price"]<=0:
                st.error("No positive sheet price is configured for this thickness.")
            else:
                sheets = math.ceil(qty/slices)
                cost = sheets*stock["price"]
                st.session_state.foam_results.append({"Material":material,"Thickness":thickness,
                    "Length":length,"Width":width,"Height":height,"Quantity":qty,
                    "Inserts per sheet":slices,"Sheets":sheets,"Material cost":cost,
                    "Pasting":pasting,"Laser cutting":laser,"Total":cost+pasting+laser})
with b:
    st.subheader("Foam summary")
    if st.session_state.foam_results:
        data = pd.DataFrame(st.session_state.foam_results)
        st.metric("Total foam estimate",money(data["Total"].sum()))
        st.metric("Stock sheets",int(data["Sheets"].sum()))
        st.write(f"{len(data)} insert calculation(s)")
        st.download_button("Download foam estimate",data.to_csv(index=False),file_name="foam_estimate.csv",mime="text/csv")
        x,y = st.columns(2)
        if x.button("Remove last"):
            st.session_state.foam_results.pop()
            st.rerun()
        if y.button("Clear all"):
            st.session_state.foam_results = []
            st.rerun()
    else:
        st.info("Add an insert to see the total.")
if st.session_state.foam_results:
    st.subheader("Insert breakdown")
    st.dataframe(pd.DataFrame(st.session_state.foam_results),hide_index=True,use_container_width=True)
