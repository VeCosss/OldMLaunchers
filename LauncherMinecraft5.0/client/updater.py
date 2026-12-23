"""
Модуль для обновлений лаунчера
"""
import requests
import json
import os
import sys
import hashlib
import base64
import hmac
from pathlib import Path

class LauncherUpdater:
    """Класс для работы с обновлениями"""
    
    def __init__(self, api_url, secret_key):
        self.api_url = api_url
        self.secret_key = secret_key
        self.session = requests.Session()
    
    def check_for_updates(self, current_version):
        """Проверка наличия обновлений"""
        try:
            response = self.session.post(
                f"{self.api_url}/check_update",
                json={'version': current_version},
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return data.get('update_available', False), data
            return False, None
        except Exception as e:
            print(f"Ошибка проверки обновлений: {e}")
            return False, None
    
    def download_update(self, download_url, save_path):
        """Скачивание обновления"""
        try:
            response = self.session.get(
                f"{self.api_url}{download_url}",
                stream=True,
                timeout=30
            )
            
            if response.status_code == 200:
                total_size = int(response.headers.get('content-length', 0))
                downloaded = 0
                
                with open(save_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            progress = (downloaded / total_size) * 100
                            yield progress
                
                yield 100
            else:
                yield -1
        except Exception as e:
            print(f"Ошибка скачивания: {e}")
            yield -1
    
    def decrypt_response(self, encrypted_data):
        """Расшифровка ответа от сервера"""
        try:
            data = base64.b64decode(encrypted_data['data']).decode()
            signature = encrypted_data['signature']
            
            # Проверяем подпись
            expected = hmac.new(
                self.secret_key.encode(),
                data.encode(),
                hashlib.sha256
            ).hexdigest()
            
            if hmac.compare_digest(expected, signature):
                return json.loads(data)
            else:
                print("Ошибка проверки подписи!")
                return None
        except Exception as e:
            print(f"Ошибка расшифровки: {e}")
            return None
    
    def get_config(self):
        """Получение конфигурации с сервера"""
        try:
            response = self.session.get(f"{self.api_url}/config", timeout=10)
            if response.status_code == 200:
                return self.decrypt_response(response.json())
            return None
        except Exception as e:
            print(f"Ошибка получения конфигурации: {e}")
            return None
    
    def get_news(self):
        """Получение новостей"""
        try:
            response = self.session.get(f"{self.api_url}/news", timeout=10)
            if response.status_code == 200:
                return self.decrypt_response(response.json())
            return None
        except Exception as e:
            print(f"Ошибка получения новостей: {e}")
            return None
    
    def get_versions(self):
        """Получение списка версий"""
        try:
            response = self.session.get(f"{self.api_url}/versions", timeout=10)
            if response.status_code == 200:
                return self.decrypt_response(response.json())
            return None
        except Exception as e:
            print(f"Ошибка получения версий: {e}")
            return None
    
    def get_mods(self):
        """Получение списка модов"""
        try:
            response = self.session.get(f"{self.api_url}/mods", timeout=10)
            if response.status_code == 200:
                return self.decrypt_response(response.json())
            return None
        except Exception as e:
            print(f"Ошибка получения модов: {e}")
            return None
    
    def get_builds(self):
        """Получение списка сборок"""
        try:
            response = self.session.get(f"{self.api_url}/builds", timeout=10)
            if response.status_code == 200:
                return self.decrypt_response(response.json())
            return None
        except Exception as e:
            print(f"Ошибка получения сборок: {e}")
            return None
    
    def send_stats(self, username, version, ram):
        """Отправка статистики"""
        try:
            self.session.post(
                f"{self.api_url}/stats",
                json={
                    'username': username,
                    'version': version,
                    'ram': ram
                },
                timeout=5
            )
        except:
            pass
    
    def send_feedback(self, username, message, rating):
        """Отправка обратной связи"""
        try:
            response = self.session.post(
                f"{self.api_url}/feedback",
                json={
                    'username': username,
                    'message': message,
                    'rating': rating
                },
                timeout=10
            )
            return response.status_code == 200
        except:
            return False