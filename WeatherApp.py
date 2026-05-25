import requests
from flask import Flask, render_template, request
from datetime import datetime, timedelta, timezone # Added timedelta and timezone

app = Flask(__name__)

# Complete Mapping to ensure every code has a CSS-linked icon & background
WEATHER_MAP = {
    0: "01", 1: "01", 2: "02", 3: "03", 
    45: "50", 48: "50", 
    51: "09", 53: "09", 55: "09", 
    61: "10", 63: "10", 65: "10", 
    66: "10", 67: "10",
    71: "13", 73: "13", 75: "13", 77: "13",
    80: "09", 81: "09", 82: "09", 
    85: "13", 86: "13",
    95: "11", 96: "11", 99: "11"
}

CONDITION_MAP = {
    0: "Clear Sky", 1: "Mainly Clear", 2: "Partly Cloudy", 3: "Overcast",
    45: "Foggy", 48: "Rime Fog", 51: "Light Drizzle", 53: "Drizzle",
    55: "Heavy Drizzle", 61: "Slight Rain", 63: "Moderate Rain", 65: "Heavy Rain",
    71: "Slight Snow", 73: "Moderate Snow", 75: "Heavy Snow",
    80: "Rain Showers", 81: "Moderate Showers", 82: "Violent Showers",
    95: "Thunderstorm"
}

@app.route('/', methods=['GET', 'POST'])
def index():
    weather_data, error_msg = None, None
    prediction = "24"
    
    if request.method == 'POST':
        city_input = request.form.get('city', '').strip()
        try:
            geo_url = f"https://geocoding-api.open-meteo.com/v1/search?name={city_input}&count=1"
            geo_res = requests.get(geo_url).json()
            
            if 'results' not in geo_res:
                error_msg = "City not found!"
            else:
                loc = geo_res['results'][0]
                city_display = f"{loc['name']}, {loc.get('country', '')}"
                
                url = (f"https://api.open-meteo.com/v1/forecast?latitude={loc['latitude']}&longitude={loc['longitude']}"
                       f"&current=temperature_2m,weather_code,is_day"
                       f"&hourly=temperature_2m,weather_code"
                       f"&daily=temperature_2m_max,temperature_2m_min,weather_code,sunrise,sunset,precipitation_probability_max"
                       f"&timezone=auto")
                res = requests.get(url).json()

                curr_code = res['current']['weather_code']
                is_day = "d" if res['current']['is_day'] == 1 else "n"
                curr_icon = f"{WEATHER_MAP.get(curr_code, '01')}{is_day}"

                sunrise_dt = datetime.fromisoformat(res['daily']['sunrise'][0])
                sunset_dt = datetime.fromisoformat(res['daily']['sunset'][0])

                # --- NEW TIME LOGIC START ---
                # Get the offset from the API (e.g., 3600 for London DST or -18000 for New York)
                offset_seconds = res.get('utc_offset_seconds', 0)
                # Calculate the local time of the city using the UTC time + offset
                city_now = datetime.now(timezone.utc) + timedelta(seconds=offset_seconds)
                # --- NEW TIME LOGIC END ---

                # Hourly Scroll Logic
                now_str = city_now.strftime("%Y-%m-%dT%H:00") # Use city local time for the index
                start_idx = 0
                for idx, t in enumerate(res['hourly']['time']):
                    if t >= now_str:
                        start_idx = idx
                        break

                hourly_list = []
                for i in range(start_idx, start_idx + 24):
                    h_time = datetime.fromisoformat(res['hourly']['time'][i])
                    
                    if h_time.hour == sunrise_dt.hour:
                        hourly_list.append({'time': 'Sunrise', 'temp': sunrise_dt.strftime("%I:%M"), 'icon_id': '01d', 'special': 'sun-rise'})
                    if h_time.hour == sunset_dt.hour:
                        hourly_list.append({'time': 'Sunset', 'temp': sunset_dt.strftime("%I:%M"), 'icon_id': '01n', 'special': 'sun-set'})

                    h_suffix = "d" if 6 <= h_time.hour < 18 else "n"
                    h_icon = f"{WEATHER_MAP.get(res['hourly']['weather_code'][i], '01')}{h_suffix}"
                    hourly_list.append({
                        'time': h_time.strftime("%I %p"),
                        'temp': int(round(res['hourly']['temperature_2m'][i])),
                        'icon_id': h_icon,
                        'special': None
                    })

                # Weekly Forecast Logic
                weekly_list = []
                for i in range(1, 6):
                    w_code = res['daily']['weather_code'][i]
                    w_icon = f"{WEATHER_MAP.get(w_code, '01')}d"
                    w_name = CONDITION_MAP.get(w_code, "Clear")
                    
                    weekly_list.append({
                        'day_name': datetime.fromisoformat(res['daily']['time'][i]).strftime("%A"),
                        'max': int(round(res['daily']['temperature_2m_max'][i])),
                        'min': int(round(res['daily']['temperature_2m_min'][i])),
                        'rain': res['daily']['precipitation_probability_max'][i],
                        'icon_id': w_icon,
                        'condition': w_name
                    })

                weather_data = {
                    'city': city_display,
                    'flag': f"https://flagcdn.com/w80/{loc.get('country_code', '').lower()}.png",
                    'temp': int(round(res['current']['temperature_2m'])),
                    'desc': CONDITION_MAP.get(curr_code, "Clear Sky"),
                    'icon': curr_icon,
                    # UPDATED TO USE city_now:
                    'time': city_now.strftime("%A, %d %B"),
                    'clock': city_now.strftime("%I:%M %p"),
                    'hourly': hourly_list,
                    'weekly': weekly_list
                }
        except Exception as e:
            print(f"Error occurred: {e}")
            error_msg = "Could not update weather."

    return render_template('index.html', weather=weather_data, error=error_msg, prediction=prediction)

if __name__ == '__main__':
    app.run(debug=True, port=5001)