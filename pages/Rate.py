import math
import pandas as pd
from pathlib import Path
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

st.divider()
st.subheader("Advanced customization")
with st.expander("Edit rates in bulk"):
    kind=st.selectbox("Choose rate table",["Manufacturing","Shipping","Foam"],key="bulk_kind")
    if kind=="Foam":
        filename="foam.csv"
        original=pd.read_csv(ROOT/filename)
        locked=["foam","thickness","dim"]
    else:
        filename="Rate.csv" if kind=="Manufacturing" else "Shiping_Rate.csv"
        original=rates(kind=="Shipping")
        locked=[original.columns[0]]
    with st.form("bulk_rates"):
        edited=st.data_editor(original,hide_index=True,use_container_width=True,disabled=locked,
            key="bulk_editor_"+kind,column_config={c:st.column_config.NumberColumn(min_value=0.,format="%.2f") for c in original.columns if c not in locked})
        confirm=st.checkbox("Confirm all edited rates")
        submitted=st.form_submit_button("Save rate table",type="primary")
    if submitted:
        if not confirm:
            st.warning("Confirm the update first.")
        else:
            try:
                numeric=edited.drop(columns=locked)
                if not all(math.isfinite(float(x)) and float(x)>=0 for x in numeric.to_numpy().ravel()):
                    raise ValueError("All rates must be finite, non-negative numbers.")
                if not edited[locked].equals(original[locked]):
                    raise ValueError("Rate identifiers cannot be changed here.")
                if kind=="Foam":
                    fd,temp=tempfile.mkstemp(dir=ROOT,suffix=".csv")
                    os.close(fd)
                    try:
                        edited.to_csv(temp,index=False)
                        os.replace(temp,ROOT/filename)
                    finally:
                        if os.path.exists(temp):
                            os.unlink(temp)
                else:
                    save(edited,filename)
                st.success("Rate table saved. Reopen this page to refresh all views.")
            except (OSError,ValueError,TypeError) as exc:
                st.error(str(exc))
    st.download_button("Back up current rate table",original.to_csv(index=False),file_name=filename,mime="text/csv",key="bulk_backup")
with st.expander("Add a new paper / board material"):
    st.caption("Uses the existing paper-material cost formula. Set an approved rate for each machine.")
    current=rates()
    with st.form("new_material"):
        name=st.text_input("Material name",max_chars=80,placeholder="e.g. SBS 350")
        rate_values=[st.number_input("Rate for "+str(machine),min_value=0.,key="new_rate_"+str(machine)) for machine in current["Machine_size"]]
        confirmed=st.checkbox("These rates are approved for estimating")
        add=st.form_submit_button("Add material",type="primary")
    if add:
        column="Material: "+name.strip()
        if not name.strip() or not confirmed or any(x<=0 for x in rate_values):
            st.warning("Enter a material name, positive rates, and confirm.")
        elif column in current.columns or name.strip() in current.columns:
            st.error("Material already exists.")
        else:
            try:
                latest=rates()
                if latest["Machine_size"].tolist()!=current["Machine_size"].tolist():
                    raise ValueError("Machine table changed; reload before adding.")
                latest[column]=rate_values
                save(latest,"Rate.csv")
                st.success("Material added. It is now available in the box estimator.")
            except (OSError,ValueError,TypeError) as exc:
                st.error(str(exc))
