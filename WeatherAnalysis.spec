# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [("app.py", "."), ("src", "src")]
binaries = []
hiddenimports = []
for package in ["streamlit", "plotly", "pandas", "numpy", "requests", "altair"]:
    d, b, h = collect_all(package)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["desktop_entry.py"], pathex=["."], binaries=binaries, datas=datas,
    hiddenimports=hiddenimports + ["src.multi_city_weather", "streamlit.web.cli"],
    hookspath=[], hooksconfig={}, runtime_hooks=[], excludes=[], noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="WeatherAnalysis",
          debug=False, bootloader_ignore_signals=False, strip=False, upx=True,
          console=False, icon="assets/weather.ico")
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=True, upx_exclude=[],
               name="WeatherAnalysis")
