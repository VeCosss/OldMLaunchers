#Импорты
from PyQt6.QtCore import QThread, pyqtSignal, QSize, QUrl,\
QRect, QCoreApplication, QMetaObject
from PyQt6.QtWidgets import QWidget, QVBoxLayout,\
QLabel, QLineEdit, QComboBox, QProgressBar, QPushButton,\
QApplication, QMainWindow, QStackedWidget, QGroupBox, QTextEdit,\
QCheckBox, QMessageBox
#Персонализация:
from PyQt6.QtGui import QColor, QPalette, QFont, QPixmap, QIcon 
#Веб-поддержка
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineSettings, QWebEngineProfile
#Связи с OS и окном
from subprocess import call, run, CalledProcessError
from sys import argv, exit, version
import platform
import psutil
import os
#Import Майнкрафт
from minecraft_launcher_lib.install import install_minecraft_version
from minecraft_launcher_lib.command import get_minecraft_command
# Эти импорты не обязательны, вместо generate_username()[0] и str(uuid1()) можно оставить просто ''
from random_username.generate import generate_username
from uuid import uuid1
#Общение с config.ini через ConfigParser
import configparser

cnf = configparser.ConfigParser()

cnf.read("config.ini")
print("Прочитан config.ini")

font = QFont()

minecraft_directory = "./.minecraft"

lang = cnf.get("Lang", "Lang")
L_profile = cnf.get("Profile", "Username")
L_Password = cnf.get("Profile", "Password")
P_Username = cnf.get("Player", "Username")
P_Version = cnf.get("Player", "Version")
Ram = cnf.get("Setting", "RAM")
SetLaunchMine = cnf.get("Setting", "SetLaunchMine")
print(f"Lang: {lang}, Profile: {L_profile} and {L_Password}. Player: {P_Username} and {P_Version}\
 RAM: {Ram}, SLM: {SetLaunchMine}")


def success_message(message):
    """Показываем информационное сообщение."""
    msg_box = QMessageBox()
    msg_box.setWindowTitle("Информация")
    msg_box.setIcon(QMessageBox.Icon.Information)
    msg_box.setText(f"{message}")
    msg_box.exec()

def error_message(message):
    """Показываем ошибку с красным фоном (ошибка)."""
    msg_box = QMessageBox()
    msg_box.setWindowTitle("Ошибка")
    msg_box.setIcon(QMessageBox.Icon.Critical)
    msg_box.setText(f"{message}")
    msg_box.exec()

def warning_message(message):
    """Показываем предупреждение (желтый фон)."""
    msg_box = QMessageBox()
    msg_box.setWindowTitle("Предупрждение!")
    msg_box.setIcon(QMessageBox.Icon.Warning)
    msg_box.setText(f"{message}")
    msg_box.exec()

class LaunchThread(QThread):
    launch_setup_signal = pyqtSignal(str, str)
    progress_update_signal = pyqtSignal(int, int, str)
    state_update_signal = pyqtSignal(bool)

    version_id = ''
    username = ''

    progress = 0
    progress_max = 0
    progress_label = ''

    def __init__(self):
        super().__init__()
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

        install_minecraft_version(
        versionid=self.version_id,
        minecraft_directory=minecraft_directory,
        callback={
        'setStatus': self.update_progress_label,
        'setProgress': self.update_progress,
        'setMax': self.update_progress_max})

        if self.username == '':
            self.username = generate_username()[0]
        
        options = {
            'username': self.username,
            'uuid': str(uuid1()),
            'token': '',
            "jvmArguments": ["-Xmx4096M"],     # 4ГБ максимум памяти
            "gameArgs": []
        }

        call(get_minecraft_command(version=self.version_id, minecraft_directory=minecraft_directory, options=options))
        self.state_update_signal.emit(False)

class Ui_MW(object):
    def setupUi(self, MainWindow):
        font = QFont()
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(871, 583)

        MainWindow.setMinimumSize(QSize(871, 590))
        MainWindow.setMaximumSize(QSize(871, 590))

        self.centralwidget = QWidget(parent=MainWindow)
        self.centralwidget.setObjectName("centralwidget")

        self.QSW = QStackedWidget(parent=self.centralwidget)
        self.QSW.setGeometry(QRect(0, 40, 871, 551))
        self.QSW.setObjectName("QSW")

        self.Main_Page = QWidget()
        self.Main_Page.setObjectName("Main_Page")
        
        self.start_progress_label = QLabel(parent=self.Main_Page)
        self.start_progress_label.setGeometry(QRect(12, 487, 651, 21))

        font.setPointSize(14)
        self.start_progress_label.setFont(font)
        self.start_progress_label.setLineWidth(1)
        self.start_progress_label.setScaledContents(False)
        self.start_progress_label.setWordWrap(False)
        self.start_progress_label.setOpenExternalLinks(False)
        self.start_progress_label.setObjectName("start_progress_label")

        self.start_progress = QProgressBar(parent=self.Main_Page)
        self.start_progress.setGeometry(QRect(10, 510, 691, 21))
        self.start_progress.setMinimum(0)
        self.start_progress.setMaximum(100)
        self.start_progress.setProperty("value", 0)
        self.start_progress.setTextVisible(True)
        self.start_progress.setTextDirection(QProgressBar.Direction.TopToBottom)
        self.start_progress.setObjectName("start_progress")
        self.start_progress.setVisible(False)

        self.walp = QLabel(parent=self.Main_Page)
        self.walp.setGeometry(QRect(0, 0, 881, 551))
        self.walp.setText("")
        self.walp.setPixmap(QPixmap("Texture/5.png"))
        self.walp.setScaledContents(True)
        self.walp.setObjectName("walp")

        self.version_select = QComboBox(parent=self.Main_Page)
        self.version_select.setGeometry(QRect(280, 460, 261, 20))
        self.version_select.setObjectName("version_select")

        self.start_button = QPushButton(parent=self.Main_Page)
        self.start_button.setGeometry(QRect(720, 490, 141, 41))
        font.setPointSize(14)
        self.start_button.setFont(font)
        self.start_button.setObjectName("start_button")
        self.start_button.clicked.connect(self.launch_game)

        self.username = QLineEdit(parent=self.Main_Page)
        self.username.setGeometry(QRect(10, 460, 261, 20))
        self.username.setObjectName("username")

        self.groupBox = QGroupBox(parent=self.Main_Page)
        self.groupBox.setGeometry(QRect(747, 12, 121, 171))
        self.groupBox.setObjectName("groupBox")

        self.OMD = QPushButton(parent=self.groupBox)
        self.OMD.setGeometry(QRect(5, 15, 111, 31))
        self.OMD.setObjectName("OMD")

        self.Omods = QPushButton(parent=self.groupBox)
        self.Omods.setGeometry(QRect(5, 45, 111, 31))
        font.setPointSize(10)
        self.Omods.setFont(font)
        self.Omods.setObjectName("Omods")

        self.Oshaders = QPushButton(parent=self.groupBox)
        self.Oshaders.setGeometry(QRect(5, 105, 111, 31))

        font.setPointSize(10)
        self.Oshaders.setFont(font)
        self.Oshaders.setObjectName("Oshaders")

        self.ORS = QPushButton(parent=self.groupBox)
        self.ORS.setGeometry(QRect(5, 75, 111, 31))
        font.setPointSize(10)
        self.ORS.setFont(font)
        self.ORS.setObjectName("ORS")

        self.Osaves = QPushButton(parent=self.groupBox)
        self.Osaves.setGeometry(QRect(5, 135, 111, 31))
        font.setPointSize(10)
        self.Osaves.setFont(font)
        self.Osaves.setObjectName("Osaves")

        self.Text_hello = QTextEdit(parent=self.Main_Page)
        self.Text_hello.setGeometry(QRect(10, 10, 500, 141))
        self.Text_hello.setObjectName("Text_hello")
        self.Text_hello.setReadOnly(True)

        self.walp.raise_()
        self.start_progress.raise_()
        self.start_progress_label.raise_()
        self.version_select.raise_()
        self.start_button.raise_()
        self.username.raise_()
        self.groupBox.raise_()
        self.Text_hello.raise_()
        self.QSW.addWidget(self.Main_Page)

        self.Settings_Page = QWidget()
        self.Settings_Page.setObjectName("Settings_Page")

        self.walp_s = QLabel(parent=self.Settings_Page)
        self.walp_s.setGeometry(QRect(-4, -8, 881, 571))
        self.walp_s.setText("")
        self.walp_s.setPixmap(QPixmap("Texture/2.jpg"))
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
        font.setPointSize(10)
        self.SelectRAM.setFont(font)
        self.SelectRAM.setObjectName("SelectRAM")
        self.SelectRAM.addItems(["16384M","10240M","8192M","5120M","4096M","3072M"])
        index = self.SelectRAM.findText(str(Ram))  # находим индекс элемента
        if index != -1:
            self.SelectRAM.setCurrentIndex(index)  # устанавливаем выбранный элемент


        self.Your_PC = QPushButton(parent=self.Settings_Page)
        self.Your_PC.setGeometry(QRect(10, 480, 75, 23))
        self.Your_PC.setObjectName("Your_PC")
        self.Your_PC.clicked.connect(lambda: self.show_system_info())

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
        self.MLaunchSelected.setObjectName("MLaunchSelected")

        self.MLaunchSelected.addItem("")
        self.MLaunchSelected.addItem("")
        self.LaunguageText = QLabel(parent=self.Settings_Page)
        self.LaunguageText.setGeometry(QRect(420, 100, 51, 21))
        font.setPointSize(12)
        self.LaunguageText.setFont(font)
        self.LaunguageText.setObjectName("LaunguageText")

        self.Language_Select = QComboBox(parent=self.Settings_Page)
        self.Language_Select.setGeometry(QRect(610, 100, 131, 22))
        self.Language_Select.setObjectName("Language_Select")

        self.Language_Select.addItem("")
        self.Language_Select.addItem("")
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

        # Создайте профиль
        profile = QWebEngineProfile.defaultProfile()

        # Настройте параметры профиля
        profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.MemoryHttpCache)
        profile.setHttpCacheMaximumSize(100 * 1024 * 1024)  # 100 MB

        # Первая страница новостей
        self.News_Page = QWidget()
        self.News_Page.setObjectName("News_Page")
        news_layout = QVBoxLayout()  # Макет для первой страницы
        
        # Виджет Web Engine View для News Page
        self.web_view1 = QWebEngineView()
        self.web_view1.load(QUrl("https://vecodis-team.ulcraft.com/novosti"))
        # Установите уровень логирования
        os.environ["QT_LOGGING_RULES"] = "qt.webenginecontext.warning=false;qt.webenginecontext.error=false"
        self.web_view1.settings().setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        self.web_view1.settings().setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        self.web_view1.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        self.web_view1.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        self.web_view1.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)

        news_layout.addWidget(self.web_view1)
                
        self.News_Page.setLayout(news_layout)  # Устанавливаем макет для первой страницы
        
        self.QSW.addWidget(self.News_Page)
        
        # Вторая страница сайтов
        self.Sites_Page = QWidget()
        self.Sites_Page.setObjectName("Sites_Page")
        sites_layout = QVBoxLayout()  # Макет для второй страницы
        
        # Виджет Web Engine View для Sites Page
        self.web_view2 = QWebEngineView()
        self.web_view2.load(QUrl("https://vecodis-team.ulcraft.com/"))
        # Установите уровень логирования
        os.environ["QT_LOGGING_RULES"] = "qt.webenginecontext.warning=false;qt.webenginecontext.error=false"
        # Настройте параметры веб-вьювера
        self.web_view2.settings().setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, True)
        self.web_view2.settings().setAttribute(QWebEngineSettings.WebAttribute.PluginsEnabled, True)
        self.web_view2.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalStorageEnabled, True)
        self.web_view2.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        self.web_view2.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls, True)
        
        sites_layout.addWidget(self.web_view2)
        
        self.Sites_Page.setLayout(sites_layout)  # Устанавливаем макет для второй страницы
        
        self.QSW.addWidget(self.Sites_Page)
    
        main_layout = QVBoxLayout()
        main_layout.addWidget(self.QSW)

        self.PlayPAGEB = QPushButton(parent=self.centralwidget)
        self.PlayPAGEB.setGeometry(QRect(620, 10, 75, 23))
        self.PlayPAGEB.setCheckable(True)
        self.PlayPAGEB.setChecked(True)
        self.PlayPAGEB.setAutoExclusive(True)
        self.PlayPAGEB.setObjectName("PlayPAGEB")
        self.PlayPAGEB.clicked.connect(lambda:self.QSW.setCurrentIndex(0))

        self.SettingsPAGEB = QPushButton(parent=self.centralwidget)
        self.SettingsPAGEB.setGeometry(QRect(540, 10, 75, 23))
        self.SettingsPAGEB.setCheckable(True)
        self.SettingsPAGEB.setChecked(False)
        self.SettingsPAGEB.setAutoExclusive(True)
        self.SettingsPAGEB.setObjectName("SettingsPAGEB")
        self.SettingsPAGEB.clicked.connect(lambda:self.QSW.setCurrentIndex(1))

        self.NewsPAGEB = QPushButton(parent=self.centralwidget)
        self.NewsPAGEB.setGeometry(QRect(700, 10, 75, 23))
        self.NewsPAGEB.setCheckable(True)
        self.NewsPAGEB.setChecked(False)
        self.NewsPAGEB.setAutoExclusive(True)
        self.NewsPAGEB.setObjectName("NewsPAGEB")
        self.NewsPAGEB.clicked.connect(lambda:self.QSW.setCurrentIndex(2))

        self.SitesPAGEB = QPushButton(parent=self.centralwidget)
        self.SitesPAGEB.setGeometry(QRect(780, 10, 75, 23))
        self.SitesPAGEB.setCheckable(True)
        self.SitesPAGEB.setChecked(False)
        self.SitesPAGEB.setAutoExclusive(True)
        self.SitesPAGEB.setObjectName("SitesPAGEB")
        self.SitesPAGEB.clicked.connect(lambda:self.QSW.setCurrentIndex(3))

        self.Support = QPushButton(parent=self.centralwidget)
        self.Support.setGeometry(QRect(280, 10, 101, 23))
        self.Support.setObjectName("Support")

        self.Icon_Profile = QLabel(parent=self.centralwidget)
        self.Icon_Profile.setGeometry(QRect(0, 0, 41, 41))
        self.Icon_Profile.setText("")
        self.Icon_Profile.setPixmap(QPixmap(""))
        self.Icon_Profile.setScaledContents(True)
        self.Icon_Profile.setObjectName("Icon_Profile")

        self.UName_Profile = QLabel(parent=self.centralwidget)
        self.UName_Profile.setGeometry(QRect(50, 10, 141, 21))
        font.setPointSize(12)
        self.UName_Profile.setFont(font)
        self.UName_Profile.setObjectName("UName_Profile")

        self.Profile = QPushButton(parent=self.centralwidget)
        self.Profile.setGeometry(QRect(200, 10, 71, 23))
        self.Profile.setFlat(False)
        self.Profile.setObjectName("Profile")

        self.WALP = QLabel(parent=self.centralwidget)
        self.WALP.setGeometry(QRect(-14, -8, 901, 51))
        self.WALP.setText("")
        self.WALP.setPixmap(QPixmap("Texture/7.png"))
        self.WALP.setScaledContents(True)
        self.WALP.setObjectName("WALP")


        self.WALP.raise_()
        self.Icon_Profile.raise_()
        self.QSW.raise_()
        self.PlayPAGEB.raise_()
        self.SettingsPAGEB.raise_()
        self.NewsPAGEB.raise_()
        self.SitesPAGEB.raise_()
        self.Support.raise_()
        self.UName_Profile.raise_()
        self.Profile.raise_()
        self.web_view1.raise_()
        self.web_view2.raise_()
        
        self.launch_thread = LaunchThread()
        self.launch_thread.state_update_signal.connect(self.state_update)
        self.launch_thread.progress_update_signal.connect(self.update_progress)

        MainWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi()
        self.QSW.setCurrentIndex(0)
        QMetaObject.connectSlotsByName(MainWindow)

    def retranslateUi(self):
        _tr = QCoreApplication.translate
        if lang == "Ru_ru":
            self.start_progress_label.setText(_tr("MainWindow", "Жду действий юзера:"))
            self.start_button.setText(_tr("MainWindow", "Играть"))
            self.username.setPlaceholderText(_tr("MainWindow", "Username"))
            self.groupBox.setTitle(_tr("MainWindow", "Открыть папку"))
            self.OMD.setText(_tr("MainWindow", "Minecraft Directory"))
            self.Omods.setText(_tr("MainWindow", "Моды"))
            self.Oshaders.setText(_tr("MainWindow", "Шейдеры"))
            self.ORS.setText(_tr("MainWindow", "Ресурс паки"))
            self.Osaves.setText(_tr("MainWindow", "Миры"))
            self.Text_hello.setHtml(_tr("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
                                        "<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
                                        "p, li { white-space: pre-wrap; }\n"
                                        "</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
                                        "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:16pt;\">Привет это Minecraft Launcher был создан</span></p>\n"
                                        "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:16pt;\">Командой VC-Team (VeCodis-Team)</span></p>\n"
                                        "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:16pt;\">У нас есть свой установщик приложений.</span></p>\n"
                                        "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:16pt;\">Можно найти в вкладке &quot;новости&quot; или &quot;наш сайт&quot;</span></p></body></html>"))

            self.Pashalko_Skrimer.setText(_tr("MainWindow", "Опыт"))
            self.TextRam.setText(_tr("MainWindow", "RAM:"))
            

            self.Your_PC.setText(_tr("MainWindow", "Твой ПК"))
            self.Abouts_This_Programm.setText(_tr("MainWindow", "О программе"))
            self.Text2.setText(_tr("MainWindow", "При запуске Майнкрафт:"))
            self.MLaunchSelected.setItemText(0, _tr("MainWindow", "Ничего"))
            self.MLaunchSelected.setItemText(1, _tr("MainWindow", "Скрывать Лаунчер"))
            self.LaunguageText.setText(_tr("MainWindow", "Язык:"))
            self.Subscribe_NL.setText(_tr("MainWindow", "Подпиаться на Nedohackers Lite"))
            self.onVirus.setText(_tr("MainWindow", "Включить вирусы"))
            self.Subscribe_Nedohackers.setText(_tr("MainWindow", "Подпиаться на Недохакеры"))
            self.VersionOld.setText(_tr("MainWindow", "Версия: OLD"))
            self.Fonk.setText(_tr("MainWindow", "Фонк"))
            self.PlayPAGEB.setText(_tr("MainWindow", "Игра"))
            self.SettingsPAGEB.setText(_tr("MainWindow", "Настройки"))
            self.NewsPAGEB.setText(_tr("MainWindow", "Новости"))
            self.SitesPAGEB.setText(_tr("MainWindow", "Наш сайт"))
            self.Support.setText(_tr("MainWindow", "Тех. Поддержка"))
            self.Profile.setText(_tr("MainWindow", "Профиль"))
            self.Save_Setting.setText(_tr("MainWindow", "Сохранить"))
        elif lang == "En_vecodis-team":
            self.start_progress_label.setText(_tr("MainWindow", "Жду действий юзера:"))
            self.start_button.setText(_tr("MainWindow", "Играть"))
            self.username.setPlaceholderText(_tr("MainWindow", "Username"))
            self.groupBox.setTitle(_tr("MainWindow", "Открыть папку"))
            self.OMD.setText(_tr("MainWindow", "Minecraft Directory"))
            self.Omods.setText(_tr("MainWindow", "Моды"))
            self.Oshaders.setText(_tr("MainWindow", "Шейдеры"))
            self.ORS.setText(_tr("MainWindow", "Ресурс паки"))
            self.Osaves.setText(_tr("MainWindow", "Миры"))
            self.Text_hello.setHtml(_tr("MainWindow", "<!DOCTYPE HTML PUBLIC \"-//W3C//DTD HTML 4.0//EN\" \"http://www.w3.org/TR/REC-html40/strict.dtd\">\n"
                                        "<html><head><meta name=\"qrichtext\" content=\"1\" /><style type=\"text/css\">\n"
                                        "p, li { white-space: pre-wrap; }\n"
                                        "</style></head><body style=\" font-family:\'MS Shell Dlg 2\'; font-size:8.25pt; font-weight:400; font-style:normal;\">\n"
                                        "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:16pt;\">Привет это Minecraft Launcher был создан</span></p>\n"
                                        "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:16pt;\">Командой VC-Team (VeCodis-Team)</span></p>\n"
                                        "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:16pt;\">У нас есть свой установщик приложений.</span></p>\n"
                                        "<p style=\" margin-top:0px; margin-bottom:0px; margin-left:0px; margin-right:0px; -qt-block-indent:0; text-indent:0px;\"><span style=\" font-size:16pt;\">Можно найти в вкладке &quot;новости&quot; или &quot;наш сайт&quot;</span></p></body></html>"))
            
            self.Pashalko_Skrimer.setText(_tr("MainWindow", "Опыт"))
            self.TextRam.setText(_tr("MainWindow", "RAM:"))
            self.Your_PC.setText(_tr("MainWindow", "Твой ПК"))

            self.Abouts_This_Programm.setText(_tr("MainWindow", "О программе"))

            self.Text2.setText(_tr("MainWindow", "При запуске Майнкрафт:"))
            self.MLaunchSelected.setItemText(0, _tr("MainWindow", "Ничего"))
            self.MLaunchSelected.setItemText(1, _tr("MainWindow", "Скрывать Лаунчер"))

            self.LaunguageText.setText(_tr("MainWindow", "Язык:"))
            
            self.Subscribe_NL.setText(_tr("MainWindow", "Подпиаться на Nedohackers Lite"))
            self.onVirus.setText(_tr("MainWindow", "Включить вирусы"))
            self.Subscribe_Nedohackers.setText(_tr("MainWindow", "Подпиаться на Недохакеры"))
            self.VersionOld.setText(_tr("MainWindow", "Версия: OLD"))
            self.Fonk.setText(_tr("MainWindow", "Фонк"))

            self.PlayPAGEB.setText(_tr("MainWindow", "Игра"))
            self.SettingsPAGEB.setText(_tr("MainWindow", "Настройки"))
            self.NewsPAGEB.setText(_tr("MainWindow", "Новости"))
            self.SitesPAGEB.setText(_tr("MainWindow", "Наш сайт"))
            self.Support.setText(_tr("MainWindow", "Тех. Поддержка"))
            
            self.Profile.setText(_tr("MainWindow", "Профиль"))

            self.Save_Setting.setText(_tr("MainWindow", "Сохранить"))

        self.UName_Profile.setText(_tr("MainWindow", f"{L_profile}"))

        self.Language_Select.setItemText(0, _tr("MainWindow", "(Russian) Русский"))
        self.Language_Select.setItemText(1, _tr("MainWindow", "(English) Ломаный"))


        self.version_select.addItems(["1.21","1.20","1.19","1.18.2",\
                                        "1.17.1","1.16.5","1.15.2","1.15",\
                                        "1.14.4","1.13","1.12.2","1.11",\
                                            "1.10","1.9","1.8","1.7","1.6","1.5","1.4","1.3","1.2","1.1","1.0"])

    def AboutProgram(self):
        try:
            result = run(['INFO-Programm.exe', '--start'], check=True)

            if result.returncode == 0:
                print("Successful")
        except FileNotFoundError:
            message = "Файл INFO-Programm.exe не найден!" \
            " Переустановите или Обновите программу через наш Установщик Приложений"
            error_message(message)
        except CalledProcessError as e:
            message = f'Ошибка при выполнении файла:\n{e}'
            warning_message(message)

    def show_system_info(self):
    # Сбор основной информации о системе
        system_info = f"""
Система: {platform.system()}
Версия ядра OS: {platform.release()}
Архитектура: {platform.architecture()[0]}
Процессор: {platform.processor()}
Имя машины: {platform.node()}
Python-версия: {version}
    """
    
        # Информация о дисках
        disk_info = ""
        for partition in psutil.disk_partitions(all=True):
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                total_gb = round(usage.total / (1024**3), 2)
                used_gb = round(usage.used / (1024**3), 2)
                free_gb = round(usage.free / (1024**3), 2)
            
                disk_info += f"\nДиск: {partition.device}\n" \
                             f"Точка монтирования: {partition.mountpoint}\n" \
                             f"Состояние ФС: {partition.fstype}\n" \
                             f"Общий объем: {total_gb} ГБ\n" \
                             f"Использовано: {used_gb} ГБ ({round((usage.used/usage.total)*100)}%)\n" \
                             f"Свободно: {free_gb} ГБ\n"
            except PermissionError:
                pass
        
        # Создаем окно сообщений с собранной информацией
        msg_box = QMessageBox()
        msg_box.setWindowTitle("Информация о системе")
        msg_box.setIcon(QMessageBox.Icon.Information)
        msg_box.setText(f"{system_info}{disk_info}")
        msg_box.exec()

    def save_settings(self):
        s_ram = self.SelectRAM.currentText()

        cnf.set("Setting", "RAM", s_ram)
        with open('config.ini', 'w') as cnf_file:
            cnf.write(cnf_file)

    def state_update(self, value):
        self.start_button.setDisabled(value)
        self.start_progress_label.setVisible(value)
        self.start_progress.setVisible(value)
    def update_progress(self, progress, max_progress, label):
        self.start_progress.setValue(progress)
        self.start_progress.setMaximum(max_progress)
        self.start_progress_label.setText(label)
    def launch_game(self):
        self.launch_thread.launch_setup_signal.emit(self.version_select.currentText(), self.username.text())
        self.launch_thread.start()


if __name__ == "__main__":
    app = QApplication(argv); MW = QMainWindow()
    app.setStyle('Windows')
    ui = Ui_MW(); ui.setupUi(MW)

    MW.setWindowOpacity(0.9)

    #Иконка приложния
    icon = QIcon("Texture\\i.png")
    MW.setWindowIcon(icon)

    # Темный фон окна
    palette = MW.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor(30, 30, 30))
    MW.setPalette(palette)

    MW.show()
    exit(app.exec())

