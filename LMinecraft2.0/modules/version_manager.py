"""
Управление версиями Minecraft с использованием minecraft-launcher-lib
"""

from minecraft_launcher_lib import fabric, forge
import requests
import json

class VersionManager:
    """Менеджер версий Minecraft"""
    
    def __init__(self):
        self.cached_forge_versions = {}
        self.cached_fabric_versions = {}
        self.cached_vanilla_versions = []
        
    def get_vanilla_versions(self, use_cache=True):
        """Получить версии Vanilla"""
        if use_cache and self.cached_vanilla_versions:
            return self.cached_vanilla_versions
        
        try:
            # Получаем версии из Mojang API
            response = requests.get("https://launchermeta.mojang.com/mc/game/version_manifest.json", timeout=10)
            if response.status_code == 200:
                data = response.json()
                # Берем только релизные версии
                versions = [v['id'] for v in data['versions'] if v['type'] == 'release']
                self.cached_vanilla_versions = versions
                return versions
        except:
            pass
        
        # Если API недоступно, возвращаем статический список
        default_versions = [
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
        self.cached_vanilla_versions = default_versions
        return default_versions
    
    def get_forge_versions(self, mc_version=None, use_cache=True):
        """Получить версии Forge"""
        try:
            if mc_version:
                # Получаем версии Forge для конкретной версии Minecraft
                if use_cache and mc_version in self.cached_forge_versions:
                    return self.cached_forge_versions[mc_version]
                
                versions = forge.list_forge_versions()
                # Фильтруем версии по версии Minecraft
                forge_versions = []
                for version in versions:
                    if mc_version in version:
                        forge_versions.append(version)
                
                self.cached_forge_versions[mc_version] = forge_versions
                return forge_versions
            else:
                # Получаем все версии Forge
                return forge.list_forge_versions()
        except Exception as e:
            print(f"Ошибка получения версий Forge: {e}")
            return []
    
    def get_fabric_versions(self, mc_version=None, use_cache=True):
        """Получить версии Fabric"""
        try:
            if mc_version:
                # Получаем версии Fabric для конкретной версии Minecraft
                if use_cache and mc_version in self.cached_fabric_versions:
                    return self.cached_fabric_versions[mc_version]
                
                # Получаем все версии Minecraft
                mc_versions = fabric.get_all_minecraft_versions()
                fabric_versions = []
                
                # Для каждой версии Minecraft получаем loader версии
                for version_info in mc_versions:
                    if version_info['version'] == mc_version:
                        loader_versions = fabric.get_all_loader_versions()
                        fabric_versions = loader_versions
                        break
                
                self.cached_fabric_versions[mc_version] = fabric_versions
                return fabric_versions
            else:
                # Получаем все версии Fabric Loader
                return fabric.get_all_loader_versions()
        except Exception as e:
            print(f"Ошибка получения версий Fabric: {e}")
            return []
    
    def is_forge_version_valid(self, version):
        """Проверка валидности версии Forge"""
        try:
            return forge.is_forge_version_valid(version)
        except:
            return False
    
    def supports_automatic_install(self, version):
        """Поддерживает ли версия автоматическую установку"""
        try:
            return forge.supports_automatic_install(version)
        except:
            return False
    
    def get_latest_stable_minecraft_version(self):
        """Получить последнюю стабильную версию Minecraft"""
        try:
            return fabric.get_latest_stable_minecraft_version()
        except:
            return "1.20.1"
    
    def is_minecraft_version_supported(self, version, loader_type='fabric'):
        """Поддерживается ли версия Minecraft"""
        try:
            if loader_type == 'fabric':
                versions = fabric.get_all_minecraft_versions()
                for v in versions:
                    if v['version'] == version:
                        return True
            return False
        except:
            return True  # На всякий случай возвращаем True
    
    def get_all_minecraft_versions(self):
        """Получить все версии Minecraft"""
        try:
            return fabric.get_all_minecraft_versions()
        except:
            return []