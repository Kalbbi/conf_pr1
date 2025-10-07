import tkinter as tk
from tkinter import scrolledtext, messagebox
import os
import sys
import shlex
from pathlib import Path
import time
import datetime
from collections import defaultdict

class VirtualFileSystem:
    def __init__(self):
        self.files = {}
        self.dirs = defaultdict(dict)
        self.current_dir = "/"
        self.owners = {}
        self.username = os.getenv('USER') or os.getenv('USERNAME', 'user')
        self.load_real_filesystem()
        
    def load_real_filesystem(self):
        """Инициализация базовой структуры VFS из реальной файловой системы"""
        # Создаем корневую структуру
        self.dirs["/"] = {
            "home": {"type": "dir", "owner": "root"},
            "etc": {"type": "dir", "owner": "root"},
            "var": {"type": "dir", "owner": "root"},
            "tmp": {"type": "dir", "owner": "root"}
        }
        
        # Создаем домашнюю директорию пользователя
        self.dirs["/home"] = {
            self.username: {"type": "dir", "owner": self.username}
        }
        
        # Создаем var структуру
        self.dirs["/var"] = {
            "log": {"type": "dir", "owner": "root"}
        }
        
        # Файлы в домашней директории
        home_path = f"/home/{self.username}"
        self.files[home_path + "/file1.txt"] = {
            "content": "Hello World!\nThis is a test file.\n" + "Line {}\n".format("x") * 3,
            "owner": self.username,
            "size": 150
        }
        
        self.files[home_path + "/document.txt"] = {
            "content": "Line 1: Important data\nLine 2: More information\n" +
                      "Line 3: System log\nLine 4: User data\nLine 5: Config\n" +
                      "Line 6: Temporary file\nLine 7: Backup data\nLine 8: Log info\n" +
                      "Line 9: Debug output\nLine 10: Final line",
            "owner": self.username,
            "size": 200
        }
        
        # Файлы в /var/log
        self.files["/var/log/system.log"] = {
            "content": "2024-01-15 10:30:15 System started\n" +
                      "2024-01-15 10:31:22 User logged in\n" +
                      "2024-01-15 10:35:45 Service started\n" +
                      "2024-01-15 10:40:12 Backup completed\n" +
                      "2024-01-15 10:45:33 Error: disk full\n" +
                      "2024-01-15 10:50:01 System update available",
            "owner": "root",
            "size": 300
        }
        
        # Файлы в /etc
        self.files["/etc/passwd"] = {
            "content": f"root:x:0:0:root:/root:/bin/bash\n" +
                      f"{self.username}:x:1000:1000:User:/home/{self.username}:/bin/bash",
            "owner": "root",
            "size": 100
        }
    
    def load_from_disk(self, disk_path):
        """Загрузка VFS из директории на диске"""
        try:
            disk_path = Path(disk_path)
            if not disk_path.exists():
                return f"Ошибка: путь не существует: {disk_path}"
                
            self._load_directory(disk_path, "/")
            return f"VFS загружена из: {disk_path}"
        except Exception as e:
            return f"Ошибка загрузки VFS: {str(e)}"
            
    def _load_directory(self, disk_path, vfs_path):
        """Рекурсивная загрузка директории"""
        for item in disk_path.iterdir():
            vfs_item_path = os.path.join(vfs_path, item.name).replace("\\", "/")
            if item.is_file():
                try:
                    with open(item, 'r', encoding='utf-8') as f:
                        content = f.read()
                    self.files[vfs_item_path] = {
                        "content": content,
                        "owner": self.username,
                        "size": len(content)
                    }
                except:
                    pass
            elif item.is_dir():
                dir_parts = vfs_item_path.strip('/').split('/')
                current = self.dirs
                for part in dir_parts:
                    if part not in current:
                        current[part] = {}
                    current = current[part]
                self._load_directory(item, vfs_item_path)
                
    def save_to_disk(self, disk_path):
        """Сохранение VFS на диск"""
        try:
            disk_path = Path(disk_path)
            disk_path.mkdir(parents=True, exist_ok=True)
            
            for vfs_path, file_info in self.files.items():
                full_path = disk_path / vfs_path.lstrip('/')
                full_path.parent.mkdir(parents=True, exist_ok=True)
                with open(full_path, 'w', encoding='utf-8') as f:
                    f.write(file_info["content"])
                    
            return f"VFS сохранена в: {disk_path}"
        except Exception as e:
            return f"Ошибка сохранения VFS: {str(e)}"
    
    def list_directory(self, path="."):
        """Реализация команды ls"""
        if path == ".":
            path = self.current_dir
        elif path == "..":
            path = os.path.dirname(self.current_dir)
        elif not path.startswith("/"):
            path = os.path.join(self.current_dir, path).replace("\\", "/")
            
        path = os.path.normpath(path).replace("\\", "/")
        if path == ".":
            path = self.current_dir
        
        try:
            if path in self.files:
                return f"ls: {path}: Это не директория"
                
            results = []
            
            # Добавляем файлы в текущей директории
            for file_path, file_info in self.files.items():
                dir_name = os.path.dirname(file_path)
                if dir_name == path:
                    filename = os.path.basename(file_path)
                    results.append({
                        'name': filename,
                        'type': 'file',
                        'owner': file_info['owner'],
                        'size': file_info['size']
                    })
            
            # Добавляем поддиректории
            if path in self.dirs:
                for dir_name, dir_info in self.dirs[path].items():
                    results.append({
                        'name': dir_name,
                        'type': 'dir',
                        'owner': dir_info.get('owner', 'user'),
                        'size': 4096
                    })
            
            # Добавляем родительскую директорию
            if path != "/":
                parent_dir = os.path.dirname(path)
                if parent_dir in self.dirs or any(os.path.dirname(p) == parent_dir for p in self.files.keys()):
                    results.append({
                        'name': '..',
                        'type': 'dir', 
                        'owner': 'root',
                        'size': 4096
                    })
            
            return results if results else []
        except Exception as e:
            return f"ls: {path}: Нет такой директории"
    
    def change_directory(self, path):
        """Реализация команды cd"""
        if not path:
            path = f"/home/{self.username}"
        
        if path == "~":
            path = f"/home/{self.username}"
        elif path == "-":
            # В реальной shell это возвращает в предыдущую директорию
            path = f"/home/{self.username}"
        
        if not path.startswith("/"):
            new_path = os.path.join(self.current_dir, path).replace("\\", "/")
        else:
            new_path = path
            
        new_path = os.path.normpath(new_path).replace("\\", "/")
        
        # Проверяем существует ли директория
        if (new_path in self.dirs or 
            any(os.path.dirname(p) == new_path for p in self.files.keys()) or
            new_path == "/"):
            self.current_dir = new_path
            return new_path
        else:
            return f"cd: {path}: Нет такой директории"
    
    def get_file_head(self, path, lines=10):
        """Реализация команды head"""
        if not path.startswith("/"):
            path = os.path.join(self.current_dir, path).replace("\\", "/")
            
        path = os.path.normpath(path).replace("\\", "/")
        
        if path not in self.files:
            return f"head: {path}: Нет такого файла"
        
        content = self.files[path]["content"]
        file_lines = content.split('\n')
        return '\n'.join(file_lines[:lines])
    
    def change_owner(self, path, owner):
        """Реализация команды chown"""
        if not path.startswith("/"):
            path = os.path.join(self.current_dir, path).replace("\\", "/")
            
        path = os.path.normpath(path).replace("\\", "/")
        
        if path in self.files:
            old_owner = self.files[path]["owner"]
            self.files[path]["owner"] = owner
            return f"Владелец {path} изменен с {old_owner} на {owner}"
        else:
            if path in self.dirs:
                changed_count = 0
                for file_path in self.files:
                    if file_path.startswith(path):
                        self.files[file_path]["owner"] = owner
                        changed_count += 1
                return f"Владелец директории {path} и {changed_count} файлов изменен на {owner}"
            else:
                return f"chown: {path}: Нет такого файла или директории"

class ShellEmulatorGUI:
    def __init__(self, root):
        self.root = root
        self.vfs = VirtualFileSystem()
        self.start_time = time.time()
        self.setup_gui()
        self.setup_title()
        
    def setup_title(self):
        username = os.getenv('USER') or os.getenv('USERNAME', 'user')
        hostname = os.uname().nodename if hasattr(os, 'uname') else os.getenv('COMPUTERNAME', 'localhost')
        self.root.title(f"Эмулятор - [{username}@{hostname}]")
        
    def setup_gui(self):
        # Текстовая область для вывода
        self.output_area = scrolledtext.ScrolledText(
            self.root, wrap=tk.WORD, width=80, height=25
        )
        self.output_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        self.output_area.config(state=tk.DISABLED)
        
        # Поле ввода
        input_frame = tk.Frame(self.root)
        input_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.prompt_label = tk.Label(input_frame, text=f"{self.vfs.current_dir}$ ")
        self.prompt_label.pack(side=tk.LEFT)
        
        self.input_entry = tk.Entry(input_frame, width=70)
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.input_entry.bind('<Return>', self.execute_command)
        self.input_entry.focus()
        
        # Кнопка выполнения
        self.execute_btn = tk.Button(input_frame, text="Выполнить", command=self.execute_command)
        self.execute_btn.pack(side=tk.RIGHT, padx=(5, 0))
        
    def update_prompt(self):
        """Обновление prompt с текущей директорией"""
        self.prompt_label.config(text=f"{self.vfs.current_dir}$ ")
        
    def print_output(self, text):
        self.output_area.config(state=tk.NORMAL)
        self.output_area.insert(tk.END, text + "\n")
        self.output_area.see(tk.END)
        self.output_area.config(state=tk.DISABLED)
        
    def expand_variables(self, command):
        """Раскрытие переменных окружения"""
        expanded = command
        for env_var in os.environ:
            expanded = expanded.replace(f'${env_var}', os.environ[env_var])
        return expanded
        
    def parse_command(self, input_text):
        """Парсинг команды с раскрытием переменных"""
        expanded = self.expand_variables(input_text)
        try:
            parts = shlex.split(expanded)
            return parts[0], parts[1:] if len(parts) > 1 else []
        except ValueError as e:
            return None, [f"Ошибка парсинга: {str(e)}"]
            
    def execute_command(self, event=None):
        command_text = self.input_entry.get().strip()
        if not command_text:
            return
            
        # Показываем введенную команду
        self.print_output(f"{self.vfs.current_dir}$ {command_text}")
        self.input_entry.delete(0, tk.END)
        
        cmd, args = self.parse_command(command_text)
        
        if cmd is None:
            self.print_output(args[0])
            return
            
        if cmd == "exit":
            self.root.quit()
        elif cmd == "ls":
            self.ls_command(args)
        elif cmd == "cd":
            self.cd_command(args)
        elif cmd == "uptime":
            self.uptime_command(args)
        elif cmd == "head":
            self.head_command(args)
        elif cmd == "chown":
            self.chown_command(args)
        elif cmd == "echo":
            self.echo_command(args)
        elif cmd == "vfs-save":
            self.vfs_save(args)
        elif cmd == "run-script":
            self.run_script(args)
        else:
            self.print_output(f"Ошибка: неизвестная команда '{cmd}'")
            
    def echo_command(self, args):
        """Реализация команды echo"""
        if args:
            self.print_output(' '.join(args))
        else:
            self.print_output("")
            
    def ls_command(self, args):
        """Реализация команды ls"""
        path = args[0] if args else "."
        
        result = self.vfs.list_directory(path)
        
        if isinstance(result, str) and result.startswith("ls:"):
            self.print_output(result)
            return
            
        if not result:
            self.print_output("")  # Пустая директория
            return
            
        # Форматированный вывод как в Linux
        for item in result:
            item_type = "d" if item['type'] == 'dir' else "-"
            size = item['size']
            owner = item['owner']
            name = item['name']
            
            self.print_output(f"{item_type}rw-r--r-- 1 {owner:8} {size:8} {name}")
            
    def cd_command(self, args):
        """Реализация команды cd"""
        path = args[0] if args else "~"
        
        result = self.vfs.change_directory(path)
        
        if isinstance(result, str) and result.startswith("cd:"):
            self.print_output(result)
        else:
            self.vfs.current_dir = result
            self.update_prompt()
            
    def uptime_command(self, args):
        """Реализация команды uptime"""
        current_time = time.time()
        uptime_seconds = current_time - self.start_time
        
        # Преобразуем в читаемый формат
        uptime_str = str(datetime.timedelta(seconds=int(uptime_seconds)))
        
        self.print_output(f"Время работы эмулятора: {uptime_str}")
        self.print_output(f"Текущее время: {time.ctime(current_time)}")
        
    def head_command(self, args):
        """Реализация команды head"""
        if not args:
            self.print_output("head: недостаточно аргументов")
            self.print_output("Использование: head [-n lines] файл")
            return
            
        path = args[0]
        lines = 10
        
        # Обработка флага -n
        if len(args) >= 3 and args[0] == "-n":
            try:
                lines = int(args[1])
                path = args[2]
            except ValueError:
                self.print_output("head: неверное число строк")
                return
        elif len(args) == 2 and args[0] == "-n":
            self.print_output("head: недостаточно аргументов")
            return
            
        result = self.vfs.get_file_head(path, lines)
        self.print_output(result)
        
    def chown_command(self, args):
        """Реализация команды chown"""
        if len(args) < 2:
            self.print_output("chown: недостаточно аргументов")
            self.print_output("Использование: chown владелец файл")
            return
            
        owner = args[0]
        path = args[1]
        
        result = self.vfs.change_owner(path, owner)
        self.print_output(result)
        
    def vfs_save(self, args):
        if len(args) != 1:
            self.print_output("Ошибка: vfs-save требует один аргумент - путь")
            return
        result = self.vfs.save_to_disk(args[0])
        self.print_output(result)
        
    def run_script(self, args):
        if len(args) != 1:
            self.print_output("Ошибка: run-script требует один аргумент - путь к скрипту")
            return
        self.execute_script(args[0])
        
    def execute_script(self, script_path):
        """Выполнение стартового скрипта"""
        try:
            with open(script_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
            for line in lines:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                    
                self.print_output(f"{self.vfs.current_dir}$ {line}")
                cmd, args = self.parse_command(line)
                
                if cmd == "exit":
                    break
                elif cmd == "echo":
                    self.echo_command(args)
                elif cmd == "ls":
                    self.ls_command(args)
                elif cmd == "cd":
                    self.cd_command(args)
                    self.update_prompt()
                elif cmd == "uptime":
                    self.uptime_command(args)
                elif cmd == "head":
                    self.head_command(args)
                elif cmd == "chown":
                    self.chown_command(args)
                elif cmd == "vfs-save":
                    self.vfs_save(args)
                else:
                    self.print_output(f"Ошибка: неизвестная команда '{cmd}'")
                    
        except FileNotFoundError:
            self.print_output(f"Ошибка: скрипт не найден: {script_path}")
        except Exception as e:
            self.print_output(f"Ошибка выполнения скрипта: {str(e)}")

def main():
    # Парсинг аргументов командной строки
    vfs_path = None
    script_path = None
    
    i = 1
    while i < len(sys.argv):
        if sys.argv[i] == "--vfs" and i + 1 < len(sys.argv):
            vfs_path = sys.argv[i + 1]
            i += 2
        elif sys.argv[i] == "--script" and i + 1 < len(sys.argv):
            script_path = sys.argv[i + 1]
            i += 2
        else:
            i += 1
            
    # Отладочный вывод параметров
    print(f"Параметры запуска:")
    print(f"  VFS путь: {vfs_path}")
    print(f"  Скрипт: {script_path}")
    
    # Запуск GUI
    root = tk.Tk()
    emulator = ShellEmulatorGUI(root)
    
    # Загрузка VFS если указан путь
    if vfs_path:
        result = emulator.vfs.load_from_disk(vfs_path)
        emulator.print_output(result)
        
    # Выполнение стартового скрипта если указан
    if script_path:
        emulator.print_output(f"Выполнение скрипта: {script_path}")
        emulator.execute_script(script_path)
    
    root.mainloop()

if __name__ == "__main__":
    main()