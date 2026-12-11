import pandas as pd
import folium
from streamlit_folium import st_folium
import streamlit as st
from math import radians, cos, sin, asin, sqrt
import numpy as np

st.title("GPS Demo")

df = pd.read_csv('./Data/Location.csv')
df = df[df['Horizontal Accuracy (m)'] < 7]
df = df.reset_index(drop = True)
lat1 = df["Latitude (°)"].mean()
lon1 = df["Longitude (°)"].mean()
my_map = folium.Map(location = [lat1, lon1], zoom_start=15)

folium.PolyLine(
    df[['Latitude (°)', 'Longitude (°)']],
    color='blue',
    weight=3.5,
    opacity=1,
).add_to(my_map)


def haversine(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance in kilometers between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371 # Radius of earth in kilometers. Use 3956 for miles. Determines return value units.
    return c * r


df['distance_calc'] = np.zeros(len(df))

for i in range(len(df)-1):
    lon_1 = df['Longitude (°)'][i]
    lon_2 = df['Longitude (°)'][i+1]
    lat_1 = df['Latitude (°)'][i]
    lat_2 = df['Latitude (°)'][i+1]
    df.loc[i+1,'distance_calc'] = haversine(lon_1, lat_1, lon_2, lat_2) #Peräökkäisten pisteiden välimatka

df['total_distance'] = df['distance_calc'].cumsum()
total_distance = round(df['total_distance'].max()*1000)
st.write("Kokonais matka: ", total_distance , " m")
avg_speed = round(total_distance/df['Time (s)'].max(), 1)
st.write("Keskivauhti: ", avg_speed)
#Nopeus : Speed (m/s)

#piirretään kuvaajia:
#Streamlitin grafiikka:

st.line_chart(df, x='Time (s)', y= 'total_distance', x_label='Aika', y_label='Etäisyys')

#Kuvaaja matplotlibillä:
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(10,5))
plt.plot(df['Time (s)'], df['Velocity (m/s)'])
plt.xlabel('Aika (s)')
plt.ylabel('Nopeus (m/s)')
st.pyplot(fig)

st_folium(my_map, width=900, height=650)