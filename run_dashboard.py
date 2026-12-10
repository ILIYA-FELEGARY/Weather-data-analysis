
import subprocess
import sys
import time
import shutil
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
APP_FILE = BASE_DIR / "app.py"
STOP_FILE = BASE_DIR / ".stop_dashboard"
PROFILE_DIR = BASE_DIR / ".dashboard_browser_profile"

URL = "http://localhost:8501"


def find_edge():
    edge = shutil.which("msedge")

    if edge:
        return edge

    possible_paths = [
        Path("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"),
        Path("C:/Program Files/Microsoft/Edge/Application/msedge.exe"),
    ]

    for path in possible_paths:
        if path.exists():
            return str(path)

    return None


def stop_process(process):
    if process and process.poll() is None:
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )


def main():
    STOP_FILE.unlink(missing_ok=True)

    streamlit_process = None
    edge_process = None

    try:
        streamlit_process = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "streamlit",
                "run",
                str(APP_FILE),
                "--server.port",
                "8501",
                "--server.headless=true",
                "--server.fileWatcherType=none"
            ],
            cwd=BASE_DIR
        )

        print("Starting Streamlit...")

        # Wait for Streamlit to become available
        for _ in range(60):
            if streamlit_process.poll() is not None:
                raise RuntimeError("Streamlit stopped unexpectedly.")

            try:
                urllib.request.urlopen(URL, timeout=1)
                break
            except Exception:
                time.sleep(1)
        else:
            raise RuntimeError("Streamlit did not start in time.")

        edge_path = find_edge()

        if not edge_path:
            raise RuntimeError("Microsoft Edge was not found.")

        PROFILE_DIR.mkdir(exist_ok=True)

        edge_process = subprocess.Popen([
            edge_path,
            f"--user-data-dir={PROFILE_DIR}",
            f"--app={URL}"
        ])

        print("Dashboard is running.")
        print("Click Exit Dashboard to close everything.")

        while True:
            if STOP_FILE.exists():
                print("Exit requested.")
                break

            if streamlit_process.poll() is not None:
                break

            time.sleep(0.5)

    except KeyboardInterrupt:
        print("Stopping dashboard...")

    except Exception as error:
        print(f"Error: {error}")

    finally:
        stop_process(edge_process)
        stop_process(streamlit_process)
        STOP_FILE.unlink(missing_ok=True)
        print("Dashboard closed.")


if __name__ == "__main__":
    main()
