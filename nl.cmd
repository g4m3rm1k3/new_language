@echo off
setlocal
if not defined NameLangPython set "NameLangPython=python"
"%NameLangPython%" -B "%~dp0nl.py" %*
exit /b %errorlevel%
