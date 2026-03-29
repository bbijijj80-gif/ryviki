@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

:: Windows User Policy Manager - Build Script
:: Скрипт для создания EXE файла из Python приложения

echo ============================================
echo Windows User Policy Manager - Build Script
echo ============================================
echo.

:: Проверка наличия Python
echo [1/5] Проверка установки Python...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ОШИБКА: Python не найден в системе!
    echo Пожалуйста, установите Python с https://www.python.org/downloads/
    echo Убедитесь, что добавили Python в PATH при установке
    pause
    exit /b 1
)

python --version
echo Python найден успешно!
echo.

:: Установка/обновление PyInstaller
echo [2/5] Установка PyInstaller...
echo Это может занять несколько минут...
python -m pip install --upgrade pip --quiet
if %errorlevel% neq 0 (
    echo ОШИБКА: Не удалось обновить pip!
    pause
    exit /b 1
)

python -m pip install pyinstaller --quiet
if %errorlevel% neq 0 (
    echo ОШИБКА: Не удалось установить PyInstaller!
    echo Попробуйте запустить скрипт от имени администратора
    pause
    exit /b 1
)

echo PyInstaller установлен успешно!
echo.

:: Проверка исходного файла
echo [3/5] Проверка исходного файла...
if not exist "policy_manager.py" (
    echo ОШИБКА: Файл policy_manager.py не найден!
    echo Убедитесь, что вы находитесь в правильной директории
    pause
    exit /b 1
)

echo Исходный файл найден!
echo.

:: Создание EXE файла
echo [4/5] Создание EXE файла...
echo Это может занять несколько минут...
echo.

:: Очистка предыдущих сборок
if exist "build" rmdir /s /q "build"
if exist "dist" rmdir /s /q "dist"
if exist "policy_manager.spec" del /q "policy_manager.spec"

:: Сборка EXE с опциями
python -m PyInstaller ^
    --onefile ^
    --windowed ^
    --name "PolicyManager" ^
    --icon=NONE ^
    --add-data "README.md;." ^
    --hidden-import=tkinter ^
    --hidden-import=tkinter.ttk ^
    --hidden-import=tkinter.messagebox ^
    --hidden-import=tkinter.scrolledtext ^
    policy_manager.py

if %errorlevel% neq 0 (
    echo.
    echo ОШИБКА: Не удалось создать EXE файл!
    echo Проверьте логи выше для получения дополнительной информации
    echo.
    echo Возможные решения:
    echo 1. Запустите этот скрипт от имени администратора
    echo 2. Убедитесь, что установлены все зависимости: pip install tkinter
    echo 3. Проверьте, что у вас достаточно места на диске
    pause
    exit /b 1
)

echo.
echo EXE файл создан успешно!
echo.

:: Копирование EXE в удобную папку
echo [5/5] Копирование готового файла...
if not exist "Release" mkdir "Release"
copy /y "dist\PolicyManager.exe" "Release\" >nul
copy /y "README.md" "Release\" >nul

echo.
echo ============================================
echo СБОРКА ЗАВЕРШЕНА УСПЕШНО!
echo ============================================
echo.
echo Готовый файл: Release\PolicyManager.exe
echo.
echo ВАЖНО:
echo - Запускайте программу от имени администратора
echo - Программа работает только на Windows
echo - Для работы требуются права локального администратора
echo.
echo Файлы в папке Release:
dir /b "Release"
echo.
echo ============================================
pause
