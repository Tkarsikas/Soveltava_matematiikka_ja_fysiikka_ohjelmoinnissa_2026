import streamlit as st
import pandas as pd
from functions import (
    add_distance_velocity,
    calculate_steps_filtered,
    filter,
    filter_plot,
    plot_map,
    plot_psd,
    step_count_fourier,
)

acceleration_data_path = "./Data_aapo/Linear Acceleration.csv"
gps_data_path = "./Data_aapo/Location.csv"
acceleration_data = pd.read_csv(acceleration_data_path)
gps_data = pd.read_csv(gps_data_path)
acceleration_signal = acceleration_data["Linear Acceleration y (m/s^2)"]
sample_count = len(acceleration_signal)
dt = acceleration_data["Time (s)"].diff().median() #sensorin näytteenottotaajuus

st.set_page_config(
    page_title="Harjoitusanalyysi",
    layout="wide"
)

st.title("My jogging analysis")

fourier_steps = step_count_fourier(
    acceleration_data,
    acc_col="Linear Acceleration y (m/s^2)",
    time_col="Time (s)",
)

distance_data = add_distance_velocity(
    gps_data,
    lat_col="Latitude (°)",
    lon_col="Longitude (°)",
    time_col="Time (s)",
)

order = 3
cutoff = 0.2
filtered_acceleration = filter(acceleration_data, order, cutoff)
filtered_steps = calculate_steps_filtered(filtered_acceleration)
total_distance = distance_data["total_distance"].max()
total_time = distance_data["Time (s)"].max()
average_speed = total_distance / total_time

st.write("Askeleet suodatetusta signaalista: ", filtered_steps)
st.write("Askeleet fourier analyysistä: ", fourier_steps)
st.write("Kokonaismatka: ", total_distance)
st.write("keskinopeus: ", average_speed)
st.write("keskimääräinen askelpituus: ", total_distance / filtered_steps)


plot_psd(dt, acceleration_signal, sample_count, 0, 5)
filter_plot(filtered_acceleration)
plot_map(gps_data)
