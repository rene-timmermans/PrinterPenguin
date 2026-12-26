#ifndef AppVersion
  #error AppVersion is required
#endif
[Setup]
AppId={{CC634904-CC83-4EAB-9C08-5FB1EFE2CEA5}
AppName=PrintPenguin
AppVersion={#AppVersion}
AppPublisher=René Timmermans
AppPublisherURL=https://github.com/rene-timmermans/PrintPenguin
AppSupportURL=https://github.com/rene-timmermans/PrintPenguin/issues
AppUpdatesURL=https://github.com/rene-timmermans/PrintPenguin/releases/latest
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\PrintPenguin
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\..\LICENSE
SetupIconFile=..\..\build\printpenguin.ico
UninstallDisplayIcon={app}\PrintPenguin.exe
OutputDir=..\..\dist
OutputBaseFilename=printpenguin-{#AppVersion}-windows-x64-setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "nl"; MessagesFile: "compiler:Languages\Dutch.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; Libraries of an older version that the new one no longer has
Type: filesandordirs; Name: "{app}\_internal"
; The app was called PrinterPenguin before 0.7.0. The AppId is unchanged, so this is an update.
Type: files; Name: "{app}\PrinterPenguin.exe"
Type: files; Name: "{autoprograms}\PrinterPenguin.lnk"
Type: files; Name: "{autodesktop}\PrinterPenguin.lnk"

[Files]
Source: "..\..\dist\PrintPenguin\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\PrintPenguin"; Filename: "{app}\PrintPenguin.exe"; AppUserModelID: "com.infodatek.printpenguin"
Name: "{autodesktop}\PrintPenguin"; Filename: "{app}\PrintPenguin.exe"; AppUserModelID: "com.infodatek.printpenguin"; Tasks: desktopicon

[Run]
Filename: "{app}\PrintPenguin.exe"; Description: "{cm:LaunchProgram,PrintPenguin}"; Flags: nowait postinstall skipifsilent
