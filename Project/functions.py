from scipy.signal import butter, filtfilt, sosfiltfilt
import streamlit as st
import numpy as np
import pandas as pd
import folium
from streamlit_folium import st_folium

def butter_lowpass_filter(data, cutoff, fs, nyq, order):
    normal_cutoff = cutoff / nyq
    # Get the filter coefficients
    b, a = butter(order, normal_cutoff, btype='low', analog=False)
    y = filtfilt(b, a, data)
    return y
     
def butter_highpass_filter(data, cutoff, fs, nyq, order):
    normal_cutoff = cutoff / nyq 
    # Get the filter coefficients
    b, a = butter(order, normal_cutoff, btype='high', analog=False)
    y = filtfilt(b, a, data)
    return y

def plot_psd(dt, f, N, x_min, x_max):
    
    #fourier
    fourier = np.fft.fft(f, N)

    #tehospektri
    psd = fourier*np.conj(fourier)/N

    #freq = 1/(dt*N)*np.arange(N) #Taajuudet
    freq = np.fft.fftfreq(N,dt)
    L = np.arange(1, np.floor(N/2), dtype='int') #Määritellään ne tehospektrin arvot, joita käytetään
    PSD = np.array([freq[L], psd[L].real]) #Taajuudet ja tehospektrin arvot

    # Muunna 2 rivin ndarray DataFrameksi, jotta line_chart saa
    # taajuuden x-akselille ja PSD-arvon y-akselille.
    dfPSD = pd.DataFrame({
        "Frequency (Hz)": PSD[0, :],
        "PSD": PSD[1, :]
    })
    filtered_dfAcc = dfPSD[
        (dfPSD["Frequency (Hz)"] >= x_min) &
        (dfPSD["Frequency (Hz)"] <= x_max)
    ]
    st.line_chart(
        filtered_dfAcc,
        x="Frequency (Hz)",
        y="PSD",
        x_label="Taajuus (Hz)",
        y_label="Tehospektri"
    )
    return

def plot_map(data):
    #"Time (s)","Latitude (°)","Longitude (°)","Height (m)","Velocity (m/s)",
    # "Direction (°)","Horizontal Accuracy (m)","Vertical Accuracy (m)"

    #Create a map where the center is at start_lat start_long and zoom level is defined
    start_lat = data['Latitude (°)'].mean()
    start_long = data['Longitude (°)'].mean()
    map = folium.Map(location = [start_lat,start_long], zoom_start = 14)

    #Draw the map
    folium.PolyLine(data[['Latitude (°)','Longitude (°)']], color = 'blue', weight = 3.5, opacity = 1).add_to(map)

    #Define map dimensions and show the map
    st_map = st_folium(map, width=900, height=650)
    return

def filter(data, order, cutoff):
    T= np.max(data['Time (s)'] - np.min(data['Time (s)'])) #koko datan pituus
    n = len(data['Time (s)'] ) #Datapisteiden lukumäärä
    fs = n/T #datapisteiden lukumäärä 100
    nyq = fs/2 #nyqvistin taajuus
    cutoff = 1/cutoff
    data['acc_filt'] = butter_lowpass_filter(data['Linear Acceleration z (m/s^2)'], cutoff, fs, nyq, order)

    return data


def filter_plot(data):

    st.line_chart(data, x="Time (s)", y= "acc_filt", y_label= 'Acc x [m/s^2]' , x_label='Time' )


def calculate_steps(data):
    n = len(data['Time (s)'])
    data['acc_diff'] = data['acc_filt'].diff() #peräkkäisten arvojen erotus
    nollanYlitykset = 0
    huiput = 0
    for i in range(n-1): 
        if data['acc_diff'].iloc[i]/data['acc_diff'].iloc[i+1] < 0:
            huiput = huiput + 1
        if data['acc_filt'].iloc[i]/data['acc_filt'].iloc[i+1] < 0:
            nollanYlitykset = nollanYlitykset +1
    
    askeleet = nollanYlitykset/2

    return askeleet


def calculate_steps_fourier(data, frequenzy):
    f = frequenzy
    t_max = np.max(data['Time (s)'])
    f_s=1/f
    askeleet = t_max/f_s
    st.write("kokonais askeleet: ", askeleet) #kokonaisaskeleet



def add_distance_velocity(df, lat_col='latitude', lon_col='longitude', time_col='timestamp'):
    """
    Adds distance (meters) and velocity (m/s) columns to a DataFrame
    using the Haversine formula.
    """
    
    df = df.copy()
    df = df.sort_values(time_col)
    # Earth radius in meters
    R = 6371000  
    # Convert degrees to radians
    lat = np.radians(df[lat_col])
    lon = np.radians(df[lon_col])
    # Shift coordinates
    lat_prev = lat.shift(1)
    lon_prev = lon.shift(1)
    # Haversine formula
    dlat = lat - lat_prev
    dlon = lon - lon_prev
    a = np.sin(dlat / 2)**2 + np.cos(lat_prev) * np.cos(lat) * np.sin(dlon / 2)**2
    c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
    distance = R * c  # meters
    df['distance_m'] = distance
    df['total_distance'] = np.cumsum(distance)
    # Time difference in seconds
    time_diff = df[time_col].diff()#.dt.total_seconds()
    # Velocity in m/s
    df['velocity_mps'] = df['distance_m'] / time_diff
    #Ignore outliers
    threshold = 5 * df['velocity_mps'].std()
    df.loc[df['velocity_mps'] > threshold,'velocity_mps'] = np.nan
    return df

def step_count(df, acc_col= 'acc', time_col = 'Time'):
    """
    Calculate the number of steps from acceleration data
    """
    signal = df[acc_col]
    t = df[time_col] #Time in seconds
    N = len(signal) #Number of samples
    dt = np.max(t)/N #Sampling interval

    #Fourier-analysis
    fourier = np.fft.fft(signal,N) #Fourier
    psd = fourier*np.conj(fourier)/N #PSD
    freq = np.fft.fftfreq(N,dt) #Freq
    L = np.arange(1,int(N/2)) #Remove negative 
    f_max = freq[L][psd[L] == np.max(psd[L])][0] 
    #T = 1/f_max #Askeleeseen kuluva aika, eli jaksonaika (oletettaen, että dominoiva taajuus on askeltaajuus)
    steps =  f_max*np.max(t) #Askelmäärä. Voi laskema myös np.max(t)/T
    return steps