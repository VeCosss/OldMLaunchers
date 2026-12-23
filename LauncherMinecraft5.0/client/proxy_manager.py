"""
Менеджер прокси и обхода блокировок
"""
import requests
import random
import socket
import socks
import threading
import time
from urllib.parse import urlparse
from typing import Optional, List, Dict
import json
import os
from pathlib import Path

class ProxyManager:
    """Менеджер прокси для обхода блокировок"""
    
    def __init__(self):
        self.proxies = []
        self.current_proxy = None
        self.proxy_list_urls = [
            "https://raw.githubusercontent.com/proxifly/free-proxy-list/main/proxies/all/data.json",
            "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
            "https://www.proxy-list.download/api/v1/get?type=http"
        ]
        self.working_proxies = []
        self.lock = threading.Lock()
        self.last_update = 0
        
    def get_free_proxies(self) -> List[Dict]:
        """Получение бесплатных прокси из публичных источников"""
        proxies = []
        
        for url in self.proxy_list_urls:
            try:
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    if 'github' in url:
                        # GitHub raw format
                        data = response.json()
                        for p in data:
                            proxies.append({
                                'ip': p.get('ip', p.get('proxy', '')).split(':')[0],
                                'port': int(p.get('port', p.get('proxy', '').split(':')[1] if ':' in p.get('proxy', '') else 8080)),
                                'protocol': p.get('protocol', 'http')
                            })
                    else:
                        # Другие форматы
                        lines = response.text.strip().split('\n')
                        for line in lines[:50]:  # Берем первые 50
                            if ':' in line:
                                parts = line.strip().split(':')
                                if len(parts) >= 2:
                                    proxies.append({
                                        'ip': parts[0],
                                        'port': int(parts[1]),
                                        'protocol': 'http'
                                    })
            except:
                continue
        
        return proxies
    
    def check_proxy(self, proxy: Dict, test_url: str = "http://google.com") -> bool:
        """Проверка работоспособности прокси"""
        try:
            proxies = {
                'http': f"{proxy['protocol']}://{proxy['ip']}:{proxy['port']}",
                'https': f"{proxy['protocol']}://{proxy['ip']}:{proxy['port']}"
            }
            response = requests.get(test_url, proxies=proxies, timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def update_proxy_list(self) -> List[Dict]:
        """Обновление списка рабочих прокси"""
        if time.time() - self.last_update < 300:  # Обновляем раз в 5 минут
            return self.working_proxies
        
        with self.lock:
            print("🔄 Обновление списка прокси...")
            all_proxies = self.get_free_proxies()
            working = []
            
            # Проверяем первые 20 прокси
            for proxy in all_proxies[:20]:
                if self.check_proxy(proxy):
                    working.append(proxy)
                    print(f"✅ Рабочий прокси: {proxy['ip']}:{proxy['port']}")
            
            self.working_proxies = working
            self.last_update = time.time()
            
            return working
    
    def get_random_working_proxy(self) -> Optional[Dict]:
        """Получение случайного рабочего прокси"""
        if not self.working_proxies or time.time() - self.last_update > 300:
            self.update_proxy_list()
        
        if self.working_proxies:
            return random.choice(self.working_proxies)
        return None
    
    def get_requests_session(self) -> requests.Session:
        """Получение сессии с настроенным прокси"""
        session = requests.Session()
        proxy = self.get_random_working_proxy()
        
        if proxy:
            proxy_url = f"{proxy['protocol']}://{proxy['ip']}:{proxy['port']}"
            session.proxies = {
                'http': proxy_url,
                'https': proxy_url
            }
            print(f"🔌 Использую прокси: {proxy['ip']}:{proxy['port']}")
        
        # Добавляем случайные заголовки
        session.headers.update({
            'User-Agent': self.get_random_user_agent(),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        
        return session
    
    def get_random_user_agent(self) -> str:
        """Получение случайного User-Agent"""
        user_agents = [
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36 Edg/119.0.0.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
        ]
        return random.choice(user_agents)

class TorManager:
    """Менеджер для работы через Tor"""
    
    def __init__(self):
        self.tor_process = None
        self.tor_running = False
    
    def start_tor(self):
        """Запуск Tor процесса"""
        try:
            import subprocess
            import platform
            
            if platform.system() == 'Windows':
                # Для Windows нужно указать путь к tor.exe
                tor_path = "C:\\Tor\\tor.exe"  # Измените на ваш путь
            else:
                tor_path = "tor"
            
            self.tor_process = subprocess.Popen(
                [tor_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
            self.tor_running = True
            time.sleep(5)  # Ждем запуска
            print("🌐 Tor запущен")
            return True
        except Exception as e:
            print(f"❌ Ошибка запуска Tor: {e}")
            return False
    
    def stop_tor(self):
        """Остановка Tor"""
        if self.tor_process:
            self.tor_process.terminate()
            self.tor_running = False
    
    def get_tor_session(self):
        """Получение сессии через Tor"""
        session = requests.Session()
        session.proxies = {
            'http': 'socks5h://127.0.0.1:9050',
            'https': 'socks5h://127.0.0.1:9050'
        }
        return session

class DnsOverHttps:
    """DNS-over-HTTPS для обхода блокировок DNS"""
    
    def __init__(self):
        self.doh_servers = [
            'https://cloudflare-dns.com/dns-query',
            'https://dns.google/dns-query',
            'https://dns.quad9.net/dns-query'
        ]
    
    def resolve(self, domain: str) -> Optional[str]:
        """Резолвинг домена через DoH"""
        for server in self.doh_servers:
            try:
                params = {
                    'name': domain,
                    'type': 'A'
                }
                headers = {'Accept': 'application/dns-json'}
                
                response = requests.get(server, params=params, headers=headers, timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    if 'Answer' in data:
                        for answer in data['Answer']:
                            if answer['type'] == 1:  # A record
                                return answer['data']
            except:
                continue
        return None

class SmartConnector:
    """Умный коннектор с автоматическим выбором метода подключения"""
    
    def __init__(self, main_url: str, backup_urls: List[str] = None):
        self.main_url = main_url
        self.backup_urls = backup_urls or []
        self.proxy_manager = ProxyManager()
        self.tor_manager = TorManager()
        self.doh = DnsOverHttps()
        self.connection_methods = ['direct', 'proxy', 'tor', 'dns_bypass']
        self.current_method = None
        self.last_successful = None
    
    def test_connection(self, url: str, method: str = 'direct') -> bool:
        """Тестирование подключения определенным методом"""
        try:
            if method == 'direct':
                response = requests.get(url, timeout=10)
                return response.status_code == 200
            
            elif method == 'proxy':
                session = self.proxy_manager.get_requests_session()
                response = session.get(url, timeout=15)
                return response.status_code == 200
            
            elif method == 'tor':
                if not self.tor_manager.tor_running:
                    self.tor_manager.start_tor()
                session = self.tor_manager.get_tor_session()
                response = session.get(url, timeout=30)
                return response.status_code == 200
            
            elif method == 'dns_bypass':
                # Получаем IP через DoH
                parsed = urlparse(url)
                ip = self.doh.resolve(parsed.netloc)
                if ip:
                    # Подменяем hosts
                    direct_url = url.replace(parsed.netloc, ip)
                    headers = {'Host': parsed.netloc}
                    response = requests.get(direct_url, headers=headers, timeout=10)
                    return response.status_code == 200
            
        except:
            return False
        return False
    
    def get_best_connection(self) -> Optional[str]:
        """Поиск лучшего метода подключения"""
        print("🔍 Поиск оптимального способа подключения...")
        
        # Сначала пробуем прямой метод
        if self.test_connection(self.main_url, 'direct'):
            print("✅ Прямое подключение работает")
            self.current_method = 'direct'
            return self.main_url
        
        # Пробуем через прокси
        for method in ['proxy', 'dns_bypass']:
            if self.test_connection(self.main_url, method):
                print(f"✅ Подключение через {method} работает")
                self.current_method = method
                return self.main_url
        
        # Пробуем Tor (медленно, но надежно)
        if self.test_connection(self.main_url, 'tor'):
            print("✅ Подключение через Tor работает")
            self.current_method = 'tor'
            return self.main_url
        
        # Пробуем бэкап URL
        for backup in self.backup_urls:
            if self.test_connection(backup, 'direct'):
                print(f"✅ Подключение к бэкап серверу работает")
                self.current_method = 'direct'
                return backup
        
        print("❌ Не удалось подключиться ни одним способом")
        return None
    
    def get_session(self) -> Optional[requests.Session]:
        """Получение сессии с настроенным подключением"""
        url = self.get_best_connection()
        if not url:
            return None
        
        if self.current_method == 'direct':
            return requests.Session()
        elif self.current_method == 'proxy':
            return self.proxy_manager.get_requests_session()
        elif self.current_method == 'tor':
            return self.tor_manager.get_tor_session()
        elif self.current_method == 'dns_bypass':
            session = requests.Session()
            # Настройки для DNS bypass
            return session
        
        return None

class ConnectionTester:
    """Тестер подключения к различным сервисам"""
    
    @staticmethod
    def test_sites() -> Dict[str, bool]:
        """Тестирование доступности популярных сайтов"""
        sites = {
            'google': 'https://www.google.com',
            'github': 'https://github.com',
            'cloudflare': 'https://www.cloudflare.com',
            'yandex': 'https://yandex.ru',
            'mailru': 'https://mail.ru'
        }
        
        results = {}
        for name, url in sites.items():
            try:
                response = requests.get(url, timeout=5)
                results[name] = response.status_code == 200
            except:
                results[name] = False
        
        return results
    
    @staticmethod
    def get_connection_info() -> Dict:
        """Получение информации о текущем подключении"""
        try:
            response = requests.get('https://api.ipify.org?format=json', timeout=5)
            ip = response.json()['ip']
            
            response = requests.get(f'http://ip-api.com/json/{ip}', timeout=5)
            geo = response.json()
            
            return {
                'ip': ip,
                'country': geo.get('country', 'Unknown'),
                'city': geo.get('city', 'Unknown'),
                'isp': geo.get('isp', 'Unknown'),
                'proxy': 'proxy' in response.text.lower()
            }
        except:
            return {
                'ip': 'Unknown',
                'country': 'Unknown',
                'city': 'Unknown',
                'isp': 'Unknown',
                'proxy': False
            }