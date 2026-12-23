from http.server import BaseHTTPRequestHandler
import json
from datetime import datetime
import os
from pathlib import Path

# Загружаем данные из JSON файлов
def load_json(filename):
    try:
        path = Path(__file__).parent.parent / 'data' / filename
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Разбираем путь
        path = self.path.split('?')[0]
        
        # CORS заголовки
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        
        # Роутинг
        if path == '/api/status' or path == '/':
            response = {
                "status": "online",
                "server": "Vercel",
                "time": datetime.now().isoformat()
            }
            
        elif path == '/api/versions':
            response = load_json('versions.json')
            
        elif path == '/api/news':
            response = load_json('news.json')
            
        elif path == '/api/mods':
            response = load_json('mods.json')
            
        elif path == '/api/builds':
            response = load_json('builds.json')
            
        elif path == '/api/config':
            response = {
                "launcher": {
                    "min_version": "1.0.0",
                    "latest_version": "2.0.0",
                    "default_ram": "4096M"
                }
            }
            
        else:
            response = {"error": "Not found"}
            self.send_response(404)
        
        self.wfile.write(json.dumps(response, ensure_ascii=False).encode())
    
    def do_POST(self):
        # Для POST запросов (статистика, фидбек)
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data)
            print(f"📥 Получены данные: {data}")
            
            response = {"success": True, "message": "Данные получены"}
        except:
            response = {"success": False, "message": "Ошибка"}
        
        self.wfile.write(json.dumps(response).encode())
    
    def do_OPTIONS(self):
        # Для CORS preflight
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()