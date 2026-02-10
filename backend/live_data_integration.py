#!/usr/bin/env python3
"""
Integrate truly live air quality data from multiple sources
"""

import requests
import pandas as pd
import time
import json
from datetime import datetime, timedelta
import sqlite3
import os

# Live data sources
OPENAQ_REALTIME = "https://api.openaq.org/v2/measurements"
WAQI_API = "https://api.waqi.info/feed/"  # World Air Quality Index

class LiveAirQualityData:
    def __init__(self):
        self.cache_file = "data/live_cache.db"
        self.cache_duration = 300  # 5 minutes cache
        self.init_cache()
    
    def init_cache(self):
        """Initialize SQLite cache for live data"""
        os.makedirs("data", exist_ok=True)
        conn = sqlite3.connect(self.cache_file)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS live_data (
                city TEXT PRIMARY KEY,
                state TEXT,
                aqi REAL,
                pm25 REAL,
                pm10 REAL,
                no2 REAL,
                so2 REAL,
                co REAL,
                temperature REAL,
                humidity REAL,
                timestamp DATETIME,
                source TEXT
            )
        ''')
        conn.commit()
        conn.close()
    
    def get_cached_data(self, city):
        """Get cached data if still valid"""
        conn = sqlite3.connect(self.cache_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM live_data 
            WHERE city = ? AND timestamp > datetime('now', '-5 minutes')
        ''', (city,))
        
        data = cursor.fetchone()
        conn.close()
        
        if data:
            return {
                'city': data[0], 'state': data[1], 'aqi': data[2], 'pm25': data[3],
                'pm10': data[4], 'no2': data[5], 'so2': data[6], 'co': data[7],
                'temperature': data[8], 'humidity': data[9], 'source': data[11]
            }
        return None
    
    def cache_data(self, city, data):
        """Cache live data with timestamp"""
        conn = sqlite3.connect(self.cache_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO live_data 
            (city, state, aqi, pm25, pm10, no2, so2, co, temperature, humidity, timestamp, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'), ?)
        ''', (
            city, data.get('state'), data.get('aqi'), data.get('pm25'),
            data.get('pm10'), data.get('no2'), data.get('so2'), data.get('co'),
            data.get('temperature'), data.get('humidity'), data.get('source')
        ))
        
        conn.commit()
        conn.close()
    
    def fetch_from_waqi(self, city):
        """Fetch live data from World Air Quality Index API"""
        try:
            # WAQI uses city codes, need to map Indian cities
            city_mapping = {
                'mumbai': 'mumbai',
                'delhi': 'delhi',
                'bangalore': 'bengaluru',
                'kolkata': 'kolkata',
                'chennai': 'chennai',
                'hyderabad': 'hyderabad',
                'pune': 'pune',
                'ahmedabad': 'ahmedabad',
                'surat': 'surat',
                'lucknow': 'lucknow',
                'kanpur': 'kanpur',
                'jaipur': 'jaipur',
                'nagpur': 'nagpur',
                'indore': 'indore',
                'thane': 'thane',
                'bhopal': 'bhopal',
                'visakhapatnam': 'visakhapatnam',
                'patna': 'patna',
                'vadodara': 'vadodara',
                'ghaziabad': 'ghaziabad',
                'ludhiana': 'ludhiana',
                'agra': 'agra',
                'nashik': 'nashik',
                'faridabad': 'faridabad',
                'meerut': 'meerut',
                'rajkot': 'rajkot',
                'kalyan': 'kalyan-dombivali',
                'vasai-virar': 'vasai-virar',
                'varanasi': 'varanasi',
                'srinagar': 'srinagar',
                'aurangabad': 'aurangabad',
                'dhanbad': 'dhanbad',
                'amritsar': 'amritsar',
                'navi-mumbai': 'navi-mumbai',
                'allahabad': 'prayagraj',
                'howrah': 'howrah',
                'gwalior': 'gwalior',
                'jabalpur': 'jabalpur',
                'coimbatore': 'coimbatore',
                'vijayawada': 'vijayawada',
                'jodhpur': 'jodhpur',
                'madurai': 'madurai',
                'raipur': 'raipur',
                'kota': 'kota',
                'guwahati': 'guwahati',
                'chandigarh': 'chandigarh',
                'hubli-dharwad': 'hubli-dharwad',
                'salem': 'salem',
                'tiruchirappalli': 'tiruchirappalli',
                'mangalore': 'mangaluru',
                'thiruvananthapuram': 'thiruvananthapuram',
                'bhiwandi': 'bhiwandi',
                'saharanpur': 'saharanpur',
                'guntur': 'guntur',
                'amravati': 'amravati',
                'bhiwani': 'bhiwani',
                'nellore': 'nellore',
                'kochi': 'kochi',
                'kurnool': 'kurnool',
                'tirupati': 'tirupati',
                'mathura': 'mathura',
                'anand': 'anand',
                'aurangabad': 'aurangabad',
                'bathinda': 'bathinda',
                'karnal': 'karnal'
            }
            
            city_code = city_mapping.get(city.lower())
            if not city_code:
                return None
            
            url = f"{WAQI_API}{city_code}/?token=demo"  # Use demo token, replace with real token
            
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('status') == 'ok':
                aqi = data.get('data', {}).get('aqi')
                iaqi = data.get('data', {}).get('iaqi', {})
                
                # Extract pollutant values
                pm25 = iaqi.get('pm25', {}).get('v')
                pm10 = iaqi.get('pm10', {}).get('v')
                no2 = iaqi.get('no2', {}).get('v')
                so2 = iaqi.get('so2', {}).get('v')
                co = iaqi.get('co', {}).get('v')
                
                # Get weather data
                time_data = data.get('data', {}).get('time', {})
                temp = time_data.get('t')
                humidity = time_data.get('h')
                
                return {
                    'city': city,
                    'aqi': aqi,
                    'pm25': pm25,
                    'pm10': pm10,
                    'no2': no2,
                    'so2': so2,
                    'co': co,
                    'temperature': temp,
                    'humidity': humidity,
                    'source': 'WAQI',
                    'timestamp': datetime.now().isoformat()
                }
                
        except Exception as e:
            print(f"WAQI API error for {city}: {e}")
            return None
    
    def fetch_from_openaq(self, city):
        """Fetch live data from OpenAQ API"""
        try:
            # OpenAQ requires coordinates, map major cities to coordinates
            city_coords = {
                'mumbai': (19.0760, 72.8777),
                'delhi': (28.7041, 77.1025),
                'bangalore': (12.9716, 77.5946),
                'kolkata': (22.5726, 88.3639),
                'chennai': (13.0827, 80.2707),
                'hyderabad': (17.3850, 78.4867),
                'pune': (18.5204, 73.8567),
                'ahmedabad': (23.0225, 72.5714),
                'surat': (21.1702, 72.8311),
                'lucknow': (26.8467, 80.9462),
                'kanpur': (26.4499, 80.3319),
                'jaipur': (26.9124, 75.7873),
                'nagpur': (21.1458, 79.0882),
                'indore': (22.7196, 75.8577),
                'thane': (19.2183, 72.9781),
                'bhopal': (23.2599, 77.4126),
                'visakhapatnam': (17.6868, 83.2185),
                'patna': (25.5941, 85.1376),
                'vadodara': (22.3072, 73.1812),
                'ghaziabad': (28.6692, 77.4538),
                'ludhiana': (30.9010, 75.8573),
                'agra': (27.1767, 78.0081),
                'nashik': (19.9975, 73.7898),
                'faridabad': (28.4089, 77.3178),
                'meerut': (28.9881, 77.7064),
                'rajkot': (22.3039, 70.8022),
                'kalyan': '19.2403, 73.1305',
                'varanasi': (25.3176, 82.9739),
                'srinagar': (34.0837, 74.7973),
                'aurangabad': (19.8762, 75.3431),
                'dhanbad': (23.7957, 86.4304),
                'amritsar': (31.6340, 74.8723),
                'navi-mumbai': (19.0330, 73.0297),
                'prayagraj': (25.4358, 81.8463),
                'howrah': (22.5958, 88.2636),
                'gwalior': (26.2124, 78.1772),
                'jabalpur': (23.1815, 79.9864),
                'coimbatore': (11.0168, 76.9558),
                'vijayawada': (16.5062, 80.6480),
                'jodhpur': (26.2389, 73.0243),
                'madurai': (9.9252, 78.1198),
                'raipur': (21.2514, 81.6296),
                'kota': (25.2138, 75.8648),
                'guwahati': (26.1445, 91.7362),
                'chandigarh': (30.7333, 76.7794),
                'hubli-dharwad': (15.3647, 75.1240),
                'salem': (11.6643, 78.1460),
                'tiruchirappalli': (10.7905, 78.7047),
                'mangaluru': (12.9141, 74.8560),
                'thiruvananthapuram': (8.5241, 76.9366),
                'bhiwandi': (19.2977, 73.0628),
                'saharanpur': (29.9670, 77.5339),
                'guntur': (16.3067, 80.4429),
                'amravati': (20.9333, 77.7550),
                'bhiwani': (28.1281, 76.1276),
                'nellore': (14.4426, 79.9864),
                'kochi': (9.9312, 76.2673),
                'kurnool': (15.8281, 78.0373),
                'tirupati': (13.6288, 79.4191),
                'mathura': (27.4924, 77.6737),
                'anand': (22.5645, 72.9285),
                'bathinda': (30.2098, 74.9453),
                'karnal': (29.6869, 76.9905)
            }
            
            coords = city_coords.get(city.lower())
            if not coords:
                return None
            
            lat, lon = coords
            
            # Get latest measurements
            params = {
                'coordinates': f'{lon},{lat}',
                'radius': 5000,  # 5km radius
                'order_by': 'datetime',
                'sort': 'desc',
                'limit': 1,
                'parameter': 'pm25,pm10,no2,so2,co'
            }
            
            response = requests.get(OPENAQ_REALTIME, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('results'):
                measurement = data['results'][0]
                
                return {
                    'city': city,
                    'aqi': self.calculate_aqi_from_pm25(measurement.get('value')),
                    'pm25': measurement.get('value') if measurement.get('parameter') == 'pm25' else None,
                    'pm10': measurement.get('value') if measurement.get('parameter') == 'pm10' else None,
                    'no2': measurement.get('value') if measurement.get('parameter') == 'no2' else None,
                    'so2': measurement.get('value') if measurement.get('parameter') == 'so2' else None,
                    'co': measurement.get('value') if measurement.get('parameter') == 'co' else None,
                    'source': 'OpenAQ',
                    'timestamp': measurement.get('date', {}).get('utc')
                }
                
        except Exception as e:
            print(f"OpenAQ API error for {city}: {e}")
            return None
    
    def calculate_aqi_from_pm25(self, pm25):
        """Calculate AQI from PM2.5 value"""
        if pm25 is None:
            return None
        
        # Simplified AQI calculation based on PM2.5
        if pm25 <= 12:
            return int((50/12) * pm25)
        elif pm25 <= 35.4:
            return int(50 + ((100-50)/(35.4-12.1)) * (pm25-12.1))
        elif pm25 <= 55.4:
            return int(100 + ((150-100)/(55.4-35.5)) * (pm25-35.5))
        elif pm25 <= 150.4:
            return int(150 + ((200-150)/(150.4-55.5)) * (pm25-55.5))
        elif pm25 <= 250.4:
            return int(200 + ((300-200)/(250.4-150.5)) * (pm25-150.5))
        else:
            return int(300 + ((400-300)/(350.4-250.5)) * min(pm25-250.5, 100))
    
    def get_live_data(self, city, state=None):
        """Get live data for a city with caching"""
        # Check cache first
        cached = self.get_cached_data(city)
        if cached:
            return cached
        
        # Try WAQI API first (more reliable for India)
        data = self.fetch_from_waqi(city)
        
        # Fallback to OpenAQ
        if not data:
            data = self.fetch_from_openaq(city)
        
        # If still no data, use historical data as fallback
        if not data:
            return None
        
        # Add state information
        data['state'] = state or self.get_state_for_city(city)
        
        # Cache the data
        self.cache_data(city, data)
        
        return data
    
    def get_state_for_city(self, city):
        """Map city to state"""
        state_mapping = {
            'mumbai': 'maharashtra', 'pune': 'maharashtra', 'nagpur': 'maharashtra',
            'nashik': 'maharashtra', 'thane': 'maharashtra', 'navi-mumbai': 'maharashtra',
            'bangalore': 'karnataka', 'mangaluru': 'karnataka', 'hubli-dharwad': 'karnataka',
            'kolkata': 'west_bengal', 'howrah': 'west_bengal',
            'delhi': 'uttar_pradesh', 'lucknow': 'uttar_pradesh', 'kanpur': 'uttar_pradesh',
            'agra': 'uttar_pradesh', 'ghaziabad': 'uttar_pradesh', 'meerut': 'uttar_pradesh',
            'chennai': 'tamil_nadu', 'coimbatore': 'tamil_nadu', 'madurai': 'tamil_nadu',
            'hyderabad': 'andhra', 'visakhapatnam': 'andhra', 'vijayawada': 'andhra',
            'kochi': 'kerala', 'thiruvananthapuram': 'kerala'
        }
        
        return state_mapping.get(city.lower(), 'unknown')

def create_live_data_files():
    """Create live data files for all cities"""
    live_data = LiveAirQualityData()
    
    # Cities from all states
    cities = [
        # Maharashtra
        'mumbai', 'pune', 'nagpur', 'nashik', 'thane',
        # Karnataka  
        'bangalore', 'mangaluru', 'hubli-dharwad',
        # West Bengal
        'kolkata', 'howrah',
        # Uttar Pradesh
        'delhi', 'lucknow', 'kanpur', 'agra', 'ghaziabad',
        # Tamil Nadu
        'chennai', 'coimbatore', 'madurai',
        # Andhra
        'hyderabad', 'visakhapatnam', 'vijayawada',
        # Kerala
        'kochi', 'thiruvananthapuram'
    ]
    
    all_data = []
    
    print("Fetching live data for cities...")
    
    for city in cities:
        print(f"Fetching data for {city}...")
        data = live_data.get_live_data(city)
        
        if data:
            # Create a row for the Excel file
            row = {
                'Date': datetime.now().strftime('%Y-%m-%d'),
                'City': city.title(),
                'PM2.5': data.get('pm25', 0),
                'PM10': data.get('pm10', 0),
                'NO2': data.get('no2', 0),
                'SO2': data.get('so2', 0),
                'CO': data.get('co', 0),
                'AQI': data.get('aqi', 150),
                'Temperature_C': data.get('temperature', 25),
                'Humidity_%': data.get('humidity', 60),
                'Rainfall_mm': 0,
                'WindSpeed_kmph': 10,
                'Pressure_hPa': 1010
            }
            all_data.append(row)
            print(f"  ✅ {city}: AQI {data.get('aqi')} ({data.get('source')})")
        else:
            print(f"  ❌ {city}: No data available")
        
        # Rate limiting
        time.sleep(1)
    
    if all_data:
        # Create DataFrame and save
        df = pd.DataFrame(all_data)
        
        # Group by state and save separate files
        state_groups = {}
        for _, row in df.iterrows():
            city = row['City'].lower()
            state = live_data.get_state_for_city(city)
            
            if state not in state_groups:
                state_groups[state] = []
            state_groups[state].append(row)
        
        for state, rows in state_groups.items():
            state_df = pd.DataFrame(rows)
            filename = f"data/{state.upper()}_LIVE_AQI_WEATHER.xlsx"
            state_df.to_excel(filename, index=False)
            print(f"✅ Saved {len(rows)} cities to {filename}")
        
        print(f"\n✅ Live data integration complete!")
        print(f"Total cities with live data: {len(all_data)}")
        
    else:
        print("❌ No live data fetched")

if __name__ == "__main__":
    create_live_data_files()
