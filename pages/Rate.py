import math
import os
import tempfile
import streamlit as st
from ui_common import start
from box_pricing import ROOT, rates

start("Rate management",admin=True)
st.title("Rate management")
st.caption("Edit manufacturing and shipping rates. Existing calculated quotes retain their submitted costs.")

def save(table,filename):
    if not all(math.isfinite(float(v)) and float(v)>=0 for v in table.iloc[:,1:].to_numpy().ravel()):
        raise ValueError("Rates must be finite and non-negative.")
    fd,temp = tempfile.mkstemp(dir=ROOT,suffix=".csv")
    os.close(fd)
    try:
        table.to_csv(temp,index=False)
        os.replace(temp,ROOT/filename)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

df = rates()
ship = rates(True)
category = st.radio("Rate category",["Machine operations","Materials & finishing","Courier weight slabs","Courier volume rates"],horizontal=True)
shipping = category.startswith("Courier")
table = ship if shipping else df
row_field = "KG" if shipping else "Machine_size"
filename = "Shiping_Rate.csv" if shipping else "Rate.csv"
global_scope = category in ["Materials & finishing","Courier volume rates"]
columns = {"Machine operations":df.columns[1:10],"Materials & finishing":df.columns[10:],
           "Courier weight slabs":ship.columns[1:4],"Courier volume rates":ship.columns[4:]}[category]
a,b = st.columns(2)
feature = a.selectbox("Feature",list(columns))
if global_scope:
    b.caption("This change applies to all rows, matching the original rate editor.")
    current = float(table[feature].iloc[0])
    row = None
else:
    row = b.selectbox("Weight slab (kg)" if shipping else "Machine",table[row_field].tolist())
    current = float(table.loc[table[row_field]==row,feature].iloc[0])
with st.form("rate_form"):
    value = st.number_input("New rate",min_value=0.0,value=current,key=f"{category}_{feature}_{row}_{current}")
    confirmed = st.checkbox("Confirm rate update")
    submitted = st.form_submit_button("Save rate",type="primary")
if submitted:
    if not confirmed:
        st.warning("Confirm the update before saving.")
    else:
        try:
            latest = rates(shipping)
            mask = slice(None) if global_scope else latest[row_field]==row
            latest.loc[mask,feature] = value
            save(latest,filename)
            st.success("Rate saved.")
        except (ValueError,OSError,KeyError) as exc:
            st.error("Rate not saved: "+str(exc))
st.subheader("Current rate tables")
a,b = st.tabs(["Manufacturing","Shipping"])
with a:
    data = rates()
    st.dataframe(data,hide_index=True,use_container_width=True)
    st.download_button("Download manufacturing rates",data.to_csv(index=False),file_name="Rate.csv",mime="text/csv")
with b:
    data = rates(True)
    st.dataframe(data,hide_index=True,use_container_width=True)
    st.download_button("Download shipping rates",data.to_csv(index=False),file_name="Shiping_Rate.csv",mime="text/csv")
