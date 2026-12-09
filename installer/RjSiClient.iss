#define AppName "RjSi Client"
#define AppExeName "RjSiClient.exe"

[Setup]
AppId={{D5C0AFA2-4B3B-4F66-9C4B-5FD8C8D4A8F2}}
AppName={#AppName}
AppVersion=1.3.0
AppPublisher=RjSi
AppPublisherURL=https://rjsi.fr
DefaultDirName={autopf}\RjSi\RjSiClient
DefaultGroupName=RjSi
DisableProgramGroupPage=yes
OutputDir=..\installer-output
OutputBaseFilename=RjSiClient-Setup-1.3.0
SetupIconFile=..\assets\RjSi.ico
WizardBackColor=$2C2F8F
WizardBackImageFile=..\assets\RjSi-Installer-Background.bmp
WizardBackImageOpacity=255
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}";

[Files]
Source: "..\dist\RjSiClient\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\RjSi Client"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\RjSi Client"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
