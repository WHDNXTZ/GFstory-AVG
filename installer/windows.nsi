Unicode true
RequestExecutionLevel user
ManifestDPIAware true
!include "MUI2.nsh"
!include "FileFunc.nsh"
!include "LogicLib.nsh"
!include "x64.nsh"
!define REGKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\GFStoryArchive"
Name "前线回响 · GFStory"
OutFile "${OUTPUT}"
InstallDir "$LOCALAPPDATA\Programs\GFStoryArchive"
InstallDirRegKey HKCU "${REGKEY}" "InstallLocation"
BrandingText "GFStory · Frontline Echoes"
SetCompressor /FINAL zlib
ShowInstDetails nevershow
ShowUninstDetails nevershow
VIProductVersion "${VERSION}.0"
VIAddVersionKey /LANG=2052 "ProductName" "前线回响 · GFStory"
VIAddVersionKey /LANG=2052 "ProductVersion" "${VERSION}"
VIAddVersionKey /LANG=2052 "FileDescription" "前线回响 Windows 离线安装程序"
VIAddVersionKey /LANG=2052 "FileVersion" "${VERSION}"
VIAddVersionKey /LANG=2052 "LegalCopyright" "游戏原作与美术 © Sunborn / MICA Team"
!define MUI_ICON "${PROJECT}\game\icon.ico"
!define MUI_UNICON "${PROJECT}\game\icon.ico"
!define MUI_WELCOMEFINISHPAGE_BITMAP "${PROJECT}\.build\wizard.bmp"
!define MUI_WELCOMEPAGE_TITLE "安装《前线回响》"
!define MUI_WELCOMEPAGE_TEXT "在这台电脑上阅读《少女前线》的剧情。$\r$\n$\r$\n此安装包包含游戏运行环境、中文剧情、原画、配乐与人形档案。安装和游玩均可离线完成。"
!define MUI_FINISHPAGE_RUN "$INSTDIR\GFStory.exe"
!define MUI_FINISHPAGE_RUN_TEXT "开始阅读"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "SimpChinese"
Var Portable
Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_ICONSTOP "请在 64 位 Windows 上安装《前线回响》。"
    Abort
  ${EndIf}
  ${GetParameters} $0
  ClearErrors
  ${GetOptions} $0 "/PORTABLE" $1
  ${IfNot} ${Errors}
    StrCpy $Portable "yes"
  ${EndIf}
FunctionEnd
Section "前线回响"
  SetShellVarContext current
  !include "${PROJECT}\.build\payload.nsh"
  Delete "$INSTDIR\resources\app\game\data\stories\4b59d2cee80b03ffa380.json"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  ${If} $Portable != "yes"
    CreateDirectory "$SMPROGRAMS\前线回响"
    CreateShortcut "$SMPROGRAMS\前线回响\前线回响.lnk" "$INSTDIR\GFStory.exe" "" "$INSTDIR\resources\app\game\icon.ico"
    CreateShortcut "$DESKTOP\前线回响.lnk" "$INSTDIR\GFStory.exe" "" "$INSTDIR\resources\app\game\icon.ico"
    WriteRegStr HKCU "${REGKEY}" "DisplayName" "前线回响 · GFStory"
    WriteRegStr HKCU "${REGKEY}" "DisplayVersion" "${VERSION}"
    WriteRegStr HKCU "${REGKEY}" "InstallLocation" "$INSTDIR"
    WriteRegStr HKCU "${REGKEY}" "DisplayIcon" "$INSTDIR\resources\app\game\icon.ico"
    WriteRegStr HKCU "${REGKEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
    WriteRegDWORD HKCU "${REGKEY}" "EstimatedSize" ${INSTALL_KB}
    WriteRegDWORD HKCU "${REGKEY}" "NoModify" 1
    WriteRegDWORD HKCU "${REGKEY}" "NoRepair" 1
  ${EndIf}
SectionEnd
Section "Uninstall"
  SetShellVarContext current
  ReadRegStr $0 HKCU "${REGKEY}" "InstallLocation"
  ${If} $0 == $INSTDIR
    Delete "$DESKTOP\前线回响.lnk"
    Delete "$SMPROGRAMS\前线回响\前线回响.lnk"
    RMDir "$SMPROGRAMS\前线回响"
    DeleteRegKey HKCU "${REGKEY}"
  ${EndIf}
  !include "${PROJECT}\.build\remove-payload.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
SectionEnd
