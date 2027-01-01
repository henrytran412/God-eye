@echo off
title Unlabelled cars
cd /d "%~dp0"
where python >nul 2>nul && (python server.py) || (py server.py)
if errorlevel 1 pause
