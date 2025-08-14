#!/usr/bin/env python3
"""
Visa Monitor Scheduler
Runs the zendriver visa monitor script every 5 minutes
"""

import asyncio
import subprocess
import sys
import time
from datetime import datetime

def run_visa_monitor():
    """Run the visa monitor script."""
    try:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Starting visa monitor check...")
        
        # Run the zendriver script
        result = subprocess.run([
            sys.executable, 
            "zendriver_single_test.py"
        ], capture_output=False, text=True, timeout=600)  # 5 minute timeout
        
        if result.returncode == 0:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Visa monitor completed successfully")
            if result.stdout:
                print("Output:", result.stdout[-500:])  # Last 500 chars
        else:
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Visa monitor failed with return code {result.returncode}")
            if result.stderr:
                print("Error:", result.stderr[-500:])
                
    except subprocess.TimeoutExpired:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Visa monitor timed out after 5 minutes")
    except Exception as e:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Error running visa monitor: {e}")

def main():
    """Main scheduler loop."""
    print("🚀 Visa Monitor Scheduler Started")
    print("📅 Running every 5 minutes")
    print("⏹️  Press Ctrl+C to stop")
    print("-" * 50)
    
    try:
        while True:
            run_visa_monitor()
            print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Waiting 2 minutes until next check...")
            print("-" * 50)
            time.sleep(30)  # 5 minutes = 300 seconds
            
    except KeyboardInterrupt:
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Scheduler stopped by user")

if __name__ == "__main__":
    main()
