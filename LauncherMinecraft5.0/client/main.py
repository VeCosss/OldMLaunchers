"""
Minecraft Launcher с подключением к серверу (БЫСТРЫЙ СТАРТ)
"""
import sys
import os
import json
import requests
from pathlib import Path
from datetime import datetime

from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox, QSystemTrayIcon, QMenu
from PyQt6.QtCore import QUrl, QThread, pyqtSignal, QObject, Qt, QPoint
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtCore import pyqtSlot
from PyQt6.QtGui import QMouseEvent, QIcon, QPixmap, QColor

# Конфигурация - ТВОЙ URL С RALWAY
SERVER_URL = "https://minecraftserver-production-c7e3.up.railway.app/api"

class ServerConnection:
    """Быстрое подключение к серверу БЕЗ прокси"""
    
    def __init__(self):
        self.server_url = SERVER_URL
        self.session = requests.Session()
        self.connected = False
        self.connect()
    
    def connect(self) -> bool:
        """Простое подключение без прокси"""
        try:
            print("🌐 Подключение к серверу...")
            response = self.session.get(f"{self.server_url}/status", timeout=5)
            
            if response.status_code == 200:
                print(f"✅ Подключено к {self.server_url}")
                self.connected = True
                return True
            else:
                print(f"❌ Ошибка: {response.status_code}")
                self.connected = False
                return False
                
        except Exception as e:
            print(f"❌ Ошибка подключения: {e}")
            self.connected = False
            return False
    
    def get(self, endpoint: str, params: dict = None):
        """GET запрос"""
        if not self.connected:
            self.connect()
        
        try:
            url = f"{self.server_url}/{endpoint.lstrip('/')}"
            response = self.session.get(url, params=params, timeout=10)
            return response
        except:
            return None
    
    def post(self, endpoint: str, data: dict = None):
        """POST запрос"""
        if not self.connected:
            self.connect()
        
        try:
            url = f"{self.server_url}/{endpoint.lstrip('/')}"
            response = self.session.post(url, json=data, timeout=10)
            return response
        except:
            return None

class LauncherCore(QObject):
    """Ядро лаунчера"""
    
    log_signal = pyqtSignal(str, str)
    progress_signal = pyqtSignal(int, str)
    versions_signal = pyqtSignal(str)
    builds_signal = pyqtSignal(str)
    mods_signal = pyqtSignal(str)
    news_signal = pyqtSignal(str)
    connection_status = pyqtSignal(bool, str)
    
    def __init__(self):
        super().__init__()
        
        # Подключаемся к серверу
        self.server = ServerConnection()
        
        # Загружаем конфиг
        self.load_config()
        
        # Получаем данные
        self.fetch_server_data()
        
        self.log("✅ Лаунчер запущен", "info")
        
        # Статус подключения
        if self.server.connected:
            self.connection_status.emit(True, "Онлайн")
        else:
            self.connection_status.emit(False, "Офлайн")
    
    def load_config(self):
        """Загрузка конфига"""
        config_file = Path("config.json")
        if config_file.exists():
            with open(config_file, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
        else:
            self.config = {
                'username': 'Player',
                'ram': '4096M',
                'java_path': 'java',
                'minecraft_dir': str(Path.home() / '.minecraft')
            }
    
    def fetch_server_data(self):
        """Получение данных с сервера"""
        try:
            # Новости
            response = self.server.get('/news')
            if response and response.status_code == 200:
                self.news_signal.emit(json.dumps(response.json()))
            
            # Версии
            response = self.server.get('/versions')
            if response and response.status_code == 200:
                self.versions_signal.emit(json.dumps(response.json()))
            
            # Моды
            response = self.server.get('/mods')
            if response and response.status_code == 200:
                self.mods_signal.emit(json.dumps(response.json()))
            
            # Сборки
            response = self.server.get('/builds')
            if response and response.status_code == 200:
                self.builds_signal.emit(json.dumps(response.json()))
                
        except Exception as e:
            self.log(f"❌ Ошибка: {e}", "error")
    
    def log(self, message, level="info"):
        """Логирование"""
        self.log_signal.emit(message, level)
        print(f"[{level.upper()}] {message}")
    
    # ============= МЕТОДЫ ДЛЯ JS =============
    
    @pyqtSlot()
    def get_all_versions(self):
        response = self.server.get('/versions')
        if response and response.status_code == 200:
            self.versions_signal.emit(json.dumps(response.json()))
    
    @pyqtSlot()
    def get_builds(self):
        response = self.server.get('/builds')
        if response and response.status_code == 200:
            self.builds_signal.emit(json.dumps(response.json()))
    
    @pyqtSlot()
    def get_mods(self):
        response = self.server.get('/mods')
        if response and response.status_code == 200:
            self.mods_signal.emit(json.dumps(response.json()))
    
    @pyqtSlot()
    def get_news(self):
        response = self.server.get('/news')
        if response and response.status_code == 200:
            self.news_signal.emit(json.dumps(response.json()))
    
    @pyqtSlot(str)
    def launch_game(self, data_json):
        data = json.loads(data_json)
        self.log(f"🚀 Запуск {data.get('version')} от {data.get('username')}", "info")
        
        # Отправляем статистику
        self.server.post('/stats', data={
            'username': data.get('username'),
            'version': data.get('version'),
            'ram': data.get('ram')
        })
    
    @pyqtSlot(str)
    def save_settings(self, data_json):
        """Сохранение настроек из JS"""
        try:
            data = json.loads(data_json)
            
            # Обновляем конфиг
            for key, value in data.items():
                self.config[key] = value
            
            # Сохраняем в файл
            with open("config.json", 'w', encoding='utf-8') as f:
                json.dump(self.config, f, indent=4)
            
            self.log("💾 Настройки сохранены", "info")
            
        except Exception as e:
            self.log(f"❌ Ошибка сохранения: {e}", "error")
    
    @pyqtSlot(str)
    def install_version(self, data_json):
        data = json.loads(data_json)
        self.log(f"📥 Установка {data.get('version')}", "info")
        # Здесь будет логика установки
    
    @pyqtSlot(str)
    def activate_build(self, name):
        self.log(f"📦 Активация сборки: {name}", "info")
    
    @pyqtSlot(str)
    def send_feedback(self, data_json):
        data = json.loads(data_json)
        response = self.server.post('/feedback', data=data)
        if response and response.status_code == 200:
            self.log("✅ Спасибо за отзыв!", "success")
        else:
            self.log("❌ Ошибка отправки", "error")
    
    @pyqtSlot()
    def reconnect(self):
        self.log("🔄 Переподключение...", "info")
        if self.server.connect():
            self.fetch_server_data()
            self.connection_status.emit(True, "Онлайн")
        else:
            self.connection_status.emit(False, "Офлайн")
    
    @pyqtSlot()
    def test_connection(self):
        info = "🌐 Статус подключения:\n"
        info += f"• Сервер: {self.server.server_url}\n"
        info += f"• Статус: {'✅ Онлайн' if self.server.connected else '❌ Офлайн'}"
        self.log(info, "info")
    
    @pyqtSlot()
    def close_app(self):
        self.log("👋 Выход", "info")
        QApplication.quit()
    
    @pyqtSlot()
    def minimize_window(self):
        if QApplication.activeWindow():
            QApplication.activeWindow().showMinimized()
    
    @pyqtSlot()
    def maximize_window(self):
        if QApplication.activeWindow():
            if QApplication.activeWindow().isMaximized():
                QApplication.activeWindow().showNormal()
            else:
                QApplication.activeWindow().showMaximized()
                
class MainWindow(QMainWindow):
    """Главное окно"""
    
    def __init__(self):
        super().__init__()
        
        # Настройки окна
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setGeometry(100, 100, 1200, 800)
        
        self.drag_pos = None
        
        # Создаем ядро
        self.core = LauncherCore()
        
        # Создаем трей
        self.create_tray_icon()
        
        # Веб виджет
        self.web_view = QWebEngineView()
        self.web_view.setStyleSheet("background: transparent; border: none;")
        self.setCentralWidget(self.web_view)
        
        # Канал для связи с JS
        self.channel = QWebChannel()
        self.channel.registerObject("backend", self.core)
        self.web_view.page().setWebChannel(self.channel)
        
        # Подключаем сигналы
        self.core.log_signal.connect(self.on_log)
        self.core.versions_signal.connect(self.on_versions)
        self.core.builds_signal.connect(self.on_builds)
        self.core.mods_signal.connect(self.on_mods)
        self.core.news_signal.connect(self.on_news)
        self.core.connection_status.connect(self.on_connection_status)
        
        # Загружаем HTML
        self.load_html()
    
    def create_tray_icon(self):
        """Иконка в трее"""
        self.tray_icon = QSystemTrayIcon(self)
        
        # Простая иконка
        pixmap = QPixmap(64, 64)
        pixmap.fill(QColor(52, 152, 219))
        self.tray_icon.setIcon(QIcon(pixmap))
        
        # Меню
        tray_menu = QMenu()
        show_action = tray_menu.addAction("Показать")
        show_action.triggered.connect(self.show)
        
        reconnect_action = tray_menu.addAction("Переподключиться")
        reconnect_action.triggered.connect(self.core.reconnect)
        
        test_action = tray_menu.addAction("Тест соединения")
        test_action.triggered.connect(self.core.test_connection)
        
        tray_menu.addSeparator()
        
        quit_action = tray_menu.addAction("Выход")
        quit_action.triggered.connect(self.core.close_app)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.show()
    
    def load_html(self):
        """Загрузка HTML с отдельными файлами"""
        html_path = Path(__file__).parent / "index.html"
        css_path = Path(__file__).parent / "style.css"
        js_path = Path(__file__).parent / "script.js"
    
        if html_path.exists():
            with open(html_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
        
            # Читаем CSS и JS
            css_content = ""
            js_content = ""
        
            if css_path.exists():
                with open(css_path, 'r', encoding='utf-8') as f:
                    css_content = f.read()
        
            if js_path.exists():
                with open(js_path, 'r', encoding='utf-8') as f:
                    js_content = f.read()
        
            # Вставляем CSS и JS прямо в HTML (чтобы работало в QWebEngine)
            html_content = html_content.replace('</head>', f'<style>{css_content}</style></head>')
            html_content = html_content.replace('</body>', f'<script>{js_content}</script></body>')
        
            self.web_view.setHtml(html_content)
            print("✅ HTML загружен с отдельными файлами")
        else:
            print(f"❌ HTML не найден: {html_path}")
    
    def on_connection_status(self, connected, message):
        """Статус подключения"""
        color = "#4CAF50" if connected else "#e74c3c"
        js = f"""
        var el = document.getElementById('connection-status');
        if (el) el.innerHTML = '<span style="color: {color};">●</span> {message}';
        """
        self.web_view.page().runJavaScript(js)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and event.position().y() < 50:
            self.drag_pos = event.globalPosition().toPoint()
    
    def mouseMoveEvent(self, event):
        if self.drag_pos:
            delta = event.globalPosition().toPoint() - self.drag_pos
            self.move(self.pos() + delta)
            self.drag_pos = event.globalPosition().toPoint()
    
    def mouseReleaseEvent(self, event):
        self.drag_pos = None
    
    def on_log(self, message, level):
        js = f"addToConsole?.({json.dumps(message)});"
        self.web_view.page().runJavaScript(js)
    
    def on_versions(self, data):
        js = f"updateVersions?.({data});"
        self.web_view.page().runJavaScript(js)
    
    def on_builds(self, data):
        js = f"updateBuilds?.({data});"
        self.web_view.page().runJavaScript(js)
    
    def on_mods(self, data):
        js = f"updateMods?.({data});"
        self.web_view.page().runJavaScript(js)
    
    def on_news(self, data):
        js = f"updateNews?.({data});"
        self.web_view.page().runJavaScript(js)

def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    print("=" * 50)
    print("🚀 Minecraft Launcher")
    print("=" * 50)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
