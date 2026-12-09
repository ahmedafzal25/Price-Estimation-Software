import math
import pandas as pd
import streamlit as st
from ui_common import start, money
from box_pricing import rates
from function_file import shipping_cost, shipping_cost_vol

start("Shipping")
st.title("Shipping estimator")
st.caption("Estimate courier charges separately from box manufacturing.")
a,b = st.columns([3,2],gap="large")
with a:
    courier = st.selectbox("Courier",["Compare all couriers","FED EX","SKY Net","DHL"])
    mode = st.radio("Weight method",["Paper weight","Volumetric weight"],horizontal=True)
    with st.form("shipping_form"):
        x,y = st.columns(2)
        length = x.number_input("Length (inches)",min_value=0.0)
        width = y.number_input("Width (inches)",min_value=0.0)
        if mode == "Volumetric weight":
            height = st.number_input("Height (inches)",min_value=0.0)
            gsm = 0
        else:
            gsm = st.number_input("GSM",min_value=0.0)
            height = 0
        x,y = st.columns(2)
        quantity = x.number_input("Quantity",min_value=1,step=1)
        extra = y.number_input("Additional packaging weight (kg)",min_value=0.0)
        submitted = st.form_submit_button("Calculate shipping",type="primary",use_container_width=True)
with b:
    st.subheader("Shipping summary")
    if submitted:
        try:
            if min(length,width)<=0 or (mode=="Paper weight" and gsm<=0) or (mode=="Volumetric weight" and height<=0):
                raise ValueError("Enter positive dimensions and stock weight or height.")
            table = rates(True)
            options = ["FED EX","SKY Net","DHL"] if courier=="Compare all couriers" else [courier]
            quotes=[]
            for carrier in options:
                if mode=="Volumetric weight":
                    price,weight = shipping_cost_vol(length,width,height,quantity,table,carrier,extra)
                else:
                    price,weight = shipping_cost(length,width,gsm,quantity,table,carrier,extra)
                if not math.isfinite(weight) or not math.isfinite(price) or weight<=0 or price<=0:
                    raise ValueError("No positive valid rate returned for "+carrier)
                quotes.append({"Courier":carrier,"Method":mode,"Length":length,"Width":width,
                    "Height":height,"GSM":gsm,"Quantity":quantity,"Additional kg":extra,"Weight (kg)":weight,"Shipping cost":price})
            quotes.sort(key=lambda q:q["Shipping cost"])
            st.session_state.shipping_options=quotes
            st.session_state.shipping_quote=quotes[0]
        except (ValueError,KeyError,OSError,TypeError) as exc:
            st.error(str(exc))
    if "shipping_quote" in st.session_state:
        q = st.session_state.shipping_quote
        st.metric("Lowest estimated shipping cost" if len(st.session_state.get("shipping_options",[]))>1 else "Shipping estimate",money(q["Shipping cost"]))
        st.caption("Courier: "+q["Courier"])
        options=st.session_state.get("shipping_options",[q])
        if len(options)>1:
            st.dataframe(pd.DataFrame(options)[["Courier","Weight (kg)","Shipping cost"]],hide_index=True,use_container_width=True)
        st.metric("Calculated weight",f"{q['Weight (kg)']:,.2f} kg")
        st.caption("Last calculated result. Existing courier slab formula retained; verify carrier charges.")
        st.download_button("Download shipping estimate",pd.DataFrame(options).to_csv(index=False),
                           file_name="shipping_estimate.csv",mime="text/csv")
        if st.button("Clear result"):
            del st.session_state.shipping_quote
            st.session_state.pop("shipping_options",None)
            st.rerun()
    else:
        st.info("Enter shipment details to calculate a price.")
