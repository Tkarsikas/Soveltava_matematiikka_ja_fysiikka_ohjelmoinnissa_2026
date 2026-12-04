import streamlit as st
import pandas as pd
import numpy as np
from streamlit_folium import st_folium
from functions import plot_psd, plot_map, filter_plot, filter, calculate_steps, add_distance_velocity, step_count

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

fourier_Steps = step_count(dfAcc, acc_col="Linear Acceleration z (m/s^2)", time_col="Time (s)",)
distance = add_distance_velocity(dfGPS, lat_col="Latitude (°)", lon_col="Longitude (°)", time_col="Time (s)",)

order = 3
cutoff = 1
filtered_acc = filter(dfAcc, order, cutoff) #datan suodatus
steps_filtered = calculate_steps(filtered_acc) #askelten laskeminen

st.write("suodatetut askeleet: ", steps_filtered)
st.write("fourier askeleet: ", fourier_Steps)

total_distance = distance['total_distance'].max()
total_time = distance['Time (s)'].max()

st.write("Kokonaismatka: ", total_distance)
average_speed = total_distance/total_time
st.write("keskinopeus: ", average_speed)
st.write("keskimääräinen askelpituus: ", total_distance/steps_filtered )

filter_plot(filtered_acc) #suodatetun kuvaajan piirto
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

