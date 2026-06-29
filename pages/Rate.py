import streamlit as st
import pandas as pd
import os
st.set_page_config(layout="wide")
# if "df" not in st.session_state:
#   if os.path.exists("Rate.csv"):
#       st.session_state["df"]=pd.read_csv("Rate.csv")
#   else:
#       st.session_state["df"]=pd.read_csv("rate_.csv")
#       st.session_state["df"].to_csv("Rate.csv",index=False)
# df=st.session_state["df"]
# ########################################################
# if "df_ship" not in st.session_state:
#   if os.path.exists("Shiping_Rate.csv"):
#       st.session_state["df_ship"]=pd.read_csv("Shiping_Rate.csv")
#   else:
#       st.session_state["df_ship"]=pd.read_csv("Shiping_rate.csv")
#       st.session_state["df_ship"].to_csv("Shiping_rate.csv",index=False)
# df_ship=st.session_state["df_ship"]
# #########################################################
if (st.session_state['login']) and (st.session_state["result"].get("role")=="admin"):
    df=st.session_state["df"]
    lab_df=st.session_state["lab_df"]
    shiping_df=st.session_state["shiping_df"]
    ###############################################
    ################### Shipping ##################

    df_ship=st.session_state["df_ship"]

    form=st.sidebar.form("Rate Update")
    m_size=form.selectbox(
        "Machine Size",
        ["12x17","23x17", "25x36", "28x40","35x45","40x56"])
    # # enter_age=form.checkbox("Enable Age")
    Col=form.selectbox(
        "Feature",df.columns[1:10]
        # ["12x17","23x17", "25x36", "28x40","35x45","40x56"]
        )
    Rate=form.number_input("Rate",)
    submitted = form.form_submit_button("Submit")
    if submitted:
        try:
            df.loc[df.Machine_size ==m_size,Col]=Rate
            df.to_csv("Rate.csv",index=False)
        except Exception as e:
            print(e)

    form1=st.sidebar.form("Rate_Update")
    # Col=form1.selectbox(
    #     "Feature",df.columns[10:]
    #     )
    Col=form1.selectbox(
        "Feature",df.columns[10:]
        )
    Rate=form1.number_input("Rate",)
    submit = form1.form_submit_button("Submit")
    if submit:
        try:
            df.loc[:,Col]=Rate
            df.to_csv("Rate.csv",index=False)
        except Exception as e:
            print(e)
    ####################################################################
    form2=st.sidebar.form("Rate_Update_ship")

    Col=form2.selectbox(
        "Feature",df_ship.columns[4:]
        )
    Rate=form2.number_input("Rate",)
    submit = form2.form_submit_button("Submit_ship")
    if submit:
        try:
            df_ship.loc[:,Col]=Rate
            df_ship.to_csv("Shiping_Rate.csv",index=False)
        except Exception as e:
            print(e)
    ##############################################
    form3=st.sidebar.form("Shiping_Rate Update")
    kg=form3.selectbox(
        "Kg",
        [1,2,5,10,15,20,25,])
    # # enter_age=form.checkbox("Enable Age")
    Col=form3.selectbox(
        "Feature",df_ship.columns[1:4]
        # ["12x17","23x17", "25x36", "28x40","35x45","40x56"]
        )
    Rate=form3.number_input("Rate",)
    submitted = form3.form_submit_button("Submit")
    if submitted:
        try:
            df_ship.loc[df_ship.KG ==kg,Col]=Rate
            df_ship.to_csv("Shiping_Rate.csv",index=False)
        except Exception as e:
            print(e)


    ##############################################
    st.dataframe(df.iloc[:,:10],hide_index=True,width=1000)
    st.dataframe(df.iloc[:1,10:21],hide_index=True,width=1000)
    st.dataframe(df.iloc[:1,21:],hide_index=True,width=1000)
    st.dataframe(df_ship,hide_index=True,width=1000)
    @st.cache_data
    def convert_df(df):
        # IMPORTANT: Cache the conversion to prevent computation on every rerun
        return df.to_csv(index=False).encode('utf-8')

    csv = convert_df(df)
    st.sidebar.download_button(
        label="Download data as CSV",
        data=csv,
        file_name='Rate.csv',
        mime='text/csv',
    )
