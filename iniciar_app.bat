@echo off
title Generador de Datos de Laboratorio - EPN / DETRI
cd /d "%~dp0"
echo Verificando librerias del entorno...
py verificar_entorno.py
if errorlevel 1 (
    echo.
    echo Hubo un problema instalando las dependencias. Revise su conexion o instalacion de Python.
    pause
    exit /b 1
)
echo.
echo Iniciando aplicacion institucional EPN...
py -m streamlit run app.py
pause