; Inno Setup tarifi; installer/build.ps1 çalıştırır.
#define Version "1.0.0"

[Setup]
AppId={{6C0B6B57-3C1E-4B5B-9C55-0E1B7B1A2F4D}
AppName=Jarvis
AppVersion={#Version}
AppPublisher=Jarvis
DefaultDirName={localappdata}\Programs\Jarvis
DefaultGroupName=Jarvis
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=JarvisKurulum
SetupIconFile=..\assets\jarvis.ico
UninstallDisplayIcon={app}\Jarvis.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
CloseApplications=force

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "desktopicon"; Description: "Masaüstüne kısayol ekle"
Name: "startup"; Description: "Windows açılınca Jarvis de başlasın (mikrofonu kendiliğinden dinler)"

[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "..\dist\Jarvis\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Jarvis"; Filename: "{app}\Jarvis.exe"
Name: "{userdesktop}\Jarvis"; Filename: "{app}\Jarvis.exe"; Tasks: desktopicon
Name: "{userstartup}\Jarvis"; Filename: "{app}\Jarvis.exe"; Tasks: startup

[Run]
Filename: "{app}\Jarvis.exe"; Description: "Jarvis'i başlat"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if (Step = usPostUninstall) and DirExists(ExpandConstant('{userappdata}\Jarvis')) then
    if SuppressibleMsgBox('Ayarlar ve kayıtlı API anahtarı da silinsin mi?', mbConfirmation, MB_YESNO, IDNO) = IDYES then
      DelTree(ExpandConstant('{userappdata}\Jarvis'), True, True, True);
end;
