from scipy.signal import butter, filtfilt
import streamlit as st
import numpy as np
import pandas as pd
import folium
from streamlit_folium import st_folium




def plot_psd(dt, f, N, x_min, x_max): #Tehospektrin kuvaaja
    fourier = np.fft.fft(f, N)
    psd = fourier * np.conj(fourier) / N
    frequencies = np.fft.fftfreq(N, dt)
    positive_frequencies = np.arange(1, np.floor(N / 2), dtype='int')

    psd_data = pd.DataFrame({
        "Frequency (Hz)": frequencies[positive_frequencies],
        "PSD": psd[positive_frequencies].real,
    })
    visible_psd = psd_data[
        (psd_data["Frequency (Hz)"] >= x_min)
        & (psd_data["Frequency (Hz)"] <= x_max)
    ]
    st.line_chart(
        visible_psd,
        x="Frequency (Hz)",
        y="PSD",
        x_label="Taajuus (Hz)",
        y_label="Teho"
    )


def plot_map(data): #Kartan piirto
    start_lat = data['Latitude (°)'].mean()
    start_long = data['Longitude (°)'].mean()
    route_map = folium.Map(location=[start_lat, start_long + 0.0018], zoom_start=17)

    folium.PolyLine(
        data[['Latitude (°)', 'Longitude (°)']],
        color='blue',
        weight=3.5,
        opacity=1,
    ).add_to(route_map)

    st_folium(route_map, width=900, height=650)


def filter_signal(data, order, cutoff, acc_col='acc', time_col='Time'): #signaalin suodattaminen
    T = np.max(data[time_col] - np.min(data[time_col]))
    n = len(data[time_col])
    fs = n / T
    nyq = fs / 2
    data['acc_filt'] = butter_lowpass_filter(
        data[acc_col],
        cutoff,
        fs,
        nyq,
        order,
    )
    return data

def butter_lowpass_filter(data, cutoff, fs, nyq, order): #Suodatus
    normal_cutoff = cutoff / nyq
    b, a = butter(order, normal_cutoff, btype='low', analog=False)
    return filtfilt(b, a, data)


def plot_filtered_signal(data): #Suodatetun signaalin kuvaajien piirto
    st.line_chart(
        data,
        x="Time (s)",
        y="acc_filt",
        y_label="Kiihtyvyys y [m/s^2]",
        x_label="Aika [s]",
    )
    zoom_data = filtered_acceleration[
    filtered_acceleration["Time (s)"].between(300, 310)
    ]

    st.subheader("Alkuperäinen ja suodatettu signaali (lähikuva)")
    st.line_chart(
        zoom_data,
        x="Time (s)",
        y=["Linear Acceleration y (m/s^2)", "acc_filt"],
        x_label="Aika (s)",
        y_label="Kiihtyvyys (m/s²)",
    )


def step_count_filtered(data): #Suodatetusta signaalista laskettu askeleet nollan ylityksien perusteella
    n = len(data['Time (s)'])
    data['acc_diff'] = data['acc_filt'].diff()
    zero_crossings = 0
    _peak_count = 0
    for i in range(n - 1):
        if data['acc_diff'].iloc[i] / data['acc_diff'].iloc[i + 1] < 0:
            _peak_count += 1
        if data['acc_filt'].iloc[i] / data['acc_filt'].iloc[i + 1] < 0:
            zero_crossings += 1
    return zero_crossings / 2


def filter_gps_accuracy(data, max_accuracy_m=10): #gps datan sorttaus tarkkuuden perusteella
    accuracy = pd.to_numeric(
        data["Horizontal Accuracy (m)"],
        errors="coerce",
    )

    valid = (
        accuracy.between(0, max_accuracy_m)
        & data["Latitude (°)"].between(-90, 90)
        & data["Longitude (°)"].between(-180, 180)
    )
    return data.loc[valid].sort_values("Time (s)").copy()


def add_distance_velocity(df, lat_col='latitude', lon_col='longitude', time_col='timestamp'): #kokonaismatkan laskenta
    """
    Adds distance (meters) and velocity (m/s) columns to a DataFrame
    using the Haversine formula.
    """
    df = df.copy()
    df = df.sort_values(time_col)
    earth_radius_m = 6371000
    lat = np.radians(df[lat_col])
    lon = np.radians(df[lon_col])
    lat_prev = lat.shift(1)
    lon_prev = lon.shift(1)
    dlat = lat - lat_prev
    dlon = lon - lon_prev
    a = (
        np.sin(dlat / 2)**2
        + np.cos(lat_prev) * np.cos(lat) * np.sin(dlon / 2)**2
    )
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    distance = earth_radius_m * c
    df['distance_m'] = distance
    df['total_distance'] = np.cumsum(distance)
    time_diff = df[time_col].diff()
    df['velocity_mps'] = df['distance_m'] / time_diff
    threshold = 5 * df['velocity_mps'].std()
    df.loc[df['velocity_mps'] > threshold, 'velocity_mps'] = np.nan
    return df


def step_count_fourier(df, acc_col='acc', time_col='Time'): #askelien lukumäärä laskettuna tehospektrin hallitsevasta taajuudesta
    """
    Calculate the number of steps from acceleration data
    """
    signal = df[acc_col]
    time = df[time_col]
    sample_count = len(signal)
    sample_interval = np.max(time) / sample_count

    fourier = np.fft.fft(signal, sample_count)
    psd = fourier * np.conj(fourier) / sample_count
    frequencies = np.fft.fftfreq(sample_count, sample_interval)
    positive_frequencies = np.arange(1, int(sample_count / 2))
    dominant_frequency = frequencies[positive_frequencies][
        psd[positive_frequencies] == np.max(psd[positive_frequencies])
    ][0]
    steps = dominant_frequency * np.max(time)
    return steps

def trim_data(acceleration_data, gps_data, min_speed=0.5, max_accuracy=7): #molempien data taulukoiden sorttaus ja asettaminen samaan nolla kohtaan

    # Etsitään hyväksyttävät GPS-havainnot
    valid_gps = gps_data[
        (gps_data["Horizontal Accuracy (m)"] <= max_accuracy)
        & (gps_data["Velocity (m/s)"] >= min_speed)
    ]

    # Määritetään liikkumisen alku ja loppu
    start_time = valid_gps["Time (s)"].min()
    end_time = valid_gps["Time (s)"].max()

    # Rajataan molemmat datat samalle aikavälille
    acceleration_data = acceleration_data[
        acceleration_data["Time (s)"].between(start_time, end_time)
    ].copy()

    gps_data = gps_data[
        gps_data["Time (s)"].between(start_time, end_time)
    ].copy()

    # Poistetaan epätarkat GPS-havainnot
    gps_data = filter_gps_accuracy(gps_data, max_accuracy)

    # Siirretään molempien datojen aika yhteiseen nollakohtaan
    acceleration_data["Time (s)"] -= start_time
    gps_data["Time (s)"] -= start_time

    return acceleration_data, gps_data



#main app


#acceleration_data_path = "./Data/Linear Acceleration.csv"
#gps_data_path = "./Data/Location.csv"
acceleration_data_path = "https://raw.githubusercontent.com/Tkarsikas/Soveltava_matematiikka_ja_fysiikka_ohjelmoinnissa_2026/refs/heads/main/Project/Data/Linear%20Acceleration.csv"
gps_data_path = "https://raw.githubusercontent.com/Tkarsikas/Soveltava_matematiikka_ja_fysiikka_ohjelmoinnissa_2026/refs/heads/main/Project/Data/Location.csv"
acceleration_data = pd.read_csv(acceleration_data_path)
gps_data = pd.read_csv(gps_data_path)

acceleration_data, gps_data = trim_data(acceleration_data, gps_data)

acceleration_signal = acceleration_data["Linear Acceleration y (m/s^2)"] #analysoitava kiihtyvyys signaali
sample_count = len(acceleration_signal) #näyte lkm.
dt = acceleration_data["Time (s)"].diff().median() #sensorin näytteenottotaajuus



st.set_page_config(
    page_title="Harjoitusanalyysi",
    layout="wide"
)

st.title("Juoksu analyysi phyphox vs suunto")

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
cutoff = 4 #hz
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


vasen, keski, oikea = st.columns(3)

with vasen:
    st.write("**Phyphox DATA ja oma laskenta**")
    st.write("Askeleet suodatetusta signaalista:", round(filtered_steps))
    st.write("Askeleet Fourier-analyysistä:", round(fourier_steps))
    st.write("Kokonaismatka:", round(total_distance, 1), "m")
    st.write("Keskinopeus:", round(average_speed, 1), "m/s")
    st.write("Keskimääräinen askelpituus:", round(total_distance / filtered_steps *100, 1), "cm")

with keski:
    st.write("**SUUNTO KELLOLLA MITATTU DATA**")
    st.write("Askeleet: 652")
    st.write("Kokonaismatka: 729 m")
    st.write("Keskinopeus:", round(7.33/3.6, 1), "m/s")
    st.write("Keskimääräinen askelpituus: 93 cm")
with oikea:
    st.write("**MITTAUKSIEN EROTUS (oma-suunto)**")
    st.write("Askeleet: ", 788-652)
    st.write("Kokonaismatka: ", 633-729, " m")
    st.write("Keskinopeus:", round(average_speed - 7.33/3.6, 1) , "m/s")
    st.write("Keskimääräinen askelpituus:", round(total_distance / filtered_steps *100 -93, 1) ,"cm")

st.subheader("Kiihtyvyyssignaalin tehospektri")
plot_psd(dt, acceleration_signal, sample_count, 0, 5)
st.subheader("Suodatettu kiihtyvyyssignaali")
plot_filtered_signal(filtered_acceleration)


left_map, right_image = st.columns(2)

with left_map:
    st.subheader("Phyphox kartta")
    plot_map(gps_data)

with right_image:
    st.subheader("Suunto-mittauksen kartta")
    st.image(
        "https://raw.githubusercontent.com/Tkarsikas/Soveltava_matematiikka_ja_fysiikka_ohjelmoinnissa_2026/main/Project/Images/SuuntoMap.jpeg",
        caption="Suunto kartta",
        width="stretch",
    )

