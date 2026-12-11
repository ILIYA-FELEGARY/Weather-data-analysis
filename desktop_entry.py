import os
import subprocess
import sys
import time
import urllib.request
import traceback
from pathlib import Path
from datetime import datetime

# In PyInstaller onedir builds, bundled data files are stored in sys._MEIPASS
# (typically the _internal directory), not beside the EXE.
BUNDLE_DIR = (
    Path(getattr(sys, "_MEIPASS"))
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
APP_DIR = BUNDLE_DIR
APP_SCRIPT = BUNDLE_DIR / "app.py"
DATA_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "WeatherAnalysis"
DATA_DIR.mkdir(parents=True, exist_ok=True)
os.environ["WEATHER_ANALYSIS_DATA_DIR"] = str(DATA_DIR)
STOP_FILE = DATA_DIR / ".stop_dashboard"
PROFILE_DIR = DATA_DIR / "browser_profile"
LOG_FILE = DATA_DIR / "startup.log"
URL = "http://127.0.0.1:8501"


def log(message):
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}\n")


def run_streamlit_child():
    try:
        log("Streamlit child process started.")
        log(f"Frozen: {getattr(sys, 'frozen', False)}")
        log(f"Executable: {sys.executable}")
        log(f"APP_DIR: {APP_DIR}")
        log(f"APP_SCRIPT exists: {APP_SCRIPT.exists()}")
        os.chdir(APP_DIR)
        from streamlit.web import cli as stcli
        sys.argv = [
            "streamlit", "run", str(APP_SCRIPT),
            "--server.headless=true",
            "--server.port=8501",
            "--server.address=127.0.0.1",
            "--server.fileWatcherType=none",
            "--global.developmentMode=false",
            "--browser.gatherUsageStats=false",
        ]
        log(f"Streamlit args: {sys.argv}")
        stcli.main()
        log("Streamlit CLI returned.")
    except BaseException:
        log("STREAMLIT CHILD EXCEPTION:\n" + traceback.format_exc())
        raise


def kill_tree(proc):
    if proc and proc.poll() is None:
        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )


def find_edge():
    candidates = [
        Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
        Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Microsoft/Edge/Application/msedge.exe",
    ]
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


def main():
    if "--streamlit-child" in sys.argv:
        run_streamlit_child()
        return

    LOG_FILE.write_text("Weather Analysis startup diagnostics\n", encoding="utf-8")
    STOP_FILE.unlink(missing_ok=True)
    child = edge = None

    try:
        if not APP_SCRIPT.exists():
            raise RuntimeError(f"Bundled app.py not found: {APP_SCRIPT}")

        child = subprocess.Popen(
            [sys.executable, "--streamlit-child"],
            cwd=APP_DIR,
            env=os.environ.copy(),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        log(f"Started child PID: {child.pid}")

        for attempt in range(90):
            if child.poll() is not None:
                raise RuntimeError(
                    f"Dashboard server exited during startup (code {child.returncode}). "
                    f"Details are in {LOG_FILE}"
                )
            try:
                with urllib.request.urlopen(URL + "/_stcore/health", timeout=1):
                    log("Streamlit health check passed.")
                    break
            except Exception:
                time.sleep(1)
        else:
            raise RuntimeError(f"Dashboard server timed out. Details are in {LOG_FILE}")

        edge_path = find_edge()
        if not edge_path:
            raise RuntimeError("Microsoft Edge was not found on this PC.")

        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        edge = subprocess.Popen([
            edge_path, f"--user-data-dir={PROFILE_DIR}", f"--app={URL}"
        ])
        log(f"Started Edge PID: {edge.pid}")

        while child.poll() is None and not STOP_FILE.exists() and edge.poll() is None:
            time.sleep(0.4)

    except Exception as exc:
        log("PARENT EXCEPTION:\n" + traceback.format_exc())
        import ctypes
        ctypes.windll.user32.MessageBoxW(
            0, f"{exc}\n\nDiagnostic log:\n{LOG_FILE}",
            "Weather Analysis", 0x10
        )
    finally:
        kill_tree(edge)
        kill_tree(child)
        STOP_FILE.unlink(missing_ok=True)
        log("Launcher shutdown complete.")


if __name__ == "__main__":
    main()
