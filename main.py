from PyQt5 import QtCore, QtGui, QtWidgets, uic
from tkinter import filedialog
import sys, os, cv2, csv, datetime, openmeteo_requests, requests_cache, folium
from PyQt5.QtGui import QImage, QPixmap, QIcon
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QUrl
from PyQt5.QtWidgets import *
from PyQt5.QtWebEngineWidgets import *
import numpy as np
import pandas as pd
from retry_requests import retry
from geopy.geocoders import Nominatim
from folium import plugins

class WeatherSearch(QtCore.QThread):
    finished = QtCore.pyqtSignal()

    def __init__(self, city):
        super(WeatherSearch, self).__init__()
        self.city = city

    def run(self):
        weather_code = np.empty(100, dtype=object)
        weather_code.put([0], "Icons/clear.png")
        weather_code.put([1,2,3], "Icons/cloudy.png")
        weather_code.put([45,48], "Icons/fog.png")
        weather_code.put([51,53,55], "Icons/drizzle.png")
        weather_code.put([56,57,66,67], "Icons/freezing_drizzle.png")
        weather_code.put([61,63,65,80,81,82], "Icons/rain.png")
        weather_code.put([71,73,75,77,85,86], "Icons/snow.png")
        weather_code.put([95,96,99], "Icons/thunder.png")
        
        geolocator = Nominatim(user_agent='myapplication')
        location = geolocator.geocode(self.city)
        latitude = location[1][0]
        longitude = location[1][1]
        
        # Setup the Open-Meteo API client with cache and retry on error
        cache_session = requests_cache.CachedSession('.cache', expire_after = 3600)
        retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
        openmeteo = openmeteo_requests.Client(session = retry_session)

        # Make sure all required weather variables are listed here
        # The order of variables in hourly or daily is important to assign them correctly below
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
        	"latitude": latitude,
        	"longitude": longitude,
        	"daily": ["weather_code", "sunset", "rain_sum", "sunrise", "temperature_2m_max", "temperature_2m_min"],
        	"hourly": ["temperature_2m", "weather_code", "relative_humidity_2m", "rain", "snowfall", "snow_depth", "cloud_cover", "visibility"],
        	"current": ["temperature_2m", "relative_humidity_2m", "is_day", "rain", "weather_code"],
        	"timezone": "Europe/Berlin",
        }
        responses = openmeteo.weather_api(url, params=params)
        response = responses[0]

        # Process current data. The order of variables needs to be the same as requested.
        current = response.Current()
        current_temperature_2m = current.Variables(0).Value()
        current_relative_humidity_2m = current.Variables(1).Value()
        current_is_day = current.Variables(2).Value()
        current_rain = current.Variables(3).Value()
        current_weather_code = current.Variables(4).Value()

        # Process daily data. The order of variables needs to be the same as requested.
        daily = response.Daily()
        daily_weather_code = daily.Variables(0).ValuesAsNumpy()
        daily_sunset = daily.Variables(1).ValuesInt64AsNumpy()
        daily_rain_sum = daily.Variables(2).ValuesAsNumpy()
        daily_sunrise = daily.Variables(3).ValuesInt64AsNumpy()
        daily_temperature_2m_max = daily.Variables(4).ValuesAsNumpy()
        daily_temperature_2m_min = daily.Variables(5).ValuesAsNumpy()

        daily_data = {"date": pd.date_range(
        	start = pd.to_datetime(daily.Time(), unit = "s", utc = True),
        	end =  pd.to_datetime(daily.TimeEnd(), unit = "s", utc = True),
        	freq = pd.Timedelta(seconds = daily.Interval()),
        	inclusive = "left"
        )}

        daily_data["weather_code"] = daily_weather_code
        daily_data["sunset"] = daily_sunset
        daily_data["rain_sum"] = daily_rain_sum
        daily_data["sunrise"] = daily_sunrise
        daily_data["temperature_2m_max"] = daily_temperature_2m_max
        daily_data["temperature_2m_min"] = daily_temperature_2m_min
        
        
        window.lb_temp_current.setText(str(int(current_temperature_2m)) + "°C")
        setFrame(window.frame_current, weather_code[int(current_weather_code)])
        window.lb_date_current.setText(str(daily_data["date"][1].strftime('%d-%m-%Y')))
        
        
        setWeather(window.lb_temp_day1_max, window.lb_temp_day1_min, 0, daily_data, weather_code[int(daily_data["weather_code"][0])], window.frame_day1, window.lb_date_day1)
        setWeather(window.lb_temp_day2_max, window.lb_temp_day2_min, 1, daily_data, weather_code[int(daily_data["weather_code"][1])], window.frame_day2, window.lb_date_day2)
        setWeather(window.lb_temp_day3_max, window.lb_temp_day3_min, 2, daily_data, weather_code[int(daily_data["weather_code"][2])], window.frame_day3, window.lb_date_day3)
        setWeather(window.lb_temp_day4_max, window.lb_temp_day4_min, 3, daily_data, weather_code[int(daily_data["weather_code"][3])], window.frame_day4, window.lb_date_day4)
        setWeather(window.lb_temp_day5_max, window.lb_temp_day5_min, 4, daily_data, weather_code[int(daily_data["weather_code"][4])], window.frame_day5, window.lb_date_day5)
        setWeather(window.lb_temp_day6_max, window.lb_temp_day6_min, 5, daily_data, weather_code[int(daily_data["weather_code"][5])], window.frame_day6, window.lb_date_day6)
        setWeather(window.lb_temp_day7_max, window.lb_temp_day7_min, 6, daily_data, weather_code[int(daily_data["weather_code"][6])], window.frame_day7, window.lb_date_day7)
        
        my_map = folium.Map(location=[latitude, longitude], zoom_start=12, tiles='OpenStreetMap')
        folium.Marker([latitude, longitude], popup='Selected Location', icon=folium.Icon(color='red', icon='info-sign')).add_to(my_map)
        plugins.Fullscreen().add_to(my_map)
        plugins.LocateControl().add_to(my_map)
        my_map.save('map.html')
        window.map_temp.setText(str(datetime.datetime.now())) #Map'in ana fonksiyonda güncelleme için reaksiyon
        
        setExtra(str(window.le_extra1.text()), window.lb_extra1, window.frame_extra1, weather_code)
        setExtra(str(window.le_extra2.text()), window.lb_extra2, window.frame_extra2, weather_code)
        setExtra(str(window.le_extra3.text()), window.lb_extra3, window.frame_extra3, weather_code)
        
        daily_dataframe = pd.DataFrame(data = daily_data)
        self.finished.emit()
        

class Ui(QtWidgets.QMainWindow):
    isVideoPlaying = True
    isRepeat = False
    
    def __init__(self):
        super(Ui, self).__init__()
        uic.loadUi('form.ui', self)
        
        self.btn_search.clicked.connect(self.startSearch)
        self.map_temp.textChanged.connect(self.updateMap)
        self.map_temp.setVisible(False)
        self.le_extra1.textChanged.connect(self.saveExtras)
        self.le_extra2.textChanged.connect(self.saveExtras)
        self.le_extra3.textChanged.connect(self.saveExtras)
        
        arr = np.empty(3, dtype=object)
        arr_index = 0
        
        with open('save.csv', mode='r') as file:
            csvFile = csv.reader(file)
            for line in csvFile:
                arr.put([arr_index], line)
                arr_index += 1
        
        self.le_extra1.setText(arr[0])
        self.le_extra2.setText(arr[1])
        self.le_extra3.setText(arr[2])
        
        self.show()


    def startSearch(self):
        self.search = WeatherSearch(self.le_city.text())
        self.search.window = self
        self.search.start()
        
    def updateMap(self):
        filename = os.path.join(os.path.dirname(os.path.realpath(__file__)), "map.html")
        url = QUrl.fromLocalFile(filename)
        window.result_map.load(url)
        
    def saveExtras(self):
        data = [
            [self.le_extra1.text()],
            [self.le_extra2.text()],
            [self.le_extra3.text()]
            ]
        with open("save.csv", 'w', newline='') as csvfile:
            csvwriter = csv.writer(csvfile)
            csvwriter.writerows(data)
        
def setWeather(temp_max, temp_min, day, daily_data, weather_frame, frame_widget, lb_date):
    temp_max.setText(str(int(daily_data["temperature_2m_max"][day])) + "°C")
    temp_min.setText(str(int(daily_data["temperature_2m_min"][day])) + "°C")
    
    formatted_data = daily_data["date"][day].strftime('%d-%m-%Y')
    lb_date.setText(str(formatted_data))
    
    setFrame(frame_widget, weather_frame)
    
    
def setFrame(frame_widget, frame_path):
    frame = cv2.imread(frame_path, cv2.IMREAD_COLOR)
    height, width, channel = frame.shape
    bytesPerLine = 3 * width
    qImg = QtGui.QImage(frame.data, width, height, bytesPerLine, QtGui.QImage.Format_RGB888).rgbSwapped()
    pixmap = QtGui.QPixmap.fromImage(qImg)
    frame_widget.setPixmap(pixmap)
    
    
def setExtra(city, lb_temp, frame_widget, weather_code):
    geolocator = Nominatim(user_agent='myapplication')
    location = geolocator.geocode(city)
    latitude = location[1][0]
    longitude = location[1][1]
    
    # Setup the Open-Meteo API client with cache and retry on error
    cache_session = requests_cache.CachedSession('.cache', expire_after = 3600)
    retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
    openmeteo = openmeteo_requests.Client(session = retry_session)

    # Make sure all required weather variables are listed here
    # The order of variables in hourly or daily is important to assign them correctly below
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
    	"latitude": latitude,
    	"longitude": longitude,
    	"daily": ["weather_code", "sunset", "rain_sum", "sunrise", "temperature_2m_max", "temperature_2m_min"],
    	"hourly": ["temperature_2m", "weather_code", "relative_humidity_2m", "rain", "snowfall", "snow_depth", "cloud_cover", "visibility"],
    	"current": ["temperature_2m", "relative_humidity_2m", "is_day", "rain", "weather_code"],
    	"timezone": "Europe/Berlin",
    }
    responses = openmeteo.weather_api(url, params=params)
    response = responses[0]

    # Process current data. The order of variables needs to be the same as requested.
    current = response.Current()
    current_temperature_2m = current.Variables(0).Value()
    current_relative_humidity_2m = current.Variables(1).Value()
    current_is_day = current.Variables(2).Value()
    current_rain = current.Variables(3).Value()
    current_weather_code = current.Variables(4).Value()
    
    lb_temp.setText(str(int(current_temperature_2m)) + "°C")
    setFrame(frame_widget, weather_code[int(current_weather_code)])

app = QtWidgets.QApplication(sys.argv)
window = Ui()
app.exec_()