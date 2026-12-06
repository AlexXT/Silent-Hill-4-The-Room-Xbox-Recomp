@echo off
setlocal
REM Build the standalone PC settings editor with the .NET Framework compiler
REM already present on Windows. No Visual Studio or Python needed to build or run.
set CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe
if not exist "%CSC%" set CSC=%WINDIR%\Microsoft.NET\Framework\v4.0.30319\csc.exe
"%CSC%" /nologo /target:winexe /out:"%~dp0config.exe" /r:System.Windows.Forms.dll /r:System.Drawing.dll "%~dp0config.cs"
if errorlevel 1 (
  echo BUILD FAILED
  exit /b 1
)
echo Built %~dp0config.exe
