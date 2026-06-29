import streamlit as st
import pandas as pd
import math

# Function to perform a calculation
def perform_calculation(material, height, l,w,h,df,qty):
    # print(df)
    foam=df[(df["foam"]==material) & (df["thickness"]==option)]
    dim=foam["dim"].iloc[0].split("x")
    length,width=int(dim[0]),int(dim[1])
    try:
        total_slice=max(((width//w)*(length//l)*(height//h)),((length//l)*(width//w)*(height//h)))
        sheets=math.ceil(qty/total_slice)
    except:
        total_slice=sheets=0
    
    price=foam["price"].iloc[0]*sheets
    return [total_slice,sheets,price]


# Initialize session state for storing results
if 'results' not in st.session_state:
    total_result=0
    st.session_state.results = []
    st.session_state['df_foam'] = pd.read_csv("foam.csv")


#################################################
st.sidebar.header("Foam Selection")
# Dropdown to select material
col1,col2=st.sidebar.columns(2)
material = col1.selectbox("Select Material", ["Molty", "EVA Normal", "EVA Fine"])

# Dynamic options based on selected material
if material == 'Molty':
    option = col2.selectbox("Select Option", [5,6,8,10,12,18,22,24,25,4])
elif material == 'EVA Normal':
    option = 30
    col2.write(f"Option: {option}")
elif material == 'EVA Fine':
    option = 27
    col2.write(f"Option: {option}")

# Inputs for width and height
col1,col2=st.sidebar.columns(2)
length = col1.number_input("Length", min_value=0.0)
width = col2.number_input("Width", min_value=0.0)
col1,col2=st.sidebar.columns(2)
height = col1.number_input("Height", min_value=0.0,)
qty = col2.number_input("Quantity", min_value=0.0, )
col1,col2=st.sidebar.columns(2)
pasting = col1.number_input("Pasting", min_value=0,step=1)
laser = col2.number_input("Laser cutting", min_value=0,step=1 )
col1,col2=st.sidebar.columns(2)
    # Button to perform the next calculation
if col1.button('Next Calculation'):
    result = perform_calculation(material, option,length ,width, height,st.session_state['df_foam'],qty)
    current_cal={"Slice_No":result[0],"Sheet":result[1],"Price":result[2],
                 "Pasting":pasting,"Laser":laser,"Total":result[-1]+pasting+laser}
    st.session_state.results.append(current_cal)
    # st.success(f"total_slice:{result[0]}, sheets:{result[1]},price:{result[2]}")
    st.table(st.session_state.results)
    df1=pd.DataFrame(st.session_state.results)
    st.write(f'Total price is :{df1["Total"].sum()}')

# # Button to show final result
# if col2.button('Show Final Result'):
#     total_result = sum(st.session_state.results)

# ##################################################
# try:
#     st.write(f"Final Result: {total_result}")
# except:
#     st.write(f"Final Result: {0}")

# st.write("Current Results:", st.session_state.results)
