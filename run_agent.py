import os
import subprocess
import sys
import time
from datetime import datetime

EMAIL_INTERVAL = 10 * 60

# When the launcher runs windowless (pythonw.exe), Python leaves
# sys.stdout/sys.stderr as None and every print() would crash. Point them
# at the null device so output can never raise or block without a console.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

# Child processes must never create a visible console window on Windows.
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def elapsed(start):
    seconds = int(time.time() - start)
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def run_email_processor():
    print(f"\n[{datetime.now():%H:%M:%S}] Checking Outlook...")

    result = subprocess.run(
        [sys.executable, "-m", "app.processors.email_processor"],
        stdin=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
    )

    if result.returncode == 0:
        print(f"[{datetime.now():%H:%M:%S}] Email scan finished.")
    else:
        print(
            f"[{datetime.now():%H:%M:%S}] "
            f"Email processor failed: {result.returncode}"
        )


def main():
    start = time.time()

    print("=" * 55)
    print("        ACADEMIC AGENT - BETA")
    print("=" * 55)
    print("Telegram : STARTING")
    print("Outlook  : CHECK EVERY 10 MINUTES")
    print("Stop     : CTRL+C")
    print("=" * 55)

    telegram = subprocess.Popen(
        [sys.executable, "-m", "app.telegram.bot"],
        stdin=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
    )

    print(f"[{datetime.now():%H:%M:%S}] Telegram bot started.")

    try:
        while True:
            run_email_processor()

            next_check = time.time() + EMAIL_INTERVAL

            while time.time() < next_check:
                remaining = int(next_check - time.time())
                mins, secs = divmod(remaining, 60)

                print(
                    f"\rRunning: {elapsed(start)} | "
                    f"Next Outlook check: {mins:02d}:{secs:02d}",
                    end="",
                    flush=True,
                )

                time.sleep(1)

            print()

    except KeyboardInterrupt:
        print("\n")
        print("=" * 55)
        print("Stopping Academic Agent...")
        print("=" * 55)

    finally:
        if telegram.poll() is None:
            print("Stopping Telegram bot...")
            telegram.terminate()

            try:
                telegram.wait(timeout=10)
            except subprocess.TimeoutExpired:
                telegram.kill()

        print(f"Total runtime: {elapsed(start)}")
        print("Academic Agent stopped.")


if __name__ == "__main__":
    main()
