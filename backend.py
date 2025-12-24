from flask import Flask, request, jsonify
from flask_cors import CORS
from geopy.geocoders import Nominatim
import openmeteo_requests, requests_cache
import pandas as pd
from retry_requests import retry

# Initialize Flask app
app = Flask(__name__)
CORS(app) # Enable CORS for all routes

# Setup the Open-Meteo API client with cache and retry on error
cache_session = requests_cache.CachedSession('.cache', expire_after = 3600)
retry_session = retry(cache_session, retries = 5, backoff_factor = 0.2)
openmeteo = openmeteo_requests.Client(session = retry_session)

def get_coord(city):
    geolocator = Nominatim(user_agent='myapplication')
    location = geolocator.geocode("Chicago Illinois")
    return location[1][0], location[1][1]

def get_weather(latitude, longitude):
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
    return response
    
    
@app.route('/api/weather_current', methods=['GET'])
def weather_current():
    city = request.args.get('city')
    if not city:
        return jsonify({'error': 'City parameter is required'}), 400
    lat, lon = get_coord(city)
    response = get_weather(lat, lon)
    
    current = response.Current()
    current_temperature_2m = current.Variables(0).Value()
    current_relative_humidity_2m = current.Variables(1).Value()
    current_is_day = current.Variables(2).Value()
    current_rain = current.Variables(3).Value()
    current_weather_code = current.Variables(4).Value()
    
    response_data = {
        'current': {
            'current_temperature_2m': current_temperature_2m,
            'current_relative_humidity_2m': current_relative_humidity_2m,
            'current_is_day': current_is_day,
            'current_rain': current_rain,
            'current_weather_code': current_weather_code
        }
    }
    return jsonify(response_data)

    
if __name__ == '__main__':
    # The default port is 5000
    # debug=True enables auto-reloading on code changes and provides a debugger
    # For production, use a proper WSGI server like Gunicorn or uWSGI and set debug=False
    app.run(debug=True, port=5000)