from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import time

# Ensure the scripts directory is in the Python path so imports never fail
script_dir = Path(__file__).resolve().parent
sys.path.append(str(script_dir))

from ingest_flights import ingest_data
from build_silver_flight_density import build_silver_flight_density
from validate_silver import validate_silver
from build_gold_marts import build_gold_marts
from validate_gold import validate_gold

# Manila timezone is UTC+8
MANILA_TZ = timezone(timedelta(hours=8))


def get_seconds_until_next_half_hour():
  """Calculates seconds from now until the next :00 or :30 mark in Manila time."""
  now_manila = datetime.now(MANILA_TZ)
  minute = now_manila.minute

  if minute < 30:
    target_time = now_manila.replace(minute=30, second=0, microsecond=0)
  else:
    target_time = (now_manila + timedelta(hours=1)).replace(
        minute=0, second=0, microsecond=0
    )

  delta = target_time - now_manila
  return delta.total_seconds()


def main():
  print("Initializing Flight Data Pipeline Scheduler (Manila Time)...")

  initial_delay = get_seconds_until_next_half_hour()
  target_startup = datetime.now(MANILA_TZ) + timedelta(seconds=initial_delay)

  print(
      "Current Manila Time:"
      f" {datetime.now(MANILA_TZ).strftime('%Y-%m-%d %H:%M:%S')}"
  )
  print(
      "First scheduled ingestion set for:"
      f" {target_startup.strftime('%Y-%m-%d %H:%M:%S')} (in"
      f" {int(initial_delay)} seconds)"
  )
  print("Press Ctrl+C to exit.\n")

  # Wait until the next half-hour mark
  time.sleep(initial_delay)

  # Execution loop: Run Bronze -> Silver -> Silver DQ -> Gold -> Gold DQ sequentially
  while True:
    try:
      print(f"[{datetime.now(MANILA_TZ)}] Step 1/5: Executing Bronze ingestion...")
      bronze_succeeded = ingest_data()

      if bronze_succeeded:
        print(
            f"[{datetime.now(MANILA_TZ)}] Step 2/5: Executing incremental"
            " Silver transformation..."
        )
        build_silver_flight_density(full_refresh=False)

        print(
            f"[{datetime.now(MANILA_TZ)}] Step 3/5: Running Silver data"
            " quality gate..."
        )
        validate_silver()

        print(
            f"[{datetime.now(MANILA_TZ)}] Step 4/5: Materializing Gold"
            " semantic marts..."
        )
        build_gold_marts()

        print(
            f"[{datetime.now(MANILA_TZ)}] Step 5/5: Running Gold data quality"
            " gate..."
        )
        validate_gold()

        print(
            f"[{datetime.now(MANILA_TZ)}] End-to-end Bronze -> Silver -> Gold"
            " cycle complete."
        )
      else:
        print(
            f"[{datetime.now(MANILA_TZ)}] Skipping Silver/Gold transformations"
            " because Bronze ingestion did not succeed."
        )

    except SystemExit as dq_exit:
      print(
          f"[{datetime.now(MANILA_TZ)}] Pipeline DQ gate halted cycle"
          f" (exit code {dq_exit.code})."
      )
    except Exception as e:
      print(f"[{datetime.now(MANILA_TZ)}] Pipeline cycle error: {e}")

    sleep_seconds = get_seconds_until_next_half_hour()
    next_run = datetime.now(MANILA_TZ) + timedelta(seconds=sleep_seconds)

    print(
        "Next pipeline cycle scheduled for "
        f"{next_run.strftime('%Y-%m-%d %H:%M:%S')}\n"
    )

    time.sleep(sleep_seconds)


if __name__ == "__main__":
  main()
