// Глобальная переменная для бэкенда
let backend = null;

// Инициализация WebChannel
document.addEventListener("DOMContentLoaded", function() {
    new QWebChannel(qt.webChannelTransport, function(channel) {
        backend = channel.objects.backend;
        console.log("✅ WebChannel connected");
        
        if (backend) {
            // Загружаем все данные
            backend.get_news();
            backend.get_all_versions();
            backend.get_mods();
            backend.get_builds();
            
            // Подключаем сигналы
            backend.log_signal.connect(function(message, level) {
                addToConsole(`[${level}] ${message}`);
            });
            
            backend.connection_status.connect(function(connected, message) {
                updateConnectionStatus(connected, message);
            });
        }
    });
    
    // Навигация
    setupNavigation();
    
    // Поиск
    setupSearch();
    
    // RAM слайдер
    setupRamSlider();
});

// Навигация по вкладкам
function setupNavigation() {
    document.querySelectorAll('.nav-item').forEach(item => {
        item.addEventListener('click', function() {
            document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
            this.classList.add('active');
            
            const section = this.dataset.section;
            document.querySelectorAll('.content-section').forEach(s => s.classList.add('hidden'));
            document.getElementById(section + '-section').classList.remove('hidden');
        });
    });
}

// Поиск версий
function setupSearch() {
    const searchInput = document.getElementById('version-search');
    if (searchInput) {
        searchInput.addEventListener('input', function(e) {
            const search = e.target.value.toLowerCase();
            document.querySelectorAll('.version-item').forEach(item => {
                const text = item.querySelector('span')?.textContent.toLowerCase() || '';
                item.style.display = text.includes(search) ? 'flex' : 'none';
            });
        });
    }
}

// RAM слайдер
function setupRamSlider() {
    const slider = document.getElementById('ram-slider');
    const value = document.getElementById('ram-value');
    
    if (slider && value) {
        slider.addEventListener('input', function(e) {
            value.textContent = e.target.value + ' MB';
        });
    }
}

// Обновление статуса подключения
function updateConnectionStatus(connected, message) {
    const el = document.getElementById('connection-status');
    if (el) {
        const color = connected ? '#4CAF50' : '#e74c3c';
        el.innerHTML = `<span style="color: ${color};">●</span> ${message}`;
    }
}

// Функции для новостей
function updateNews(data) {
    try {
        const newsData = typeof data === 'string' ? JSON.parse(data) : data;
        const newsGrid = document.getElementById('news-grid');
        if (!newsGrid) return;
        
        newsGrid.innerHTML = '';
        
        if (Array.isArray(newsData) && newsData.length > 0) {
            newsData.forEach(news => {
                const card = document.createElement('div');
                card.className = 'news-card';
                card.innerHTML = `
                    <div class="news-image" style="background: linear-gradient(135deg, #3498db, #9b59b6);"></div>
                    <div class="news-content">
                        <h3>${news.title || 'Новость'}</h3>
                        <p>${news.description || ''}</p>
                        <span class="news-badge">${news.date || ''}</span>
                    </div>
                `;
                newsGrid.appendChild(card);
            });
        } else {
            newsGrid.innerHTML = '<p style="color: #aaa;">Новости загружаются...</p>';
        }
    } catch (e) {
        console.error('Error updating news:', e);
    }
}

// Функции для версий
function updateVersions(data) {
    try {
        const versionsData = typeof data === 'string' ? JSON.parse(data) : data;
        const versionList = document.getElementById('version-list');
        if (!versionList) return;
        
        versionList.innerHTML = '';
        
        let versions = [];
        if (Array.isArray(versionsData)) {
            versions = versionsData;
        } else if (versionsData.versions) {
            versions = versionsData.versions;
        }
        
        if (versions.length === 0) {
            versionList.innerHTML = '<div class="version-item">Нет доступных версий</div>';
            return;
        }
        
        let installedCount = 0;
        
        versions.forEach(v => {
            const div = document.createElement('div');
            div.className = 'version-item';
            if (v.installed) {
                div.classList.add('selected');
                installedCount++;
            }
            div.dataset.version = v.version || v;
            
            div.innerHTML = `
                <div style="display: flex; align-items: center; gap: 10px;">
                    <span>${v.version || v}</span>
                    ${v.type ? `<span class="version-type ${v.type}">${v.type}</span>` : ''}
                    ${v.installed ? '<span class="version-installed">✓</span>' : ''}
                </div>
                <div>
                    <button class="btn btn-small btn-success" onclick="event.stopPropagation(); installVersion('${v.version || v}')">📥</button>
                </div>
            `;
            
            div.onclick = function() {
                document.querySelectorAll('.version-item').forEach(el => el.classList.remove('selected'));
                this.classList.add('selected');
            };
            
            versionList.appendChild(div);
        });
        
        // Обновляем счетчики
        const totalEl = document.getElementById('total-versions');
        if (totalEl) totalEl.textContent = versions.length;
        
        const installedEl = document.getElementById('installed-versions');
        if (installedEl) installedEl.textContent = installedCount;
        
    } catch (e) {
        console.error('Error updating versions:', e);
    }
}

// Функции для сборок
function updateBuilds(data) {
    try {
        const buildsData = typeof data === 'string' ? JSON.parse(data) : data;
        const buildsGrid = document.getElementById('builds-grid');
        if (!buildsGrid) return;
        
        buildsGrid.innerHTML = '';
        
        if (Array.isArray(buildsData) && buildsData.length > 0) {
            buildsData.forEach(build => {
                const card = document.createElement('div');
                card.className = 'build-card';
                card.innerHTML = `
                    <h3>${build.name || 'Без названия'}</h3>
                    <div class="build-meta">
                        <span>${build.version || '?'}</span>
                        <span class="version-type ${build.loader || 'vanilla'}">${build.loader || 'vanilla'}</span>
                    </div>
                    <p>Модов: ${build.mods?.length || 0}</p>
                    <div class="build-actions">
                        <button class="btn btn-primary btn-small" onclick="activateBuild('${build.name}')">Активировать</button>
                    </div>
                `;
                buildsGrid.appendChild(card);
            });
        } else {
            buildsGrid.innerHTML = '<p style="color: #aaa; padding: 50px; text-align: center;">Нет доступных сборок</p>';
        }
        
        const totalEl = document.getElementById('total-builds');
        if (totalEl) totalEl.textContent = buildsData.length || 0;
        
    } catch (e) {
        console.error('Error updating builds:', e);
        const buildsGrid = document.getElementById('builds-grid');
        if (buildsGrid) {
            buildsGrid.innerHTML = '<p style="color: #e74c3c;">Ошибка загрузки сборок</p>';
        }
    }
}

// Функции для модов
function updateMods(data) {
    try {
        const modsData = typeof data === 'string' ? JSON.parse(data) : data;
        
        const popularGrid = document.getElementById('popular-mods-grid');
        const installedGrid = document.getElementById('installed-mods-grid');
        
        if (popularGrid) {
            popularGrid.innerHTML = '<p style="color: #aaa;">Моды будут доступны позже</p>';
        }
        
        if (installedGrid) {
            installedGrid.innerHTML = '<p style="color: #aaa;">Нет установленных модов</p>';
        }
        
        const totalEl = document.getElementById('total-mods');
        if (totalEl) totalEl.textContent = '0';
        
    } catch (e) {
        console.error('Error updating mods:', e);
    }
}

// Установка версии
function installVersion(version) {
    if (backend) {
        backend.install_version(JSON.stringify({version: version}));
        addToConsole(`📥 Установка ${version}...`);
    } else {
        addToConsole('❌ Бэкенд не подключен');
    }
}

// Активация сборки
function activateBuild(name) {
    if (backend) {
        backend.activate_build(name);
        addToConsole(`📦 Активация сборки: ${name}`);
    }
}

// Запуск игры
function launchGame() {
    if (!backend) return;
    
    const selected = document.querySelector('.version-item.selected');
    const username = document.getElementById('settings-username')?.value || 'Player';
    const ram = document.getElementById('ram-slider')?.value + 'M' || '4096M';
    
    backend.launch_game(JSON.stringify({
        version: selected ? selected.dataset.version : '1.20.1',
        username: username,
        ram: ram
    }));
    
    addToConsole(`🚀 Запуск игры...`);
}

// Сохранение настроек
function saveSettings() {
    if (!backend) return;
    
    const settings = {
        username: document.getElementById('settings-username')?.value,
        ram: document.getElementById('ram-slider')?.value + 'M',
        minecraft_dir: document.getElementById('minecraft-dir')?.value,
        java_path: document.getElementById('java-path')?.value
    };
    
    backend.save_settings(JSON.stringify(settings));
    
    const display = document.getElementById('username-display');
    if (display) display.textContent = settings.username;
    
    addToConsole('💾 Настройки сохранены');
}

// Фильтрация версий
function filterVersions(filter) {
    document.querySelectorAll('.filter-btn').forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');
    
    // Пока просто обновляем список
    if (backend) backend.get_all_versions();
}

// Консоль
function addToConsole(message) {
    const console = document.getElementById('console');
    if (!console) return;
    
    const line = document.createElement('div');
    line.className = 'console-line';
    
    if (message.includes('ERROR') || message.includes('❌')) {
        line.classList.add('error');
    } else if (message.includes('✅')) {
        line.classList.add('success');
    }
    
    line.textContent = message;
    console.appendChild(line);
    console.scrollTop = console.scrollHeight;
}

function clearConsole() {
    const console = document.getElementById('console');
    if (console) console.innerHTML = '';
}

// Управление окном
function closeApp() { if (backend) backend.close_app(); }
function minimizeApp() { if (backend) backend.minimize_window(); }
function maximizeApp() { if (backend) backend.maximize_window(); }
function testConnection() { if (backend) backend.test_connection(); }
function reconnect() { if (backend) backend.reconnect(); }

// Загружаем данные при старте
setTimeout(() => {
    if (backend) {
        backend.get_news();
        backend.get_all_versions();
    }
}, 500);