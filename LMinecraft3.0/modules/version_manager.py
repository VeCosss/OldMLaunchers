"""
Менеджер версий Minecraft
Здесь используются ВАШИ версии из старого лаунчера
"""
import requests
from minecraft_launcher_lib.utils import get_version_list

class VersionManager:
    """Класс для управления версиями Minecraft"""
    
    def __init__(self):
        # ВАШИ ВЕРСИИ из старого лаунчера
        self.your_versions = [
            "1.21.4", "1.21.3", "1.21.2", "1.21.1", "1.21",
            "1.20.6", "1.20.5", "1.20.4", "1.20.3", "1.20.2", "1.20.1",
            "1.19.4", "1.19.3", "1.19.2", "1.19.1",
            "1.18.2", "1.18.1",
            "1.17.1",
            "1.16.5", "1.16.4", "1.16.3", "1.16.2", "1.16.1",
            "1.15.2", "1.15.1",
            "1.14.4", "1.14.3", "1.14.2", "1.14.1",
            "1.13.2", "1.13.1",
            "1.12.2", "1.12.1",
            "1.11.2", "1.11.1",
            "1.10.2", "1.10.1",
            "1.9.4", "1.9.3", "1.9.2", "1.9.1",
            "1.8.9", "1.8.8", "1.8.7", "1.8.6", "1.8.5", "1.8.4", "1.8.3", "1.8.2", "1.8.1",
            "1.7.10", "1.7.9", "1.7.8", "1.7.7", "1.7.6", "1.7.5", "1.7.4", "1.7.3", "1.7.2",
            "1.6.4", "1.6.2", "1.6.1",
            "1.5.2", "1.5.1",
            "1.4.7", "1.4.6", "1.4.5", "1.4.4", "1.4.3", "1.4.2",
            "1.3.2", "1.3.1",
            "1.2.5", "1.2.4", "1.2.3", "1.2.2", "1.2.1",
            "1.1",
            "1.0"
        ]
        
        # Кэш для версий
        self.cache = {
            'vanilla': self.your_versions,  # Используем ваши версии по умолчанию
            'forge': [],
            'fabric': []
        }
    
    def get_all_versions(self):
        """Получение всех версий (ваши + официальные)"""
        try:
            # Пробуем получить официальные версии
            official = get_version_list()
            if official:
                # Добавляем официальные версии
                all_versions = list(set(self.your_versions + [v['id'] for v in official]))
                all_versions.sort(reverse=True)
                return all_versions
        except:
            pass
        
        # Если не получилось, возвращаем ваши версии
        return self.your_versions
    
    def get_vanilla_versions(self):
        """Получение ванильных версий"""
        return [v for v in self.get_all_versions() if not any(x in v.lower() for x in ['forge', 'fabric', 'optifine'])]
    
    def get_forge_versions(self):
        """Получение Forge версий"""
        try:
            from minecraft_launcher_lib.forge import list_forge_versions
            return list_forge_versions()
        except:
            # Если не получилось, генерируем из ваших версий
            return [f"{v}-forge" for v in self.your_versions[:10]]
    
    def get_fabric_versions(self):
        """Получение Fabric версий"""
        try:
            from minecraft_launcher_lib.fabric import get_all_loader_versions
            return get_all_loader_versions()
        except:
            return ["0.15.11", "0.15.10", "0.15.9", "0.15.8"]
    
    def is_version_installed(self, version, minecraft_dir):
        """Проверка, установлена ли версия"""
        import os
        from pathlib import Path
        
        version_dir = Path(minecraft_dir) / "versions" / version
        return version_dir.exists() and (version_dir / f"{version}.jar").exists()
    
    def get_installed_versions(self, minecraft_dir):
        """Получение установленных версий"""
        import os
        from pathlib import Path
        
        versions_dir = Path(minecraft_dir) / "versions"
        if not versions_dir.exists():
            return []
        
        installed = []
        for item in versions_dir.iterdir():
            if item.is_dir() and (item / f"{item.name}.jar").exists():
                installed.append(item.name)
        
        return installed