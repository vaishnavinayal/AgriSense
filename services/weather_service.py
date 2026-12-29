"""
AgriSense Weather Service
Integrates Open-Meteo API (free, no API key) for weather data.
Provides current weather, 7-day forecast, and deterministic agricultural advisories.
"""
import requests
import json
import os
import time
from datetime import datetime, timedelta

import config

# In-memory cache with TTL
_weather_cache = {}
CACHE_TTL_SECONDS = 1800  # 30 minutes


def _get_cache_key(latitude, longitude):
    """Generate a cache key from coordinates, rounded to 2 decimal places."""
    return f"{round(latitude, 2)}_{round(longitude, 2)}"


def _is_cache_valid(cache_entry):
    """Check if a cache entry is still within TTL."""
    if not cache_entry:
        return False
    cached_time = cache_entry.get('cached_at', 0)
    return (time.time() - cached_time) < CACHE_TTL_SECONDS


def _save_cache_to_file(key, data):
    """Persist cache entry to a JSON file for resilience across restarts."""
    try:
        cache_dir = getattr(config, 'WEATHER_CACHE_DIR', os.path.join(config.BASE_DIR, 'data', 'cache', 'weather'))
        os.makedirs(cache_dir, exist_ok=True)
        cache_file = os.path.join(cache_dir, f"{key}.json")
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except (OSError, IOError):
        pass  # File cache is best-effort


def _load_cache_from_file(key):
    """Load a cache entry from file if in-memory cache misses."""
    try:
        cache_dir = getattr(config, 'WEATHER_CACHE_DIR', os.path.join(config.BASE_DIR, 'data', 'cache', 'weather'))
        cache_file = os.path.join(cache_dir, f"{key}.json")
        if os.path.exists(cache_file):
            with open(cache_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if _is_cache_valid(data):
                return data
    except (OSError, IOError, json.JSONDecodeError):
        pass
    return None


def get_weather(latitude, longitude):
    """
    Fetch current weather and 7-day forecast from Open-Meteo API.

    Args:
        latitude (float): Latitude of the location (-90 to 90).
        longitude (float): Longitude of the location (-180 to 180).

    Returns:
        dict: Weather data with keys: current, forecast, advisories, metadata.
              On failure, returns dict with 'error' key.
    """
    # Validate inputs
    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError):
        return {'error': 'Invalid coordinates. Latitude and longitude must be numbers.'}

    if not (-90 <= latitude <= 90) or not (-180 <= longitude <= 180):
        return {'error': 'Coordinates out of range. Latitude: -90 to 90, Longitude: -180 to 180.'}

    # Check cache
    cache_key = _get_cache_key(latitude, longitude)
    if cache_key in _weather_cache and _is_cache_valid(_weather_cache[cache_key]):
        cached = _weather_cache[cache_key].copy()
        cached['from_cache'] = True
        return cached

    # Check file cache
    file_cached = _load_cache_from_file(cache_key)
    if file_cached:
        _weather_cache[cache_key] = file_cached
        file_cached['from_cache'] = True
        return file_cached

    # Fetch from Open-Meteo API
    try:
        result = _fetch_from_api(latitude, longitude)
        if 'error' not in result:
            result['cached_at'] = time.time()
            _weather_cache[cache_key] = result
            _save_cache_to_file(cache_key, result)
        return result
    except Exception as e:
        return {
            'error': f'Weather service unavailable: {str(e)}',
            'error_type': 'api_failure',
            'timestamp': datetime.now().isoformat()
        }


def _fetch_from_api(latitude, longitude):
    """
    Make the actual API call to Open-Meteo.

    Args:
        latitude (float): Latitude.
        longitude (float): Longitude.

    Returns:
        dict: Parsed weather data or error dict.
    """
    base_url = "https://api.open-meteo.com/v1/forecast"
    params = {
        'latitude': latitude,
        'longitude': longitude,
        'current': 'temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m,weather_code',
        'daily': 'temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max,weather_code,relative_humidity_2m_max,relative_humidity_2m_min',
        'timezone': 'Asia/Kolkata',
        'forecast_days': 7
    }

    response = requests.get(base_url, params=params, timeout=10)
    response.raise_for_status()
    data = response.json()

    # Parse current weather
    current_data = data.get('current', {})
    w_code = current_data.get('weather_code')
    current = {
        'temperature': current_data.get('temperature_2m'),
        'humidity': current_data.get('relative_humidity_2m'),
        'precipitation': current_data.get('precipitation'),
        'wind_speed': current_data.get('wind_speed_10m'),
        'weather_code': w_code,
        'weather_description': _weather_code_to_description(w_code),
        'weather_description_hi': _weather_code_to_description_hi(w_code),
        'timestamp': current_data.get('time', datetime.now().isoformat())
    }

    # Parse 7-day forecast
    daily_data = data.get('daily', {})
    forecast = []
    dates = daily_data.get('time', [])
    for i in range(len(dates)):
        d_code = _safe_index(daily_data.get('weather_code', []), i, 0)
        day = {
            'date': dates[i],
            'temperature_max': _safe_index(daily_data.get('temperature_2m_max', []), i),
            'temperature_min': _safe_index(daily_data.get('temperature_2m_min', []), i),
            'precipitation': _safe_index(daily_data.get('precipitation_sum', []), i),
            'wind_speed_max': _safe_index(daily_data.get('wind_speed_10m_max', []), i),
            'weather_code': _safe_index(daily_data.get('weather_code', []), i),
            'weather_description': _weather_code_to_description(d_code),
            'weather_description_hi': _weather_code_to_description_hi(d_code),
            'humidity_max': _safe_index(daily_data.get('relative_humidity_2m_max', []), i),
            'humidity_min': _safe_index(daily_data.get('relative_humidity_2m_min', []), i),
        }
        forecast.append(day)

    # Generate advisories
    advisories = _generate_advisories(current, forecast)

    return {
        'current': current,
        'forecast': forecast,
        'advisories': advisories,
        'metadata': {
            'latitude': latitude,
            'longitude': longitude,
            'timezone': data.get('timezone', 'Asia/Kolkata'),
            'fetched_at': datetime.now().isoformat(),
            'source': 'Open-Meteo API (open-meteo.com)',
            'advisory_type': 'Rule-based weather advisory (deterministic)'
        }
    }


def _safe_index(lst, idx, default=None):
    """Safely get an element from a list by index."""
    try:
        return lst[idx]
    except (IndexError, TypeError):
        return default


def _weather_code_to_description(code):
    """
    Convert WMO weather code to human-readable description.

    Args:
        code (int): WMO weather interpretation code.

    Returns:
        str: Weather description.
    """
    if code is None:
        return "Unknown"
    wmo_codes = {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Depositing rime fog",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        56: "Light freezing drizzle",
        57: "Dense freezing drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        66: "Light freezing rain",
        67: "Heavy freezing rain",
        71: "Slight snowfall",
        73: "Moderate snowfall",
        75: "Heavy snowfall",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with slight hail",
        99: "Thunderstorm with heavy hail",
    }
    return wmo_codes.get(code, f"Weather code {code}")


def _weather_code_to_description_hi(code):
    """Convert WMO weather code to Hindi description."""
    if code is None:
        return "अज्ञात"
    wmo_codes_hi = {
        0: "साफ आसमान", 1: "मुख्यतः साफ", 2: "आंशिक रूप से बादल", 3: "घने बादल",
        45: "कोहरा", 48: "जमा देने वाला कोहरा", 51: "हल्की बूंदाबांदी", 53: "मध्यम बूंदाबांदी",
        55: "तेज़ बूंदाबांदी", 61: "हल्की बारिश", 63: "मध्यम बारिश", 65: "भारी बारिश",
        80: "हल्की बौछारें", 81: "मध्यम बौछारें", 82: "तेज़ बौछारें",
        95: "गरज के साथ तूफान", 96: "ओलावृष्टि के साथ तूफान", 99: "भारी ओलावृष्टि तूफान",
    }
    return wmo_codes_hi.get(code, f"मौसम कोड {code}")


def _generate_advisories(current, forecast):
    """
    Generate deterministic agricultural advisories based on weather conditions.
    All advisories are rule-based — no AI/ML involved.

    Args:
        current (dict): Current weather data.
        forecast (list): 7-day forecast data.

    Returns:
        list: List of advisory dicts with type, severity, message, and details.
    """
    advisories = []

    # --- Current condition advisories ---
    temp = current.get('temperature')
    humidity = current.get('humidity')
    precip = current.get('precipitation')
    wind = current.get('wind_speed')

    # High temperature advisory
    if temp is not None and temp > 40:
        advisories.append({
            'type': 'high_temperature',
            'severity': 'high',
            'title': 'Extreme Heat Warning',
            'message': f'Current temperature is {temp}°C. Crops may experience heat stress.',
            'recommendations': [
                'Increase irrigation frequency',
                'Apply mulch to conserve soil moisture',
                'Avoid pesticide application during peak heat (10 AM - 4 PM)',
                'Consider shade nets for sensitive crops',
                'Monitor for signs of wilting and leaf scorch'
            ],
            'source': 'Rule-based weather advisory'
        })
    elif temp is not None and temp > 35:
        advisories.append({
            'type': 'high_temperature',
            'severity': 'medium',
            'title': 'High Temperature Alert',
            'message': f'Current temperature is {temp}°C. Monitor crops for heat stress.',
            'recommendations': [
                'Ensure adequate irrigation',
                'Apply mulch to retain soil moisture',
                'Schedule field work for early morning or evening'
            ],
            'source': 'Rule-based weather advisory'
        })

    # Low temperature / frost advisory
    if temp is not None and temp < 5:
        advisories.append({
            'type': 'low_temperature',
            'severity': 'high',
            'title': 'Frost Risk Warning',
            'message': f'Current temperature is {temp}°C. Risk of frost damage to crops.',
            'recommendations': [
                'Cover sensitive crops with plastic sheets or straw',
                'Apply light irrigation before frost (water releases heat as it freezes)',
                'Avoid pruning frost-damaged plants immediately',
                'Delay transplanting of seedlings'
            ],
            'source': 'Rule-based weather advisory'
        })

    # Heavy rain advisory (current)
    if precip is not None and precip > 20:
        advisories.append({
            'type': 'heavy_rain',
            'severity': 'high',
            'title': 'Heavy Rain Warning',
            'message': f'Current precipitation is {precip} mm. Risk of waterlogging and soil erosion.',
            'recommendations': [
                'Ensure proper drainage channels are clear',
                'Postpone fertilizer application (risk of runoff)',
                'Delay harvesting if possible',
                'Monitor fields for waterlogging',
                'Check for pest/disease outbreaks after rain subsides'
            ],
            'source': 'Rule-based weather advisory'
        })

    # High humidity — disease risk
    if humidity is not None and humidity > 85:
        advisories.append({
            'type': 'disease_risk',
            'severity': 'medium',
            'title': 'High Humidity — Fungal Disease Risk',
            'message': f'Humidity is {humidity}%. Conditions favor fungal diseases like blight, mildew, and rust.',
            'recommendations': [
                'Scout fields for early signs of fungal infection',
                'Ensure adequate plant spacing for air circulation',
                'Consider preventive fungicide spray if crops are in susceptible growth stage',
                'Avoid overhead irrigation',
                'Remove and destroy infected plant material'
            ],
            'source': 'Rule-based weather advisory'
        })

    # High wind advisory
    if wind is not None and wind > 40:
        advisories.append({
            'type': 'high_wind',
            'severity': 'high',
            'title': 'High Wind Warning',
            'message': f'Wind speed is {wind} km/h. Risk of crop lodging and mechanical damage.',
            'recommendations': [
                'Provide staking/support for tall crops',
                'Postpone spraying operations (spray drift risk)',
                'Secure greenhouse covers and shade nets',
                'Delay transplanting of young seedlings'
            ],
            'source': 'Rule-based weather advisory'
        })
    elif wind is not None and wind > 25:
        advisories.append({
            'type': 'high_wind',
            'severity': 'low',
            'title': 'Moderate Wind Advisory',
            'message': f'Wind speed is {wind} km/h. Exercise caution with spray operations.',
            'recommendations': [
                'Avoid pesticide/herbicide spraying to prevent drift',
                'Monitor tall crops for lodging'
            ],
            'source': 'Rule-based weather advisory'
        })

    # --- Forecast-based advisories ---
    total_forecast_precip = 0
    max_forecast_temp = -100
    min_forecast_temp = 100
    consecutive_rain_days = 0
    max_consecutive_rain = 0
    high_humidity_days = 0

    for day in forecast:
        day_precip = day.get('precipitation') or 0
        total_forecast_precip += day_precip

        if day_precip > 5:
            consecutive_rain_days += 1
            max_consecutive_rain = max(max_consecutive_rain, consecutive_rain_days)
        else:
            consecutive_rain_days = 0

        t_max = day.get('temperature_max')
        t_min = day.get('temperature_min')
        if t_max is not None:
            max_forecast_temp = max(max_forecast_temp, t_max)
        if t_min is not None:
            min_forecast_temp = min(min_forecast_temp, t_min)

        h_max = day.get('humidity_max')
        if h_max is not None and h_max > 85:
            high_humidity_days += 1

    # Heavy rain forecast
    if total_forecast_precip > 100:
        advisories.append({
            'type': 'forecast_heavy_rain',
            'severity': 'high',
            'title': 'Heavy Rainfall Expected This Week',
            'message': f'Total expected rainfall: {total_forecast_precip:.1f} mm over 7 days.',
            'recommendations': [
                'Prepare drainage systems',
                'Complete harvesting of mature crops before rains',
                'Postpone sowing if soil is already saturated',
                'Stock essential supplies (seeds, fertilizer) in dry storage',
                'Plan pesticide application during dry windows'
            ],
            'source': 'Rule-based weather advisory'
        })
    elif total_forecast_precip > 50:
        advisories.append({
            'type': 'forecast_moderate_rain',
            'severity': 'medium',
            'title': 'Moderate Rainfall Expected',
            'message': f'Total expected rainfall: {total_forecast_precip:.1f} mm over 7 days.',
            'recommendations': [
                'Plan field operations around expected rain',
                'Reduce irrigation as rain will supplement water needs',
                'Monitor for pest activity after rain events'
            ],
            'source': 'Rule-based weather advisory'
        })

    # Consecutive rain days — waterlogging risk
    if max_consecutive_rain >= 3:
        advisories.append({
            'type': 'consecutive_rain',
            'severity': 'medium',
            'title': 'Prolonged Wet Period Expected',
            'message': f'{max_consecutive_rain} consecutive days of rain expected. Risk of waterlogging.',
            'recommendations': [
                'Clear drainage channels urgently',
                'Delay land preparation and sowing',
                'Prioritize harvesting of standing crops'
            ],
            'source': 'Rule-based weather advisory'
        })

    # Persistent high humidity — disease risk
    if high_humidity_days >= 4:
        advisories.append({
            'type': 'persistent_humidity',
            'severity': 'high',
            'title': 'Prolonged High Humidity — Disease Outbreak Risk',
            'message': f'{high_humidity_days} of the next 7 days have humidity above 85%. High risk of fungal and bacterial diseases.',
            'recommendations': [
                'Apply preventive fungicide spray',
                'Increase field monitoring frequency',
                'Ensure wide plant spacing in new plantings',
                'Remove weeds that trap moisture',
                'Consider disease-resistant varieties for upcoming planting'
            ],
            'source': 'Rule-based weather advisory'
        })

    # Dry spell — irrigation advisory
    if total_forecast_precip < 5 and temp is not None and temp > 30:
        advisories.append({
            'type': 'dry_spell',
            'severity': 'medium',
            'title': 'Dry Spell — Irrigation Advisory',
            'message': f'Very little rainfall expected ({total_forecast_precip:.1f} mm) with temperatures above 30°C.',
            'recommendations': [
                'Plan irrigation schedule to maintain soil moisture',
                'Use drip irrigation if available to conserve water',
                'Apply mulch to reduce evaporation',
                'Prioritize irrigation for crops in critical growth stages'
            ],
            'source': 'Rule-based weather advisory'
        })

    # No advisories — good conditions
    if not advisories:
        advisories.append({
            'type': 'favorable',
            'severity': 'info',
            'title': 'Favorable Weather Conditions',
            'message': 'Current and forecast weather conditions are generally favorable for agriculture.',
            'recommendations': [
                'Continue normal farming operations',
                'Good conditions for spraying and field work',
                'Monitor weather updates regularly'
            ],
            'source': 'Rule-based weather advisory'
        })

    # Attach Hindi translations for every generated advisory
    _ADV_HI = {
        'high_temperature': ('अत्यधिक गर्मी चेतावनी', f'वर्तमान तापमान {temp}°C है। फसलों में ताप तनाव का जोखिम है।', ['सिंचाई की आवृत्ति बढ़ाएं', 'मिट्टी की नमी बचाने हेतु मल्चिंग करें', 'दोपहर (10 AM - 4 PM) में छिड़काव से बचें']),
        'low_temperature': ('पाला (फ्रॉस्ट) जोखिम चेतावनी', f'वर्तमान तापमान {temp}°C है। फसलों को पाले से नुकसान का खतरा है।', ['संवेदनशील फसलों को पुआल या शीट से ढकें', 'पाले से पहले हल्की सिंचाई करें', 'नई रोपाई स्थगित करें']),
        'heavy_rain': ('भारी बारिश चेतावनी', f'वर्तमान वर्षा {precip} मिमी है। जलभराव और मिट्टी कटाव का जोखिम है।', ['जल निकासी नालियां साफ रखें', 'उर्वरक प्रयोग टालें (बहने का खतरा)', 'बारिश के बाद कीट/रोग की निगरानी करें']),
        'disease_risk': ('उच्च आर्द्रता — फफूंद रोग जोखिम', f'आर्द्रता {humidity}% है। यह स्थिति झुलसा, फफूंदी और रतुआ रोगों के अनुकूल है।', ['फफूंद संक्रमण के शुरुआती लक्षणों की जांच करें', 'हवा के संचार हेतु उचित दूरी रखें', 'ओवरहेड सिंचाई से बचें']),
        'high_wind': ('तेज़ हवा चेतावनी', f'हवा की गति {wind} किमी/घंटा है। फसल गिरने और छिड़काव बहने का जोखिम है।', ['ऊंची फसलों को सहारा (स्टेकिंग) दें', 'कीटनाशक छिड़काव स्थगित करें', 'पॉलीहाउस कवर सुरक्षित करें']),
        'forecast_heavy_rain': ('इस सप्ताह भारी वर्षा की संभावना', f'अगले 7 दिनों में अनुमानित कुल वर्षा: {total_forecast_precip:.1f} मिमी।', ['जल निकासी व्यवस्था तैयार रखें', 'पकी हुई फसलों की कटाई बारिश से पहले करें', 'बीज व खाद सूखे स्थान पर रखें']),
        'forecast_moderate_rain': ('मध्यम वर्षा की संभावना', f'अगले 7 दिनों में अनुमानित कुल वर्षा: {total_forecast_precip:.1f} मिमी।', ['बारिश के अनुसार खेत के कार्य तय करें', 'सिंचाई कम करें']),
        'consecutive_rain': ('लगातार गीले मौसम की संभावना', f'{max_consecutive_rain} लगातार दिनों तक बारिश की संभावना है। जलभराव का खतरा है।', ['जल निकासी चैनल तुरंत साफ करें', 'बुवाई कुछ समय के लिए टालें']),
        'persistent_humidity': ('लगातार उच्च आर्द्रता — रोग प्रकोप जोखिम', f'अगले 7 में से {high_humidity_days} दिनों में आर्द्रता 85% से अधिक रहेगी।', ['निवारक फफूंदनाशी का उपयोग करें', 'खेतों की नियमित निगरानी बढ़ाएं']),
        'dry_spell': ('शुष्क अवधि — सिंचाई सलाह', f'बहुत कम वर्षा ({total_forecast_precip:.1f} मिमी) और 30°C से ऊपर तापमान की संभावना।', ['नमी बनाए रखने हेतु सिंचाई अनुसूची बनाएं', 'ड्रिप सिंचाई और मल्चिंग अपनाएं']),
        'favorable': ('अनुकूल मौसम परिस्थितियां', 'वर्तमान और आगामी मौसम खेती के कार्यों के लिए सामान्यतः अनुकूल है।', ['सामान्य कृषि कार्य जारी रखें', 'छिड़काव और खेत कार्यों के लिए अच्छा समय']),
    }
    for adv in advisories:
        hi = _ADV_HI.get(adv.get('type'))
        if hi:
            adv['title_hi'], adv['message_hi'], adv['recommendations_hi'] = hi

    return advisories


def clear_cache():
    """Clear the in-memory weather cache."""
    global _weather_cache
    _weather_cache = {}


def get_cache_stats():
    """Return cache statistics."""
    valid_entries = sum(1 for v in _weather_cache.values() if _is_cache_valid(v))
    return {
        'total_entries': len(_weather_cache),
        'valid_entries': valid_entries,
        'ttl_seconds': CACHE_TTL_SECONDS
    }
