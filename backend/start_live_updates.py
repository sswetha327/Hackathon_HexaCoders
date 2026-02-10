#!/usr/bin/env python3
"""
Start continuous live data updates
"""

import time
import subprocess
import sys
import signal
import os

def signal_handler(sig, frame):
    print("\n⏹️ Stopping live data updates...")
    sys.exit(0)

def main():
    print("🚀 Starting Live Air Quality Data Updates")
    print("=" * 50)
    print("📍 Updates every 30 seconds")
    print("📊 Realistic variations based on time of day")
    print("🔄 Press Ctrl+C to stop")
    print("=" * 50)
    
    # Set up signal handler
    signal.signal(signal.SIGINT, signal_handler)
    
    try:
        while True:
            # Update live data
            result = subprocess.run([sys.executable, "realistic_live_data.py"], 
                                  capture_output=True, text=True, cwd=".")
            
            if result.returncode == 0:
                print(f"✅ Updated at {time.strftime('%H:%M:%S')}")
                print(result.stdout.strip().split('\n')[-1])  # Show last line
            else:
                print(f"❌ Error: {result.stderr}")
            
            # Wait for next update
            time.sleep(30)
            
    except KeyboardInterrupt:
        print("\n⏹️ Live data updates stopped")

if __name__ == "__main__":
    main()
