"""
Minecraft Launcher VC-Team
Версия: 2.3
Разработчик: VC-Team (VeCodis-Team)
"""

import os
import sys
import platform
import psutil
import configparser
import argparse
import threading
import time
import hashlib
import uuid
from datetime import datetime
from uuid import uuid1
from subprocess import Popen
import subprocess
from random_username.generate import generate_username

# Импорты Qt
from PyQt6.QtCore import QThread, pyqtSignal, Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QComboBox, QProgressBar,
    QPushButton, QApplication, QMainWindow, QGroupBox,
    QTextEdit, QCheckBox, QMessageBox, QHBoxLayout, QGridLayout,
    QFileDialog, QTabWidget, QListWidget, QDialog,
    QFormLayout, QDialogButtonBox
)
from PyQt6.QtGui import QColor, QPalette, QFont, QIcon, QTextCursor

# Импорты Minecraft
from minecraft_launcher_lib.install import install_minecraft_version
from minecraft_launcher_lib.command import get_minecraft_command
from minecraft_launcher_lib.forge import install_forge_version
from minecraft_launcher_lib.fabric import install_fabric

# Константы
TEXTURE_DIR = "Texture"
DEFAULT_RAM_OPTIONS = ["1024M", "2048M", "3072M", "4096M", "5120M", "6144M", "8192M", "10240M", "16384M"]

# Импортируем наши модули
try:
    from modules.version_manager import VersionManager
    from modules.build_manager import BuildManager
    MODULES_LOADED = True
except ImportError as e:
    print(f"Ошибка импорта модулей: {e}")
    MODULES_LOADED = False

class ConfigManager:
    """Менеджер конфигурации"""
    def __init__(self):
        self.config = configparser.ConfigParser()
        self.load_config()
    
    def load_config(self):
        """Загрузка конфигурации"""
        if os.path.exists("config.ini"):
            self.config.read("config.ini", encoding='utf-8')
        else:
            self.create_default_config()
    
    def create_default_config(self):
        """Создание конфигурации по умолчанию"""
        self.config['Lang'] = {'lang': 'Ru_ru'}
        self.config['Profile'] = {'username': 'Player', 'password': ''}
        self.config['Player'] = {'username': 'Player', 'version': '1.20.1'}
        self.config['Settings'] = {'ram': '4096M', 'java_path': 'java', 'minecraft_dir': './.minecraft'}
        self.save_config()
    
    def save_config(self):
        """Сохранение конфигурации"""
        with open('config.ini', 'w', encoding='utf-8') as configfile:
            self.config.write(configfile)
    
    def get(self, section, option, fallback=''):
        """Получение значения из конфига"""
        try:
            return self.config.get(section, option, fallback=fallback)
        except:
            return fallback
    
    def set(self, section, option, value):
        """Установка значения в конфиг"""
        if section not in self.config:
            self.config[section] = {}
        self.config.set(section, option, value)
        self.save_config()

def parse_arguments():
    """Парсинг аргументов командной строки"""
    parser = argparse.ArgumentParser(description='Minecraft Launcher VC-Team')
    
    parser.add_argument('-minecraft', '--launch', action='store_true',
                       help='Автоматический запуск Minecraft')
    parser.add_argument('-version', '--version', type=str,
                       help='Версия Minecraft для запуска')
    parser.add_argument('-username', '--username', type=str,
                       help='Имя пользователя')
    parser.add_argument('-ram', '--ram', type=str,
                       help='Количество RAM (например, 4096M)')
    parser.add_argument('-dir', '--directory', type=str,
                       help='Директория Minecraft')
    
    return parser.parse_args()

class MinecraftLogger:
    """Класс для логирования (ВАШ СТАРЫЙ КОД)"""
    def __init__(self, log_file="launcher.log"):
        self.log_file = log_file
        self.setup_logging()
    
    def setup_logging(self):
        """Настройка системы логирования"""
        # Создаем папку для логов если нет
        log_dir = "logs"
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        self.log_file = os.path.join(log_dir, self.log_file)
    
    def log(self, message, level="INFO"):
        """Запись лога"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{level}] {message}\n"
        
        # Запись в файл
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(log_entry)
        except:
            pass
        
        return log_entry

class InstallThread(QThread):
    """Поток для установки версий"""
    progress_update = pyqtSignal(int, int, str)
    status_update = pyqtSignal(str)
    log_update = pyqtSignal(str, str)  # сообщение, уровень
    finished = pyqtSignal(bool, str)
    
    def __init__(self, version_info, minecraft_dir, parent=None):
        super().__init__(parent)
        self.version_info = version_info
        self.minecraft_dir = minecraft_dir
        self.is_cancelled = False
    
    def run(self):
        try:
            version = self.version_info['version']
            loader_type = self.version_info.get('loader_type')
            loader_version = self.version_info.get('loader_version')
            
            self.log_update.emit(f"Начало установки {version}", "INFO")
            self.status_update.emit(f"Установка {version}...")
            
            # Функция обратного вызова для установки
            def install_callback(msg):
                self.log_update.emit(msg, "INFO")
                # Пробуем извлечь прогресс
                if "%" in msg:
                    try:
                        # Ищем число перед %
                        import re
                        match = re.search(r'(\d+)%', msg)
                        if match:
                            percent = int(match.group(1))
                            self.progress_update.emit(percent, 100, msg)
                    except:
                        pass
            
            # Создаем директорию если не существует
            os.makedirs(self.minecraft_dir, exist_ok=True)
            
            if loader_type == 'forge' and loader_version:
                # Установка Forge
                mc_version = version
                forge_version = loader_version
                self.log_update.emit(f"Установка Forge {forge_version} для Minecraft {mc_version}", "INFO")
                
                install_forge_version(
                    forge_version=forge_version,
                    minecraft_directory=self.minecraft_dir,
                    callback={
                        'setStatus': lambda text: self.log_update.emit(text, "INFO"),
                        'setProgress': lambda value: self.progress_update.emit(value, 100, ""),
                        'setMax': lambda value: self.progress_update.emit(0, value, "")
                    }
                )
                
            elif loader_type == 'fabric' and loader_version:
                # Установка Fabric
                mc_version = version
                fabric_version = loader_version
                self.log_update.emit(f"Установка Fabric {fabric_version} для Minecraft {mc_version}", "INFO")
                
                install_fabric(
                    minecraft_version=mc_version,
                    minecraft_directory=self.minecraft_dir,
                    loader_version=fabric_version,
                    callback={
                        'setStatus': lambda text: self.log_update.emit(text, "INFO"),
                        'setProgress': lambda value: self.progress_update.emit(value, 100, ""),
                        'setMax': lambda value: self.progress_update.emit(0, value, "")
                    }
                )
                
            else:
                # Установка Vanilla
                self.log_update.emit(f"Установка Minecraft {version}", "INFO")
                
                install_minecraft_version(
                    versionid=version,
                    minecraft_directory=self.minecraft_dir,
                    callback={
                        'setStatus': lambda text: self.log_update.emit(text, "INFO"),
                        'setProgress': lambda value: self.progress_update.emit(value, 100, ""),
                        'setMax': lambda value: self.progress_update.emit(0, value, "")
                    }
                )
            
            if self.is_cancelled:
                self.finished.emit(False, "Отменено пользователем")
            else:
                self.log_update.emit(f"Версия {version} успешно установлена", "INFO")
                self.finished.emit(True, f"Версия {version} установлена")
                
        except Exception as e:
            self.log_update.emit(f"Ошибка установки: {str(e)}", "ERROR")
            self.finished.emit(False, f"Ошибка установки: {str(e)}")

class LaunchThread(QThread):
    """Поток для запуска Minecraft (ВАШ СТАРЫЙ КОД БЕЗ ИЗМЕНЕНИЙ)"""
    progress_update = pyqtSignal(int, int, str)
    status_update = pyqtSignal(str)
    log_update = pyqtSignal(str, str)  # сообщение, уровень
    finished = pyqtSignal(bool, str)
    
    def __init__(self, version, username, minecraft_dir, ram, java_path='java'):
        super().__init__()
        self.version = version
        self.username = username
        self.minecraft_dir = minecraft_dir
        self.ram = ram
        self.java_path = java_path
        self.is_cancelled = False
        self.minecraft_process = None
    
    def run(self):
        try:
            self.log_update.emit(f"Начало запуска Minecraft версии {self.version}", "INFO")
            self.status_update.emit(f"Установка версии {self.version}...")
            
            # Создаем директорию если не существует
            os.makedirs(self.minecraft_dir, exist_ok=True)
            
            # Установка версии
            install_minecraft_version(
                versionid=self.version,
                minecraft_directory=self.minecraft_dir,
                callback={
                    'setStatus': lambda text: (
                        self.status_update.emit(text),
                        self.log_update.emit(text, "INFO")
                    ),
                    'setProgress': lambda value: self.progress_update.emit(value, 100, ""),
                    'setMax': lambda value: self.progress_update.emit(0, value, "")
                }
            )
            
            if self.is_cancelled:
                self.finished.emit(False, "Отменено пользователем")
                return
            
            # Генерация имени если не указано
            if not self.username or self.username.strip() == '':
                self.username = generate_username()[0]
                self.log_update.emit(f"Сгенерировано имя пользователя: {self.username}", "INFO")
            
            # Опции запуска
            options = {
                'username': self.username,
                'uuid': str(uuid1()),
                'token': '',
                'jvmArguments': [
                    f"-Xmx{self.ram}",
                    f"-Xms{self.ram.replace('M', '')}M",
                    "-XX:+UnlockExperimentalVMOptions",
                    "-XX:+UseG1GC",
                    "-XX:G1NewSizePercent=20",
                    "-XX:G1ReservePercent=20",
                    "-XX:MaxGCPauseMillis=50",
                    "-XX:G1HeapRegionSize=32M"
                ],
                'launcherName': 'VC-Team Launcher',
                'launcherVersion': '2.3'
            }
            
            # Если указан путь к Java
            if self.java_path and self.java_path != 'java':
                options['executablePath'] = self.java_path
            
            self.log_update.emit("Запуск Minecraft...", "INFO")
            self.status_update.emit("Запуск Minecraft...")
            
            # Получаем команду для запуска
            command = get_minecraft_command(
                version=self.version,
                minecraft_directory=self.minecraft_dir,
                options=options
            )
            
            # Логируем команду запуска
            self.log_update.emit(f"Команда запуска: {' '.join(command)}", "DEBUG")
            
            # Запускаем Minecraft
            self.minecraft_process = Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                universal_newlines=True,
                encoding='utf-8',
                errors='replace'
            )
            
            # Читаем вывод Minecraft
            self.log_update.emit("=== ЗАПУСК MINECRAFT ===", "MINECRAFT")
            for line in iter(self.minecraft_process.stdout.readline, ''):
                if self.is_cancelled:
                    self.minecraft_process.terminate()
                    break
                
                if line.strip():
                    self.log_update.emit(line.strip(), "MINECRAFT")
                    self.status_update.emit(f"Minecraft: {line.strip()[:50]}...")
            
            self.minecraft_process.wait()
            return_code = self.minecraft_process.returncode
            
            if return_code == 0:
                self.log_update.emit("Minecraft успешно завершил работу", "INFO")
                self.finished.emit(True, "Minecraft успешно завершил работу")
            else:
                self.log_update.emit(f"Minecraft завершил работу с кодом ошибки: {return_code}", "ERROR")
                self.finished.emit(False, f"Minecraft завершил работу с кодом ошибки: {return_code}")
            
        except Exception as e:
            error_msg = f"Ошибка запуска: {str(e)}"
            self.log_update.emit(error_msg, "ERROR")
            self.finished.emit(False, error_msg)
    
    def cancel(self):
        """Отмена запуска"""
        self.is_cancelled = True
        if self.minecraft_process:
            self.minecraft_process.terminate()

class CreateBuildDialog(QDialog):
    """Диалог создания сборки"""
    def __init__(self, version_manager, parent=None):
        super().__init__(parent)
        self.version_manager = version_manager
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Создание сборки")
        self.setFixedSize(600, 400)
        
        layout = QFormLayout(self)
        
        # Название сборки
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Например: Моя сборка 1.20.1")
        layout.addRow("Название сборки:", self.name_input)
        
        # Описание
        self.description_input = QLineEdit()
        self.description_input.setPlaceholderText("Краткое описание сборки")
        layout.addRow("Описание:", self.description_input)
        
        # Версия Minecraft
        self.version_combo = QComboBox()
        versions = self.version_manager.get_vanilla_versions()
        self.version_combo.addItems(versions[:20])  # Показываем только 20 последних версий
        layout.addRow("Версия Minecraft:", self.version_combo)
        
        # Тип загрузчика
        self.loader_combo = QComboBox()
        self.loader_combo.addItems(["Vanilla", "Forge", "Fabric"])
        layout.addRow("Тип загрузчика:", self.loader_combo)
        
        # Версия загрузчика
        self.loader_version_combo = QComboBox()
        layout.addRow("Версия загрузчика:", self.loader_version_combo)
        
        # Предупреждение о автоматической установке
        self.auto_install_label = QLabel("")
        self.auto_install_label.setStyleSheet("color: #ffaa00;")
        layout.addRow("", self.auto_install_label)
        
        # Кнопки
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | 
                                      QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addRow(button_box)
        
        # Подключение сигналов
        self.loader_combo.currentTextChanged.connect(self.update_loader_versions)
        self.version_combo.currentTextChanged.connect(self.update_loader_versions)
        self.loader_version_combo.currentTextChanged.connect(self.update_auto_install_info)
        
        # Инициализация списка версий загрузчика
        self.update_loader_versions()
    
    def update_loader_versions(self):
        """Обновление списка версий загрузчика"""
        self.loader_version_combo.clear()
        
        loader_type = self.loader_combo.currentText().lower()
        mc_version = self.version_combo.currentText()
        
        if loader_type == 'vanilla':
            self.loader_version_combo.addItem("N/A")
            self.loader_version_combo.setEnabled(False)
            self.auto_install_label.setText("")
        else:
            self.loader_version_combo.setEnabled(True)
            
            if loader_type == 'forge':
                versions = self.version_manager.get_forge_versions(mc_version)
                if versions:
                    self.loader_version_combo.addItems(versions[:10])  # Ограничиваем 10 версиями
                else:
                    self.loader_version_combo.addItem("Нет доступных версий")
                    
            elif loader_type == 'fabric':
                versions = self.version_manager.get_fabric_versions(mc_version)
                if versions:
                    self.loader_version_combo.addItems(versions[:10])
                else:
                    self.loader_version_combo.addItem("Нет доступных версий")
    
    def update_auto_install_info(self):
        """Обновление информации об автоматической установке"""
        loader_type = self.loader_combo.currentText().lower()
        version = self.loader_version_combo.currentText()
        
        if loader_type == 'forge' and version != "Нет доступных версий":
            if self.version_manager.supports_automatic_install(version):
                self.auto_install_label.setText("✅ Поддерживает автоматическую установку")
            else:
                self.auto_install_label.setText("⚠️ Требует ручной установки")
        else:
            self.auto_install_label.setText("")
    
    def get_build_data(self):
        """Получение данных сборки"""
        loader_type = self.loader_combo.currentText().lower()
        loader_version = self.loader_version_combo.currentText() if loader_type != 'vanilla' else None
        
        return {
            'name': self.name_input.text(),
            'description': self.description_input.text(),
            'version': self.version_combo.currentText(),
            'loader_type': None if loader_type == 'vanilla' else loader_type,
            'loader_version': loader_version
        }

class MinecraftLauncher(QMainWindow):
    """Основное окно лаунчера"""
    
    def __init__(self, args=None):
        super().__init__()
        self.args = args or parse_arguments()
        self.config = ConfigManager()
        self.minecraft_dir = self.config.get('Settings', 'minecraft_dir', '/.minecraft')
        self.launch_thread = None
        self.install_thread = None
        self.logger = MinecraftLogger()
        self.system_logs = []  # Для хранения системных логов
        
        # Инициализация менеджеров
        self.version_manager = VersionManager()
        self.build_manager = BuildManager(self.minecraft_dir)
        
        self.init_ui()
        self.load_styles()
        
        # Автозапуск если передан аргумент
        if self.args.launch:
            self.auto_launch()
        
        # Начальный лог
        self.add_log("Лаунчер запущен", "INFO")
        self.add_log(f"Директория Minecraft: {self.minecraft_dir}", "INFO")
        self.add_log(f"Система: {platform.system()} {platform.release()}", "INFO")
    
    def init_ui(self):
        """Инициализация интерфейса"""
        self.setWindowTitle('Minecraft Launcher - VC-Team v2.3')
        self.setFixedSize(1100, 750)  # Увеличил ширину для вкладок
        
        # Центральный виджет с вкладками
        self.tab_widget = QTabWidget()
        self.setCentralWidget(self.tab_widget)
        
        # Создаем вкладки
        self.create_play_tab()      # Главная страница (ваш старый интерфейс)
        self.create_versions_tab()  # Установка версий
        self.create_builds_tab()    # Сборки
        self.create_settings_tab()  # Настройки
        self.create_logs_tab()      # Логи (ваша старая вкладка логов)
        
        # Устанавливаем первую страницу
        self.tab_widget.setCurrentIndex(0)
    
    def create_play_tab(self):
        """Создание главной страницы (ВАШ СТАРЫЙ КОД БЕЗ ИЗМЕНЕНИЙ)"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Верхняя часть - приветствие и управление
        top_widget = QWidget()
        top_layout = QHBoxLayout(top_widget)
        
        build_group = QGroupBox("📦 Выбор сборки")
        build_layout = QHBoxLayout(build_group)
        
        self.build_combo = QComboBox()
        self.update_builds_combo()
        build_layout.addWidget(self.build_combo, 3)
        
        refresh_btn = QPushButton("🔄")
        refresh_btn.setToolTip("Обновить список сборок")
        refresh_btn.clicked.connect(self.update_builds_combo)
        refresh_btn.setMaximumWidth(40)
        build_layout.addWidget(refresh_btn)
        
        activate_btn = QPushButton("✅ Активировать")
        activate_btn.setToolTip("Активировать выбранную сборку")
        activate_btn.clicked.connect(self.activate_selected_build)
        build_layout.addWidget(activate_btn)
        
        layout.addWidget(build_group)

        # Приветственный текст
        welcome_text = QTextEdit()
        welcome_text.setHtml(self.get_welcome_text())
        welcome_text.setReadOnly(True)
        welcome_text.setMaximumHeight(120)
        welcome_text.setObjectName("welcome_text")
        top_layout.addWidget(welcome_text, 3)
        
        # Блок кнопок быстрого доступа
        quick_access = QGroupBox("📁 Быстрый доступ")
        quick_layout = QVBoxLayout(quick_access)
        
        buttons_info = [
            ("📂 Папка Minecraft", self.open_minecraft_dir),
            ("⚙️ Моды", self.open_mods_folder),
            ("🎨 Ресурспаки", self.open_resourcepacks_folder),
            ("✨ Шейдеры", self.open_shaders_folder),
            ("🌍 Сохранения", self.open_saves_folder),
            ("📝 Логи Minecraft", self.open_minecraft_logs)
        ]
        
        for text, callback in buttons_info:
            btn = QPushButton(text)
            btn.clicked.connect(callback)
            btn.setMaximumHeight(30)
            quick_layout.addWidget(btn)
        
        top_layout.addWidget(quick_access, 2)
        
        layout.addWidget(top_widget)
        
        # Центральная часть - настройки запуска
        center_widget = QWidget()
        center_layout = QGridLayout(center_widget)
        center_layout.setSpacing(15)
        
        # Имя пользователя
        center_layout.addWidget(QLabel("Имя игрока:"), 0, 0)
        self.username_input = QLineEdit(self.config.get('Player', 'username', 'Player'))
        self.username_input.setPlaceholderText("Введите имя игрока")
        center_layout.addWidget(self.username_input, 0, 1)
        
        # Выбор версии
        center_layout.addWidget(QLabel("Версия Minecraft:"), 1, 0)
        self.version_combo = QComboBox()
        self.version_combo.addItems(self.version_manager.get_vanilla_versions())
        current_version = self.config.get('Player', 'version', '1.20.1')
        index = self.version_combo.findText(current_version)
        if index >= 0:
            self.version_combo.setCurrentIndex(index)
        center_layout.addWidget(self.version_combo, 1, 1)
        
        # RAM
        center_layout.addWidget(QLabel("Оперативная память:"), 2, 0)
        self.ram_combo = QComboBox()
        self.ram_combo.addItems(DEFAULT_RAM_OPTIONS)
        current_ram = self.config.get('Settings', 'ram', '4096M')
        index = self.ram_combo.findText(current_ram)
        if index >= 0:
            self.ram_combo.setCurrentIndex(index)
        center_layout.addWidget(self.ram_combo, 2, 1)
        
        layout.addWidget(center_widget)
        
        # Кнопка запуска
        self.play_button = QPushButton("🚀 ЗАПУСТИТЬ MINECRAFT")
        self.play_button.setObjectName("start_button")
        self.play_button.clicked.connect(self.launch_game)
        self.play_button.setMinimumHeight(50)
        layout.addWidget(self.play_button)
        
        # Прогресс-бар и статус
        bottom_widget = QWidget()
        bottom_layout = QVBoxLayout(bottom_widget)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        bottom_layout.addWidget(self.progress_bar)
        
        self.status_label = QLabel("✅ Готов к запуску")
        self.status_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
        bottom_layout.addWidget(self.status_label)
        
        layout.addWidget(bottom_widget)
        
        self.tab_widget.addTab(page, "🎮 Игра")
    
    def create_versions_tab(self):
        """Создание страницы установки версий"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Заголовок
        title = QLabel("📚 Установка версий")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #00adb5;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Тип версии
        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("Тип:"))
        
        self.version_type_combo = QComboBox()
        self.version_type_combo.addItems(["Vanilla", "Forge", "Fabric"])
        self.version_type_combo.currentTextChanged.connect(self.update_versions_list)
        type_layout.addWidget(self.version_type_combo)
        
        layout.addLayout(type_layout)
        
        # Список версий
        self.versions_list = QListWidget()
        self.update_versions_list()
        layout.addWidget(self.versions_list)
        
        # Кнопки
        buttons_layout = QHBoxLayout()
        
        install_btn = QPushButton("⬇️ Установить выбранную версию")
        install_btn.clicked.connect(self.install_version)
        buttons_layout.addWidget(install_btn)
        
        cancel_btn = QPushButton("❌ Отменить")
        cancel_btn.clicked.connect(self.cancel_install)
        cancel_btn.setEnabled(False)
        self.cancel_install_btn = cancel_btn
        buttons_layout.addWidget(cancel_btn)
        
        layout.addLayout(buttons_layout)
        
        # Прогресс установки
        self.install_progress = QProgressBar()
        self.install_progress.setVisible(False)
        layout.addWidget(self.install_progress)
        
        self.tab_widget.addTab(page, "📚 Версии")
    
    def create_builds_tab(self):
        """Создание страницы сборок"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Заголовок
        title = QLabel("📦 Управление сборками")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #00adb5;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Информация о текущей сборке
        current_build_group = QGroupBox("Текущая сборка")
        current_layout = QVBoxLayout(current_build_group)

        self.current_build_label = QLabel("Не выбрана")
        self.current_build_label.setStyleSheet("font-weight: bold; color: #4CAF50;")
        current_layout.addWidget(self.current_build_label)

        layout.addWidget(current_build_group)

        # Список сборок
        self.builds_list = QListWidget()
        self.update_builds_list()
        self.builds_list.itemClicked.connect(self.on_build_selected)
        layout.addWidget(self.builds_list)
        
        # Кнопки управления
        buttons_layout = QHBoxLayout()
        
        create_btn = QPushButton("➕ Создать сборку")
        create_btn.clicked.connect(self.show_create_build_dialog)
        buttons_layout.addWidget(create_btn)
        
        delete_btn = QPushButton("🗑️ Удалить")
        delete_btn.clicked.connect(self.delete_build)
        buttons_layout.addWidget(delete_btn)

        activate_btn = QPushButton("✅ Активировать")
        activate_btn.clicked.connect(self.activate_build_from_list)
        buttons_layout.addWidget(activate_btn)
        
        add_mod_btn = QPushButton("📦 Добавить мод")
        add_mod_btn.clicked.connect(self.add_mod_to_selected_build)
        buttons_layout.addWidget(add_mod_btn)
        
        export_btn = QPushButton("📤 Экспорт")
        export_btn.clicked.connect(self.export_build)
        buttons_layout.addWidget(export_btn)
        
        import_btn = QPushButton("📥 Импорт")
        import_btn.clicked.connect(self.import_build)
        buttons_layout.addWidget(import_btn)
        
        layout.addLayout(buttons_layout)
        
        self.tab_widget.addTab(page, "📦 Сборки")
    

    def update_builds_combo(self):
        """Обновление комбобокса сборок на главной странице"""
        self.build_combo.clear()
        self.build_combo.addItem("-- Выберите сборку --", None)
        
        builds = self.build_manager.list_builds()
        for build in builds:
            display_text = f"{build['name']} ({build['version']})"
            if build.get('loader_type'):
                display_text += f" [{build['loader_type']}]"
            self.build_combo.addItem(display_text, build['name'])
    
    def activate_selected_build(self):
        """Активация выбранной сборки с главной страницы"""
        build_name = self.build_combo.currentData()
        if not build_name:
            QMessageBox.warning(self, "Ошибка", "Выберите сборку для активации!")
            return
        
        if self.build_manager.activate_build(build_name):
            self.add_log(f"Сборка '{build_name}' активирована", "INFO")
            QMessageBox.information(self, "Успех", f"Сборка '{build_name}' активирована!")
            
            # Обновляем версию в комбобоксе версий
            build_info = self.build_manager.get_build_info(build_name)
            if build_info:
                index = self.version_combo.findText(build_info['version'])
                if index >= 0:
                    self.version_combo.setCurrentIndex(index)
        else:
            QMessageBox.critical(self, "Ошибка", f"Не удалось активировать сборку '{build_name}'!")

    def create_settings_tab(self):
        """Создание страницы настроек (ВАШ СТАРЫЙ КОД)"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Заголовок
        title = QLabel("⚙️ Настройки лаунчера")
        title.setStyleSheet("font-size: 18px; font-weight: bold; color: #00adb5;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Настройки Minecraft
        mc_settings = QGroupBox("Настройки Minecraft")
        mc_layout = QGridLayout(mc_settings)
        
        mc_layout.addWidget(QLabel("Директория Minecraft:"), 0, 0)
        self.mc_dir_input = QLineEdit(self.minecraft_dir)
        mc_layout.addWidget(self.mc_dir_input, 0, 1)
        browse_btn = QPushButton("Обзор...")
        browse_btn.clicked.connect(self.browse_minecraft_dir)
        mc_layout.addWidget(browse_btn, 0, 2)
        
        mc_layout.addWidget(QLabel("Путь к Java:"), 1, 0)
        self.java_path_input = QLineEdit(self.config.get('Settings', 'java_path', 'java'))
        mc_layout.addWidget(self.java_path_input, 1, 1)
        
        layout.addWidget(mc_settings)
        
        # Настройки лаунчера
        launcher_settings = QGroupBox("Настройки лаунчера")
        launcher_layout = QVBoxLayout(launcher_settings)
        
        self.auto_save_check = QCheckBox("Автоматически сохранять настройки")
        self.auto_save_check.setChecked(True)
        launcher_layout.addWidget(self.auto_save_check)
        
        self.hide_on_launch_check = QCheckBox("Скрывать лаунчер при запуске игры")
        launcher_layout.addWidget(self.hide_on_launch_check)
        
        self.show_logs_check = QCheckBox("Показывать логи в реальном времени")
        self.show_logs_check.setChecked(True)
        launcher_layout.addWidget(self.show_logs_check)
        
        layout.addWidget(launcher_settings)
        
        # Кнопки действий
        buttons_widget = QWidget()
        buttons_layout = QHBoxLayout(buttons_widget)
        
        save_btn = QPushButton("💾 Сохранить настройки")
        save_btn.clicked.connect(self.save_settings)
        buttons_layout.addWidget(save_btn)
        
        sysinfo_btn = QPushButton("🖥️ Информация о системе")
        sysinfo_btn.clicked.connect(self.show_system_info)
        buttons_layout.addWidget(sysinfo_btn)
        
        reset_btn = QPushButton("🔄 Сбросить настройки")
        reset_btn.clicked.connect(self.reset_settings)
        buttons_layout.addWidget(reset_btn)
        
        layout.addWidget(buttons_widget)
        
        layout.addStretch()
        
        self.tab_widget.addTab(page, "⚙️ Настройки")
    
    


    def create_logs_tab(self):
        """Создание страницы с логами (ВАШ СТАРЫЙ КОД БЕЗ ИЗМЕНЕНИЙ)"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Заголовок
        title = QLabel("📋 Логи системы и Minecraft")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #00adb5;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)
        
        # Панель управления логами
        log_controls = QWidget()
        log_controls_layout = QHBoxLayout(log_controls)
        
        self.log_level_combo = QComboBox()
        self.log_level_combo.addItems(["Все", "INFO", "DEBUG", "WARNING", "ERROR", "MINECRAFT"])
        self.log_level_combo.currentTextChanged.connect(self.filter_logs)
        log_controls_layout.addWidget(QLabel("Фильтр:"))
        log_controls_layout.addWidget(self.log_level_combo)
        
        clear_btn = QPushButton("🗑️ Очистить логи")
        clear_btn.setObjectName("clear_logs")
        clear_btn.clicked.connect(self.clear_logs)
        log_controls_layout.addWidget(clear_btn)
        
        save_btn = QPushButton("💾 Сохранить логи")
        save_btn.setObjectName("save_logs")
        save_btn.clicked.connect(self.save_logs_to_file)
        log_controls_layout.addWidget(save_btn)
        
        refresh_btn = QPushButton("🔄 Обновить")
        refresh_btn.clicked.connect(self.refresh_logs)
        log_controls_layout.addWidget(refresh_btn)
        
        layout.addWidget(log_controls)
        
        # Поле для логов
        self.log_text = QTextEdit()
        self.log_text.setObjectName("log_text")
        self.log_text.setReadOnly(True)
        
        # Устанавливаем моноширинный шрифт для логов
        font = QFont("Consolas", 9)
        self.log_text.setFont(font)
        
        layout.addWidget(self.log_text)
        
        # Статус логов
        self.log_status_label = QLabel(f"Логов: 0")
        layout.addWidget(self.log_status_label)
        
        self.tab_widget.addTab(page, "📋 Логи")
    
    
    def load_styles(self):
        """Загрузка CSS стилей"""
        if os.path.exists("style.css"):
            with open("style.css", "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())
    
    def get_welcome_text(self):
        """Получение приветственного текста"""
        return f"""
        <div style='text-align: center;'>
            <h2 style='color: #00adb5;'>Minecraft Launcher VC-Team</h2>
            <p style='color: #eeeeee;'>Версия 2.3</p>
            <p style='color: #aaaaaa; font-size: 12px;'>
                Разработано командой VeCodis-Team<br>
                Быстрый и удобный запуск Minecraft
            </p>
        </div>
        """
    
    def add_log(self, message, level="INFO"):
        """Добавление лога в систему"""
        timestamp = datetime.now().strftime("%H:%M:%S")
    
        # Цвета для разных уровней логов
        colors = {
            "INFO": "#00adb5",
            "DEBUG": "#888888",
            "WARNING": "#ffaa00",
            "ERROR": "#ff4444",
            "MINECRAFT": "#4CAF50"
        }
    
        color = colors.get(level, "#ffffff")
        formatted_message = f"[{timestamp}] [{level}] {message}"
    
        # Сохраняем в список логов
        self.system_logs.append((formatted_message, level))
    
        # Всегда обновляем отображение логов (независимо от активной вкладки)
        # Используем QTimer для безопасного обновления из другого потока
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(0, self.update_log_display)
    
        # Также пишем в файл
        self.logger.log(message, level)
    
        # Выводим в консоль для отладки
        print(formatted_message)
    
    def update_log_display(self):
        """Обновление отображения логов"""
        if not hasattr(self, 'log_text'):
            return
    
        # Сохраняем текущую позицию прокрутки
        scrollbar = self.log_text.verticalScrollBar()
        at_bottom = scrollbar.value() == scrollbar.maximum()
    
        self.log_text.clear()
    
        filter_level = self.log_level_combo.currentText()
    
        filtered_logs = []
        for log_message, level in self.system_logs:
            if filter_level == "Все" or level == filter_level:
                filtered_logs.append((log_message, level))
    
        for log_message, level in filtered_logs[-1000:]:  # Показываем последние 1000 логов
            # Устанавливаем цвет в зависимости от уровня
            if level == "MINECRAFT":
                self.log_text.setTextColor(QColor("#4CAF50"))
            elif level == "ERROR":
                self.log_text.setTextColor(QColor("#ff4444"))
            elif level == "WARNING":
                self.log_text.setTextColor(QColor("#ffaa00"))
            elif level == "INFO":
                self.log_text.setTextColor(QColor("#00adb5"))
            else:
                self.log_text.setTextColor(QColor("#888888"))
        
            self.log_text.append(log_message)
    
        # Прокручиваем вниз только если до этого были внизу
        if at_bottom:
            cursor = self.log_text.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.log_text.setTextCursor(cursor)
    
        # Обновляем статус
        self.log_status_label.setText(f"Логов: {len(self.system_logs)} | Отфильтровано: {len(filtered_logs)}")
    
    def filter_logs(self):
        """Фильтрация логов"""
        self.update_log_display()
    
    def clear_logs(self):
        """Очистка логов"""
        reply = QMessageBox.question(self, 'Очистка логов',
                                   'Вы уверены, что хотите очистить все логи?',
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            self.system_logs.clear()
            self.update_log_display()
            self.add_log("Логи очищены", "INFO")
    
    def save_logs_to_file(self):
        """Сохранение логов в файл"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить логи", "logs.txt", "Текстовые файлы (*.txt);;Все файлы (*)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    for log_message, level in self.system_logs:
                        f.write(log_message + '\n')
                
                self.add_log(f"Логи сохранены в {file_path}", "INFO")
                QMessageBox.information(self, "Успех", f"Логи успешно сохранены в:\n{file_path}")
            except Exception as e:
                self.add_log(f"Ошибка сохранения логов: {str(e)}", "ERROR")
                QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить логи:\n{str(e)}")
    
    def refresh_logs(self):
        """Обновление логов"""
        self.update_log_display()
        self.add_log("Логи обновлены", "INFO")
    
    def browse_minecraft_dir(self):
        """Выбор директории Minecraft"""
        directory = QFileDialog.getExistingDirectory(self, "Выберите директорию Minecraft")
        if directory:
            self.mc_dir_input.setText(directory)
            self.minecraft_dir = directory
    
    # Методы для открытия папок
    def open_minecraft_dir(self):
        """Открыть папку Minecraft"""
        try:
            # Создаем директорию если не существует
            os.makedirs(self.minecraft_dir, exist_ok=True)
        
            # Проверяем, существует ли директория после создания
            if os.path.exists(self.minecraft_dir):
                self.add_log(f"Открытие папки Minecraft: {self.minecraft_dir}", "INFO")
                os.startfile(self.minecraft_dir)
            else:
                self.add_log(f"Не удалось создать папку: {self.minecraft_dir}", "ERROR")
                QMessageBox.critical(self, "Ошибка", 
                               f"Не удалось создать директорию Minecraft:\n{self.minecraft_dir}")
        except Exception as e:
            self.add_log(f"Ошибка открытия папки Minecraft: {str(e)}", "ERROR")
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть папку:\n{str(e)}")

    def open_mods_folder(self):
        """Открыть папку с модами"""
        mods_dir = os.path.join(self.minecraft_dir, "mods")
        try:
            os.makedirs(mods_dir, exist_ok=True)
            if os.path.exists(mods_dir):
                self.add_log(f"Открытие папки модов: {mods_dir}", "INFO")
                os.startfile(mods_dir)
            else:
                self.add_log(f"Не удалось создать папку модов", "ERROR")
        except Exception as e:
            self.add_log(f"Ошибка открытия папки модов: {str(e)}", "ERROR")
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть папку модов:\n{str(e)}")

    def open_resourcepacks_folder(self):
        """Открыть папку с ресурспаками"""
        rp_dir = os.path.join(self.minecraft_dir, "resourcepacks")
        try:
            os.makedirs(rp_dir, exist_ok=True)
            if os.path.exists(rp_dir):
                self.add_log(f"Открытие папки ресурспаков: {rp_dir}", "INFO")
                os.startfile(rp_dir)
            else:
                self.add_log(f"Не удалось создать папку ресурспаков", "ERROR")
        except Exception as e:
            self.add_log(f"Ошибка открытия папки ресурспаков: {str(e)}", "ERROR")
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть папку ресурспаков:\n{str(e)}")

    def open_shaders_folder(self):
        """Открыть папку с шейдерами"""
        shaders_dir = os.path.join(self.minecraft_dir, "shaderpacks")
        try:
            os.makedirs(shaders_dir, exist_ok=True)
            if os.path.exists(shaders_dir):
                self.add_log(f"Открытие папки шейдеров: {shaders_dir}", "INFO")
                os.startfile(shaders_dir)
            else:
                self.add_log(f"Не удалось создать папку шейдеров", "ERROR")
        except Exception as e:
            self.add_log(f"Ошибка открытия папки шейдеров: {str(e)}", "ERROR")
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть папку шейдеров:\n{str(e)}")

    def open_saves_folder(self):
        """Открыть папку с сохранениями"""
        saves_dir = os.path.join(self.minecraft_dir, "saves")
        try:
            os.makedirs(saves_dir, exist_ok=True)
            if os.path.exists(saves_dir):
                self.add_log(f"Открытие папки сохранений: {saves_dir}", "INFO")
                os.startfile(saves_dir)
            else:
                self.add_log(f"Не удалось создать папку сохранений", "ERROR")
        except Exception as e:
            self.add_log(f"Ошибка открытия папки сохранений: {str(e)}", "ERROR")
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть папку сохранений:\n{str(e)}")

    def open_minecraft_logs(self):
        """Открыть папку с логами Minecraft"""
        logs_dir = os.path.join(self.minecraft_dir, "logs")
        latest_log = os.path.join(logs_dir, "latest.log")
    
        try:
            # Создаем директорию логов если не существует
            os.makedirs(logs_dir, exist_ok=True)
        
            if os.path.exists(latest_log):
                self.add_log(f"Открытие логов Minecraft: {latest_log}", "INFO")
                os.startfile(latest_log)
            else:
                self.add_log("Логи Minecraft не найдены", "WARNING")
            
                # Создаем пустой файл логов
                with open(latest_log, 'w', encoding='utf-8') as f:
                    f.write("# Логи Minecraft будут здесь после запуска игры\n")
            
                QMessageBox.information(self, "Информация", 
                                  "Логи Minecraft еще не созданы.\n"
                                  "Запустите игру хотя бы один раз.\n"
                                  f"Файл создан: {latest_log}")
        except Exception as e:
            self.add_log(f"Ошибка открытия логов Minecraft: {str(e)}", "ERROR")
            QMessageBox.critical(self, "Ошибка", f"Не удалось открыть логи Minecraft:\n{str(e)}")
    
    def show_system_info(self):
        """Показать информацию о системе"""
        try:
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage(self.minecraft_dir)
            
            info = f"""
            <h3>Системная информация</h3>
            <b>ОС:</b> {platform.system()} {platform.release()}<br>
            <b>Архитектура:</b> {platform.architecture()[0]}<br>
            <b>Процессор:</b> {platform.processor() or 'Неизвестно'}<br>
            <b>Память ОЗУ:</b> {mem.total // (1024**3)} ГБ (свободно: {mem.available // (1024**3)} ГБ)<br>
            <b>Диск:</b> {disk.total // (1024**3)} ГБ (свободно: {disk.free // (1024**3)} ГБ)<br>
            <b>Python:</b> {platform.python_version()}<br>
            <b>Директория Minecraft:</b> {os.path.abspath(self.minecraft_dir)}
            """
            
            QMessageBox.information(self, "Информация о системе", info)
            self.add_log("Показана информация о системе", "INFO")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось получить информацию о системе:\n{str(e)}")
            self.add_log(f"Ошибка получения системной информации: {str(e)}", "ERROR")
    
    def save_settings(self):
        """Сохранение настроек"""
        try:
            self.config.set('Player', 'username', self.username_input.text())
            self.config.set('Player', 'version', self.version_combo.currentText())
            self.config.set('Settings', 'ram', self.ram_combo.currentText())
            self.config.set('Settings', 'java_path', self.java_path_input.text())
            self.config.set('Settings', 'minecraft_dir', self.minecraft_dir)
            
            QMessageBox.information(self, "Сохранено", "Настройки успешно сохранены!")
            self.add_log("Настройки сохранены", "INFO")
            
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить настройки:\n{str(e)}")
            self.add_log(f"Ошибка сохранения настроек: {str(e)}", "ERROR")
    
    def reset_settings(self):
        """Сброс настроек к значениям по умолчанию"""
        reply = QMessageBox.question(self, 'Сброс настроек',
                                   'Вы уверены, что хотите сбросить все настройки?\n'
                                   'Это действие нельзя отменить.',
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        
        if reply == QMessageBox.StandardButton.Yes:
            self.config = ConfigManager()
            self.minecraft_dir = self.config.get('Settings', 'minecraft_dir', './.minecraft')
            
            # Обновляем UI
            self.username_input.setText(self.config.get('Player', 'username', 'Player'))
            
            index = self.version_combo.findText(self.config.get('Player', 'version', '1.20.1'))
            if index >= 0:
                self.version_combo.setCurrentIndex(index)
            
            index = self.ram_combo.findText(self.config.get('Settings', 'ram', '4096M'))
            if index >= 0:
                self.ram_combo.setCurrentIndex(index)
            
            self.java_path_input.setText(self.config.get('Settings', 'java_path', 'java'))
            self.mc_dir_input.setText(self.minecraft_dir)
            
            self.add_log("Настройки сброшены к значениям по умолчанию", "INFO")
            QMessageBox.information(self, "Сброс настроек", "Настройки успешно сброшены!")
    
    def auto_launch(self):
        """Автоматический запуск с аргументами командной строки"""
        version = self.args.version or self.config.get('Player', 'version', '1.20.1')
        username = self.args.username or self.config.get('Player', 'username', 'Player')
        ram = self.args.ram or self.config.get('Settings', 'ram', '4096M')
        
        if self.args.directory:
            self.minecraft_dir = self.args.directory
            self.config.set('Settings', 'minecraft_dir', self.minecraft_dir)
        
        # Обновляем UI
        index = self.version_combo.findText(version)
        if index >= 0:
            self.version_combo.setCurrentIndex(index)
        
        self.username_input.setText(username)
        
        index = self.ram_combo.findText(ram)
        if index >= 0:
            self.ram_combo.setCurrentIndex(index)
        
        # Добавляем лог
        self.add_log(f"Автозапуск Minecraft с аргументами командной строки", "INFO")
        
        # Запускаем
        self.launch_game()
    
    def update_progress(self, value, maximum, text):
        """Обновление прогресса"""
        self.progress_bar.setMaximum(maximum)
        self.progress_bar.setValue(value)
    
    def update_status(self, text):
        """Обновление статуса"""
        self.status_label.setText(text)
    
    def on_launch_finished(self, success, message):
        """Завершение запуска"""
        self.play_button.setEnabled(True)
        self.play_button.setText("🚀 ЗАПУСТИТЬ MINECRAFT")
        self.progress_bar.setVisible(False)
        
        if success:
            self.status_label.setText("✅ Minecraft завершил работу")
            self.status_label.setStyleSheet("color: #4CAF50; font-weight: bold;")
        else:
            self.status_label.setText("❌ " + message)
            self.status_label.setStyleSheet("color: #ff4444; font-weight: bold;")
        
        # Показываем лаунчер обратно если был скрыт
        if self.hide_on_launch_check.isChecked():
            self.show()
            self.raise_()
            self.activateWindow()
            self.add_log("Лаунчер показан", "INFO")
    
    def update_versions_list(self):
        """Обновление списка версий (с динамическим получением)"""
        self.versions_list.clear()
        version_type = self.version_type_combo.currentText().lower()
        
        if version_type == 'vanilla':
            versions = self.version_manager.get_vanilla_versions()
            for version in versions[:20]:  # Показываем только 20 последних
                self.versions_list.addItem(f"{version} (Vanilla)")
            
            if len(versions) > 20:
                self.versions_list.addItem(f"... и еще {len(versions) - 20} версий")
                
        elif version_type == 'forge':
            try:
                versions = self.version_manager.get_forge_versions()
                # Сортируем от новых к старым
                for version in versions[:30]:  # Ограничиваем 30 версиями
                    self.versions_list.addItem(version)
            except Exception as e:
                self.versions_list.addItem(f"Ошибка загрузки: {str(e)}")
                
        elif version_type == 'fabric':
            try:
                # Получаем версии Minecraft с поддержкой Fabric
                mc_versions = []
                for version_info in self.version_manager.get_all_minecraft_versions():
                    if version_info['stable']:  # Только стабильные
                        mc_versions.append(version_info['version'])
                
                for version in mc_versions[:20]:
                    self.versions_list.addItem(f"{version} (Fabric)")
            except Exception as e:
                self.versions_list.addItem(f"Ошибка загрузки: {str(e)}")
    
    def install_version(self):
        """Установка выбранной версии"""
        current_item = self.versions_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Ошибка", "Выберите версию для установки!")
            return
        
        version_str = current_item.text()
        
        # Парсим информацию о версии
        version_info = {}
        if "forge" in version_str.lower():
            parts = version_str.split("-")
            if len(parts) >= 3:
                version_info = {
                    'version': parts[0],
                    'loader_type': 'forge',
                    'loader_version': parts[2]
                }
        elif "fabric" in version_str.lower():
            parts = version_str.split("-")
            if len(parts) >= 3:
                version_info = {
                    'version': parts[0],
                    'loader_type': 'fabric',
                    'loader_version': parts[2]
                }
        else:
            version_info = {
                'version': version_str.split(" (")[0],
                'loader_type': 'vanilla'
            }
        
        self.add_log(f"Начало установки версии: {version_str}", "INFO")
        
        # Создаем поток установки
        self.install_thread = InstallThread(version_info, self.minecraft_dir, self)
        self.install_thread.progress_update.connect(self.update_install_progress)
        self.install_thread.status_update.connect(self.update_status)
        self.install_thread.log_update.connect(self.add_log)
        self.install_thread.finished.connect(self.on_install_finished)
        
        self.install_progress.setVisible(True)
        self.install_progress.setValue(0)
        self.cancel_install_btn.setEnabled(True)
        self.install_thread.start()
    
    def update_install_progress(self, value, maximum, text):
        """Обновление прогресса установки"""
        self.install_progress.setMaximum(maximum)
        self.install_progress.setValue(value)
    
    def on_install_finished(self, success, message):
        """Завершение установки"""
        self.install_progress.setVisible(False)
        self.cancel_install_btn.setEnabled(False)
        
        if success:
            self.add_log(message, "INFO")
            QMessageBox.information(self, "Успех", message)
        else:
            self.add_log(message, "ERROR")
            QMessageBox.critical(self, "Ошибка", message)
    
    def install_minecraft_version(self, version):
        """Установка версии Minecraft"""
        try:
            self.add_log(f"Начало установки Minecraft {version}", "INFO")
        
            # Запускаем установку в отдельном потоке
            version_info = {
                'version': version,
                'loader_type': 'vanilla'
            }
        
            self.install_thread = InstallThread(version_info, self.minecraft_dir, self)
            self.install_thread.progress_update.connect(self.update_install_progress)
            self.install_thread.status_update.connect(self.update_status)
            self.install_thread.log_update.connect(self.add_log)
            self.install_thread.finished.connect(self.on_minecraft_install_finished)

            self.install_thread.start()
        
        except Exception as e:
            self.add_log(f"Ошибка запуска установки Minecraft: {str(e)}", "ERROR")
            QMessageBox.critical(self, "Ошибка", f"Не удалось начать установку:\n{str(e)}")

    def on_minecraft_install_finished(self, success, message):
        """Завершение установки Minecraft"""
        if success:
            self.add_log(f"Minecraft успешно установлен", "INFO")
            QMessageBox.information(self, "Успех", message + "\nТеперь можно запустить игру.")
        else:
            self.add_log(f"Ошибка установки: {message}", "ERROR")
            QMessageBox.critical(self, "Ошибка", message)

    def cancel_install(self):
        """Отмена установки"""
        if self.install_thread and self.install_thread.isRunning():
            self.install_thread.is_cancelled = True
            self.install_thread.terminate()
            self.add_log("Установка отменена пользователем", "INFO")
            self.install_progress.setVisible(False)
            self.cancel_install_btn.setEnabled(False)
    
    def update_builds_list(self):
        """Обновление списка сборок"""
        self.builds_list.clear()
        builds = self.build_manager.list_builds()
        for build in builds:
            loader_info = ""
            if build.get('loader_type'):
                loader_info = f" [{build['loader_type']}]"
            self.builds_list.addItem(f"{build['name']} ({build['version']}{loader_info})")
    
    def show_create_build_dialog(self):
        """Показать диалог создания сборки"""
        dialog = CreateBuildDialog(self.version_manager, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            build_data = dialog.get_build_data()
            
            if not build_data['name']:
                QMessageBox.warning(self, "Ошибка", "Введите название сборки!")
                return
            
            build_info = self.build_manager.create_build(
                name=build_data['name'],
                version=build_data['version'],
                loader_type=build_data['loader_type'],
                loader_version=build_data['loader_version']
            )
            
            if build_info:
                self.update_builds_list()
                self.add_log(f"Создана сборка: {build_data['name']} ({build_data['version']})", "INFO")
                QMessageBox.information(self, "Успех", f"Сборка '{build_data['name']}' создана!")
    
    def delete_build(self):
        """Удаление сборки"""
        current_item = self.builds_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Ошибка", "Выберите сборку для удаления!")
            return
        
        build_name = current_item.text().split(" (")[0]
        
        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Вы уверены, что хотите удалить сборку '{build_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            if self.build_manager.delete_build(build_name):
                self.update_builds_list()
                self.add_log(f"Удалена сборка: {build_name}", "INFO")
                QMessageBox.information(self, "Успех", f"Сборка '{build_name}' удалена!")
            else:
                QMessageBox.critical(self, "Ошибка", f"Не удалось удалить сборку '{build_name}'!")
    
    def on_build_selected(self, item):
        """Обработка выбора сборки из списка"""
        build_name = item.text().split(" (")[0]
        build_info = self.build_manager.get_build_info(build_name)
    
        if build_info:
            # Используем get() с значениями по умолчанию для избежания KeyError
            mods_count = len(build_info.get('mods', []))
            resourcepacks_count = len(build_info.get('resourcepacks', []))
            loader_type = build_info.get('loader_type', 'Vanilla')
            created_at = build_info.get('created_at', 'Неизвестно')

            # Обрезаем дату если она слишком длинная
            if created_at and len(created_at) > 10:
                created_at = created_at[:10]
        
            info_text = f"""
            <b>Название:</b> {build_info.get('name', build_name)}<br>
            <b>Версия:</b> {build_info.get('version', 'Неизвестно')}<br>
            <b>Тип:</b> {loader_type}<br>
            <b>Создана:</b> {created_at}<br>
            <b>Моды:</b> {mods_count}<br>
            <b>Ресурспаки:</b> {resourcepacks_count}
            """
            self.current_build_label.setText(info_text)
        else:
            self.current_build_label.setText(f"Не удалось загрузить информацию о сборке '{build_name}'")
    
    def activate_build_from_list(self):
        """Активация сборки из списка на вкладке сборок"""
        current_item = self.builds_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Ошибка", "Выберите сборку для активации!")
            return
        
        build_name = current_item.text().split(" (")[0]
        
        if self.build_manager.activate_build(build_name):
            self.add_log(f"Сборка '{build_name}' активирована", "INFO")
            QMessageBox.information(self, "Успех", f"Сборка '{build_name}' активирована!")
            
            # Обновляем версию в комбобоксе на главной странице
            build_info = self.build_manager.get_build_info(build_name)
            if build_info:
                index = self.version_combo.findText(build_info['version'])
                if index >= 0:
                    self.version_combo.setCurrentIndex(index)
        else:
            QMessageBox.critical(self, "Ошибка", f"Не удалось активировать сборку '{build_name}'!")
    
    def add_mod_to_selected_build(self):
        """Добавление мода в выбранную сборку"""
        current_item = self.builds_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Ошибка", "Выберите сборку!")
            return
        
        build_name = current_item.text().split(" (")[0]
        
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите файл мода", 
            "", 
            "JAR Files (*.jar);;All Files (*)"
        )
        
        if file_path:
            if self.build_manager.add_mod_to_build(build_name, file_path):
                self.add_log(f"Мод добавлен в сборку '{build_name}'", "INFO")
                QMessageBox.information(self, "Успех", "Мод успешно добавлен в сборку!")
                self.update_builds_list()
            else:
                QMessageBox.critical(self, "Ошибка", "Не удалось добавить мод!")

    def export_build(self):
        """Экспорт сборки"""
        current_item = self.builds_list.currentItem()
        if not current_item:
            QMessageBox.warning(self, "Ошибка", "Выберите сборку для экспорта!")
            return
    
        build_name = current_item.text().split(" (")[0]
    
        # Предлагаем выбрать место для сохранения
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Экспорт сборки",
            f"{build_name}.zip",
            "ZIP Files (*.zip);;All Files (*)"
        )
    
        if file_path:
            try:
                # Экспортируем сборку через BuildManager
                if self.build_manager.export_build(build_name, file_path):
                    self.add_log(f"Сборка '{build_name}' экспортирована в {file_path}", "INFO")
                    QMessageBox.information(self, "Успех", f"Сборка '{build_name}' успешно экспортирована!")
                else:
                    QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать сборку '{build_name}'!")
            except Exception as e:
                self.add_log(f"Ошибка экспорта сборки: {str(e)}", "ERROR")
                QMessageBox.critical(self, "Ошибка", f"Не удалось экспортировать сборку:\n{str(e)}")

    def import_build(self):
        """Импорт сборки"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Импорт сборки",
            "",
            "ZIP Files (*.zip);;All Files (*)"
        )
    
        if file_path:
            try:
                # Импортируем сборку через BuildManager
                if self.build_manager.import_build(file_path):
                    self.update_builds_list()
                    self.add_log(f"Сборка импортирована из {file_path}", "INFO")
                    QMessageBox.information(self, "Успех", "Сборка успешно импортирована!")
                else:
                    QMessageBox.critical(self, "Ошибка", "Не удалось импортировать сборку!")
            except Exception as e:
                self.add_log(f"Ошибка импорта сборки: {str(e)}", "ERROR")
                QMessageBox.critical(self, "Ошибка", f"Не удалось импортировать сборку:\n{str(e)}")
    
    def launch_game(self):
        """Запуск игры с учетом активной сборки"""
        version = self.version_combo.currentText()
        username = self.username_input.text().strip()
        ram = self.ram_combo.currentText()
    
        # Проверяем, есть ли активная сборка
        if self.build_manager.current_build:
            build_info = self.build_manager.get_build_info(self.build_manager.current_build)
            if build_info:
                # Используем версию из сборки
                version = build_info['version']
                self.add_log(f"Используется сборка: {build_info['name']} ({version})", "INFO")
            
                # Проверяем, установлена ли эта версия
                version_dir = os.path.join(self.minecraft_dir, "versions", version)
            
                if not os.path.exists(version_dir):
                    self.add_log(f"Версия {version} не установлена", "WARNING")
                    reply = QMessageBox.question(
                        self, "Версия не установлена",
                        f"Версия Minecraft {version} не установлена.\n"
                        f"Установить её сейчас?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    )
                
                    if reply == QMessageBox.StandardButton.Yes:
                        self.install_minecraft_version(version)
                        return
                    else:
                        return
    
        if not version:
            QMessageBox.warning(self, "Предупреждение", "Выберите версию Minecraft!")
            return
    
        if not username:
            username = generate_username()[0]
            self.username_input.setText(username)
    
        # Обновляем конфиг
        self.config.set('Player', 'username', username)
        self.config.set('Player', 'version', version)
        self.config.set('Settings', 'ram', ram)
        self.config.save_config()
    
        # Добавляем лог о начале запуска
        self.add_log(f"Запуск Minecraft {version} от имени {username} с {ram} RAM", "INFO")
    
        # Скрываем лаунчер если выбрано
        if hasattr(self, 'hide_on_launch_check') and self.hide_on_launch_check.isChecked():
            self.hide()
            self.add_log("Лаунчер скрыт", "INFO")
    
        # Запускаем поток
        self.launch_thread = LaunchThread(
            version=version,
            username=username,
            minecraft_dir=self.minecraft_dir,
            ram=ram,
            java_path=self.java_path_input.text()
        )
    
        self.launch_thread.progress_update.connect(self.update_progress)
        self.launch_thread.status_update.connect(self.update_status)
        self.launch_thread.log_update.connect(self.add_log)
        self.launch_thread.finished.connect(self.on_launch_finished)
    
        self.play_button.setEnabled(False)
        self.play_button.setText("🚀 ЗАПУСК...")
        self.progress_bar.setVisible(True)
        self.status_label.setText("Подготовка к запуску...")
    
        self.launch_thread.start()

def main():
    """Точка входа в программу"""
    # Парсим аргументы
    args = parse_arguments()
    
    # Создаем приложение
    app = QApplication(sys.argv)
    
    # Устанавливаем темную тему по умолчанию
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(26, 26, 46))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(238, 238, 238))
    palette.setColor(QPalette.ColorRole.Base, QColor(34, 40, 49))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(34, 40, 49))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(34, 40, 49))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(238, 238, 238))
    palette.setColor(QPalette.ColorRole.Text, QColor(238, 238, 238))
    palette.setColor(QPalette.ColorRole.Button, QColor(22, 36, 71))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(238, 238, 238))
    palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Link, QColor(0, 173, 181))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(0, 173, 181))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(34, 40, 49))
    app.setPalette(palette)
    
    # Иконка приложения
    app_icon = QIcon(os.path.join(TEXTURE_DIR, "i.png"))
    app.setWindowIcon(app_icon)
    
    # Создаем и показываем лаунчер
    launcher = MinecraftLauncher(args)
    launcher.show()
    
    # Запускаем приложение
    sys.exit(app.exec())

if __name__ == "__main__":
    main()