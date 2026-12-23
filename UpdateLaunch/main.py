import os
import sys
import json
import requests
import webbrowser
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QLabel, QProgressBar, QPushButton, QComboBox, QLineEdit, 
                            QMessageBox, QListWidget, QStackedWidget, QFileDialog, 
                            QTabWidget, QFrame, QInputDialog)
from PyQt6.QtCore import QThread, pyqtSignal, Qt, QUrl, QSize
from PyQt6.QtGui import QDesktopServices, QPixmap, QIcon, QFont
from minecraft_launcher_lib.install import install_minecraft_version
from minecraft_launcher_lib.command import get_minecraft_command
from minecraft_launcher_lib import (forge, fabric, utils)
from uuid import uuid1
from random_username.generate import generate_username
import configparser

class ModManager(QThread):
    progress_update = pyqtSignal(int, int, str)
    operation_finished = pyqtSignal(bool, str)

    def __init__(self, operation, minecraft_dir, mod_data=None):
        super().__init__()
        self.operation = operation
        self.minecraft_dir = minecraft_dir
        self.mod_data = mod_data

    def run(self):
        try:
            mods_dir = os.path.join(self.minecraft_dir, "mods")
            os.makedirs(mods_dir, exist_ok=True)

            if self.operation == "install":
                mod_path = self.mod_data["path"]
                mod_name = os.path.basename(mod_path)
                dest_path = os.path.join(mods_dir, mod_name)
                
                self.progress_update.emit(0, 100, f"Установка {mod_name}...")
                with open(mod_path, "rb") as src, open(dest_path, "wb") as dst:
                    dst.write(src.read())
                self.operation_finished.emit(True, f"{mod_name} успешно установлен!")

            elif self.operation == "remove":
                mod_name = self.mod_data["name"]
                mod_path = os.path.join(mods_dir, mod_name)
                
                self.progress_update.emit(0, 100, f"Удаление {mod_name}...")
                if os.path.exists(mod_path):
                    os.remove(mod_path)
                    self.operation_finished.emit(True, f"{mod_name} удален!")
                else:
                    self.operation_finished.emit(False, f"{mod_name} не найден!")

            elif self.operation == "download":
                mod_url = self.mod_data["url"]
                mod_name = os.path.basename(mod_url)
                dest_path = os.path.join(mods_dir, mod_name)
                
                self.progress_update.emit(0, 100, f"Загрузка {mod_name}...")
                response = requests.get(mod_url, stream=True)
                total_size = int(response.headers.get('content-length', 0))
                downloaded = 0
                
                with open(dest_path, "wb") as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            progress = int(downloaded / total_size * 100)
                            self.progress_update.emit(progress, 100, 
                                                    f"Загрузка {mod_name}: {downloaded/1024/1024:.1f}MB/{total_size/1024/1024:.1f}MB")
                
                self.operation_finished.emit(True, f"{mod_name} успешно загружен!")

        except Exception as e:
            self.operation_finished.emit(False, f"Ошибка: {str(e)}")

class MinecraftLauncher(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Minecraft Launcher")
        self.setMinimumSize(900, 600)
        self.setWindowIcon(QIcon("icon.png"))
        
        # Конфигурация
        self.config = configparser.ConfigParser()
        self.minecraft_dir = os.path.join(os.getcwd(), ".minecraft")
        self.load_config()
        
        # UI
        self.init_ui()
        self.setup_mods_tab()
        self.setup_skin_tab()
        
        # Стиль TLauncher
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2d2d2d;
            }
            QLabel {
                color: #ffffff;
            }
            QPushButton {
                background-color: #3a3a3a;
                color: white;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #2a2a2a;
            }
            QComboBox, QLineEdit {
                background-color: #3a3a3a;
                color: white;
                border: 1px solid #555;
                padding: 5px;
            }
            QListWidget {
                background-color: #3a3a3a;
                color: white;
                border: 1px solid #555;
            }
            QProgressBar {
                border: 1px solid #555;
                border-radius: 3px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                width: 10px;
            }
            QTabWidget::pane {
                border: 1px solid #444;
                background: #3a3a3a;
            }
            QTabBar::tab {
                background: #3a3a3a;
                color: white;
                padding: 8px;
                border: 1px solid #444;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background: #2d2d2d;
                border-bottom: 2px solid #4CAF50;
            }
        """)

    def load_config(self):
        if not os.path.exists("launcher.ini"):
            self.config["DEFAULT"] = {
                "version": "1.20.1",
                "username": "Player",
                "memory": "4G",
                "mod_loader": "vanilla",
                "loader_version": "",
                "skin": "default"
            }
            with open("launcher.ini", "w") as f:
                self.config.write(f)
        else:
            self.config.read("launcher.ini")

    def save_config(self):
        with open("launcher.ini", "w") as f:
            self.config.write(f)

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        # Верхняя панель
        top_panel = QFrame()
        top_panel.setFrameShape(QFrame.Shape.StyledPanel)
        top_layout = QHBoxLayout(top_panel)
        
        # Логотип
        logo = QLabel()
        logo.setPixmap(QPixmap("logo.png").scaled(150, 150, Qt.AspectRatioMode.KeepAspectRatio))
        top_layout.addWidget(logo)
        
        # Информация о пользователе
        user_info = QVBoxLayout()
        self.username_label = QLabel(self.config["DEFAULT"].get("username", "Player"))
        self.username_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        user_info.addWidget(self.username_label)
        
        # Кнопка смены скина
        change_skin_btn = QPushButton("Изменить скин")
        change_skin_btn.clicked.connect(self.change_skin)
        user_info.addWidget(change_skin_btn)
        top_layout.addLayout(user_info)
        
        main_layout.addWidget(top_panel)

        # Вкладки
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # Вкладка запуска
        self.launch_tab = QWidget()
        self.tabs.addTab(self.launch_tab, "Играть")
        self.setup_launch_tab()

        # Вкладка модов
        self.mods_tab = QWidget()
        self.tabs.addTab(self.mods_tab, "Моды")

        # Вкладка настроек
        self.settings_tab = QWidget()
        self.tabs.addTab(self.settings_tab, "Настройки")
        self.setup_settings_tab()

        # Статус бар
        self.status_bar = QLabel("Готов к работе")
        self.status_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(self.status_bar)

        # Прогресс бар
        self.progress_bar = QProgressBar()
        self.progress_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_bar.setFormat("%p% - %v из %m")
        self.progress_bar.hide()
        main_layout.addWidget(self.progress_bar)

    def setup_launch_tab(self):
        layout = QVBoxLayout()
        self.launch_tab.setLayout(layout)

        # Выбор версии
        version_frame = QFrame()
        version_frame.setFrameShape(QFrame.Shape.StyledPanel)
        version_layout = QVBoxLayout(version_frame)
        
        self.version_combo = QComboBox()
        self.version_combo.addItems([
            "1.20.1", "1.19.4", "1.18.2", "1.17.1", 
            "1.16.5", "1.15.2", "1.14.4", "1.12.2"
        ])
        self.version_combo.setCurrentText(self.config["DEFAULT"].get("version", "1.20.1"))
        version_layout.addWidget(QLabel("Версия Minecraft:"))
        version_layout.addWidget(self.version_combo)
        layout.addWidget(version_frame)

        # Модлоадер
        loader_frame = QFrame()
        loader_frame.setFrameShape(QFrame.Shape.StyledPanel)
        loader_layout = QVBoxLayout(loader_frame)
        
        self.loader_combo = QComboBox()
        self.loader_combo.addItems(["Vanilla", "Forge", "Fabric", "OptiFine"])
        self.loader_combo.setCurrentText(
            self.config["DEFAULT"].get("mod_loader", "Vanilla").title()
        )
        loader_layout.addWidget(QLabel("Модлоадер:"))
        loader_layout.addWidget(self.loader_combo)

        # Версия модлоадера
        self.loader_version_combo = QComboBox()
        self.update_loader_versions()
        loader_layout.addWidget(QLabel("Версия модлоадера:"))
        loader_layout.addWidget(self.loader_version_combo)
        layout.addWidget(loader_frame)

        # Кнопка запуска
        self.launch_button = QPushButton("ИГРАТЬ")
        self.launch_button.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                font-size: 16px;
                padding: 10px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #66BB6A;
            }
            QPushButton:pressed {
                background-color: #388E3C;
            }
        """)
        self.launch_button.clicked.connect(self.launch_minecraft)
        layout.addWidget(self.launch_button)

        # Обновляем версии модлоадера при изменении
        self.loader_combo.currentTextChanged.connect(self.update_loader_versions)

    def setup_mods_tab(self):
        layout = QVBoxLayout()
        self.mods_tab.setLayout(layout)

        # Список модов
        self.mods_list = QListWidget()
        self.update_mods_list()
        layout.addWidget(QLabel("Установленные моды:"))
        layout.addWidget(self.mods_list)

        # Кнопки управления модами
        buttons_layout = QHBoxLayout()

        self.add_mod_button = QPushButton("Добавить мод")
        self.add_mod_button.clicked.connect(self.add_mod)
        buttons_layout.addWidget(self.add_mod_button)

        self.remove_mod_button = QPushButton("Удалить мод")
        self.remove_mod_button.clicked.connect(self.remove_mod)
        buttons_layout.addWidget(self.remove_mod_button)

        self.download_mod_button = QPushButton("Скачать OptiFine")
        self.download_mod_button.clicked.connect(self.download_optifine)
        buttons_layout.addWidget(self.download_mod_button)

        layout.addLayout(buttons_layout)

    def setup_settings_tab(self):
        layout = QVBoxLayout()
        self.settings_tab.setLayout(layout)

        # Настройки памяти
        memory_frame = QFrame()
        memory_frame.setFrameShape(QFrame.Shape.StyledPanel)
        memory_layout = QVBoxLayout(memory_frame)
        
        self.memory_combo = QComboBox()
        self.memory_combo.addItems(["1G", "2G", "3G", "4G", "6G", "8G"])
        self.memory_combo.setCurrentText(self.config["DEFAULT"].get("memory", "4G"))
        memory_layout.addWidget(QLabel("Выделенная память:"))
        memory_layout.addWidget(self.memory_combo)
        layout.addWidget(memory_frame)

        # Кнопка сохранения
        save_button = QPushButton("Сохранить настройки")
        save_button.clicked.connect(self.save_settings)
        layout.addWidget(save_button)

    def setup_skin_tab(self):
        # Вкладка для скинов (можно добавить позже)
        pass

    def update_loader_versions(self):
        self.loader_version_combo.clear()
        loader = self.loader_combo.currentText().lower()
        
        if loader == "vanilla":
            self.loader_version_combo.addItem("Нет")
            self.loader_version_combo.setEnabled(False)
        else:
            self.loader_version_combo.setEnabled(True)
            try:
                if loader == "forge":
                    versions = forge.list_forge_versions()
                elif loader == "fabric":
                    versions = fabric.get_all_minecraft_versions()
                elif loader == "optifine":
                    # Оптифайн версии (примерные)
                    versions = [
                        "1.20.1_HD_U_I6",
                        "1.19.4_HD_U_I5",
                        "1.18.2_HD_U_H9",
                        "1.17.1_HD_U_G9",
                        "1.16.5_HD_U_G8"
                    ]
                
                # Фильтруем версии для текущей версии Minecraft
                mc_version = self.version_combo.currentText()
                filtered_versions = [v for v in versions if mc_version in v]
                
                if not filtered_versions:
                    filtered_versions = versions[:10]
                
                self.loader_version_combo.addItems(filtered_versions)
                
                # Восстанавливаем сохраненную версию
                saved_version = self.config["DEFAULT"].get("loader_version", "")
                if saved_version and saved_version in filtered_versions:
                    self.loader_version_combo.setCurrentText(saved_version)
            except Exception as e:
                self.show_error(f"Ошибка получения версий {loader}: {str(e)}")

    def update_mods_list(self):
        self.mods_list.clear()
        mods_dir = os.path.join(self.minecraft_dir, "mods")
        
        if os.path.exists(mods_dir):
            for mod in os.listdir(mods_dir):
                if mod.endswith(".jar"):
                    self.mods_list.addItem(mod)

    def launch_minecraft(self):
        version = self.version_combo.currentText()
        username = self.config["DEFAULT"].get("username", "Player")
        loader = self.loader_combo.currentText().lower()
        loader_version = self.loader_version_combo.currentText() if loader != "vanilla" else ""
        memory = self.memory_combo.currentText()
        
        # Сохраняем настройки
        self.config["DEFAULT"]["version"] = version
        self.config["DEFAULT"]["mod_loader"] = loader
        self.config["DEFAULT"]["loader_version"] = loader_version
        self.config["DEFAULT"]["memory"] = memory
        self.save_config()

        # Подготовка параметров запуска
        options = {
            'username': username,
            'uuid': str(uuid1()),
            'token': '',
            'jvmArguments': [f"-Xmx{memory}"]
        }

        # Определяем версию для запуска
        if loader == "forge":
            version_to_launch = f"{version}-forge-{loader_version}"
        elif loader == "fabric":
            version_to_launch = f"{version}-fabric-{loader_version}"
        elif loader == "optifine":
            version_to_launch = version  # OptiFine устанавливается как мод
            options['jvmArguments'].append("-Dfml.ignoreInvalidMinecraftCertificates=true")
            options['jvmArguments'].append("-Dfml.ignorePatchDiscrepancies=true")
        else:
            version_to_launch = version

        # Запуск Minecraft
        try:
            self.progress_bar.show()
            self.status_bar.setText("Запуск Minecraft...")
            
            if loader == "optifine":
                # Для OptiFine сначала устанавливаем Forge
                forge_version = next((v for v in forge.list_forge_versions() if version in v), None)
                if forge_version:
                    forge.install_forge_version(forge_version, self.minecraft_dir)
                    version_to_launch = f"{version}-forge-{forge_version}"
            
            command = get_minecraft_command(
                version=version_to_launch,
                minecraft_directory=self.minecraft_dir,
                options=options
            )
            
            # Запускаем в отдельном процессе
            import subprocess
            subprocess.Popen(command, shell=True)
            
            self.status_bar.setText("Minecraft запущен!")
        except Exception as e:
            self.show_error(f"Ошибка запуска: {str(e)}")
        finally:
            self.progress_bar.hide()

    def add_mod(self):
        file_dialog = QFileDialog()
        file_dialog.setFileMode(QFileDialog.FileMode.ExistingFiles)
        file_dialog.setNameFilter("Mod files (*.jar *.zip)")
        
        if file_dialog.exec():
            files = file_dialog.selectedFiles()
            for file_path in files:
                self.start_mod_operation("install", {"path": file_path})

    def remove_mod(self):
        selected = self.mods_list.currentItem()
        if not selected:
            self.show_error("Выберите мод для удаления!")
            return
        
        mod_name = selected.text()
        self.start_mod_operation("remove", {"name": mod_name})

    def download_optifine(self):
        version = self.version_combo.currentText()
        optifine_versions = {
            "1.20.1": "https://optifine.net/adloadx?f=OptiFine_1.20.1_HD_U_I6.jar",
            "1.19.4": "https://optifine.net/adloadx?f=OptiFine_1.19.4_HD_U_I5.jar",
            "1.18.2": "https://optifine.net/adloadx?f=OptiFine_1.18.2_HD_U_H9.jar",
            "1.17.1": "https://optifine.net/adloadx?f=OptiFine_1.17.1_HD_U_G9.jar",
            "1.16.5": "https://optifine.net/adloadx?f=OptiFine_1.16.5_HD_U_G8.jar"
        }
        
        if version in optifine_versions:
            self.start_mod_operation("download", {"url": optifine_versions[version]})
        else:
            self.show_error(f"OptiFine не доступен для версии {version}")

    def change_skin(self):
        file_dialog = QFileDialog()
        file_dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        file_dialog.setNameFilter("Skin files (*.png)")
        
        if file_dialog.exec():
            skin_file = file_dialog.selectedFiles()[0]
            skin_dir = os.path.join(self.minecraft_dir, "skins")
            os.makedirs(skin_dir, exist_ok=True)
            
            try:
                with open(skin_file, "rb") as src, open(os.path.join(skin_dir, "skin.png"), "wb") as dst:
                    dst.write(src.read())
                self.config["DEFAULT"]["skin"] = "custom"
                self.save_config()
                self.show_info("Скин успешно изменен!")
            except Exception as e:
                self.show_error(f"Ошибка изменения скина: {str(e)}")

    def save_settings(self):
        self.config["DEFAULT"]["memory"] = self.memory_combo.currentText()
        self.save_config()
        self.show_info("Настройки сохранены!")

    def start_mod_operation(self, operation, mod_data):
        self.progress_bar.show()
        self.manager = ModManager(operation, self.minecraft_dir, mod_data)
        self.manager.progress_update.connect(self.update_progress)
        self.manager.operation_finished.connect(self.mod_operation_finished)
        self.manager.start()

    def update_progress(self, progress, max_progress, status):
        self.progress_bar.setMaximum(max_progress)
        self.progress_bar.setValue(progress)
        self.status_bar.setText(status)

    def mod_operation_finished(self, success, message):
        self.progress_bar.hide()
        if success:
            self.show_info(message)
            self.update_mods_list()
        else:
            self.show_error(message)
        self.status_bar.setText("Готов к работе")

    def show_error(self, message):
        QMessageBox.critical(self, "Ошибка", message)

    def show_info(self, message):
        QMessageBox.information(self, "Информация", message)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # Проверяем наличие необходимых файлов
    if not os.path.exists("icon.png"):
        # Скачиваем иконку, если её нет
        try:
            response = requests.get("https://example.com/minecraft_icon.png")
            with open("icon.png", "wb") as f:
                f.write(response.content)
        except:
            pass
    
    if not os.path.exists("logo.png"):
        try:
            response = requests.get("https://example.com/minecraft_logo.png")
            with open("logo.png", "wb") as f:
                f.write(response.content)
        except:
            pass
    
    launcher = MinecraftLauncher()
    launcher.show()
    sys.exit(app.exec())