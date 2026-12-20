@echo off
rem Builds SatucordSetup.exe with the C# compiler that ships with Windows (.NET Framework 4).
rem Usage: build.cmd <sha256 of satucord-host-1.0.9002-win.tar.gz>
setlocal
cd /d "%~dp0"
if "%~1"=="" (echo usage: build.cmd ^<package sha256^> & exit /b 1)
powershell -NoProfile -Command "(Get-Content -Raw SatucordSetup.cs).Replace('@SHA256@','%~1') | Set-Content -Encoding UTF8 obj_setup.cs"
"%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /optimize+ /out:SatucordSetup.exe /win32icon:..\satucord.ico /win32manifest:app.manifest /r:System.Web.Extensions.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll obj_setup.cs
set ERR=%ERRORLEVEL%
del obj_setup.cs
exit /b %ERR%
