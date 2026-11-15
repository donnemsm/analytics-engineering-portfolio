from datetime import datetime, timezone, timedelta
from pathlib import Path
import sys
import time

# Ensure the scripts directory is in the Python path so imports never fail
script_dir = Path(__file__).resolve().parent
sys.path.append(str(script_dir))

from ingest_flights import ingest_data

# Manila timezone is UTC+8
MANILA_TZ = timezone(timedelta(hours=8))

def get_seconds_until_next_half_hour():
    """Calculates seconds from now until the next :00 or :30 mark in Manila time."""
    now_manila = datetime.now(MANILA_TZ)
    minute = now_manila.minute
    
    if minute < 30:
        target_time = now_manila.replace(minute=30, second=0, microsecond=0)
    else:
        target_time = (now_manila + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        
    delta = target_time - now_manila
    return delta.total_seconds()

def main():
    print("Initializing Flight Data Pipeline Scheduler (Manila Time)...")
    
    initial_delay = get_seconds_until_next_half_hour()
    target_startup = datetime.now(MANILA_TZ) + timedelta(seconds=initial_delay)
    
    print(f"Current Manila Time: {datetime.now(MANILA_TZ).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"First scheduled ingestion set for: {target_startup.strftime('%Y-%m-%d %H:%M:%S')} (in {int(initial_delay)} seconds)")
    print("Press Ctrl+C to exit.\n")
    
    # Wait until the next half-hour mark
    time.sleep(initial_delay)
    
    # Execution loop: Run immediately at target, then loop every 1800 seconds (30 minutes)
    while True:
      try:
        print(f"[{datetime.now(MANILA_TZ)}] Executing scheduled ingestion...")
        ingest_data()
        print(f"[{datetime.now(MANILA_TZ)}] Ingestion complete.")
      except Exception as e:
        print(f"Error during ingestion execution: {e}")

      sleep_seconds = get_seconds_until_next_half_hour()

      next_run = datetime.now(MANILA_TZ) + timedelta(seconds=sleep_seconds)

      print(
        f"Next ingestion scheduled for "
        f"{next_run.strftime('%Y-%m-%d %H:%M:%S')}"
      )

      time.sleep(sleep_seconds)

if __name__ == "__main__":
    main()