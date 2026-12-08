import streamlit as st
import pandas as pd
import urllib.request
from pathlib import Path

url = "https://raw.githubusercontent.com/Tkarsikas/Soveltava_matematiikka_ja_fysiikka_ohjelmoinnissa_2026/refs/heads/main/Project/functions.py"

path = Path(__file__).parent / "functions.py"

if not path.exists():
    urllib.request.urlretrieve(url, path)

from functions import (
    add_distance_velocity,
    filter_signal,
    filter_gps_accuracy,
    step_count_filtered,
    step_count_fourier,
    plot_filtered_signal,
    plot_map,
    plot_psd,
)

#acceleration_data_path = "./Data_aapo/Linear Acceleration.csv"
acceleration_data_path = "https://raw.githubusercontent.com/Tkarsikas/Soveltava_matematiikka_ja_fysiikka_ohjelmoinnissa_2026/refs/heads/main/Project/Data_aapo/Linear%20Acceleration.csv"
#gps_data_path = "./Data_aapo/Location.csv"
gps_data_path = "https://raw.githubusercontent.com/Tkarsikas/Soveltava_matematiikka_ja_fysiikka_ohjelmoinnissa_2026/refs/heads/main/Project/Data_aapo/Location.csv"
acceleration_data = pd.read_csv(acceleration_data_path)
gps_data = pd.read_csv(gps_data_path)
gps_data = filter_gps_accuracy(gps_data, max_accuracy_m=20.0)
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
cutoff = 5 #hz
filtered_acceleration = filter_signal(
    acceleration_data,
    order,
    cutoff,
    acc_col="Linear Acceleration y (m/s^2)",
    time_col="Time (s)"
)
filtered_steps = step_count_filtered(filtered_acceleration)
total_distance = distance_data["total_distance"].max()
total_time = distance_data["Time (s)"].max()
average_speed = total_distance / total_time

st.write("Askeleet suodatetusta signaalista: ", filtered_steps)
st.write("Askeleet fourier analyysistä: ", fourier_steps)
st.write("Kokonaismatka: ", total_distance)
st.write("keskinopeus: ", average_speed)
st.write("keskimääräinen askelpituus: ", total_distance / filtered_steps)


plot_psd(dt, acceleration_signal, sample_count, 0, 5)
plot_filtered_signal(filtered_acceleration)
plot_map(gps_data)
