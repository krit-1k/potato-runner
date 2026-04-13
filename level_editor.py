"""
Редактор уровней для Potato Runner
Управление:
- ЛКМ - поставить платформу
- ПКМ - удалить платформу
- СКМ (колесо нажатие) - установить точку спавна игрока
- WASD - перемещение камеры
- 1-6 - выбор типа платформы
- Колесо мыши - изменить выбранный параметр (ширина/высота)
- X - переключить параметр (ширина/высота)
- Q - включить/выключить предпросмотр
- + / - - изменить ширину/высоту новой платформы
- F - сохранить уровень
- Z - отмена действия
- L - загрузить уровень
- R - тест уровня (запуск игры)
- F1-F5 - выбор уровня для редактирования
- ESC - выход в меню
"""

import pygame
import json
import os

# Инициализация Pygame
pygame.init()

# Пиксельный шрифт
class PixelFont:
    """Класс для рендеринга текста в пиксельном стиле"""
    def __init__(self, small_font, scale=3):
        self.small_font = small_font
        self.scale = scale
        self.cache = {}
    
    def render(self, text, antialias, color):
        cache_key = (text, color)
        if cache_key in self.cache:
            return self.cache[cache_key].copy()
        
        # Рендерим маленьким шрифтом
        small_surface = self.small_font.render(text, antialias, color)
        
        # Масштабируем с NEAREST для пиксельного эффекта
        new_size = (small_surface.get_width() * self.scale, 
                    small_surface.get_height() * self.scale)
        scaled_surface = pygame.transform.scale(small_surface, new_size)
        
        self.cache[cache_key] = scaled_surface
        return scaled_surface.copy()


# Константы
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
GRID_SIZE = 40  # Размер клетки сетки (увеличен для производительности)
FPS = 60

# Цвета
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (100, 100, 100)
DARK_GRAY = (30, 30, 30)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
BLUE = (50, 100, 255)
YELLOW = (255, 255, 50)
ORANGE = (255, 150, 50)
PURPLE = (150, 50, 255)

# Типы платформ
PLATFORM_TYPES = {
    1: {'name': 'Floor', 'color': (139, 90, 43), 'height': 40, 'key': '1'},
    2: {'name': 'Wall', 'color': (100, 100, 100), 'height': 100, 'key': '2'},
    3: {'name': 'Lava', 'color': (255, 100, 0), 'height': 40, 'key': '3'},
    4: {'name': 'Roof', 'color': (80, 80, 80), 'height': 25, 'key': '4'},
    5: {'name': 'Portal', 'color': (150, 50, 255), 'height': 100, 'key': '5'},
    6: {'name': 'Platform', 'color': (100, 150, 100), 'height': 25, 'key': '6'},
}

# Уровни для редактирования
EDITABLE_LEVELS = {
    1: {'name': 'Warm-up', 'file': 'level_1.json', 'func': 'generate_level_1'},
    2: {'name': 'Factory', 'file': 'edited_level.json', 'func': 'generate_level_2'},
    3: {'name': 'Saw', 'file': 'level_3.json', 'func': 'generate_level_3'},
    4: {'name': 'Tutorial', 'file': 'level_4.json', 'func': 'generate_level_4'},
    5: {'name': 'Chaos', 'file': 'level_5.json', 'func': 'generate_level_5'},
}


class Platform:
    def __init__(self, x, y, width, height, ptype=1):
        self.rect = pygame.Rect(x, y, width, height)
        self.type = ptype
        self.color = PLATFORM_TYPES.get(ptype, PLATFORM_TYPES[1])['color']
    
    def draw(self, surface, camera_x, camera_y):
        draw_x = self.rect.x - camera_x
        draw_y = self.rect.y - camera_y
        pygame.draw.rect(surface, self.color, (draw_x, draw_y, self.rect.width, self.rect.height))
        pygame.draw.rect(surface, WHITE, (draw_x, draw_y, self.rect.width, self.rect.height), 2)


class Editor:
    def __init__(self):
        # Выбранный уровень (должен быть до заголовка окна)
        self.current_level = 2  # По умолчанию уровень 2 (Factory)
        
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        level_name = EDITABLE_LEVELS.get(self.current_level, {}).get('name', 'Unknown')
        pygame.display.set_caption(f"Редактор уровней - Potato Runner (Level {self.current_level}: {level_name})")
        self.clock = pygame.time.Clock()

        # Пиксельные шрифты
        self.small_font = PixelFont(pygame.font.Font(None, 18))
        self.font = PixelFont(pygame.font.Font(None, 24))

        # Камера
        self.camera_x = 0
        self.camera_y = 0

        # Платформы
        self.platforms = []

        # Выбранный тип платформы
        self.selected_type = 1

        # Размер новой платформы
        self.platform_width = 60
        self.platform_height = 40

        # Выбор параметра для изменения (0 = ширина, 1 = высота)
        self.size_param = 0  # По умолчанию ширина

        # Показывать предпросмотр платформы
        self.show_preview = True

        # Сетка
        self.show_grid = False  # Выключена по умолчанию для производительности
        self.snap_to_grid = True

        # История для отмены
        self.history = []

        # Сообщение
        self.message = ""
        self.message_timer = 0

        # FPS счётчик
        self.fps = 0
        self.fps_timer = 0

        # Кэширование для оптимизации
        self.grid_surface = None
        self.grid_dirty = True

        # Точка спавна игрока
        self.spawn_x = 50
        self.spawn_y = 300

        # Загрузка существующего уровня
        self.load_level_data()
    
    def load_level_data(self):
        """Загрузить выбранный уровень для редактирования"""
        try:
            from levels import generate_level_1, generate_level_2, generate_level_3, generate_level_4, generate_level_5

            level_funcs = {
                1: generate_level_1,
                2: generate_level_2,
                3: generate_level_3,
                4: generate_level_4,
                5: generate_level_5,
            }

            level_func = level_funcs.get(self.current_level, generate_level_2)
            level_data = level_func()

            # Проверяем, есть ли в данных точка спавна (новый формат)
            if isinstance(level_data, dict) and 'spawn_x' in level_data:
                self.spawn_x = level_data['spawn_x']
                self.spawn_y = level_data['spawn_y']
                level_platforms = level_data['platforms']
            else:
                # Старый формат - только список платформ
                self.spawn_x = 50
                self.spawn_y = 300
                level_platforms = level_data

            self.platforms = []
            for pdata in level_platforms:
                if len(pdata) == 5:
                    x, y, w, h, ptype = pdata
                    # Конвертируем тип
                    type_map = {'floor': 1, 'wall': 2, 'lava': 3, 'roof': 4, 'portal': 5}
                    ptype_num = type_map.get(ptype, 1)
                else:
                    x, y, w, h = pdata
                    ptype_num = 1
                self.platforms.append(Platform(x, y, w, h, ptype_num))
            self.show_message(f"Loaded {len(self.platforms)} platforms (Level {self.current_level})")
        except Exception as e:
            self.show_message(f"Load error: {e}")

    def show_message(self, text):
        self.message = text
        self.message_timer = 180  # 3 seconds at 60 FPS

    def save_to_file(self, filename=None):
        """Save level to JSON"""
        if filename is None:
            # Используем файл для текущего уровня - сохраняем прямо в assets
            file_name = EDITABLE_LEVELS.get(self.current_level, {}).get('file', 'edited_level.json')
            filename = os.path.join(os.path.dirname(__file__), 'assets', file_name)

        data = {
            'spawn_x': self.spawn_x,
            'spawn_y': self.spawn_y,
            'platforms': []
        }
        
        for p in self.platforms:
            type_map = {1: 'floor', 2: 'wall', 3: 'lava', 4: 'roof', 5: 'portal', 6: 'floor'}
            data['platforms'].append({
                'x': p.rect.x,
                'y': p.rect.y,
                'w': p.rect.width,
                'h': p.rect.height,
                'type': type_map.get(p.type, 'floor')
            })

        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

        self.show_message(f"Saved to {filename}")
    
    def increment_version(self):
        """Увеличить версию игры на 0.1"""
        try:
            version_file = os.path.join(os.path.dirname(__file__), 'version.py')
            with open(version_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Находим текущую версию
            import re
            match = re.search(r'VERSION\s*=\s*"([\d.]+)"', content)
            if match:
                current_version = float(match.group(1))
                new_version = current_version + 0.1
                new_version_str = f"{new_version:.1f}"
                
                # Заменяем версию
                new_content = re.sub(
                    r'VERSION\s*=\s*"[\d.]+"',
                    f'VERSION = "{new_version_str}"',
                    content
                )
                
                with open(version_file, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                
                print(f"Version updated: {current_version} -> {new_version_str}")
        except Exception as e:
            print(f"Failed to increment version: {e}")
    
    def get_mouse_pos(self):
        """Получить позицию мыши в мире"""
        mx, my = pygame.mouse.get_pos()
        world_x = mx + self.camera_x
        world_y = my + self.camera_y
        
        if self.snap_to_grid:
            world_x = (world_x // GRID_SIZE) * GRID_SIZE
            world_y = (world_y // GRID_SIZE) * GRID_SIZE
        
        return world_x, world_y
    
    def handle_events(self):
        """Обработка событий"""
        running = True
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False

                # Выбор уровня (F1-F5)
                if event.key in [pygame.K_F1, pygame.K_F2, pygame.K_F3, pygame.K_F4, pygame.K_F5]:
                    level_num = event.key - pygame.K_F1 + 1
                    if level_num in EDITABLE_LEVELS:
                        self.current_level = level_num
                        pygame.display.set_caption(f"Редактор уровней - Potato Runner (Level {self.current_level}: {EDITABLE_LEVELS[level_num]['name']})")
                        self.load_level_data()

                # Выбор типа платформы
                if event.key in [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6]:
                    self.selected_type = event.key - pygame.K_1 + 1
                    self.platform_height = PLATFORM_TYPES[self.selected_type]['height']
                    self.show_message(f"Type: {PLATFORM_TYPES[self.selected_type]['name']}")

                # Сохранение
                if event.key == pygame.K_f:
                    self.save_to_file()

                # Загрузка
                if event.key == pygame.K_l:
                    self.load_from_file()

                # Отмена
                if event.key == pygame.K_z:
                    if self.platforms:
                        self.platforms.pop()
                        self.show_message("Undone")

                # Сетка
                if event.key == pygame.K_g:
                    self.show_grid = not self.show_grid
                if event.key == pygame.K_h:
                    self.snap_to_grid = not self.snap_to_grid

                # Изменение размера новой платформы
                if event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                    if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                        self.platform_height += 10
                    else:
                        self.platform_width += 10
                if event.key == pygame.K_MINUS:
                    if pygame.key.get_mods() & pygame.KMOD_SHIFT:
                        self.platform_height = max(20, self.platform_height - 10)
                    else:
                        self.platform_width = max(20, self.platform_width - 10)

                # Переключение параметра размера (ширина/высота)
                if event.key == pygame.K_x:
                    self.size_param = 1 - self.size_param
                    param_name = "Width" if self.size_param == 0 else "Height"
                    self.show_message(f"Changing: {param_name}")

                # Переключение предпросмотра
                if event.key == pygame.K_q:
                    self.show_preview = not self.show_preview
                    self.show_message(f"Preview: {'ON' if self.show_preview else 'OFF'}")

                # Тест уровня
                if event.key == pygame.K_r:
                    self.save_to_file("test_level.json")
                    self.show_message("Saved for test! Copy from test_level.json")
            
            # Колесо мыши - изменение размера
            if event.type == pygame.MOUSEWHEEL:
                if self.size_param == 0:
                    self.platform_width += event.y * 10
                    self.platform_width = max(20, self.platform_width)
                else:
                    self.platform_height += event.y * 10
                    self.platform_height = max(20, self.platform_height)
            
            # Кнопки мыши
            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # ЛКМ - поставить платформу
                    mx, my = pygame.mouse.get_pos()
                    world_x, world_y = self.get_mouse_pos()

                    # Проверяем клик по панели выбора типа
                    if self.check_type_selector_click(mx, my):
                        continue

                    # Ставим новую платформу
                    platform = Platform(world_x, world_y, self.platform_width, self.platform_height, self.selected_type)
                    self.platforms.append(platform)

                if event.button == 3:  # ПКМ - удалить
                    mx, my = pygame.mouse.get_pos()
                    # Преобразуем экранные координаты в мировые
                    world_x = mx + self.camera_x
                    world_y = my + self.camera_y
                    mouse_rect = pygame.Rect(world_x, world_y, 1, 1)
                    for p in self.platforms[:]:
                        if p.rect.colliderect(mouse_rect):
                            self.platforms.remove(p)
                            break

                if event.button == 2:  # СКМ - установить точку спавна
                    world_x, world_y = self.get_mouse_pos()
                    self.spawn_x = world_x
                    self.spawn_y = world_y
                    self.show_message(f"Spawn point set to ({int(self.spawn_x)}, {int(self.spawn_y)})")
        
        # Камера (зажатые клавиши)
        keys = pygame.key.get_pressed()
        cam_speed = 20
        if keys[pygame.K_a]:
            self.camera_x -= cam_speed
        if keys[pygame.K_d]:
            self.camera_x += cam_speed
        if keys[pygame.K_w]:
            self.camera_y -= cam_speed
        if keys[pygame.K_s]:
            self.camera_y += cam_speed

        self.camera_x = max(0, self.camera_x)
        # Нижняя граница зависит от уровня
        if self.current_level in (3, 4):
            min_camera_y = -1900  # Достаточно низко для уровней 3 и 4
        else:
            min_camera_y = -700
        self.camera_y = max(min_camera_y, min(500, self.camera_y))
        
        return running
    
    def load_from_file(self, filename=None):
        """Load level from JSON"""
        if filename is None:
            # Используем файл для текущего уровня
            filename = EDITABLE_LEVELS.get(self.current_level, {}).get('file', 'edited_level.json')

        try:
            with open(filename, 'r') as f:
                data = json.load(f)
            
            # Проверяем формат данных
            if isinstance(data, dict) and 'platforms' in data:
                # Новый формат с точкой спавна
                self.spawn_x = data.get('spawn_x', 50)
                self.spawn_y = data.get('spawn_y', 300)
                platforms_data = data['platforms']
            else:
                # Старый формат - только список платформ
                self.spawn_x = 50
                self.spawn_y = 300
                platforms_data = data
            
            self.platforms = []
            for p in platforms_data:
                type_map = {'floor': 1, 'wall': 2, 'lava': 3, 'roof': 4, 'portal': 5}
                ptype = type_map.get(p.get('type', 'floor'), 1)
                self.platforms.append(Platform(p['x'], p['y'], p['w'], p['h'], ptype))
            self.show_message(f"Loaded {len(self.platforms)} platforms from {filename}")
        except FileNotFoundError:
            self.show_message(f"File not found: {filename}")
        except Exception as e:
            self.show_message(f"Error: {e}")
    
    def create_grid_surface(self):
        """Создать кэшированную поверхность сетки"""
        grid_surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        grid_surf.fill((40, 40, 40))
        
        for x in range(0, SCREEN_WIDTH, GRID_SIZE):
            color = GRAY if (x // GRID_SIZE) % 5 == 0 else (50, 50, 50)
            pygame.draw.line(grid_surf, color, (x, 0), (x, SCREEN_HEIGHT))
        
        for y in range(0, SCREEN_HEIGHT, GRID_SIZE):
            color = GRAY if (y // GRID_SIZE) % 5 == 0 else (50, 50, 50)
            pygame.draw.line(grid_surf, color, (0, y), (SCREEN_WIDTH, y))
        
        return grid_surf

    def draw_grid(self):
        """Отрисовка сетки (кэшированная)"""
        if not self.show_grid:
            return
        
        if self.grid_surface is None or self.grid_dirty:
            self.grid_surface = self.create_grid_surface()
            self.grid_dirty = False
        
        self.screen.blit(self.grid_surface, (0, 0))
    
    def draw_ui(self):
        """Отрисовка интерфейса (упрощённая)"""
        # Панель информации
        info_bg = pygame.Surface((350, 210))
        info_bg.set_alpha(180)
        info_bg.fill(DARK_GRAY)
        self.screen.blit(info_bg, (10, 10))

        # Информация
        fps_color = GREEN if self.fps >= 50 else (YELLOW if self.fps >= 30 else RED)
        param_name = "Width" if self.size_param == 0 else "Height"
        param_color = GREEN if self.size_param == 0 else BLUE
        level_name = EDITABLE_LEVELS.get(self.current_level, {}).get('name', 'Unknown')
        info_texts = [
            f"FPS: {self.fps}",
            f"Level: {self.current_level} - {level_name}",
            f"Platforms: {len(self.platforms)}",
            f"Type: {PLATFORM_TYPES[self.selected_type]['name']}",
            f"Size: {self.platform_width}x{self.platform_height}",
            f"Camera: ({self.camera_x}, {self.camera_y})",
        ]

        for i, text in enumerate(info_texts):
            surf = self.small_font.render(text, True, WHITE)
            self.screen.blit(surf, (20, 25 + i * 28))

        # Выбор параметра
        param_surf = self.small_font.render(f"[X] {param_name}", True, param_color)
        self.screen.blit(param_surf, (20, 175))

        # Подсказка по выбору уровня
        hint_surf = self.small_font.render("[F1-F5] Change Level", True, YELLOW)
        self.screen.blit(hint_surf, (20, 203))

        # Панель выбора типа платформы
        self.draw_type_selector()
        
        # Сообщение
        if self.message_timer > 0:
            msg_surf = self.font.render(self.message, True, GREEN)
            msg_rect = msg_surf.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 30))
            pygame.draw.rect(self.screen, DARK_GRAY, msg_rect.inflate(20, 10))
            self.screen.blit(msg_surf, msg_rect)
            self.message_timer -= 1
        
        # Мини-карта
        self.draw_minimap()
    
    def check_type_selector_click(self, mx, my):
        """Проверка клика по панели выбора типа"""
        selector_x = 10
        selector_y = 150
        btn_width = 130
        btn_height = 35
        gap = 5

        for i, (ptype, data) in enumerate(PLATFORM_TYPES.items()):
            x = selector_x + (i % 2) * (btn_width + gap)
            y = selector_y + (i // 2) * (btn_height + gap)

            btn_rect = pygame.Rect(x, y, btn_width, btn_height)
            if btn_rect.collidepoint(mx, my):
                self.selected_type = ptype
                self.platform_height = data['height']
                self.show_message(f"Type: {data['name']}")
                return True
        return False
    
    def draw_type_selector(self):
        """Отрисовка панели выбора типа платформы"""
        selector_x = 10
        selector_y = 150
        btn_width = 130
        btn_height = 35
        gap = 5
        
        for i, (ptype, data) in enumerate(PLATFORM_TYPES.items()):
            x = selector_x + (i % 2) * (btn_width + gap)
            y = selector_y + (i // 2) * (btn_height + gap)
            
            # Цвет кнопки
            if self.selected_type == ptype:
                color = data['color']
                border = WHITE
                border_width = 3
            else:
                color = tuple(c // 2 for c in data['color'])  # Темнее
                border = GRAY
                border_width = 2
            
            # Фон кнопки
            pygame.draw.rect(self.screen, color, (x, y, btn_width, btn_height))
            pygame.draw.rect(self.screen, border, (x, y, btn_width, btn_height), border_width, border_radius=5)
            
            # Текст
            text = f"[{data['key']}] {data['name']}"
            surf = self.small_font.render(text, True, WHITE)
            text_rect = surf.get_rect(center=(x + btn_width // 2, y + btn_height // 2))
            self.screen.blit(surf, text_rect)
    
    def draw_minimap(self):
        """Отрисовка мини-карты (упрощённая)"""
        if not self.platforms or len(self.platforms) > 500:
            return
        
        # Найти границы
        min_x = min(p.rect.x for p in self.platforms)
        max_x = max(p.rect.x + p.rect.width for p in self.platforms)
        min_y = min(p.rect.y for p in self.platforms)
        max_y = max(p.rect.y + p.rect.height for p in self.platforms)
        
        level_w = max_x - min_x + 100
        level_h = max_y - min_y + 100
        
        if level_w <= 0 or level_h <= 0:
            return
        
        # Мини-карта
        map_w, map_h = 200, 150
        map_x, map_y = SCREEN_WIDTH - map_w - 10, SCREEN_HEIGHT - map_h - 10
        
        # Фон
        pygame.draw.rect(self.screen, DARK_GRAY, (map_x, map_y, map_w, map_h))
        pygame.draw.rect(self.screen, GRAY, (map_x, map_y, map_w, map_h), 2)
        
        # Платформы (только если их немного)
        scale_x = map_w / level_w
        scale_y = map_h / level_h
        
        for p in self.platforms[:100]:  # Максимум 100 платформ для скорости
            px = map_x + (p.rect.x - min_x) * scale_x
            py = map_y + (p.rect.y - min_y) * scale_y
            pw = max(1, p.rect.width * scale_x)
            ph = max(1, p.rect.height * scale_y)
            pygame.draw.rect(self.screen, p.color, (px, py, pw, ph))
        
        # Камера
        cam_x = map_x + max(0, (self.camera_x - min_x) * scale_x)
        cam_y = map_y + max(0, (self.camera_y - min_y) * scale_y)
        cam_w = min(SCREEN_WIDTH * scale_x, map_w - cam_x + map_x)
        cam_h = min(SCREEN_HEIGHT * scale_y, map_h - cam_y + map_y)
        pygame.draw.rect(self.screen, RED, (cam_x, cam_y, cam_w, cam_h), 2)
    
    def draw_preview(self):
        """Отрисовка предпросмотра платформы"""
        if not self.show_preview:
            return

        mx, my = pygame.mouse.get_pos()
        world_x = mx + self.camera_x
        world_y = my + self.camera_y

        if self.snap_to_grid:
            world_x = (world_x // GRID_SIZE) * GRID_SIZE
            world_y = (world_y // GRID_SIZE) * GRID_SIZE

        # Предпросмотр
        preview_rect = pygame.Rect(world_x - self.camera_x, world_y - self.camera_y,
                                   self.platform_width, self.platform_height)
        color = PLATFORM_TYPES[self.selected_type]['color']
        pygame.draw.rect(self.screen, color, preview_rect, 0)
        pygame.draw.rect(self.screen, WHITE, preview_rect, 2)

    def draw_spawn_point(self):
        """Отрисовка точки спавна игрока"""
        # Преобразуем мировые координаты в экранные
        screen_x = self.spawn_x - self.camera_x
        screen_y = self.spawn_y - self.camera_y

        # Рисуем иконку игрока (зелёный квадрат с обводкой)
        spawn_size = 50
        spawn_rect = pygame.Rect(screen_x - spawn_size // 2, screen_y - spawn_size // 2, 
                                  spawn_size, spawn_size)
        
        # Пульсирующий эффект
        pulse = (pygame.time.get_ticks() % 1000) / 1000.0
        alpha = int(180 + 75 * pulse)
        
        # Внешний круг
        pygame.draw.circle(self.screen, GREEN, spawn_rect.center, spawn_size // 2 + 5, 3)
        # Внутренний квадрат
        pygame.draw.rect(self.screen, (0, 200, 0), spawn_rect, border_radius=10)
        pygame.draw.rect(self.screen, WHITE, spawn_rect, 3, border_radius=10)
        
        # Подпись
        label_surf = self.small_font.render("SPAWN", True, YELLOW)
        label_rect = label_surf.get_rect(center=(spawn_rect.centerx, spawn_rect.bottom + 15))
        self.screen.blit(label_surf, label_rect)
        
        # Координаты
        coords_surf = self.small_font.render(f"({int(self.spawn_x)}, {int(self.spawn_y)})", True, WHITE)
        coords_rect = coords_surf.get_rect(center=(spawn_rect.centerx, spawn_rect.top - 15))
        self.screen.blit(coords_surf, coords_rect)
    
    def run(self):
        """Главный цикл редактора"""
        running = True
        fps_clock = pygame.time.Clock()
        version_increased = False  # Флаг для увеличения версии только один раз при закрытии

        # Обновляем заголовок при запуске
        level_name = EDITABLE_LEVELS.get(self.current_level, {}).get('name', 'Unknown')
        pygame.display.set_caption(f"Редактор уровней - Potato Runner (Level {self.current_level}: {level_name})")

        while running:
            # Считаем FPS
            fps_clock.tick(FPS)
            self.fps = int(fps_clock.get_fps())
            self.fps_timer += 1

            running = self.handle_events()

            # Отрисовка
            self.screen.fill((40, 40, 40))

            self.draw_grid()

            # Платформы (оптимизированная отрисовка - только видимые)
            view_left = self.camera_x
            view_right = self.camera_x + SCREEN_WIDTH
            view_top = self.camera_y
            view_bottom = self.camera_y + SCREEN_HEIGHT

            for p in self.platforms:
                # Пропуск невидимых платформ
                if (p.rect.right < view_left or p.rect.left > view_right or
                    p.rect.bottom < view_top or p.rect.top > view_bottom):
                    continue
                p.draw(self.screen, self.camera_x, self.camera_y)

            self.draw_preview()
            self.draw_spawn_point()
            self.draw_ui()

            pygame.display.flip()

        # Увеличиваем версию при закрытии редактора (только один раз)
        if not version_increased:
            self.increment_version()
            version_increased = True

        pygame.quit()


if __name__ == "__main__":
    editor = Editor()
    editor.run()
