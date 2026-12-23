"""
Minecraft Launcher VC-Team
Версия: 2.1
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
from datetime import datetime
from uuid import uuid1
from subprocess import Popen, run, CalledProcessError, PIPE
import subprocess
from random_username.generate import generate_username

# Импорты Qt
from PyQt6.QtCore import QThread, pyqtSignal, QSize, QUrl, QRect, QCoreApplication, QMetaObject, Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QLineEdit, QComboBox, QProgressBar,
    QPushButton, QApplication, QMainWindow, QStackedWidget, QGroupBox,
    QTextEdit, QCheckBox, QMessageBox, QHBoxLayout, QGridLayout, QPlainTextEdit,
    QFileDialog
)
from PyQt6.QtGui import QColor, QPalette, QFont, QPixmap, QIcon, QTextCursor, QFontDatabase

# Импорты Minecraft
from minecraft_launcher_lib.install import install_minecraft_version
from minecraft_launcher_lib.command import get_minecraft_command

# Константы
TEXTURE_DIR = "Texture"
DEFAULT_RAM_OPTIONS = ["1024M", "2048M", "3072M", "4096M", "5120M", "6144M", "8192M", "10240M", "16384M"]
VERSIONS = [
    "1.21", "1.20.4", "1.20.1", "1.19.4", "1.19.2", "1.18.2", "1.17.1", "1.16.5",
    "1.15.2", "1.14.4", "1.13.2", "1.12.2", "1.11.2", "1.10.2", "1.9.4", "1.8.9",
    "1.7.10", "1.6.4", "1.5.2", "1.4.7", "1.3.2", "1.2.5", "1.1", "1.0"
]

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
    """Класс для логирования"""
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

class LaunchThread(QThread):
    """Поток для запуска Minecraft"""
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
                'launcherVersion': '2.1'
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
                stdout=Popen.PIPE,
                stderr=Popen.STDOUT,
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

class MinecraftLauncher(QMainWindow):
    """Основное окно лаунчера"""
    
    def __init__(self, args=None):
        super().__init__()
        self.args = args or parse_arguments()
        self.config = ConfigManager()
        self.minecraft_dir = self.config.get('Settings', 'minecraft_dir', '/.minecraft')
        self.launch_thread = None
        self.logger = MinecraftLogger()
        self.system_logs = []  # Для хранения системных логов
        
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
        self.setWindowTitle('Minecraft Launcher - VC-Team v2.1')
        self.setFixedSize(900, 700)  # Увеличил высоту для логов
        
        # Центральный виджет
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Основной layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(5, 5, 5, 5)
        main_layout.setSpacing(5)
        
        # Панель навигации
        nav_widget = self.create_navigation_bar()
        main_layout.addWidget(nav_widget)
        
        # Stacked Widget для страниц
        self.stacked_widget = QStackedWidget()
        main_layout.addWidget(self.stacked_widget)
        
        # Создаем страницы
        self.create_main_page()
        self.create_settings_page()
        self.create_logs_page()
        
        # Устанавливаем первую страницу
        self.stacked_widget.setCurrentIndex(0)
    
    def create_navigation_bar(self):
        """Создание панели навигации"""
        nav_widget = QWidget()
        nav_widget.setObjectName("nav_background")
        nav_widget.setFixedHeight(50)
        nav_layout = QHBoxLayout(nav_widget)
        nav_layout.setContentsMargins(10, 5, 10, 5)
        
        # Профиль
        profile_widget = QWidget()
        profile_layout = QHBoxLayout(profile_widget)
        profile_layout.setSpacing(5)
        
        self.profile_icon = QLabel()
        icon_path = os.path.join(TEXTURE_DIR, "i.png")
        if os.path.exists(icon_path):
            self.profile_icon.setPixmap(QPixmap(icon_path).scaled(32, 32))
        self.profile_icon.setObjectName("Icon_Profile")
        profile_layout.addWidget(self.profile_icon)
        
        self.profile_name = QLabel(self.config.get('Profile', 'username', 'Player'))
        self.profile_name.setObjectName("UName_Profile")
        profile_layout.addWidget(self.profile_name)
        
        nav_layout.addWidget(profile_widget)
        nav_layout.addStretch()
        
        # Кнопки навигации
        self.nav_buttons = []
        pages = [
            ("🎮 Игра", self.show_main_page),
            ("⚙️ Настройки", self.show_settings_page),
            ("📋 Логи", self.show_logs_page)
        ]
        
        for text, callback in pages:
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.clicked.connect(callback)
            btn.setMinimumWidth(100)
            nav_layout.addWidget(btn)
            self.nav_buttons.append(btn)
        
        self.nav_buttons[0].setChecked(True)
        
        return nav_widget
    
    def create_main_page(self):
        """Создание главной страницы"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Верхняя часть - приветствие и управление
        top_widget = QWidget()
        top_layout = QHBoxLayout(top_widget)
        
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
        self.version_combo.addItems(VERSIONS)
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
        
        self.stacked_widget.addWidget(page)
    
    def create_settings_page(self):
        """Создание страницы настроек"""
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
        
        self.stacked_widget.addWidget(page)
    
    def create_logs_page(self):
        """Создание страницы с логами"""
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
        
        self.stacked_widget.addWidget(page)
    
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
            <p style='color: #eeeeee;'>Версия 2.1</p>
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
        
        # Обновляем на странице логов если она активна
        if self.stacked_widget.currentIndex() == 2:  # Страница логов
            self.update_log_display()
        
        # Также пишем в файл
        self.logger.log(message, level)
        
        # Выводим в консоль для отладки
        print(formatted_message)
    
    def update_log_display(self):
        """Обновление отображения логов"""
        if not hasattr(self, 'log_text'):
            return
        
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
        
        # Прокручиваем вниз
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
    
    def show_main_page(self):
        """Показать главную страницу"""
        self.stacked_widget.setCurrentIndex(0)
        self.update_nav_buttons(0)
    
    def show_settings_page(self):
        """Показать страницу настроек"""
        self.stacked_widget.setCurrentIndex(1)
        self.update_nav_buttons(1)
    
    def show_logs_page(self):
        """Показать страницу логов"""
        self.stacked_widget.setCurrentIndex(2)
        self.update_nav_buttons(2)
        self.update_log_display()
    
    def update_nav_buttons(self, index):
        """Обновление состояния кнопок навигации"""
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)
    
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
    
    def launch_game(self):
        """Запуск игры"""
        if self.launch_thread and self.launch_thread.isRunning():
            QMessageBox.warning(self, "Предупреждение", "Игра уже запускается!")
            return
        
        version = self.version_combo.currentText()
        username = self.username_input.text().strip()
        ram = self.ram_combo.currentText()
        
        if not version:
            QMessageBox.warning(self, "Предупреждение", "Выберите версию Minecraft!")
            return
        
        # Генерируем имя если не указано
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
        if self.hide_on_launch_check.isChecked():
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