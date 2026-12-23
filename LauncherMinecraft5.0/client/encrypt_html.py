"""
Скрипт для шифрования HTML файла
"""
import base64
import hashlib
import os

def encrypt_html(input_file, output_file, key="your-secret-key"):
    """Шифрование HTML файла"""
    with open(input_file, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    # Простое шифрование (в реальности используйте AES)
    encoded = base64.b64encode(html_content.encode()).decode()
    
    # Создаем загрузчик
    loader = f'''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Minecraft Launcher</title>
    <style>
        body {{ background: #1a1a2e; color: white; font-family: Arial; }}
        .loader {{ 
            position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
            text-align: center;
        }}
        .spinner {{
            border: 4px solid #f3f3f3;
            border-top: 4px solid #3498db;
            border-radius: 50%;
            width: 50px;
            height: 50px;
            animation: spin 2s linear infinite;
            margin: 20px auto;
        }}
        @keyframes spin {{ 0% {{ transform: rotate(0deg); }} 100% {{ transform: rotate(360deg); }} }}
    </style>
</head>
<body>
    <div class="loader">
        <div class="spinner"></div>
        <h2>Загрузка лаунчера...</h2>
    </div>
    
    <script src="qrc:///qtwebchannel/qwebchannel.js"></script>
    <script>
    // Зашифрованный контент
    const encrypted = "{encoded}";
    
    function decrypt(data, key) {{
        try {{
            // Простая дешифровка
            return atob(data);
        }} catch(e) {{
            console.error('Decryption error:', e);
            return '';
        }}
    }}
    
    document.addEventListener("DOMContentLoaded", function() {{
        // Дешифруем и вставляем HTML
        const html = decrypt(encrypted, "key");
        document.open();
        document.write(html);
        document.close();
    }});
    </script>
</body>
</html>
    '''
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(loader)
    
    print(f"✅ Файл зашифрован: {output_file}")

if __name__ == "__main__":
    encrypt_html("index.html", "index.encrypted.html")