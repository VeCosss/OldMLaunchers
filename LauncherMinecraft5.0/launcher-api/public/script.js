// Загрузка данных с API
const API_URL = window.location.origin;

// Загрузка новостей
async function loadNews() {
    try {
        const response = await fetch(`${API_URL}/api/news`);
        const news = await response.json();
        
        const newsGrid = document.getElementById('news-grid');
        if (!newsGrid) return;
        
        newsGrid.innerHTML = '';
        
        news.forEach(item => {
            const card = document.createElement('div');
            card.className = 'news-card';
            card.dataset.category = item.category || 'release';
            
            card.innerHTML = `
                <div class="news-image" style="background: linear-gradient(135deg, ${item.color1 || '#3498db'}, ${item.color2 || '#9b59b6'});"></div>
                <div class="news-content">
                    <span class="news-date">${item.date}</span>
                    <h3>${item.title}</h3>
                    <p>${item.description}</p>
                    <span class="news-badge">${item.badge || 'Новость'}</span>
                </div>
            `;
            
            newsGrid.appendChild(card);
        });
        
    } catch (e) {
        console.error('Ошибка загрузки новостей:', e);
    }
}

// Загрузка модов
async function loadMods() {
    try {
        const response = await fetch(`${API_URL}/api/mods`);
        const mods = await response.json();
        
        const catalog = document.getElementById('mods-catalog');
        if (!catalog) return;
        
        catalog.innerHTML = '';
        
        mods.forEach(mod => {
            const card = document.createElement('div');
            card.className = 'mod-card';
            card.dataset.mcVersion = mod.mc_version;
            card.dataset.loader = mod.loader;
            card.dataset.name = mod.name.toLowerCase();
            
            card.innerHTML = `
                <img src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%233498db'%3E%3Cpath d='M20 8h-2.81c-.45-.78-1.07-1.45-1.82-1.96L17 4.41 15.59 3l-2.17 2.17C12.96 5.06 12.49 5 12 5s-.96.06-1.41.17L8.41 3 7 4.41l1.62 1.63C7.88 6.55 7.26 7.22 6.81 8H4v2h2.09c-.05.33-.09.66-.09 1v1H4v2h2v1c0 .34.04.67.09 1H4v2h2.81c1.79 2.59 5.01 4 8.19 4s6.4-1.41 8.19-4H20v-2h-2.09c.05-.33.09-.66.09-1v-1h2v-2h-2v-1c0-.34-.04-.67-.09-1H20V8z'/%3E%3C/svg%3E" alt="${mod.name}">
                <h4>${mod.name}</h4>
                <p>${mod.description}</p>
                <div class="mod-meta">
                    <span class="mod-version">${mod.mc_version}</span>
                    <span class="mod-loader ${mod.loader}">${mod.loader}</span>
                </div>
                <button class="btn btn-primary btn-small" onclick="downloadMod('${mod.id}')">Скачать</button>
            `;
            
            catalog.appendChild(card);
        });
        
    } catch (e) {
        console.error('Ошибка загрузки модов:', e);
    }
}

// Фильтрация новостей
function filterNews(category) {
    document.querySelectorAll('.filter-btn').forEach(btn => {
        btn.classList.toggle('active', btn.textContent.toLowerCase() === category || (category === 'all' && btn.textContent === 'Все'));
    });
    
    const cards = document.querySelectorAll('.news-card');
    cards.forEach(card => {
        if (category === 'all' || card.dataset.category === category) {
            card.style.display = 'block';
        } else {
            card.style.display = 'none';
        }
    });
}

// Поиск модов
function setupModSearch() {
    const searchInput = document.getElementById('mod-search');
    const versionFilter = document.getElementById('version-filter');
    const loaderFilter = document.getElementById('loader-filter');
    
    function filterMods() {
        const searchTerm = searchInput?.value.toLowerCase() || '';
        const version = versionFilter?.value || 'all';
        const loader = loaderFilter?.value || 'all';
        
        const cards = document.querySelectorAll('.mod-card');
        cards.forEach(card => {
            const matchesSearch = card.dataset.name.includes(searchTerm);
            const matchesVersion = version === 'all' || card.dataset.mcversion === version;
            const matchesLoader = loader === 'all' || card.dataset.loader.includes(loader);
            
            card.style.display = matchesSearch && matchesVersion && matchesLoader ? 'block' : 'none';
        });
    }
    
    searchInput?.addEventListener('input', filterMods);
    versionFilter?.addEventListener('change', filterMods);
    loaderFilter?.addEventListener('change', filterMods);
}

// Скачивание мода (заглушка)
function downloadMod(modId) {
    alert(`Скачивание мода ${modId} будет доступно в лаунчере!`);
}

// Загрузка при открытии страницы
document.addEventListener('DOMContentLoaded', () => {
    if (document.getElementById('news-grid')) {
        loadNews();
    }
    
    if (document.getElementById('mods-catalog')) {
        loadMods();
        setupModSearch();
    }
});