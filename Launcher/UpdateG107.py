# Импорты сгруппированы и упорядочены
import os
import platform
import psutil
import configparser
from uuid import uuid1
from sys import argv, exit, version
from subprocess import call, run, CalledProcessError
from random_username.generate import generate_username

# Импорты Qt
from PyQt6.QtCore import QThread, pyqtSignal, QSize, QUrl, QRect, QCoreApplication, QMetaObject
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QLineEdit, QComboBox, QProgressBar, 
                            QPushButton, QApplication, QMainWindow, QStackedWidget, QGroupBox, 
                            QTextEdit, QCheckBox, QMessageBox)
from PyQt6.QtGui import QColor, QPalette, QFont, QPixmap, QIcon
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings, QWebEngineProfile

# Импорты Minecraft
from minecraft_launcher_lib.install import install_minecraft_version
from minecraft_launcher_lib.command import get_minecraft_command

# Константы вынесены в начало
MINECRAFT_DIR = "./.minecraft"
TEXTURE_DIR = "Texture"
DEFAULT_RAM_OPTIONS = ["16384M", "10240M", "8192M", "5120M", "4096M", "3072M"]
VERSIONS = [
    "1.21", "1.20", "1.19", "1.18.2", "1.17.1", "1.16.5", 
    "1.15.2", "1.15", "1.14.4", "1.13", "1.12.2", "1.11", 
    "1.10", "1.9", "1.8", "1.7", "1.6", "1.5", "1.4", "1.3", "1.2", "1.1", "1.0"
]

# Инициализация конфига
cnf = configparser.ConfigParser()
cnf.read("config.ini")
print("Прочитан config.ini")

# Получение настроек
font = QFont()
lang = cnf.get("Lang", "Lang", fallback="Ru_ru")
L_profile = cnf.get("Profile", "Username", fallback="Player")
L_Password = cnf.get("Profile", "Password", fallback="")
P_Username = cnf.get("Player", "Username", fallback="Player")
P_Version = cnf.get("Player", "Version", fallback="1.20")
Ram = cnf.get("Setting", "RAM", fallback="4096M")
SetLaunchMine = cnf.get("Setting", "SetLaunchMine", fallback="Ничего")

print(f"Lang: {lang}, Profile: {L_profile} and {L_Password}. Player: {P_Username} and {P_Version} RAM: {Ram}, SLM: {SetLaunchMine}")

# Утилитные функции для сообщений
def show_message(title, message, icon_type):
    """Универсальная функция для показа сообщений"""
    msg_box = QMessageBox()
    msg_box.setWindowTitle(title)
    msg_box.setIcon(icon_type)
    msg_box.setText(message)
    msg_box.exec()

def success_message(message):
    show_message("Информация", message, QMessageBox.Icon.Information)

def error_message(message):
    show_message("Ошибка", message, QMessageBox.Icon.Critical)

def warning_message(message):
    show_message("Предупреждение", message, QMessageBox.Icon.Warning)

class LaunchThread(QThread):
    # Сигналы с аннотацией типов
    launch_setup_signal = pyqtSignal(str, str)
    progress_update_signal = pyqtSignal(int, int, str)
    state_update_signal = pyqtSignal(bool)

    def __init__(self):
        super().__init__()
        self.version_id = ''
        self.username = ''
        self.progress = 0
        self.progress_max = 0
        self.progress_label = ''
        self.launch_setup_signal.connect(self.launch_setup)

    def launch_setup(self, version_id, username):
        self.version_id = version_id
        self.username = username
    
    def update_progress_label(self, value):
        self.progress_label = value
        self.progress_update_signal.emit(self.progress, self.progress_max, self.progress_label)
    
    def update_progress(self, value):
        self.progress = value
        self.progress_update_signal.emit(self.progress, self.progress_max, self.progress_label)
    
    def update_progress_max(self, value):
        self.progress_max = value
        self.progress_update_signal.emit(self.progress, self.progress_max, self.progress_label)

    def run(self):
        self.state_update_signal.emit(True)
        
        try:
            # Установка версии Minecraft
            install_minecraft_version(
                versionid=self.version_id,
                minecraft_directory=MINECRAFT_DIR,
                callback={
                    'setStatus': self.update_progress_label,
                    'setProgress': self.update_progress,
                    'setMax': self.update_progress_max
                }
            )

            # Генерация имени пользователя если нужно
            if not self.username:
                self.username = generate_username()[0]
            
            # Опции запуска
            options = {
                'username': self.username,
                'uuid': str(uuid1()),
                'token': '',
                "jvmArguments": [f"-Xmx{Ram}"],  # Используем RAM из настроек
                "gameArgs": []
            }

            # Запуск Minecraft
            call(get_minecraft_command(
                version=self.version_id,
                minecraft_directory=MINECRAFT_DIR,
                options=options
            ))
            
        except Exception as e:
            error_message(f"Ошибка запуска: {str(e)}")
        finally:
            self.state_update_signal.emit(False)

class Ui_MW(object):
    def setupUi(self, MainWindow):
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(871, 583)
        MainWindow.setMinimumSize(QSize(871, 590))
        MainWindow.setMaximumSize(QSize(871, 590))

        # Центральный виджет
        self.centralwidget = QWidget(parent=MainWindow)
        self.centralwidget.setObjectName("centralwidget")

        # Виджет страниц
        self.QSW = QStackedWidget(parent=self.centralwidget)
        self.QSW.setGeometry(QRect(0, 40, 871, 551))
        self.QSW.setObjectName("QSW")

        # --- Главная страница ---
        self.Main_Page = QWidget()
        self.Main_Page.setObjectName("Main_Page")
        
        # Элементы интерфейса
        self.start_progress_label = QLabel(parent=self.Main_Page)
        self.start_progress_label.setGeometry(QRect(12, 487, 651, 21))
        font.setPointSize(14)
        self.start_progress_label.setFont(font)
        self.start_progress_label.setObjectName("start_progress_label")

        self.start_progress = QProgressBar(parent=self.Main_Page)
        self.start_progress.setGeometry(QRect(10, 510, 691, 21))
        self.start_progress.setRange(0, 100)
        self.start_progress.setValue(0)
        self.start_progress.setVisible(False)
        self.start_progress.setObjectName("start_progress")

        self.walp = QLabel(parent=self.Main_Page)
        self.walp.setGeometry(QRect(0, 0, 881, 551))
        self.walp.setPixmap(QPixmap(os.path.join(TEXTURE_DIR, "5.png")))
        self.walp.setScaledContents(True)
        self.walp.setObjectName("walp")

        self.version_select = QComboBox(parent=self.Main_Page)
        self.version_select.setGeometry(QRect(280, 460, 261, 20))
        self.version_select.addItems(VERSIONS)
        self.version_select.setCurrentText(P_Version)  # Установка сохраненной версии
        self.version_select.setObjectName("version_select")

        self.start_button = QPushButton(parent=self.Main_Page)
        self.start_button.setGeometry(QRect(720, 490, 141, 41))
        font.setPointSize(14)
        self.start_button.setFont(font)
        self.start_button.setObjectName("start_button")
        self.start_button.clicked.connect(self.launch_game)

        self.username = QLineEdit(parent=self.Main_Page)
        self.username.setGeometry(QRect(10, 460, 261, 20))
        self.username.setText(P_Username)  # Установка сохраненного имени
        self.username.setObjectName("username")

        self.groupBox = QGroupBox(parent=self.Main_Page)
        self.groupBox.setGeometry(QRect(747, 12, 121, 171))
        self.groupBox.setObjectName("groupBox")

        # Кнопки группы
        buttons = [
            ("OMD", "Minecraft Directory", QRect(5, 15, 111, 31)),
            ("Omods", "Моды", QRect(5, 45, 111, 31)),
            ("ORS", "Ресурс паки", QRect(5, 75, 111, 31)),
            ("Oshaders", "Шейдеры", QRect(5, 105, 111, 31)),
            ("Osaves", "Миры", QRect(5, 135, 111, 31))
        ]
        
        for name, text, geometry in buttons:
            btn = QPushButton(parent=self.groupBox)
            btn.setGeometry(geometry)
            btn.setObjectName(name)
            btn.setText(text)
            if name == "Omods":
                btn.clicked.connect(lambda: os.startfile(os.path.join(MINECRAFT_DIR, "mods")))
            elif name == "Oshaders":
                btn.clicked.connect(lambda: os.startfile(os.path.join(MINECRAFT_DIR, "shaderpacks")))
            elif name == "ORS":
                btn.clicked.connect(lambda: os.startfile(os.path.join(MINECRAFT_DIR, "resourcepacks")))
            elif name == "Osaves":
                btn.clicked.connect(lambda: os.startfile(os.path.join(MINECRAFT_DIR, "saves")))

        self.Text_hello = QTextEdit(parent=self.Main_Page)
        self.Text_hello.setGeometry(QRect(10, 10, 500, 141))
        self.Text_hello.setReadOnly(True)
        self.Text_hello.setObjectName("Text_hello")

        # Порядок отображения
        self.walp.lower()
        self.QSW.addWidget(self.Main_Page)

        # --- Страница настроек ---
        self.Settings_Page = QWidget()
        self.Settings_Page.setObjectName("Settings_Page")

        self.walp_s = QLabel(parent=self.Settings_Page)
        self.walp_s.setGeometry(QRect(-4, -8, 881, 571))
        self.walp_s.setPixmap(QPixmap(os.path.join(TEXTURE_DIR, "2.jpg")))
        self.walp_s.setScaledContents(True)
        self.walp_s.setObjectName("walp_s")

        self.Pashalko_Skrimer = QPushButton(parent=self.Settings_Page)
        self.Pashalko_Skrimer.setGeometry(QRect(10, 10, 75, 23))
        self.Pashalko_Skrimer.setObjectName("Pashalko_Skrimer")

        self.TextRam = QLabel(parent=self.Settings_Page)
        self.TextRam.setGeometry(QRect(420, 20, 51, 21))
        font.setPointSize(12)
        self.TextRam.setFont(font)
        self.TextRam.setObjectName("TextRam")

        self.SelectRAM = QComboBox(parent=self.Settings_Page)
        self.SelectRAM.setGeometry(QRect(610, 20, 81, 22))
        self.SelectRAM.addItems(DEFAULT_RAM_OPTIONS)
        self.SelectRAM.setCurrentText(Ram)  # Установка сохраненного значения
        self.SelectRAM.setObjectName("SelectRAM")

        self.Your_PC = QPushButton(parent=self.Settings_Page)
        self.Your_PC.setGeometry(QRect(10, 480, 75, 23))
        self.Your_PC.setObjectName("Your_PC")
        self.Your_PC.clicked.connect(self.show_system_info)

        self.Abouts_This_Programm = QPushButton(parent=self.Settings_Page)
        self.Abouts_This_Programm.setGeometry(QRect(10, 510, 91, 23))
        self.Abouts_This_Programm.setObjectName("Abouts_This_Programm")
        self.Abouts_This_Programm.clicked.connect(self.AboutProgram)

        self.Text2 = QLabel(parent=self.Settings_Page)
        self.Text2.setGeometry(QRect(420, 60, 191, 20))
        font.setPointSize(12)
        self.Text2.setFont(font)
        self.Text2.setObjectName("Text2")

        self.MLaunchSelected = QComboBox(parent=self.Settings_Page)
        self.MLaunchSelected.setGeometry(QRect(610, 60, 141, 22))
        self.MLaunchSelected.addItems(["Ничего", "Скрывать Лаунчер"])
        self.MLaunchSelected.setCurrentText(SetLaunchMine)  # Установка сохраненного значения
        self.MLaunchSelected.setObjectName("MLaunchSelected")

        self.LaunguageText = QLabel(parent=self.Settings_Page)
        self.LaunguageText.setGeometry(QRect(420, 100, 51, 21))
        font.setPointSize(12)
        self.LaunguageText.setFont(font)
        self.LaunguageText.setObjectName("LaunguageText")

        self.Language_Select = QComboBox(parent=self.Settings_Page)
        self.Language_Select.setGeometry(QRect(610, 100, 131, 22))
        self.Language_Select.addItems(["(Russian) Русский", "(English) Ломаный"])
        self.Language_Select.setCurrentText(
            "(Russian) Русский" if lang == "Ru_ru" else "(English) Ломаный"
        )
        self.Language_Select.setObjectName("Language_Select")

        # Чекбоксы
        self.Subscribe_NL = QCheckBox(parent=self.Settings_Page)
        self.Subscribe_NL.setGeometry(QRect(10, 40, 201, 21))
        self.Subscribe_NL.setObjectName("Subscribe_NL")

        self.onVirus = QCheckBox(parent=self.Settings_Page)
        self.onVirus.setGeometry(QRect(10, 82, 121, 17))
        self.onVirus.setObjectName("onVirus")

        self.Subscribe_Nedohackers = QCheckBox(parent=self.Settings_Page)
        self.Subscribe_Nedohackers.setGeometry(QRect(10, 60, 191, 21))
        self.Subscribe_Nedohackers.setObjectName("Subscribe_Nedohackers")

        self.VersionOld = QCheckBox(parent=self.Settings_Page)
        self.VersionOld.setGeometry(QRect(10, 103, 101, 17))
        self.VersionOld.setChecked(True)
        self.VersionOld.setObjectName("VersionOld")

        self.Fonk = QCheckBox(parent=self.Settings_Page)
        self.Fonk.setGeometry(QRect(10, 125, 70, 17))
        self.Fonk.setObjectName("Fonk")

        self.Save_Setting = QPushButton(parent=self.Settings_Page)
        self.Save_Setting.setGeometry(QRect(684, 502, 171, 41))
        font.setPointSize(16)
        self.Save_Setting.setFont(font)
        self.Save_Setting.setObjectName("Save_Setting")
        self.Save_Setting.clicked.connect(self.save_settings)

        self.QSW.addWidget(self.Settings_Page)

        # --- Страница новостей ---
        self.News_Page = QWidget()
        self.News_Page.setObjectName("News_Page")
        news_layout = QVBoxLayout(self.News_Page)
        
        self.web_view1 = QWebEngineView()
        self.web_view1.load(QUrl("https://vecodis-team.ulcraft.com/novosti"))
        
        # Настройка WebEngine
        settings = self.web_view1.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        
        news_layout.addWidget(self.web_view1)
        self.QSW.addWidget(self.News_Page)

        # --- Страница сайта ---
        self.Sites_Page = QWidget()
        self.Sites_Page.setObjectName("Sites_Page")
        sites_layout = QVBoxLayout(self.Sites_Page)
        
        self.web_view2 = QWebEngineView()
        self.web_view2.load(QUrl("https://vecodis-team.ulcraft.com/"))
        
        # Настройка WebEngine
        settings = self.web_view2.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        
        sites_layout.addWidget(self.web_view2)
        self.QSW.addWidget(self.Sites_Page)

        # --- Панель навигации ---
        nav_buttons = [
            ("PlayPAGEB", "Игра", QRect(620, 10, 75, 23), 0),
            ("SettingsPAGEB", "Настройки", QRect(540, 10, 75, 23), 1),
            ("NewsPAGEB", "Новости", QRect(700, 10, 75, 23), 2),
            ("SitesPAGEB", "Сайт", QRect(780, 10, 75, 23), 3)
        ]
        
        for name, text, geometry, index in nav_buttons:
            btn = QPushButton(parent=self.centralwidget)
            btn.setGeometry(geometry)
            btn.setText(text)
            btn.setObjectName(name)
            btn.clicked.connect(lambda _, idx=index: self.QSW.setCurrentIndex(idx))

        self.Support = QPushButton(parent=self.centralwidget)
        self.Support.setGeometry(QRect(280, 10, 101, 23))
        self.Support.setObjectName("Support")

        self.Icon_Profile = QLabel(parent=self.centralwidget)
        self.Icon_Profile.setGeometry(QRect(0, 0, 41, 41))
        self.Icon_Profile.setPixmap(QPixmap())
        self.Icon_Profile.setScaledContents(True)
        self.Icon_Profile.setObjectName("Icon_Profile")

        self.UName_Profile = QLabel(parent=self.centralwidget)
        self.UName_Profile.setGeometry(QRect(50, 10, 141, 21))
        font.setPointSize(12)
        self.UName_Profile.setFont(font)
        self.UName_Profile.setText(L_profile)
        self.UName_Profile.setObjectName("UName_Profile")

        self.Profile = QPushButton(parent=self.centralwidget)
        self.Profile.setGeometry(QRect(200, 10, 71, 23))
        self.Profile.setObjectName("Profile")

        self.WALP = QLabel(parent=self.centralwidget)
        self.WALP.setGeometry(QRect(-14, -8, 901, 51))
        self.WALP.setPixmap(QPixmap(os.path.join(TEXTURE_DIR, "7.png")))
        self.WALP.setScaledContents(True)
        self.WALP.setObjectName("WALP")
        self.WALP.lower()

        # Инициализация потока запуска
        self.launch_thread = LaunchThread()
        self.launch_thread.state_update_signal.connect(self.state_update)
        self.launch_thread.progress_update_signal.connect(self.update_progress)

        MainWindow.setCentralWidget(self.centralwidget)
        self.retranslateUi()
        self.QSW.setCurrentIndex(0)
        QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self):
        _tr = QCoreApplication.translate
    
        # Тексты для русского языка
        if lang == "Ru_ru":
            texts = {
            "start_progress_label": "Жду действий юзера:",
            "start_button": "Играть",
            "username_placeholder": "Username",
            "groupBox": "Открыть папку",
            "Text_hello": self.get_hello_text(),
            "Pashalko_Skrimer": "Опыт",
            "TextRam": "RAM:",
            "Your_PC": "Твой ПК",
            "Abouts_This_Programm": "О программе",
            "Text2": "При запуске Майнкрафт:",
            "MLaunchSelected": ["Ничего", "Скрывать Лаунчер"],
            "LaunguageText": "Язык:",
            "Subscribe_NL": "Подписаться на Nedohackers Lite",
            "onVirus": "Включить вирусы",
            "Subscribe_Nedohackers": "Подписаться на Недохакеры",
            "VersionOld": "Версия: OLD",
            "Fonk": "Фонк",
            "PlayPAGEB": "Игра",
            "SettingsPAGEB": "Настройки",
            "NewsPAGEB": "Новости",
            "SitesPAGEB": "Наш сайт",
            "Support": "Тех. Поддержка",
            "Profile": "Профиль",
            "Save_Setting": "Сохранить"
        }
        # Тексты для английского
        else:
            texts = {
            "start_progress_label": "Waiting for user:",
            "start_button": "Play",
            "username_placeholder": "Username",
            "groupBox": "Open folder",
            "Text_hello": self.get_hello_text(),
            "Pashalko_Skrimer": "Experience",
            "TextRam": "RAM:",
            "Your_PC": "Your PC",
            "Abouts_This_Programm": "About program",
            "Text2": "When Minecraft starts:",
            "MLaunchSelected": ["Nothing", "Hide Launcher"],
            "LaunguageText": "Language:",
            "Subscribe_NL": "Subscribe to Nedohackers Lite",
            "onVirus": "Enable viruses",
            "Subscribe_Nedohackers": "Subscribe to Nedohackers",
            "VersionOld": "Version: OLD",
            "Fonk": "Fonk",
            "PlayPAGEB": "Game",
            "SettingsPAGEB": "Settings",
            "NewsPAGEB": "News",
            "SitesPAGEB": "Our site",
            "Support": "Support",
            "Profile": "Profile",
            "Save_Setting": "Save"
        }
    
        # Применение текстов
        self.start_progress_label.setText(_tr("MainWindow", texts["start_progress_label"]))
        self.start_button.setText(_tr("MainWindow", texts["start_button"]))
        self.username.setPlaceholderText(_tr("MainWindow", texts["username_placeholder"]))
        self.groupBox.setTitle(_tr("MainWindow", texts["groupBox"]))
        self.Text_hello.setHtml(_tr("MainWindow", texts["Text_hello"]))
        self.Pashalko_Skrimer.setText(_tr("MainWindow", texts["Pashalko_Skrimer"]))
        self.TextRam.setText(_tr("MainWindow", texts["TextRam"]))
        self.Your_PC.setText(_tr("MainWindow", texts["Your_PC"]))
        self.Abouts_This_Programm.setText(_tr("MainWindow", texts["Abouts_This_Programm"]))
        self.Text2.setText(_tr("MainWindow", texts["Text2"]))
    
        for i, text in enumerate(texts["MLaunchSelected"]):
            self.MLaunchSelected.setItemText(i, _tr("MainWindow", text))
    
        self.LaunguageText.setText(_tr("MainWindow", texts["LaunguageText"]))
        self.Subscribe_NL.setText(_tr("MainWindow", texts["Subscribe_NL"]))
        self.onVirus.setText(_tr("MainWindow", texts["onVirus"]))
        self.Subscribe_Nedohackers.setText(_tr("MainWindow", texts["Subscribe_Nedohackers"]))
        self.VersionOld.setText(_tr("MainWindow", texts["VersionOld"]))
        self.Fonk.setText(_tr("MainWindow", texts["Fonk"]))
    
        # Навигационные кнопки
        #self.PlayPAGEB.setText(_tr("MainWindow", texts["PlayPAGEB"]))
        #self.SettingsPAGEB.setText(_tr("MainWindow", texts["SettingsPAGEB"]))
        #self.NewsPAGEB.setText(_tr("MainWindow", texts["NewsPAGEB"]))
        #self.SitesPAGEB.setText(_tr("MainWindow", texts["SitesPAGEB"]))
        self.Support.setText(_tr("MainWindow", texts["Support"]))
        self.Profile.setText(_tr("MainWindow", texts["Profile"]))
        self.Save_Setting.setText(_tr("MainWindow", texts["Save_Setting"]))

    def get_hello_text(self):
        """Генерирует приветственный текст в зависимости от языка"""
        if lang == "Ru_ru":
            return (
                "<!DOCTYPE HTML><html><body>"
                "<p style='font-size:16pt;'>Привет, это Minecraft Launcher был создан</p>"
                "<p style='font-size:16pt;'>Командой VC-Team (VeCodis-Team)</p>"
                "<p style='font-size:16pt;'>У нас есть свой установщик приложений.</p>"
                "<p style='font-size:16pt;'>Можно найти в вкладке 'новости' или 'наш сайт'</p>"
                "</body></html>"
            )
        else:
            return (
                "<!DOCTYPE HTML><html><body>"
                "<p style='font-size:16pt;'>Hello, this Minecraft Launcher was created</p>"
                "<p style='font-size:16pt;'>By VC-Team (VeCodis-Team)</p>"
                "<p style='font-size:16pt;'>We have our own application installer.</p>"
                "<p style='font-size:16pt;'>Can be found in the 'news' or 'our site' tab</p>"
                "</body></html>"
            )

    def AboutProgram(self):
        try:
            result = run(['INFO-Programm.exe', '--start'], check=True)
            if result.returncode == 0:
                print("INFO-Programm launched successfully")
        except FileNotFoundError:
            error_message("INFO-Programm.exe not found! Please reinstall the application.")
        except CalledProcessError as e:
            warning_message(f"Error executing INFO-Programm.exe: {e}")

    def show_system_info(self):
        """Показывает информацию о системе"""
        try:
            # Системная информация
            sys_info = (
                f"Система: {platform.system()}\n"
                f"Версия: {platform.release()}\n"
                f"Архитектура: {platform.architecture()[0]}\n"
                f"Процессор: {platform.processor() or 'Неизвестен'}\n"
                f"Имя ПК: {platform.node()}\n"
                f"Python: {version}"
            )
            
            # Информация о памяти
            mem = psutil.virtual_memory()
            mem_info = (
                f"\n\nПамять:\n"
                f"Всего: {mem.total // (1024**3)} ГБ\n"
                f"Использовано: {mem.used // (1024**3)} ГБ\n"
                f"Свободно: {mem.free // (1024**3)} ГБ"
            )
            
            # Информация о дисках
            disk_info = "\n\nДиски:"
            for part in psutil.disk_partitions(all=False):
                if part.fstype:
                    try:
                        usage = psutil.disk_usage(part.mountpoint)
                        disk_info += (
                            f"\n{part.device} ({part.fstype}):\n"
                            f"  Всего: {usage.total // (1024**3)} ГБ\n"
                            f"  Использовано: {usage.used // (1024**3)} ГБ\n"
                            f"  Свободно: {usage.free // (1024**3)} ГБ"
                        )
                    except PermissionError:
                        disk_info += f"\n{part.device}: доступ запрещен"
            
            show_message("Системная информация", sys_info + mem_info + disk_info, QMessageBox.Icon.Information)
        
        except Exception as e:
            error_message(f"Ошибка получения системной информации: {str(e)}")

    def save_settings(self):
        """Сохраняет настройки в конфиг"""
        try:
            # Получаем значения
            s_ram = self.SelectRAM.currentText()
            s_launch = self.MLaunchSelected.currentText()
            s_lang = "Ru_ru" if "Русский" in self.Language_Select.currentText() else "En_vecodis-team"
            
            # Обновляем конфиг
            cnf.set("Setting", "RAM", s_ram)
            cnf.set("Setting", "SetLaunchMine", s_launch)
            cnf.set("Lang", "Lang", s_lang)
            cnf.set("Player", "Username", self.username.text())
            cnf.set("Player", "Version", self.version_select.currentText())
            
            # Сохраняем
            with open('config.ini', 'w') as cnf_file:
                cnf.write(cnf_file)
            
            success_message("Настройки успешно сохранены!")
            
        except Exception as e:
            error_message(f"Ошибка сохранения настроек: {str(e)}")

    def state_update(self, value):
        """Обновляет состояние интерфейса при запуске игры"""
        self.start_button.setDisabled(value)
        self.start_progress_label.setVisible(value)
        self.start_progress.setVisible(value)

    def update_progress(self, progress, max_progress, label):
        """Обновляет прогресс-бар"""
        self.start_progress.setValue(progress)
        self.start_progress.setMaximum(max_progress)
        self.start_progress_label.setText(label)

    def launch_game(self):
        """Запускает игру с выбранными параметрами"""
        version = self.version_select.currentText()
        username = self.username.text().strip()
        
        if not version:
            warning_message("Выберите версию Minecraft!")
            return
            
        if not username:
            username = generate_username()[0]
            self.username.setText(username)
        
        self.launch_thread.launch_setup_signal.emit(version, username)
        self.launch_thread.start()


if __name__ == "__main__":
    app = QApplication(argv)
    MW = QMainWindow()
    ui = Ui_MW()
    ui.setupUi(MW)
    
    # Настройка окна
    MW.setWindowOpacity(0.9)
    MW.setWindowIcon(QIcon(os.path.join(TEXTURE_DIR, "i.png")))
    
    # Темная тема
    palette = MW.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor(30, 30, 30))
    MW.setPalette(palette)
    
    MW.show()
    exit(app.exec())