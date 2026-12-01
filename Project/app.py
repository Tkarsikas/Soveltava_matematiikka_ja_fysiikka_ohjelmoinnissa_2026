import streamlit as st
import pandas as pd
import numpy as np
from streamlit_folium import st_folium
from functions import calculate_steps_fourier, plot_psd, plot_map, filter_plot, filter, calculate_steps

#"Time (s)","Linear Acceleration x (m/s^2)","Linear Acceleration y (m/s^2)","Linear Acceleration z (m/s^2)"
pathAcc = "./Data/Linear Acceleration.csv" 
pathGPS = "./Data/Location.csv"
dfAcc = pd.read_csv(pathAcc)
dfGPS = pd.read_csv(pathGPS)


st.set_page_config(
    page_title="Harjoitusanalyysi",
    layout="wide"
)

st.title("My jogging analysis")

order = 3
cutoff = 1
filtered_acc = filter(dfAcc, order, cutoff) #datan suodatus
steps = calculate_steps(filtered_acc) #askelten laskeminen
steps = filter_plot(filtered_acc) #suodatetun kuvaajan piirto
#st.line_chart(dfAcc, x="Time (s)", y= "Linear Acceleration y (m/s^2)", y_label= 'Acc x [m/s^2]' , x_label='Time' )

#Laske ja piirrä tehospektri, voi määrittää myös x-akselin leveyden
dt = 0.01
fAcc = dfAcc["Linear Acceleration y (m/s^2)"]
N = len(fAcc)
x_min = 0
x_max = 5
plot_psd(dt, fAcc, N, x_min, x_max )

#kartan piirto
plot_map(dfGPS)
