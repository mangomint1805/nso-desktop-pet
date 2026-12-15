; Bộ cài NSO Desktop Pet cho Windows (Inno Setup 6) — song ngữ Việt / Anh, tự chọn theo ngôn ngữ của Windows.
; Windows installer for NSO Desktop Pet (Inno Setup 6) — Vietnamese / English, picked from the Windows UI language.
;
; Biên dịch / build:  iscc /DAppVersion=1.2.3 /DSrcDir=..\build\app installer\nso-desktop-pet.iss
;   SrcDir = thư mục đã gộp hai bản PyInstaller (nso-desktop-pet.exe + _internal\, nso-desktop-pet-setup.exe + _setup\)
;
; Bộ cài CHỈ có code của bé. Không kèm hình hay âm thanh của game: bước cuối mở wizard để
; người dùng tự lấy từ bản game của chính họ.
; The installer ships code only: no sprites or sounds from the game. The last step opens the
; wizard so users import them from their own copy of the game.

#ifndef AppVersion
  #define AppVersion "0.0.0-dev"
#endif
#ifndef SrcDir
  #define SrcDir "..\build\app"
#endif
#define AppName "NSO Desktop Pet"
#define AppExe "nso-desktop-pet.exe"
#define WizExe "nso-desktop-pet-setup.exe"
#define AppUMID "MangoMint.NSODesktopPet"

[Setup]
AppId={{D6B7120A-68DF-494C-96F8-9FF02BAAD098}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=mangomint1805 (fan-made, unofficial)
AppPublisherURL=https://github.com/mangomint1805/nso-desktop-pet
AppSupportURL=https://github.com/mangomint1805/nso-desktop-pet/issues
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=auto
; cài cho riêng mình (không cần quyền admin), hoặc chọn cài cho mọi người
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
ShowLanguageDialog=auto
LanguageDetectionMethod=uilanguage
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=nso-desktop-pet-{#AppVersion}-setup
Compression=lzma2/max
SolidCompression=yes
UninstallDisplayName={#AppName}
UninstallDisplayIcon={app}\{#AppExe}
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "vietnamese"; MessagesFile: "Vietnamese.isl"

[CustomMessages]
english.TaskAutostart=Start the pet when I sign in to Windows
vietnamese.TaskAutostart=Cho bé tự chạy khi đăng nhập Windows
english.GroupExtra=Options:
vietnamese.GroupExtra=Tuỳ chọn:
english.IconWizard={#AppName} — import assets
vietnamese.IconWizard={#AppName} — lấy tài nguyên
english.RunWizard=Import the pet's sprites and sounds from my copy of the game
vietnamese.RunWizard=Lấy hình và âm thanh của bé từ bản game của tôi
english.RunPet=Start the pet now
vietnamese.RunPet=Gọi bé ra chơi ngay
english.AskDeleteData=Also delete the pet's data (imported sprites, settings, reminders, chat history)?%n%nChoose "No" to keep them for a later reinstall.
vietnamese.AskDeleteData=Xoá luôn dữ liệu của bé (hình đã lấy, cài đặt, nhắc việc, lịch sử trò chuyện)?%n%nChọn "No" để giữ lại, lần sau cài lại vẫn còn.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "{cm:TaskAutostart}"; GroupDescription: "{cm:GroupExtra}"

[Files]
Source: "{#SrcDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\config.example.json"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; AppUserModelID: để thông báo (toast) của bé hiện tên "NSO Desktop Pet"
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "{#AppUMID}"
Name: "{group}\{cm:IconWizard}"; Filename: "{app}\{#WizExe}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: autostart

[Run]
; Bước cuối: chưa có hình của bé → mở wizard lấy tài nguyên; có rồi → gọi bé ra luôn
Filename: "{app}\{#WizExe}"; Description: "{cm:RunWizard}"; Flags: postinstall nowait skipifsilent runasoriginaluser; Check: not HasAssets
Filename: "{app}\{#AppExe}"; Description: "{cm:RunPet}"; Flags: postinstall nowait skipifsilent runasoriginaluser; Check: HasAssets

[UninstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
Type: filesandordirs; Name: "{app}\_setup"

[Code]
function HasAssets: Boolean;
begin
  { mặc định của wizard: %LOCALAPPDATA%\nso-desktop-pet\assets (đổi chỗ khác thì config.json ghi asset_dir) }
  Result := FileExists(ExpandConstant('{localappdata}\nso-desktop-pet\assets\pet\idle_000.png'))
         or FileExists(ExpandConstant('{userappdata}\nso-desktop-pet\config.json'));
end;

procedure StopPet;
var
  Code: Integer;
begin
  { tắt bé và wizard đang chạy để chép đè / gỡ được }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM {#AppExe}', '', SW_HIDE, ewWaitUntilTerminated, Code);
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM {#WizExe}', '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopPet;
  Result := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
    StopPet;
  if CurUninstallStep = usPostUninstall then
  begin
    if (not UninstallSilent) and
       (MsgBox(ExpandConstant('{cm:AskDeleteData}'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES) then
    begin
      DelTree(ExpandConstant('{localappdata}\nso-desktop-pet'), True, True, True);
      DelTree(ExpandConstant('{userappdata}\nso-desktop-pet'), True, True, True);
    end;
  end;
end;
