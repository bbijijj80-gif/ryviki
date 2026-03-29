@echo off
chcp 65001 >nul
title Windows Admin Policy Builder

echo ========================================================
echo   Windows User Policy Tool - Build Script (EXE Creator)
echo ========================================================
echo.

REM Проверка наличия Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python не найден! Пожалуйста, установите Python 3.x
    echo Скачайте с: https://www.python.org/downloads/
    pause
    exit /b 1
)

echo [OK] Python найден.
echo.

REM Установка необходимых библиотек
echo [INFO] Установка библиотеки pyinstaller...
pip install pyinstaller --quiet
if %errorlevel% neq 0 (
    echo [WARN] Возможны проблемы с установкой pyinstaller, пробуем продолжить...
)

echo.
echo [INFO] Компиляция admin_tool.py в exe...
echo.

REM Создание EXE файла
REM --onefile: создать один исполняемый файл
REM --windowed: скрыть консольное окно (для GUI приложений)
REM --icon: (опционально) можно добавить иконку
REM --name: имя выходного файла
pyinstaller --onefile --windowed --name "WinPolicyManager" --clean admin_tool.py

if %errorlevel% equ 0 (
    echo.
    echo ========================================================
    echo   СБОРКА ЗАВЕРШЕНА УСПЕШНО!
    echo ========================================================
    echo.
    echo Ваш EXE файл находится в папке: .\dist\WinPolicyManager.exe
    echo.
    echo Инструкция:
    echo 1. Запустите WinPolicyManager.exe от имени Администратора
    echo 2. Настройте нужные ограничения в графическом интерфейсе
    echo 3. Нажмите "Применить" или "Создать .REG файл" для GPO
    echo.
    echo Файл исходного кода: admin_tool.py
    echo Файл сборки: build\WinPolicyManager\WinPolicyManager.exe.manifest (если нужен)
    echo.
    
    REM Очистка мусора (опционально, раскомментируйте если нужно)
    :: rmdir /s /q build
    :: del WinPolicyManager.spec
    
    dir dist\WinPolicyManager.exe
    echo.
    echo Готово! Нажмите любую клавишу для выхода...
    pause >nul
) else (
    echo.
    echo [ERROR] Произошла ошибка при компиляции.
    echo Проверьте логи выше или попробуйте запустить команду вручную:
    echo pyinstaller --onefile --windowed admin_tool.py
    echo.
    pause
)
