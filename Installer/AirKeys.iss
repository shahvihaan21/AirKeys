#define MyAppName "AirKeys"
#ifndef MyAppVersion
  #define MyAppVersion "1.2.0"
#endif
#define MyAppPublisher "AirKeys Project"
#define MyAppExeName "AirKeys.exe"
[Setup]
AppId={{A9A4C3E1-3C62-4B74-9F7B-6C5B0C4E7F21}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\AirKeys
DefaultGroupName=AirKeys
DisableProgramGroupPage=yes
OutputDir=..\artifacts
OutputBaseFilename=AirKeys-Setup-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\AirKeys.exe
[Files]
Source: "..\artifacts\AirKeys\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Check Bluetooth"; Filename: "{app}\Check Bluetooth.bat"
Name: "{group}\Start AirKeys"; Filename: "{app}\Start AirKeys.bat"
Name: "{group}\AirKeys Control Center"; Filename: "{app}\ControlCenter\AirKeys-ControlCenter.exe"
Name: "{group}\Stop AirKeys"; Filename: "{app}\Stop AirKeys.bat"
Name: "{group}\AirKeys Status"; Filename: "{app}\AirKeys Status.bat"
Name: "{group}\Uninstall AirKeys"; Filename: "{uninstallexe}"
[Run]
Filename: "{app}\Check Bluetooth.bat"; Description: "Check Bluetooth compatibility now"; Flags: postinstall shellexec skipifsilent
Filename: "{app}\Start AirKeys.bat"; Description: "Start AirKeys now"; Flags: postinstall shellexec skipifsilent
Filename: "{app}\ControlCenter\AirKeys-ControlCenter.exe"; Description: "Open AirKeys Control Center"; Flags: postinstall skipifsilent unchecked
