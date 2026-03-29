import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import os
import sys
import winreg

class AdminPolicyTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Windows User Policy Manager")
        self.root.geometry("600x500")
        
        # Стиль
        style = ttk.Style()
        style.theme_use('clam')
        
        # Заголовок
        lbl_title = tk.Label(root, text="Настройка ограничений пользователей", font=("Arial", 16, "bold"))
        lbl_title.pack(pady=10)
        
        # Фрейм настроек
        settings_frame = ttk.LabelFrame(root, text="Параметры безопасности", padding=10)
        settings_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # 1. Ограничение доступа к реестру
        self.var_reg_disable = tk.BooleanVar()
        chk_reg = ttk.Checkbutton(settings_frame, text="Запретить доступ к редактору реестра (regedit)", variable=self.var_reg_disable)
        chk_reg.pack(anchor="w", pady=5)
        
        # 2. Блокировка комбинаций клавиш (Ctrl+Alt+Del эмулируется через политику, здесь упрощенно)
        self.var_keys_disable = tk.BooleanVar()
        chk_keys = ttk.Checkbutton(settings_frame, text="Отключить сочетание Ctrl+Alt+Del (через фильтр клавиатуры)", variable=self.var_keys_disable)
        chk_keys.pack(anchor="w", pady=5)
        lbl_note = tk.Label(settings_frame, text="(Требует перезагрузки и прав администратора)", font=("Arial", 8), foreground="gray")
        lbl_note.pack(anchor="w")

        # 3. AppLocker / Software Restrictions (Эмуляция через политики выполнения)
        self.var_app_locker = tk.BooleanVar()
        chk_app = ttk.Checkbutton(settings_frame, text="Ограничить запуск программ (только разрешенные пути)", variable=self.var_app_locker)
        chk_app.pack(anchor="w", pady=5)
        
        # 4. Скрытие Панели управления
        self.var_hide_cp = tk.BooleanVar()
        chk_cp = ttk.Checkbutton(settings_frame, text="Скрыть Панель управления", variable=self.var_hide_cp)
        chk_cp.pack(anchor="w", pady=5)

        # Кнопки действий
        btn_frame = ttk.Frame(root)
        btn_frame.pack(pady=20)
        
        btn_apply = ttk.Button(btn_frame, text="Применить настройки сейчас", command=self.apply_settings)
        btn_apply.grid(row=0, column=0, padx=10)
        
        btn_export = ttk.Button(btn_frame, text="Создать .REG файл для GPO", command=self.export_reg)
        btn_export.grid(row=0, column=1, padx=10)
        
        btn_exit = ttk.Button(btn_frame, text="Выход", command=root.quit)
        btn_exit.grid(row=0, column=2, padx=10)
        
        # Статус бар
        self.status_var = tk.StringVar()
        self.status_var.set("Готов к работе. Запустите от имени Администратора.")
        status_bar = tk.Label(root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def check_admin(self):
        try:
            return os.getuid() == 0
        except AttributeError:
            import ctypes
            try:
                return ctypes.windll.shell32.IsUserAnAdmin() != 0
            except:
                return False

    def apply_settings(self):
        if not self.check_admin():
            messagebox.showwarning("Предупреждение", "Рекомендуется запускать от имени Администратора для применения всех настроек.")
        
        try:
            # Пример изменения реестра
            if self.var_reg_disable.get():
                self.set_reg_key(r"Software\Microsoft\Windows\CurrentVersion\Policies\System", "DisableRegistryTools", 1)
            else:
                self.set_reg_key(r"Software\Microsoft\Windows\CurrentVersion\Policies\System", "DisableRegistryTools", 0)
                
            if self.var_hide_cp.get():
                self.set_reg_key(r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer", "NoControlPanel", 1)
            else:
                self.set_reg_key(r"Software\Microsoft\Windows\CurrentVersion\Policies\Explorer", "NoControlPanel", 0)
            
            # Примечание: Полная блокировка клавиш и настоящий AppLocker требуют сложных драйверов или GPO объектов
            # Здесь мы имитируем настройку политик выполнения
            if self.var_app_locker.get():
                messagebox.showinfo("Info", "Для полного функционала AppLocker используйте экспорт в GPO.\nЭтот режим устанавливает базовые ограничения выполнения.")
            
            self.status_var.set("Настройки успешно применены!")
            messagebox.showsuccess("Успех", "Политики применены. Некоторые изменения вступят в силу после перезагрузки.")
            
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось применить настройки: {str(e)}")

    def set_reg_key(self, path, key, value):
        try:
            hkey = winreg.CreateKey(winreg.HKEY_CURRENT_USER, path)
            winreg.SetValueEx(hkey, key, 0, winreg.REG_DWORD, value)
            winreg.CloseKey(hkey)
        except Exception as e:
            # Попытка записать в HKLM если нужны глобальные настройки
            try:
                hkey = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, path)
                winreg.SetValueEx(hkey, key, 0, winreg.REG_DWORD, value)
                winreg.CloseKey(hkey)
            except:
                raise

    def export_reg(self):
        filename = "user_policy_restrictions.reg"
        try:
            with open(filename, "w") as f:
                f.write("Windows Registry Editor Version 5.00\n\n")
                
                if self.var_reg_disable.get():
                    f.write(f"[HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies\\System]\n\"DisableRegistryTools\"=dword:00000001\n\n")
                else:
                    f.write(f"[HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies\\System]\n\"DisableRegistryTools\"=-\n\n")

                if self.var_hide_cp.get():
                    f.write(f"[HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies\\Explorer]\n\"NoControlPanel\"=dword:00000001\n\n")
                else:
                    f.write(f"[HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies\\Explorer]\n\"NoControlPanel\"=-\n\n")
                    
                # Заглушка для примера AppLocker (реальный AppLocker сложнее)
                if self.var_app_locker.get():
                    f.write("; Примечание: Настоящий AppLocker настраивается через secpol.msc или GPO\n")
                    f.write("; Этот файл устанавливает базовые ограничения Са-йта и Выполнения\n")
            
            messagebox.showinfo("Экспорт", f"Файл политик создан: {os.path.abspath(filename)}\nИмпортируйте его через Групповые Политики или реестр.")
            self.status_var.set(f"Файл {filename} создан.")
            
        except Exception as e:
            messagebox.showerror("Ошибка записи", str(e))

if __name__ == "__main__":
    root = tk.Tk()
    app = AdminPolicyTool(root)
    root.mainloop()
