"""
Minecraft Launcher с веб-интерфейсом
Поддержка Vanilla, Forge, Fabric, OptiFine, Alpha, Beta
"""
import sys
import os
import json
import shutil
import zipfile
import requests
from pathlib import Path
from datetime import datetime

from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox, QFileDialog
from PyQt6.QtCore import QUrl, QThread, pyqtSignal, QObject, Qt, QPoint
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtCore import pyqtSlot
from PyQt6.QtGui import QMouseEvent

# Импорты для Minecraft
from minecraft_launcher_lib.command import get_minecraft_command
from minecraft_launcher_lib.install import install_minecraft_version
from minecraft_launcher_lib.forge import install_forge_version, list_forge_versions
from minecraft_launcher_lib.fabric import install_fabric, get_all_loader_versions
from minecraft_launcher_lib.utils import get_version_list

# Добавляем путь к modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Импорт базы данных
from database import Database

class ModManager:
    """Менеджер модов для скачивания с CurseForge и Modrinth"""
    
    def __init__(self, minecraft_dir):
        self.minecraft_dir = Path(minecraft_dir)
        self.mods_dir = self.minecraft_dir / "mods"
        self.mods_dir.mkdir(parents=True, exist_ok=True)
        
        # Кэш популярных модов
        self.popular_mods = [
            {
                "name": "JEI",
                "description": "Just Enough Items - просмотр рецептов",
                "version": "1.20.1",
                "url": "https://www.curseforge.com/minecraft/mc-mods/jei",
                "loader": "forge,fabric"
            },
            {
                "name": "OptiFine",
                "description": "Оптимизация графики и производительности",
                "version": "1.20.1",
                "url": "https://optifine.net",
                "loader": "forge"
            },
            {
                "name": "Create",
                "description": "Механизмы и автоматизация",
                "version": "1.20.1",
                "url": "https://www.curseforge.com/minecraft/mc-mods/create",
                "loader": "forge,fabric"
            },
            {
                "name": "Biomes O' Plenty",
                "description": "Добавляет новые биомы",
                "version": "1.20.1",
                "url": "https://www.curseforge.com/minecraft/mc-mods/biomes-o-plenty",
                "loader": "forge,fabric"
            },
            {
                "name": "Tinkers' Construct",
                "description": "Инструменты и оружие",
                "version": "1.18.2",
                "url": "https://www.curseforge.com/minecraft/mc-mods/tinkers-construct",
                "loader": "forge"
            },
            {
                "name": "Applied Energistics 2",
                "description": "Хранение предметов",
                "version": "1.20.1",
                "url": "https://www.curseforge.com/minecraft/mc-mods/applied-energistics-2",
                "loader": "forge,fabric"
            },
            {
                "name": "Iron Chests",
                "description": "Улучшенные сундуки",
                "version": "1.20.1",
                "url": "https://www.curseforge.com/minecraft/mc-mods/iron-chests",
                "loader": "forge,fabric"
            },
            {
                "name": "JourneyMap",
                "description": "Мини-карта и карта мира",
                "version": "1.20.1",
                "url": "https://www.curseforge.com/minecraft/mc-mods/journeymap",
                "loader": "forge"
            },
            {
                "name": "Xaero's Minimap",
                "description": "Легкая мини-карта",
                "version": "1.20.1",
                "url": "https://www.curseforge.com/minecraft/mc-mods/xaeros-minimap",
                "loader": "forge,fabric"
            },
            {
                "name": "CraftTweaker",
                "description": "Изменение рецептов",
                "version": "1.20.1",
                "url": "https://www.curseforge.com/minecraft/mc-mods/crafttweaker",
                "loader": "forge"
            }
        ]
    
    def get_popular_mods(self, mc_version=None, loader=None):
        """Получить список популярных модов"""
        mods = self.popular_mods.copy()
        
        if mc_version:
            mods = [m for m in mods if m["version"] == mc_version or m["version"] == "any"]
        
        if loader:
            mods = [m for m in mods if loader in m["loader"]]
        
        return mods
    
    def download_mod(self, mod_name, version, loader, callback=None):
        """Скачать мод (имитация - в реальности нужно API CurseForge)"""
        # В реальности здесь был бы запрос к API CurseForge или Modrinth
        # Сейчас просто создаем заглушку
        mod_file = self.mods_dir / f"{mod_name}-{version}.jar"
        
        # Создаем пустой файл для демонстрации
        with open(mod_file, 'w') as f:
            f.write(f"# Mod: {mod_name}\n# Version: {version}\n# Loader: {loader}")
        
        if callback:
            callback(f"✅ Мод {mod_name} установлен")
        
        return str(mod_file)
    
    def install_mod_from_file(self, file_path):
        """Установить мод из файла"""
        file_path = Path(file_path)
        if file_path.exists() and file_path.suffix == '.jar':
            shutil.copy2(file_path, self.mods_dir / file_path.name)
            return True
        return False
    
    def get_installed_mods(self):
        """Получить список установленных модов"""
        installed = []
        if self.mods_dir.exists():
            for mod_file in self.mods_dir.glob("*.jar"):
                installed.append({
                    "name": mod_file.stem,
                    "file": mod_file.name,
                    "size": mod_file.stat().st_size // 1024  # KB
                })
        return installed
    
    def remove_mod(self, mod_name):
        """Удалить мод"""
        mod_file = self.mods_dir / mod_name
        if not mod_file.exists():
            mod_file = self.mods_dir / f"{mod_name}.jar"
        
        if mod_file.exists():
            mod_file.unlink()
            return True
        return False

class InstallThread(QThread):
    """Поток для установки версий"""
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int, str)
    finished_signal = pyqtSignal(bool, str)
    
    def __init__(self, version_info, minecraft_dir):
        super().__init__()
        self.version_info = version_info
        self.minecraft_dir = minecraft_dir
    
    def run(self):
        try:
            version = self.version_info['version']
            loader = self.version_info.get('loader', 'vanilla')
            loader_version = self.version_info.get('loader_version')
            
            # Извлекаем чистую версию Minecraft
            clean_version = version.split('-')[0] if '-' in version else version
            
            self.log_signal.emit(f"📥 Установка {version} ({loader})...")
            self.progress_signal.emit(10, "Подготовка...")
            
            versions_dir = Path(self.minecraft_dir) / "versions"
            versions_dir.mkdir(parents=True, exist_ok=True)
            
            if loader == 'forge':
                self.progress_signal.emit(30, "Загрузка Forge...")
                if loader_version:
                    install_forge_version(loader_version, self.minecraft_dir)
                else:
                    forge_versions = list_forge_versions()
                    forge_for_version = [v for v in forge_versions if clean_version in v]
                    if forge_for_version:
                        install_forge_version(forge_for_version[0], self.minecraft_dir)
                    else:
                        install_forge_version(clean_version, self.minecraft_dir)
                    
            elif loader == 'fabric':
                self.progress_signal.emit(30, "Загрузка Fabric...")
                if loader_version:
                    install_fabric(clean_version, self.minecraft_dir, loader_version)
                else:
                    install_fabric(clean_version, self.minecraft_dir)
                    
            else:  # vanilla
                self.progress_signal.emit(30, "Загрузка Minecraft...")
                install_minecraft_version(clean_version, self.minecraft_dir)
            
            self.progress_signal.emit(100, "Готово!")
            self.log_signal.emit(f"✅ {version} ({loader}) установлена")
            self.finished_signal.emit(True, f"{version} установлена")
            
        except Exception as e:
            self.log_signal.emit(f"❌ Ошибка: {e}")
            self.finished_signal.emit(False, str(e))

class LaunchThread(QThread):
    """Поток для запуска игры"""
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int, str)
    finished = pyqtSignal(bool, str)
    
    def __init__(self, version, username, ram, java_path, minecraft_dir, extra_args=""):
        super().__init__()
        self.version = version
        self.username = username
        self.ram = ram
        self.java_path = java_path
        self.minecraft_dir = minecraft_dir
        self.extra_args = extra_args
        self.process = None
    
    def run(self):
        try:
            self.progress_signal.emit(20, "Подготовка к запуску...")
            
            # Базовые JVM аргументы
            jvm_args = [f"-Xmx{self.ram}", f"-Xms{self.ram}"]
            
            # Добавляем дополнительные аргументы если есть
            if self.extra_args:
                extra = self.extra_args.strip().split()
                jvm_args.extend(extra)
            
            options = {
                "username": self.username,
                "uuid": "",
                "token": "",
                "jvmArguments": jvm_args,
                "launcherName": "Minecraft Launcher",
                "launcherVersion": "3.0"
            }
            
            if self.java_path and self.java_path != "java":
                options["executablePath"] = self.java_path
            
            # Извлекаем чистую версию для запуска
            clean_version = self.version.split('-')[0] if '-' in self.version else self.version
            
            self.progress_signal.emit(40, "Сборка команды...")
            command = get_minecraft_command(
                version=clean_version,
                minecraft_directory=self.minecraft_dir,
                options=options
            )
            
            self.log_signal.emit(f"📋 Команда: {' '.join(command)}")
            self.progress_signal.emit(60, "Запуск Minecraft...")
            
            import subprocess
            self.process = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            self.progress_signal.emit(80, "Игра запущена")
            
            for line in iter(self.process.stdout.readline, ''):
                if line.strip():
                    self.log_signal.emit(line.strip())
            
            self.process.wait()
            self.progress_signal.emit(100, "Игра завершена")
            
            if self.process.returncode == 0:
                self.finished.emit(True, "Игра завершена")
            else:
                self.finished.emit(False, f"Код ошибки: {self.process.returncode}")
                
        except Exception as e:
            self.finished.emit(False, str(e))

class BuildManager:
    """Менеджер сборок"""
    
    def __init__(self, minecraft_dir):
        self.minecraft_dir = Path(minecraft_dir)
        self.builds_dir = self.minecraft_dir / "builds"
        self.builds_dir.mkdir(parents=True, exist_ok=True)
    
    def create_build(self, name, version, loader, description=""):
        """Создание новой сборки"""
        build_dir = self.builds_dir / name
        
        if build_dir.exists():
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            name = f"{name}_{timestamp}"
            build_dir = self.builds_dir / name
        
        build_dir.mkdir(parents=True, exist_ok=True)
        
        build_info = {
            'name': name,
            'version': version,
            'loader': loader,
            'description': description,
            'created_at': datetime.now().isoformat(),
            'mods': [],
            'resourcepacks': []
        }
        
        with open(build_dir / "build.json", 'w', encoding='utf-8') as f:
            json.dump(build_info, f, indent=2)
        
        # Создаем папки
        (build_dir / "mods").mkdir(exist_ok=True)
        (build_dir / "resourcepacks").mkdir(exist_ok=True)
        
        return build_info
    
    def list_builds(self):
        """Список всех сборок"""
        builds = []
        for build_folder in self.builds_dir.iterdir():
            if build_folder.is_dir():
                build_json = build_folder / "build.json"
                if build_json.exists():
                    with open(build_json, 'r', encoding='utf-8') as f:
                        build_info = json.load(f)
                        build_info['path'] = str(build_folder)
                        builds.append(build_info)
        return sorted(builds, key=lambda x: x['created_at'], reverse=True)
    
    def get_build(self, name):
        """Получить информацию о сборке"""
        build_json = self.builds_dir / name / "build.json"
        if build_json.exists():
            with open(build_json, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None
    
    def delete_build(self, name):
        """Удалить сборку"""
        build_dir = self.builds_dir / name
        if build_dir.exists():
            shutil.rmtree(build_dir)
            return True
        return False
    
    def activate_build(self, name):
        """Активировать сборку"""
        build_info = self.get_build(name)
        if not build_info:
            return False
        
        try:
            build_dir = self.builds_dir / name
            
            # Очищаем папку модов
            mods_dst = self.minecraft_dir / "mods"
            if mods_dst.exists():
                for f in mods_dst.glob("*.jar"):
                    f.unlink()
            mods_dst.mkdir(exist_ok=True)
            
            # Копируем моды из сборки
            mods_src = build_dir / "mods"
            if mods_src.exists():
                for mod in mods_src.iterdir():
                    if mod.is_file() and mod.suffix == '.jar':
                        shutil.copy2(mod, mods_dst / mod.name)
            
            # Копируем ресурспаки
            rp_src = build_dir / "resourcepacks"
            rp_dst = self.minecraft_dir / "resourcepacks"
            rp_dst.mkdir(exist_ok=True)
            
            if rp_src.exists():
                for rp in rp_src.iterdir():
                    if rp.is_file():
                        shutil.copy2(rp, rp_dst / rp.name)
            
            return True
        except Exception as e:
            print(f"Ошибка активации сборки: {e}")
            return False
    
    def add_mod(self, build_name, mod_path):
        """Добавить мод в сборку"""
        build_dir = self.builds_dir / build_name
        if not build_dir.exists():
            return False
        
        mods_dir = build_dir / "mods"
        mods_dir.mkdir(exist_ok=True)
        
        mod_file = Path(mod_path)
        if mod_file.exists():
            shutil.copy2(mod_file, mods_dir / mod_file.name)
            
            # Обновляем JSON
            build_json = build_dir / "build.json"
            if build_json.exists():
                with open(build_json, 'r', encoding='utf-8') as f:
                    build_info = json.load(f)
                
                if mod_file.name not in build_info['mods']:
                    build_info['mods'].append(mod_file.name)
                    
                    with open(build_json, 'w', encoding='utf-8') as f:
                        json.dump(build_info, f, indent=2)
            
            return True
        return False

class LauncherCore(QObject):
    """Ядро лаунчера"""
    
    log_signal = pyqtSignal(str, str)
    progress_signal = pyqtSignal(int, str)
    versions_signal = pyqtSignal(str)
    builds_signal = pyqtSignal(str)
    mods_signal = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        
        self.minecraft_dir = self.get_default_minecraft_dir()
        self.db = Database("launcher.db")
        self.build_manager = BuildManager(self.minecraft_dir)
        self.mod_manager = ModManager(self.minecraft_dir)
        
        self.load_settings()
        self.install_thread = None
        self.launch_thread = None
        
        # Кэш версий
        self.vanilla_versions = []
        self.alpha_versions = []
        self.beta_versions = []
        
        self.log("✅ Лаунчер инициализирован", "info")
        self.log(f"📁 Папка Minecraft: {self.minecraft_dir}", "info")
    
    def get_default_minecraft_dir(self):
        """Получение стандартной папки Minecraft"""
        home = Path.home()
        paths = [
            home / "AppData/Roaming/.minecraft",  # Windows
            home / ".minecraft",                    # Linux/Mac
            Path("./.minecraft")                     # Локальная папка
        ]
        
        for path in paths:
            try:
                path.mkdir(parents=True, exist_ok=True)
                return str(path)
            except:
                continue
        
        local_path = Path("./.minecraft")
        local_path.mkdir(exist_ok=True)
        return str(local_path)
    
    def load_settings(self):
        """Загрузка настроек из БД"""
        self.settings = {
            'username': self.db.get_setting("username", "Player"),
            'ram': self.db.get_setting("ram", "4096M"),
            'java_path': self.db.get_setting("java_path", "java"),
            'minecraft_dir': self.minecraft_dir,
            'version': self.db.get_setting("version", "1.20.1"),
            'extra_args': self.db.get_setting("extra_args", ""),
            'fullscreen': self.db.get_setting("fullscreen", "false") == "true",
            'auto_hide': self.db.get_setting("auto_hide", "false") == "true"
        }
    
    def log(self, message, level="info"):
        """Отправка лога"""
        self.log_signal.emit(message, level)
        print(f"[{level.upper()}] {message}")
    
    @pyqtSlot()
    def get_all_versions(self):
        """Получение всех версий с сортировкой по типам"""
        try:
            # Vanilla версии (релизы)
            if not self.vanilla_versions:
                version_list = get_version_list()
                all_versions = version_list
                
                # Сортируем по типу
                self.vanilla_versions = [v['id'] for v in all_versions if v['type'] == 'release']
                self.alpha_versions = [v['id'] for v in all_versions if 'alpha' in v['id'].lower()]
                self.beta_versions = [v['id'] for v in all_versions if 'beta' in v['id'].lower()]
                self.snapshot_versions = [v['id'] for v in all_versions if v['type'] == 'snapshot']
            
            # Получаем установленные версии
            installed = []
            versions_dir = Path(self.minecraft_dir) / "versions"
            if versions_dir.exists():
                installed = [d.name for d in versions_dir.iterdir() if d.is_dir()]
            
            # Формируем список всех версий с типами
            all_versions_list = []
            
            # Vanilla (релизы)
            for v in self.vanilla_versions[:30]:
                all_versions_list.append({
                    'version': v,
                    'type': 'vanilla',
                    'category': 'Релизы',
                    'loader': 'vanilla',
                    'installed': v in installed
                })
            
            # Snapshots
            for v in self.snapshot_versions[:15]:
                all_versions_list.append({
                    'version': v,
                    'type': 'snapshot',
                    'category': 'Снимки',
                    'loader': 'vanilla',
                    'installed': v in installed
                })
            
            # Forge
            for v in self.vanilla_versions[:20]:
                forge_ver = f"{v}-forge"
                all_versions_list.append({
                    'version': forge_ver,
                    'type': 'forge',
                    'category': 'Forge',
                    'loader': 'forge',
                    'installed': forge_ver in installed
                })
            
            # Fabric
            for v in self.vanilla_versions[:20]:
                fabric_ver = f"{v}-fabric"
                all_versions_list.append({
                    'version': fabric_ver,
                    'type': 'fabric',
                    'category': 'Fabric',
                    'loader': 'fabric',
                    'installed': fabric_ver in installed
                })
            
            # OptiFine
            for v in self.vanilla_versions[:15]:
                optifine_ver = f"{v}-optifine"
                all_versions_list.append({
                    'version': optifine_ver,
                    'type': 'optifine',
                    'category': 'OptiFine',
                    'loader': 'optifine',
                    'installed': optifine_ver in installed
                })
            
            # Alpha
            for v in self.alpha_versions[:10]:
                all_versions_list.append({
                    'version': v,
                    'type': 'alpha',
                    'category': 'Alpha',
                    'loader': 'vanilla',
                    'installed': v in installed
                })
            
            # Beta
            for v in self.beta_versions[:10]:
                all_versions_list.append({
                    'version': v,
                    'type': 'beta',
                    'category': 'Beta',
                    'loader': 'vanilla',
                    'installed': v in installed
                })
            
            versions_data = {
                'versions': all_versions_list,
                'installed': installed,
                'current': self.settings['version']
            }
            
            self.versions_signal.emit(json.dumps(versions_data))
            self.log(f"📋 Отправлено {len(all_versions_list)} версий", "debug")
            
        except Exception as e:
            self.log(f"❌ Ошибка получения версий: {e}", "error")
    
    @pyqtSlot(str)
    def get_versions_by_category(self, category):
        """Получение версий по категории"""
        try:
            self.get_all_versions()  # Пока просто возвращаем все
        except Exception as e:
            self.log(f"❌ Ошибка: {e}", "error")
    
    @pyqtSlot()
    def get_builds(self):
        """Получение списка сборок"""
        try:
            builds = self.build_manager.list_builds()
            self.builds_signal.emit(json.dumps(builds))
        except Exception as e:
            self.log(f"❌ Ошибка получения сборок: {e}", "error")
            self.builds_signal.emit(json.dumps([]))
    
    @pyqtSlot()
    def get_mods(self):
        """Получение списка модов"""
        try:
            installed = self.mod_manager.get_installed_mods()
            popular = self.mod_manager.get_popular_mods()
            
            mods_data = {
                'installed': installed,
                'popular': popular
            }
            
            self.mods_signal.emit(json.dumps(mods_data))
        except Exception as e:
            self.log(f"❌ Ошибка получения модов: {e}", "error")
    
    @pyqtSlot(str)
    def install_mod(self, mod_data_json):
        """Установка мода"""
        try:
            data = json.loads(mod_data_json)
            mod_name = data['name']
            version = data.get('version', 'latest')
            loader = data.get('loader', 'forge')
            
            self.log(f"📥 Установка мода {mod_name}...", "info")
            
            # Скачиваем мод
            mod_file = self.mod_manager.download_mod(mod_name, version, loader, 
                lambda msg: self.log(msg, "info"))
            
            self.log(f"✅ Мод {mod_name} установлен", "success")
            self.get_mods()
            
        except Exception as e:
            self.log(f"❌ Ошибка установки мода: {e}", "error")
    
    @pyqtSlot(str)
    def install_mod_from_file(self, file_path):
        """Установка мода из файла"""
        try:
            if self.mod_manager.install_mod_from_file(file_path):
                self.log(f"✅ Мод установлен из {Path(file_path).name}", "success")
                self.get_mods()
                return True
        except Exception as e:
            self.log(f"❌ Ошибка: {e}", "error")
        return False
    
    @pyqtSlot(str)
    def remove_mod(self, mod_name):
        """Удаление мода"""
        try:
            if self.mod_manager.remove_mod(mod_name):
                self.log(f"🗑️ Мод {mod_name} удален", "info")
                self.get_mods()
                return True
        except Exception as e:
            self.log(f"❌ Ошибка: {e}", "error")
        return False
    
    @pyqtSlot(str)
    def create_build(self, data_json):
        """Создание новой сборки"""
        try:
            data = json.loads(data_json)
            build_info = self.build_manager.create_build(
                name=data['name'],
                version=data['version'],
                loader=data.get('loader', 'vanilla'),
                description=data.get('description', '')
            )
            self.log(f"✅ Сборка '{data['name']}' создана", "success")
            self.get_builds()
            
        except Exception as e:
            self.log(f"❌ Ошибка создания сборки: {e}", "error")
    
    @pyqtSlot(str)
    def delete_build(self, name):
        """Удаление сборки"""
        try:
            if self.build_manager.delete_build(name):
                self.log(f"🗑️ Сборка '{name}' удалена", "info")
                self.get_builds()
        except Exception as e:
            self.log(f"❌ Ошибка удаления сборки: {e}", "error")
    
    @pyqtSlot(str)
    def activate_build(self, name):
        """Активация сборки"""
        try:
            if self.build_manager.activate_build(name):
                self.log(f"✅ Сборка '{name}' активирована", "success")
        except Exception as e:
            self.log(f"❌ Ошибка активации сборки: {e}", "error")
    
    @pyqtSlot(str)
    def add_mod_to_build(self, data_json):
        """Добавить мод в сборку"""
        try:
            data = json.loads(data_json)
            build_name = data['build_name']
            mod_path = data['mod_path']
            
            if self.build_manager.add_mod(build_name, mod_path):
                self.log(f"✅ Мод добавлен в сборку {build_name}", "success")
                self.get_builds()
        except Exception as e:
            self.log(f"❌ Ошибка: {e}", "error")
    
    @pyqtSlot(str)
    def save_settings(self, settings_json):
        """Сохранение настроек"""
        try:
            settings = json.loads(settings_json)
            
            for key, value in settings.items():
                self.settings[key] = value
                self.db.save_setting(key, str(value))
            
            if 'minecraft_dir' in settings:
                self.minecraft_dir = settings['minecraft_dir']
                Path(self.minecraft_dir).mkdir(parents=True, exist_ok=True)
                self.build_manager = BuildManager(self.minecraft_dir)
                self.mod_manager = ModManager(self.minecraft_dir)
            
            self.log("💾 Настройки сохранены", "info")
            
        except Exception as e:
            self.log(f"❌ Ошибка сохранения настроек: {e}", "error")
    
    @pyqtSlot(str)
    def launch_game(self, data_json):
        """Запуск игры"""
        try:
            data = json.loads(data_json)
            
            version = data.get('version', self.settings['version'])
            username = data.get('username', self.settings['username'])
            ram = data.get('ram', self.settings['ram'])
            extra_args = data.get('extra_args', self.settings.get('extra_args', ''))
            
            self.log(f"🚀 Запуск Minecraft {version} от имени {username}", "info")
            
            self.launch_thread = LaunchThread(
                version, username, ram,
                self.settings['java_path'],
                self.minecraft_dir,
                extra_args
            )
            self.launch_thread.log_signal.connect(lambda msg: self.log(msg, "minecraft"))
            self.launch_thread.progress_signal.connect(self.on_launch_progress)
            self.launch_thread.finished.connect(self.on_launch_finished)
            self.launch_thread.start()
            
            self.db.save_setting("last_version", version)
            self.db.save_setting("last_username", username)
            
        except Exception as e:
            self.log(f"❌ Ошибка запуска: {e}", "error")
    
    @pyqtSlot(str)
    def install_version(self, version_json):
        """Установка версии"""
        try:
            data = json.loads(version_json)
            
            # Определяем загрузчик из версии
            version = data['version']
            loader = 'vanilla'
            
            if '-forge' in version:
                loader = 'forge'
                version = version.replace('-forge', '')
            elif '-fabric' in version:
                loader = 'fabric'
                version = version.replace('-fabric', '')
            elif '-optifine' in version:
                loader = 'optifine'
                version = version.replace('-optifine', '')
            
            version_info = {
                'version': version,
                'loader': loader
            }
            
            self.log(f"📥 Установка {data['version']} ({loader})", "info")
            
            self.install_thread = InstallThread(version_info, self.minecraft_dir)
            self.install_thread.log_signal.connect(lambda msg: self.log(msg, "info"))
            self.install_thread.progress_signal.connect(self.on_install_progress)
            self.install_thread.finished_signal.connect(self.on_install_finished)
            self.install_thread.start()
            
        except Exception as e:
            self.log(f"❌ Ошибка установки: {e}", "error")
    
    def on_install_progress(self, percent, status):
        """Прогресс установки"""
        self.progress_signal.emit(percent, status)
    
    def on_install_finished(self, success, message):
        """Завершение установки"""
        if success:
            self.log(f"✅ {message}", "success")
        else:
            self.log(f"❌ {message}", "error")
        self.get_all_versions()
        self.progress_signal.emit(0, "")
    
    def on_launch_progress(self, percent, status):
        """Прогресс запуска"""
        self.progress_signal.emit(percent, status)
    
    def on_launch_finished(self, success, message):
        """Завершение запуска"""
        if success:
            self.log("✅ Игра завершена", "success")
        else:
            self.log(f"❌ Ошибка: {message}", "error")
        self.progress_signal.emit(0, "")
    
    @pyqtSlot(str)
    def browse_folder(self, path_type):
        """Открыть диалог выбора папки"""
        from PyQt6.QtWidgets import QFileDialog
        
        if path_type == "minecraft":
            folder = QFileDialog.getExistingDirectory(None, "Выберите папку Minecraft", self.minecraft_dir)
            if folder:
                self.settings['minecraft_dir'] = folder
                self.minecraft_dir = folder
                self.db.save_setting("minecraft_dir", folder)
                self.log(f"📁 Папка изменена: {folder}", "info")
                return folder
        
        return ""
    
    @pyqtSlot()
    def browse_mod_file(self):
        """Открыть диалог выбора файла мода"""
        file_path, _ = QFileDialog.getOpenFileName(
            None, 
            "Выберите файл мода", 
            "", 
            "JAR files (*.jar)"
        )
        return file_path
    
    @pyqtSlot()
    def close_app(self):
        """Закрытие приложения"""
        self.log("👋 Завершение работы", "info")
        QApplication.quit()

class MainWindow(QMainWindow):
    """Главное окно"""
    
    def __init__(self):
        super().__init__()
        
        # Убираем стандартное окно
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setGeometry(100, 100, 1400, 900)
        
        # Для перетаскивания окна
        self.drag_pos = None
        
        try:
            from PyQt6.QtWebEngineWidgets import QWebEngineView
            from PyQt6.QtWebChannel import QWebChannel
        except ImportError:
            QMessageBox.critical(self, "Ошибка", "Установите: pip install PyQt6-WebEngine")
            sys.exit(1)
        
        self.web_view = QWebEngineView()
        self.web_view.setStyleSheet("background: transparent; border: none;")
        self.setCentralWidget(self.web_view)
        
        self.channel = QWebChannel()
        self.core = LauncherCore()
        self.channel.registerObject("backend", self.core)
        self.web_view.page().setWebChannel(self.channel)
        
        self.core.log_signal.connect(self.on_log)
        self.core.versions_signal.connect(self.on_versions)
        self.core.builds_signal.connect(self.on_builds)
        self.core.mods_signal.connect(self.on_mods)
        self.core.progress_signal.connect(self.on_progress)
        
        self.load_html()
    
    def mousePressEvent(self, event: QMouseEvent):
        """Для перетаскивания окна"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint()
    
    def mouseMoveEvent(self, event: QMouseEvent):
        """Перетаскивание окна"""
        if self.drag_pos is not None:
            delta = event.globalPosition().toPoint() - self.drag_pos
            self.move(self.pos() + delta)
            self.drag_pos = event.globalPosition().toPoint()
    
    def mouseReleaseEvent(self, event: QMouseEvent):
        """Отпускание окна"""
        self.drag_pos = None
    
    def load_html(self):
        """Загрузка HTML"""
        html_path = os.path.join(os.path.dirname(__file__), "index.html")
        
        if os.path.exists(html_path):
            with open(html_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            
            # Добавляем скрипт для связи
            webchannel_js = """
            <script src="qrc:///qtwebchannel/qwebchannel.js"></script>
            <script>
            var backend;
            document.addEventListener("DOMContentLoaded", function() {
                new QWebChannel(qt.webChannelTransport, function(channel) {
                    backend = channel.objects.backend;
                    console.log("WebChannel connected");
                    
                    if (backend) {
                        backend.get_all_versions();
                        backend.get_builds();
                        backend.get_mods();
                    }
                });
            });
            
            function launchGame() {
                if (!backend) return;
                var versionElem = document.querySelector('.version-item.selected');
                var username = document.getElementById('settings-username').value;
                var ram = document.getElementById('ram-slider').value + 'M';
                var extraArgs = document.getElementById('extra-args')?.value || '';
                
                var version = versionElem ? versionElem.dataset.version : '1.20.1';
                
                backend.launch_game(JSON.stringify({
                    version: version,
                    username: username,
                    ram: ram,
                    extra_args: extraArgs
                }));
            }
            
            function installVersion(version) {
                if (!backend) return;
                backend.install_version(JSON.stringify({version: version}));
                showProgress();
            }
            
            function saveSettings() {
                if (!backend) return;
                var settings = {
                    username: document.getElementById('settings-username').value,
                    ram: document.getElementById('ram-slider').value + 'M',
                    minecraft_dir: document.getElementById('minecraft-dir').value,
                    java_path: document.getElementById('java-path').value,
                    extra_args: document.getElementById('extra-args').value,
                    fullscreen: document.getElementById('fullscreen').checked,
                    auto_hide: document.getElementById('hide-launcher').checked
                };
                backend.save_settings(JSON.stringify(settings));
                document.getElementById('username-display').textContent = settings.username;
            }
            
            function browseMinecraftDir() {
                if (!backend) return;
                backend.browse_folder('minecraft').then(function(path) {
                    if (path) document.getElementById('minecraft-dir').value = path;
                });
            }
            
            function installMod(modName, version, loader) {
                if (!backend) return;
                backend.install_mod(JSON.stringify({
                    name: modName,
                    version: version,
                    loader: loader
                }));
            }
            
            function browseModFile() {
                if (!backend) return;
                backend.browse_mod_file().then(function(path) {
                    if (path) {
                        backend.install_mod_from_file(path);
                    }
                });
            }
            
            function removeMod(modName) {
                if (!backend) return;
                if (confirm('Удалить мод ' + modName + '?')) {
                    backend.remove_mod(modName);
                }
            }
            
            function createBuild() {
                if (!backend) return;
                var name = document.getElementById('build-name')?.value;
                var version = document.getElementById('build-version')?.value;
                var loader = document.getElementById('build-loader')?.value;
                if (name && version) {
                    backend.create_build(JSON.stringify({
                        name: name,
                        version: version,
                        loader: loader
                    }));
                    hideCreateBuildDialog();
                }
            }
            
            function deleteBuild(name) {
                if (!backend) return;
                if (confirm('Удалить сборку ' + name + '?')) {
                    backend.delete_build(name);
                }
            }
            
            function activateBuild(name) {
                if (!backend) return;
                backend.activate_build(name);
            }
            
            function addModToBuild(buildName) {
                if (!backend) return;
                backend.browse_mod_file().then(function(path) {
                    if (path) {
                        backend.add_mod_to_build(JSON.stringify({
                            build_name: buildName,
                            mod_path: path
                        }));
                    }
                });
            }
            
            function updateProgress(percent, status) {
                var progress = document.getElementById('downloadProgress');
                var fill = document.getElementById('progressFill');
                var text = document.getElementById('progressText');
                
                if (percent > 0) {
                    progress.style.display = 'block';
                    fill.style.width = percent + '%';
                    text.textContent = status || 'Загрузка: ' + percent + '%';
                } else {
                    progress.style.display = 'none';
                }
            }
            
            function showProgress() {
                document.getElementById('downloadProgress').style.display = 'block';
            }
            
            function filterVersions(category) {
                if (!backend) return;
                backend.get_versions_by_category(category);
            }
            
            function closeApp() {
                if (backend) backend.close_app();
            }
            
            function minimizeApp() {
                if (window.qt) window.qt.minimize();
            }
            
            function maximizeApp() {
                if (window.qt) window.qt.maximize();
            }
            </script>
            """
            
            html_content = html_content.replace('</body>', webchannel_js + '</body>')
            self.web_view.setHtml(html_content)
            print(f"✅ HTML загружен")
        else:
            self.web_view.setHtml(f"""
            <html><body style="background:#1a1a2e;color:white;padding:50px;">
                <h1>❌ Ошибка: index.html не найден</h1>
                <p>Путь: {html_path}</p>
            </body></html>
            """)
    
    def on_log(self, message, level):
        """Логи"""
        js = f"addToConsole?.({json.dumps(message)});"
        self.web_view.page().runJavaScript(js)
    
    def on_versions(self, versions_json):
        """Версии"""
        js = f"updateVersions?.({versions_json});"
        self.web_view.page().runJavaScript(js)
    
    def on_builds(self, builds_json):
        """Сборки"""
        js = f"updateBuilds?.({builds_json});"
        self.web_view.page().runJavaScript(js)
    
    def on_mods(self, mods_json):
        """Моды"""
        js = f"updateMods?.({mods_json});"
        self.web_view.page().runJavaScript(js)
    
    def on_progress(self, percent, status):
        """Прогресс"""
        js = f"updateProgress?.({percent}, {json.dumps(status)});"
        self.web_view.page().runJavaScript(js)

def main():
    app = QApplication(sys.argv)
    print("=" * 50)
    print("🚀 Minecraft Launcher 3.0 - Полная версия")
    print("=" * 50)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()