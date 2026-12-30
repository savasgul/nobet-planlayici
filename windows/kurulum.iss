; Nöbet Planlayıcı Windows kurulumu (Inno Setup 6). windows\paketle.ps1 çağırır.
; Yalnız geçerli kullanıcıya kurar: yönetici parolası istemez.
#ifndef Surum
  #error Surum verilmedi (/DSurum=x.y.z)
#endif

[Setup]
AppId={{6D0B7C52-3E0B-4C1E-9E57-2F4B8A7D1C93}
AppName=Nöbet Planlayıcı
AppVersion={#Surum}
AppVerName=Nöbet Planlayıcı {#Surum}
VersionInfoVersion={#Surum}
DefaultDirName={localappdata}\Programs\NobetPlanlayici
DefaultGroupName=Nöbet Planlayıcı
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.17763
SourceDir=..
OutputDir=dist
OutputBaseFilename=NobetPlanlayici-Kurulum
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
UninstallDisplayIcon={app}\Nobet Planlayici.exe

[Languages]
Name: "tr"; MessagesFile: "compiler:Languages\Turkish.isl"

[Tasks]
Name: "masaustu"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[InstallDelete]
; Güncellemede eski sürümün kitaplıkları yenilerle karışmasın
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\Nobet Planlayici\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\Nöbet Planlayıcı"; Filename: "{app}\Nobet Planlayici.exe"
Name: "{autodesktop}\Nöbet Planlayıcı"; Filename: "{app}\Nobet Planlayici.exe"; Tasks: masaustu

[Run]
Filename: "{app}\Nobet Planlayici.exe"; Description: "{cm:LaunchProgram,Nöbet Planlayıcı}"; Flags: nowait postinstall skipifsilent

; Kişiler, arşiv ve ayarlar %LOCALAPPDATA%\NobetPlanlayici altındadır; kaldırınca silinmez.
