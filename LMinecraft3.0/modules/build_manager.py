"""
Управление сборками Minecraft
"""
import os
import json
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

class BuildManager:
    """Менеджер сборок Minecraft"""
    
    def __init__(self, minecraft_dir):
        self.minecraft_dir = Path(minecraft_dir)
        self.builds_dir = self.minecraft_dir / "builds"
        self.builds_dir.mkdir(exist_ok=True)
        self.current_build = None
    
    def create_build(self, name, version, loader_type=None, loader_version=None, description=""):
        """Создание новой сборки"""
        build_dir = self.builds_dir / name
        
        # Проверяем, существует ли уже сборка с таким именем
        if build_dir.exists():
            # Добавляем timestamp к имени
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            name = f"{name}_{timestamp}"
            build_dir = self.builds_dir / name
        
        build_dir.mkdir(exist_ok=True)
        
        build_info = {
            'name': name,
            'version': version,
            'loader_type': loader_type,  # 'forge', 'fabric', None
            'loader_version': loader_version,
            'description': description,
            'created_at': datetime.now().isoformat(),
            'last_modified': datetime.now().isoformat(),
            'mods': [],
            'resourcepacks': [],
            'shaderpacks': [],
            'configs': [],
            'worlds': []
        }
        
        # Сохраняем информацию о сборке
        with open(build_dir / "build.json", 'w', encoding='utf-8') as f:
            json.dump(build_info, f, indent=2, ensure_ascii=False)
        
        # Создаем структуру папок
        (build_dir / "mods").mkdir(exist_ok=True)
        (build_dir / "resourcepacks").mkdir(exist_ok=True)
        (build_dir / "shaderpacks").mkdir(exist_ok=True)
        (build_dir / "config").mkdir(exist_ok=True)
        (build_dir / "saves").mkdir(exist_ok=True)
        (build_dir / "logs").mkdir(exist_ok=True)
        
        return build_info
    
    def list_builds(self):
        """Список доступных сборок"""
        builds = []
        for build_folder in self.builds_dir.iterdir():
            if build_folder.is_dir():
                build_json = build_folder / "build.json"
                if build_json.exists():
                    try:
                        with open(build_json, 'r', encoding='utf-8') as f:
                            build_info = json.load(f)
                            build_info['path'] = str(build_folder)
                            builds.append(build_info)
                    except:
                        continue
        return sorted(builds, key=lambda x: x['created_at'], reverse=True)
    
    def get_build_info(self, name):
        """Получить информацию о сборке"""
        build_json = self.builds_dir / name / "build.json"
        if build_json.exists():
            try:
                with open(build_json, 'r', encoding='utf-8') as f:
                    build_info = json.load(f)

                # Убеждаемся, что все необходимые поля присутствуют
                default_info = {
                    'name': name,
                    'version': 'Неизвестно',
                    'loader_type': None,
                    'loader_version': None,
                    'description': '',
                    'created_at': 'Неизвестно',
                    'last_modified': 'Неизвестно',
                    'mods': [],
                    'resourcepacks': [],
                    'shaderpacks': [],
                    'configs': [],
                    'worlds': []
                }
            
                # Обновляем значения по умолчанию данными из файла
                for key in default_info:
                    if key in build_info:
                        default_info[key] = build_info[key]
            
                default_info['path'] = str(self.builds_dir / name)
                return default_info
            except Exception as e:
                print(f"Ошибка загрузки информации о сборке {name}: {e}")
                return None
        return None
    
    def delete_build(self, name):
        """Удаление сборки"""
        build_dir = self.builds_dir / name
        if build_dir.exists():
            try:
                shutil.rmtree(build_dir)
                return True
            except Exception as e:
                print(f"Ошибка удаления сборки {name}: {e}")
                return False
        return False
    
    def activate_build(self, name):
        """Активация сборки (установка в папку Minecraft)"""
        build_info = self.get_build_info(name)
        if not build_info:
            return False
        
        try:
            build_dir = Path(build_info['path'])
            
            # Копируем файлы сборки в папку Minecraft
            self._copy_folder_contents(build_dir / "mods", self.minecraft_dir / "mods")
            self._copy_folder_contents(build_dir / "resourcepacks", self.minecraft_dir / "resourcepacks")
            self._copy_folder_contents(build_dir / "shaderpacks", self.minecraft_dir / "shaderpacks")
            self._copy_folder_contents(build_dir / "config", self.minecraft_dir / "config")
            self._copy_folder_contents(build_dir / "saves", self.minecraft_dir / "saves")
            
            # Сохраняем текущую активную сборку
            self.current_build = name
            
            # Обновляем время последнего использования
            build_info['last_used'] = datetime.now().isoformat()
            with open(build_dir / "build.json", 'w', encoding='utf-8') as f:
                json.dump(build_info, f, indent=2, ensure_ascii=False)
            
            return True
        except Exception as e:
            print(f"Ошибка активации сборки {name}: {e}")
            return False
    
    def export_build(self, name, export_path):
        """Экспорт сборки в архив"""
        build_dir = self.builds_dir / name
        if not build_dir.exists():
            return False
        
        export_path = Path(export_path)
        if export_path.suffix.lower() != '.zip':
            export_path = export_path.with_suffix('.zip')
        
        try:
            with zipfile.ZipFile(export_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for root, dirs, files in os.walk(build_dir):
                    for file in files:
                        file_path = Path(root) / file
                        arcname = file_path.relative_to(self.builds_dir)
                        zipf.write(file_path, arcname)
            return True
        except Exception as e:
            print(f"Ошибка экспорта сборки {name}: {e}")
            return False
    
    def import_build(self, zip_path, name=None):
        """Импорт сборки из архива"""
        zip_path = Path(zip_path)
        if not zip_path.exists():
            return False
        
        # Если имя не указано, используем имя архива
        if not name:
            name = zip_path.stem
        
        build_dir = self.builds_dir / name
        
        # Если папка уже существует, создаем уникальное имя
        counter = 1
        original_name = name
        while build_dir.exists():
            name = f"{original_name}_{counter}"
            build_dir = self.builds_dir / name
            counter += 1
        
        try:
            build_dir.mkdir(exist_ok=True)
            
            with zipfile.ZipFile(zip_path, 'r') as zipf:
                zipf.extractall(build_dir)
            
            return True
        except Exception as e:
            print(f"Ошибка импорта сборки {zip_path}: {e}")
            if build_dir.exists():
                shutil.rmtree(build_dir)
            return False
    
    def add_mod_to_build(self, build_name, mod_path):
        """Добавить мод в сборку"""
        build_dir = self.builds_dir / build_name
        if not build_dir.exists():
            return False
        
        mods_dir = build_dir / "mods"
        mods_dir.mkdir(exist_ok=True)
        
        mod_file = Path(mod_path)
        if mod_file.exists():
            try:
                shutil.copy2(mod_file, mods_dir / mod_file.name)
                
                # Обновляем информацию о сборке
                build_info = self.get_build_info(build_name)
                if build_info:
                    if mod_file.name not in build_info['mods']:
                        build_info['mods'].append(mod_file.name)
                        build_info['last_modified'] = datetime.now().isoformat()
                        
                        build_json = build_dir / "build.json"
                        with open(build_json, 'w', encoding='utf-8') as f:
                            json.dump(build_info, f, indent=2, ensure_ascii=False)
                
                return True
            except Exception as e:
                print(f"Ошибка добавления мода: {e}")
                return False
        return False
    
    def _copy_folder_contents(self, src, dst):
        """Копирование содержимого папки"""
        if not src.exists():
            return
        
        dst.mkdir(exist_ok=True)
        
        # Очищаем целевую папку
        for item in dst.iterdir():
            try:
                if item.is_file():
                    item.unlink()
                elif item.is_dir():
                    shutil.rmtree(item)
            except:
                pass
        
        # Копируем новое содержимое
        for item in src.iterdir():
            try:
                if item.is_file():
                    shutil.copy2(item, dst / item.name)
                elif item.is_dir():
                    shutil.copytree(item, dst / item.name)
            except Exception as e:
                print(f"Ошибка копирования {item}: {e}")
                continue