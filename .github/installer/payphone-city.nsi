!include "MUI2.nsh"

Name "Payphone City"
OutFile "${OUT_FILE}"
InstallDir "$LOCALAPPDATA\Payphone City"
RequestExecutionLevel user

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"

Section "Payphone City"
  SetOutPath "$INSTDIR"
  File /r "${APP_OUT}\*.*"
  CreateDirectory "$SMPROGRAMS\Payphone City"
  CreateShortcut "$SMPROGRAMS\Payphone City\Payphone City.lnk" "$INSTDIR\payphone-city.exe"
  CreateShortcut "$SMPROGRAMS\Payphone City\Uninstall.lnk" "$INSTDIR\Uninstall.exe"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Payphone City" "DisplayName" "Payphone City"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Payphone City" "UninstallString" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Payphone City" "DisplayIcon" "$INSTDIR\payphone-city.exe"
SectionEnd

Section "Uninstall"
  Delete "$SMPROGRAMS\Payphone City\Payphone City.lnk"
  Delete "$SMPROGRAMS\Payphone City\Uninstall.lnk"
  RMDir "$SMPROGRAMS\Payphone City"
  RMDir /r "$INSTDIR"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\Payphone City"
SectionEnd
