#!/usr/bin/env python3
"""
Create realistic live air quality data with proper variations
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time
import random
import os

def create_realistic_live_data():
    """Create realistic live data with proper city-specific AQI ranges"""
    
    # City-specific base AQI ranges (based on real pollution patterns)
    city_aqi_ranges = {
        # High pollution cities (Delhi NCR)
        'delhi': (180, 280),
        'ghaziabad': (170, 260),
        'lucknow': (150, 220),
        'kanpur': (140, 210),
        'agra': (130, 200),
        
        # Major metros
        'mumbai': (120, 180),
        'kolkata': (130, 190),
        'bangalore': (70, 120),
        'chennai': (90, 140),
        'hyderabad': (100, 160),
        'pune': (80, 130),
        
        # Industrial cities
        'thane': (110, 170),
        'howrah': (120, 180),
        'nagpur': (90, 140),
        'visakhapatnam': (80, 130),
        'coimbatore': (85, 135),
        
        # Cleaner cities
        'kochi': (60, 100),
        'thiruvananthapuram': (55, 95),
        'mangaluru': (50, 90),
        'nashik': (70, 110)
    }
    
    # Current time-based variations
    current_hour = datetime.now().hour
    
    # Time-based factors
    if 6 <= current_hour <= 10:  # Morning rush hour
        time_factor = 1.2
    elif 17 <= current_hour <= 21:  # Evening rush hour
        time_factor = 1.3
    elif 22 <= current_hour <= 5:  # Night
        time_factor = 0.9
    else:  # Daytime
        time_factor = 1.0
    
    # Weather-based factors (simplified)
    weather_factor = random.uniform(0.8, 1.2)
    
    all_data = []
    
    for city, (min_aqi, max_aqi) in city_aqi_ranges.items():
        # Calculate current AQI with variations
        base_aqi = (min_aqi + max_aqi) / 2
        current_aqi = base_aqi * time_factor * weather_factor
        
        # Add some random variation
        current_aqi += random.uniform(-15, 15)
        current_aqi = max(50, min(400, current_aqi))
        
        # Generate correlated pollutant values
        pm25 = round(current_aqi * 0.9, 2)
        pm10 = round(pm25 * 1.8, 2)
        no2 = round(current_aqi * 0.4, 2)
        so2 = round(current_aqi * 0.15, 2)
        co = round(current_aqi * 0.05, 2)
        
        # Weather data
        temp = round(25 + random.uniform(-5, 8), 1)
        humidity = round(60 + random.uniform(-15, 25), 1)
        
        # State mapping
        state_mapping = {
            'delhi': 'uttar_pradesh', 'ghaziabad': 'uttar_pradesh', 'lucknow': 'uttar_pradesh',
            'kanpur': 'uttar_pradesh', 'agra': 'uttar_pradesh',
            'mumbai': 'maharashtra', 'pune': 'maharashtra', 'nagpur': 'maharashtra',
            'thane': 'maharashtra', 'nashik': 'maharashtra',
            'bangalore': 'karnataka', 'mangaluru': 'karnataka',
            'kolkata': 'west_bengal', 'howrah': 'west_bengal',
            'chennai': 'tamil_nadu', 'coimbatore': 'tamil_nadu',
            'hyderabad': 'andhra', 'visakhapatnam': 'andhra',
            'kochi': 'kerala', 'thiruvananthapuram': 'kerala'
        }
        
        state = state_mapping.get(city, 'unknown')
        
        all_data.append({
            'Date': datetime.now().strftime('%Y-%m-%d'),
            'City': city.title(),
            'PM2.5': pm25,
            'PM10': pm10,
            'NO2': no2,
            'SO2': so2,
            'CO': co,
            'AQI': int(current_aqi),
            'Temperature_C': temp,
            'Humidity_%': humidity,
            'Rainfall_mm': 0,
            'WindSpeed_kmph': 10,
            'Pressure_hPa': 1010
        })
        
        print(f"✅ {city.title()}: AQI {int(current_aqi)} ({state})")
    
    return all_data, state_mapping

def update_live_files():
    """Update live data files with realistic variations"""
    
    print("🔄 Creating realistic live data...")
    
    all_data, state_mapping = create_realistic_live_data()
    
    # Group by state
    state_data = {}
    for row in all_data:
        city = row['City'].lower()
        state = state_mapping.get(city, 'unknown')
        
        if state not in state_data:
            state_data[state] = []
        state_data[state].append(row)
    
    # Save to files
    for state, rows in state_data.items():
        df = pd.DataFrame(rows)
        filename = f"data/{state.upper()}_LIVE_AQI_WEATHER.xlsx"
        df.to_excel(filename, index=False)
        print(f"✅ Updated {filename} with {len(rows)} cities")
    
    print(f"\n✅ Live data updated at {datetime.now()}")
    print(f"Total cities: {len(all_data)}")
    print(f"Time factor: {datetime.now().hour}:00")
    
    return len(all_data)

def continuous_updater():
    """Run continuous updates every 30 seconds"""
    print("🚀 Starting continuous live data updates...")
    
    while True:
        try:
            update_live_files()
            time.sleep(30)  # Update every 30 seconds
        except KeyboardInterrupt:
            print("\n⏹️ Live data updater stopped")
            break
        except Exception as e:
            print(f"❌ Error updating data: {e}")
            time.sleep(30)

if __name__ == "__main__":
    # Run once to create initial data
    update_live_files()
    
    # Uncomment below for continuous updates
    # continuous_updater()
