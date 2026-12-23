#ifndef AppVersion
  #error AppVersion is required
#endif
[Setup]
AppId={{CC634904-CC83-4EAB-9C08-5FB1EFE2CEA5}
AppName=PrinterPenguin
AppVersion={#AppVersion}
AppPublisher=René Timmermans
AppPublisherURL=https://github.com/rene-timmermans/PrinterPenguin
AppSupportURL=https://github.com/rene-timmermans/PrinterPenguin/issues
AppUpdatesURL=https://github.com/rene-timmermans/PrinterPenguin/releases/latest
VersionInfoVersion={#AppVersion}
DefaultDirName={autopf}\PrinterPenguin
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\..\LICENSE
SetupIconFile=..\..\build\printerpenguin.ico
UninstallDisplayIcon={app}\PrinterPenguin.exe
OutputDir=..\..\dist
OutputBaseFilename=printerpenguin-{#AppVersion}-windows-x64-setup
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

[Files]
Source: "..\..\dist\PrinterPenguin\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\PrinterPenguin"; Filename: "{app}\PrinterPenguin.exe"; AppUserModelID: "com.infodatek.printerpenguin"
Name: "{autodesktop}\PrinterPenguin"; Filename: "{app}\PrinterPenguin.exe"; AppUserModelID: "com.infodatek.printerpenguin"; Tasks: desktopicon

[Run]
Filename: "{app}\PrinterPenguin.exe"; Description: "{cm:LaunchProgram,PrinterPenguin}"; Flags: nowait postinstall skipifsilent
