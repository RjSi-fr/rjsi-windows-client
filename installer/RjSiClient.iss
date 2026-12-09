#define AppName "RjSi Client"
#define AppExeName "RjSiClient.exe"

[Setup]
AppId={{D5C0AFA2-4B3B-4F66-9C4B-5FD8C8D4A8F2}}
AppName={#AppName}
AppVersion=1.15.1
AppPublisher=RjSi
AppPublisherURL=https://rjsi.fr
DefaultDirName={autopf}\RjSi\RjSiClient
DefaultGroupName=RjSi
DisableProgramGroupPage=yes
OutputDir=..\installer-output
OutputBaseFilename=RjSiClient-Setup-1.15.1
SetupIconFile=..\assets\RjSi.ico
WizardBackColor=$1B2A4E
WizardSmallImageFile=..\assets\RjSi-Installer-Small.bmp
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
CloseApplications=yes
CloseApplicationsFilter=RjSiClient.exe
RestartApplications=yes

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}";

[Files]
Source: "..\dist\RjSiClient\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{commonprograms}\Applications RjSi\RjSi Client"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\RjSi Client"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
