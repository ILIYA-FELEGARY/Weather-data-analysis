#define MyAppName "Weather Analysis"
#define MyAppVersion "1.0.0"
#define MyAppExeName "WeatherAnalysis.exe"

[Setup]
AppId={{D9B8BDA1-9D52-4A44-A1C9-2F36D6C80B12}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
DefaultDirName={autopf}\Weather Analysis
DefaultGroupName={#MyAppName}
OutputDir=..\installer_output
OutputBaseFilename=WeatherAnalysis_Setup
SetupIconFile=..\assets\weather.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesInstallIn64BitMode=x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin

[Files]
Source: "..\dist\WeatherAnalysis\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
