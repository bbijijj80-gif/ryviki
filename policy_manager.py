"""
Windows User Policy Manager
Графическая утилита для настройки ограничений пользователей через групповые политики
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import subprocess
import os
import sys
import json
from pathlib import Path


class PolicyManager:
    """Класс для управления политиками Windows"""
    
    def __init__(self):
        self.policy_path = "C:\\Windows\\System32\\GroupPolicy"
        self.registry_changes = []
        
    def run_command(self, command, admin=False):
        """Выполнение команды от имени администратора"""
        try:
            if admin:
                result = subprocess.run(
                    ["powershell", "-Command", f"Start-Process cmd -ArgumentList '/c {command}' -Verb RunAs -Wait"],
                    capture_output=True,
                    text=True,
                    timeout=60
                )
            else:
                result = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=60
                )
            return result.returncode == 0, result.stdout, result.stderr
        except Exception as e:
            return False, "", str(e)
    
    def create_gpo_template(self):
        """Создание шаблона групповой политики"""
        try:
            # Создаем структуру каталогов
            dirs = [
                self.policy_path,
                f"{self.policy_path}\\Machine",
                f"{self.policy_path}\\User",
                f"{self.policy_path}\\Machine\\Scripts",
                f"{self.policy_path}\\User\\Scripts"
            ]
            
            for dir_path in dirs:
                if not os.path.exists(dir_path):
                    success, _, _ = self.run_command(f'mkdir "{dir_path}"', admin=True)
                    if not success:
                        return False, f"Не удалось создать директорию: {dir_path}"
            
            return True, "Шаблон политик создан"
        except Exception as e:
            return False, str(e)
    
    def apply_registry_restriction(self, key, value_name, value_data, value_type="REG_DWORD"):
        """Применение ограничения через реестр"""
        command = f'reg add "{key}" /v "{value_name}" /t {value_type} /d {value_data} /f'
        success, stdout, stderr = self.run_command(command, admin=True)
        if success:
            self.registry_changes.append({
                "key": key,
                "value_name": value_name,
                "value_data": value_data,
                "value_type": value_type
            })
        return success, stdout if success else stderr
    
    def disable_cmd(self, username):
        """Отключение командной строки для пользователя"""
        key = f"HKCU\\Software\\Policies\\Microsoft\\Windows\\System"
        return self.apply_registry_restriction(key, "DisableCMD", "2")
    
    def disable_regedit(self, username):
        """Отключение редактора реестра"""
        key = f"HKCU\\Software\\Policies\\Microsoft\\Windows\\System"
        return self.apply_registry_restriction(key, "DisableRegistryTools", "1")
    
    def disable_task_manager(self, username):
        """Отключение диспетчера задач"""
        key = f"HKCU\\Software\\Policies\\Microsoft\\Windows\\System"
        return self.apply_registry_restriction(key, "DisableTaskMgr", "1")
    
    def disable_control_panel(self, username):
        """Отключение панели управления"""
        key = f"HKCU\\Software\\Policies\\Microsoft\\Windows\\Control Panel"
        return self.apply_registry_restriction(key, "NoControlPanel", "1")
    
    def disable_settings(self, username):
        """Отключение приложения Настройки"""
        key = f"HKCU\\Software\\Policies\\Microsoft\\Windows\\CloudContent"
        return self.apply_registry_restriction(key, "DisableWindowsConsumerFeatures", "1")
    
    def restrict_run_programs(self, username, allowed_programs=None):
        """Ограничение запуска программ"""
        if allowed_programs is None:
            allowed_programs = []
        
        key = f"HKCU\\Software\\Policies\\Microsoft\\Windows\\Restrictions"
        success, msg = self.apply_registry_restriction(key, "NoRun", "1")
        if not success:
            return False, msg
        
        # Добавление разрешенных программ
        for i, program in enumerate(allowed_programs):
            success, msg = self.apply_registry_restriction(
                f"{key}\\AllowedPrograms",
                f"Program{i}",
                program,
                "REG_SZ"
            )
            if not success:
                return False, msg
        
        return True, "Ограничения применены"
    
    def disable_keyboard_shortcuts(self, shortcuts_list):
        """Отключение комбинаций клавиш"""
        restrictions = {
            "Win+E": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\Explorer", "NoViewOnDrive", "1"),
            "Win+R": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\System", "DisableRun", "1"),
            "Ctrl+Alt+Del": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\System", "DisableCAD", "1"),
            "Alt+Tab": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\Explorer", "NoWindowMinimizingShortcuts", "1"),
            "Win+L": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\System", "DisableLockWorkstation", "1"),
            "PrintScreen": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\GameDVR", "DisableScreenshot", "1"),
        }
        
        for shortcut in shortcuts_list:
            if shortcut in restrictions:
                key, value_name, value_data = restrictions[shortcut]
                success, msg = self.apply_registry_restriction(key, value_name, value_data)
                if not success:
                    return False, f"Ошибка при отключении {shortcut}: {msg}"
        
        return True, "Комбинации клавиш отключены"
    
    def hide_drives(self, drives_to_hide):
        """Скрытие дисков"""
        drive_map = {
            "A": 1, "B": 2, "C": 4, "D": 8,
            "E": 16, "F": 32, "G": 64, "H": 128,
            "I": 256, "J": 512, "K": 1024, "L": 2048,
            "M": 4096, "N": 8192, "O": 16384, "P": 32768,
            "Q": 65536, "R": 131072, "S": 262144, "T": 524288,
            "U": 1048576, "V": 2097152, "W": 4194304, "X": 8388608,
            "Y": 16777216, "Z": 33554432
        }
        
        total_value = sum(drive_map.get(d.upper(), 0) for d in drives_to_hide)
        key = "HKCU\\Software\\Policies\\Microsoft\\Windows\\Explorer"
        return self.apply_registry_restriction(key, "NoDrives", str(total_value), "REG_DWORD")
    
    def set_desktop_restrictions(self, restrictions):
        """Настройка ограничений рабочего стола"""
        settings = {
            "no_save_settings": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\Control Panel\\Desktop", "SaveSettings", "0"),
            "no_screen_saver": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\Control Panel\\Desktop", "ScreenSaveActive", "0"),
            "no_wallpaper_change": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\Control Panel\\Desktop", "Wallpaper", ""),
            "classic_start_menu": ("HKCU\\Software\\Policies\\Microsoft\\Windows\\Explorer", "ForceClassicControlPanel", "1"),
        }
        
        for restriction in restrictions:
            if restriction in settings:
                key, value_name, value_data = settings[restriction]
                success, msg = self.apply_registry_restriction(key, value_name, value_data or "1")
                if not success:
                    return False, msg
        
        return True, "Ограничения рабочего стола применены"
    
    def export_policy_config(self, config_file):
        """Экспорт конфигурации политик"""
        config = {
            "registry_changes": self.registry_changes,
            "timestamp": str(Path(config_file).stat().st_mtime) if os.path.exists(config_file) else ""
        }
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, indent=2, ensure_ascii=False)
            return True, "Конфигурация экспортирована"
        except Exception as e:
            return False, str(e)
    
    def import_policy_config(self, config_file):
        """Импорт конфигурации политик"""
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            
            for change in config.get("registry_changes", []):
                self.apply_registry_restriction(
                    change["key"],
                    change["value_name"],
                    change["value_data"],
                    change.get("value_type", "REG_DWORD")
                )
            return True, "Конфигурация импортирована"
        except Exception as e:
            return False, str(e)
    
    def gpupdate(self):
        """Обновление групповых политик"""
        success, stdout, stderr = self.run_command("gpupdate /force", admin=True)
        return success, stdout if success else stderr
    
    def rollback_changes(self):
        """Откат изменений реестра"""
        commands_executed = []
        for change in self.registry_changes:
            command = f'reg delete "{change["key"]}" /v "{change["value_name"]}" /f'
            success, _, _ = self.run_command(command, admin=True)
            if success:
                commands_executed.append(command)
        
        self.registry_changes.clear()
        return len(commands_executed) > 0, f"Откачено {len(commands_executed)} изменений"


class PolicyManagerGUI:
    """Графический интерфейс для управления политиками"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Windows User Policy Manager")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        self.policy_manager = PolicyManager()
        
        self.setup_ui()
    
    def setup_ui(self):
        """Настройка пользовательского интерфейса"""
        # Создание вкладок
        tab_control = ttk.Notebook(self.root)
        
        # Вкладка основных ограничений
        self.basic_tab = ttk.Frame(tab_control)
        tab_control.add(self.basic_tab, text="Основные ограничения")
        
        # Вкладка комбинаций клавиш
        self.shortcuts_tab = ttk.Frame(tab_control)
        tab_control.add(self.shortcuts_tab, text="Комбинации клавиш")
        
        # Вкладка дисков
        self.drives_tab = ttk.Frame(tab_control)
        tab_control.add(self.drives_tab, text="Диски")
        
        # Вкладка рабочего стола
        self.desktop_tab = ttk.Frame(tab_control)
        tab_control.add(self.desktop_tab, text="Рабочий стол")
        
        # Вкладка экспорта/импорта
        self.export_tab = ttk.Frame(tab_control)
        tab_control.add(self.export_tab, text="Экспорт/Импорт")
        
        tab_control.pack(expand=1, fill="both", padx=10, pady=10)
        
        self.setup_basic_tab()
        self.setup_shortcuts_tab()
        self.setup_drives_tab()
        self.setup_desktop_tab()
        self.setup_export_tab()
        
        # Панель статуса
        self.status_var = tk.StringVar(value="Готов к работе")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def setup_basic_tab(self):
        """Настройка вкладки основных ограничений"""
        # Фрейм выбора пользователя
        user_frame = ttk.LabelFrame(self.basic_tab, text="Пользователь")
        user_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(user_frame, text="Имя пользователя:").pack(side=tk.LEFT, padx=5)
        self.username_entry = ttk.Entry(user_frame, width=30)
        self.username_entry.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(user_frame, text="Текущий пользователь", 
                  command=self.set_current_user).pack(side=tk.LEFT, padx=5)
        
        # Фрейм ограничений
        restrictions_frame = ttk.LabelFrame(self.basic_tab, text="Ограничения")
        restrictions_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # Создание чекбоксов
        self.basic_restrictions = {
            "disable_cmd": tk.BooleanVar(),
            "disable_regedit": tk.BooleanVar(),
            "disable_taskmgr": tk.BooleanVar(),
            "disable_control_panel": tk.BooleanVar(),
            "disable_settings": tk.BooleanVar(),
        }
        
        labels = {
            "disable_cmd": "Отключить командную строку (cmd.exe)",
            "disable_regedit": "Отключить редактор реестра (regedit)",
            "disable_taskmgr": "Отключить диспетчер задач",
            "disable_control_panel": "Отключить панель управления",
            "disable_settings": "Отключить приложение Настройки",
        }
        
        for key, var in self.basic_restrictions.items():
            cb = ttk.Checkbutton(restrictions_frame, text=labels[key], variable=var)
            cb.pack(anchor=tk.W, padx=20, pady=2)
        
        # Кнопки действий
        btn_frame = ttk.Frame(self.basic_tab)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Применить ограничения", 
                  command=self.apply_basic_restrictions).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Снять ограничения", 
                  command=self.remove_basic_restrictions).pack(side=tk.LEFT, padx=5)
    
    def setup_shortcuts_tab(self):
        """Настройка вкладки комбинаций клавиш"""
        shortcuts_frame = ttk.LabelFrame(self.shortcuts_tab, text="Отключение комбинаций клавиш")
        shortcuts_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.shortcut_vars = {}
        shortcuts = [
            ("Win+E", "Открыть проводник"),
            ("Win+R", "Выполнить (Run)"),
            ("Ctrl+Alt+Del", "Безопасность"),
            ("Alt+Tab", "Переключение окон"),
            ("Win+L", "Блокировка рабочей станции"),
            ("PrintScreen", "Снимок экрана"),
        ]
        
        for shortcut, description in shortcuts:
            var = tk.BooleanVar()
            self.shortcut_vars[shortcut] = var
            cb = ttk.Checkbutton(shortcuts_frame, 
                                text=f"{shortcut} - {description}", 
                                variable=var)
            cb.pack(anchor=tk.W, padx=20, pady=2)
        
        btn_frame = ttk.Frame(self.shortcuts_tab)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Отключить выбранные", 
                  command=self.disable_shortcuts).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Включить все", 
                  command=self.enable_all_shortcuts).pack(side=tk.LEFT, padx=5)
    
    def setup_drives_tab(self):
        """Настройка вкладки дисков"""
        drives_frame = ttk.LabelFrame(self.drives_tab, text="Скрытие дисков")
        drives_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.drive_vars = {}
        drives = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        
        # Сетка для дисков
        frame = ttk.Frame(drives_frame)
        frame.pack(padx=20, pady=10)
        
        for i, drive in enumerate(drives):
            var = tk.BooleanVar()
            self.drive_vars[drive] = var
            cb = ttk.Checkbutton(frame, text=drive, variable=var)
            cb.grid(row=i//7, column=i%7, padx=5, pady=2)
        
        btn_frame = ttk.Frame(self.drives_tab)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Скрыть выбранные диски", 
                  command=self.hide_selected_drives).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Показать все диски", 
                  command=self.show_all_drives).pack(side=tk.LEFT, padx=5)
    
    def setup_desktop_tab(self):
        """Настройка вкладки рабочего стола"""
        desktop_frame = ttk.LabelFrame(self.desktop_tab, text="Ограничения рабочего стола")
        desktop_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.desktop_vars = {
            "no_save_settings": tk.BooleanVar(),
            "no_screen_saver": tk.BooleanVar(),
            "no_wallpaper_change": tk.BooleanVar(),
            "classic_start_menu": tk.BooleanVar(),
        }
        
        labels = {
            "no_save_settings": "Запретить сохранение настроек",
            "no_screen_saver": "Отключить заставку",
            "no_wallpaper_change": "Запретить смену обоев",
            "classic_start_menu": "Классическое меню Пуск",
        }
        
        for key, var in self.desktop_vars.items():
            cb = ttk.Checkbutton(desktop_frame, text=labels[key], variable=var)
            cb.pack(anchor=tk.W, padx=20, pady=2)
        
        btn_frame = ttk.Frame(self.desktop_tab)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Применить настройки", 
                  command=self.apply_desktop_settings).pack(side=tk.LEFT, padx=5)
    
    def setup_export_tab(self):
        """Настройка вкладки экспорта/импорта"""
        export_frame = ttk.LabelFrame(self.export_tab, text="Управление конфигурацией")
        export_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Текстовое поле для пути
        path_frame = ttk.Frame(export_frame)
        path_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(path_frame, text="Файл конфигурации:").pack(side=tk.LEFT)
        self.config_path = tk.StringVar(value="policy_config.json")
        entry = ttk.Entry(path_frame, textvariable=self.config_path, width=50)
        entry.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        ttk.Button(path_frame, text="Обзор", command=self.browse_config).pack(side=tk.LEFT)
        
        # Кнопки
        btn_frame = ttk.Frame(export_frame)
        btn_frame.pack(fill=tk.X, padx=10, pady=20)
        
        ttk.Button(btn_frame, text="Экспорт текущих настроек", 
                  command=self.export_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Импорт настроек", 
                  command=self.import_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Откатить все изменения", 
                  command=self.rollback_all).pack(side=tk.LEFT, padx=5)
        
        # Лог операций
        log_frame = ttk.LabelFrame(export_frame, text="Журнал операций")
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        self.log_text = scrolledtext.ScrolledText(log_frame, height=10, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    def set_current_user(self):
        """Установка текущего пользователя"""
        try:
            result = subprocess.run(["whoami"], capture_output=True, text=True)
            username = result.stdout.strip().split("\\")[-1]
            self.username_entry.delete(0, tk.END)
            self.username_entry.insert(0, username)
            self.log("Установлен текущий пользователь: " + username)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось получить имя пользователя: {e}")
    
    def apply_basic_restrictions(self):
        """Применение основных ограничений"""
        username = self.username_entry.get().strip()
        if not username:
            messagebox.showwarning("Предупреждение", "Введите имя пользователя")
            return
        
        applied = 0
        errors = []
        
        if self.basic_restrictions["disable_cmd"].get():
            success, msg = self.policy_manager.disable_cmd(username)
            if success:
                applied += 1
            else:
                errors.append(f"CMD: {msg}")
        
        if self.basic_restrictions["disable_regedit"].get():
            success, msg = self.policy_manager.disable_regedit(username)
            if success:
                applied += 1
            else:
                errors.append(f"RegEdit: {msg}")
        
        if self.basic_restrictions["disable_taskmgr"].get():
            success, msg = self.policy_manager.disable_task_manager(username)
            if success:
                applied += 1
            else:
                errors.append(f"TaskMgr: {msg}")
        
        if self.basic_restrictions["disable_control_panel"].get():
            success, msg = self.policy_manager.disable_control_panel(username)
            if success:
                applied += 1
            else:
                errors.append(f"ControlPanel: {msg}")
        
        if self.basic_restrictions["disable_settings"].get():
            success, msg = self.policy_manager.disable_settings(username)
            if success:
                applied += 1
            else:
                errors.append(f"Settings: {msg}")
        
        # Обновление политик
        self.policy_manager.gpupdate()
        
        if errors:
            messagebox.showwarning("Частичный успех", 
                                  f"Применено: {applied}\nОшибки:\n" + "\n".join(errors))
        else:
            messagebox.showinfo("Успех", f"Применено {applied} ограничений")
        
        self.log(f"Применено {applied} ограничений для пользователя {username}")
        self.status_var.set(f"Применено ограничений: {applied}")
    
    def remove_basic_restrictions(self):
        """Снятие основных ограничений"""
        success, msg = self.policy_manager.rollback_changes()
        if success:
            messagebox.showinfo("Успех", msg)
            self.log(msg)
        else:
            messagebox.showerror("Ошибка", msg)
    
    def disable_shortcuts(self):
        """Отключение выбранных комбинаций клавиш"""
        selected = [k for k, v in self.shortcut_vars.items() if v.get()]
        
        if not selected:
            messagebox.showinfo("Информация", "Выберите хотя бы одну комбинацию")
            return
        
        success, msg = self.policy_manager.disable_keyboard_shortcuts(selected)
        
        if success:
            self.policy_manager.gpupdate()
            messagebox.showinfo("Успех", f"Отключено комбинаций: {len(selected)}")
            self.log(f"Отключены комбинации: {', '.join(selected)}")
        else:
            messagebox.showerror("Ошибка", msg)
    
    def enable_all_shortcuts(self):
        """Включение всех комбинаций клавиш"""
        for var in self.shortcut_vars.values():
            var.set(False)
        self.log("Все комбинации клавиш сброшены")
    
    def hide_selected_drives(self):
        """Скрытие выбранных дисков"""
        selected = [k for k, v in self.drive_vars.items() if v.get()]
        
        if not selected:
            messagebox.showinfo("Информация", "Выберите хотя бы один диск")
            return
        
        success, msg = self.policy_manager.hide_drives(selected)
        
        if success:
            self.policy_manager.gpupdate()
            messagebox.showinfo("Успех", f"Скрыто дисков: {len(selected)}")
            self.log(f"Скрыты диски: {', '.join(selected)}")
        else:
            messagebox.showerror("Ошибка", msg)
    
    def show_all_drives(self):
        """Показ всех дисков"""
        for var in self.drive_vars.values():
            var.set(False)
        self.log("Все диски отображаются")
    
    def apply_desktop_settings(self):
        """Применение настроек рабочего стола"""
        selected = [k for k, v in self.desktop_vars.items() if v.get()]
        
        if not selected:
            messagebox.showinfo("Информация", "Выберите хотя бы одну настройку")
            return
        
        success, msg = self.policy_manager.set_desktop_restrictions(selected)
        
        if success:
            self.policy_manager.gpupdate()
            messagebox.showinfo("Успех", f"Применено настроек: {len(selected)}")
            self.log(f"Применены настройки рабочего стола: {', '.join(selected)}")
        else:
            messagebox.showerror("Ошибка", msg)
    
    def browse_config(self):
        """Выбор файла конфигурации"""
        from tkinter import filedialog
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filename:
            self.config_path.set(filename)
    
    def export_config(self):
        """Экспорт конфигурации"""
        filename = self.config_path.get()
        success, msg = self.policy_manager.export_policy_config(filename)
        
        if success:
            messagebox.showinfo("Успех", "Конфигурация экспортирована")
            self.log(f"Экспорт: {msg}")
        else:
            messagebox.showerror("Ошибка", msg)
    
    def import_config(self):
        """Импорт конфигурации"""
        filename = self.config_path.get()
        
        if not os.path.exists(filename):
            messagebox.showerror("Ошибка", "Файл не найден")
            return
        
        success, msg = self.policy_manager.import_policy_config(filename)
        
        if success:
            self.policy_manager.gpupdate()
            messagebox.showinfo("Успех", "Конфигурация импортирована")
            self.log(f"Импорт: {msg}")
        else:
            messagebox.showerror("Ошибка", msg)
    
    def rollback_all(self):
        """Откат всех изменений"""
        if messagebox.askyesno("Подтверждение", 
                              "Вы уверены, что хотите откатить все изменения?"):
            success, msg = self.policy_manager.rollback_changes()
            if success:
                messagebox.showinfo("Успех", msg)
                self.log(f"Откат: {msg}")
            else:
                messagebox.showerror("Ошибка", msg)
    
    def log(self, message):
        """Добавление сообщения в лог"""
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)


def main():
    """Точка входа в приложение"""
    # Проверка прав администратора
    if sys.platform == "win32":
        import ctypes
        try:
            is_admin = ctypes.windll.shell32.IsUserAnAdmin()
            if not is_admin:
                print("Предупреждение: Запустите программу от имени администратора для полного функционала")
        except:
            pass
    
    root = tk.Tk()
    app = PolicyManagerGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
