"""
Potato Runner - Главная игра
Запуск: python main.py
"""

import pygame
import os
import sys
import json

# Добавляем текущую директорию в path для импортов
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game import Player, GameObject, Camera
from game import death_occurred
import game as game_module
from ui import Menu, LevelSelect, WinScreen, Settings, set_click_volume
from levels import LEVELS, MAX_LEVEL, LEVEL_WIDTH
from assets import (
    SOUND_DEATH, SOUND_DEATH_LEVEL3, SOUND_LEVEL_COMPLETE, SOUND_CLICK, SOUND_AMBIENT_LEVEL2,
    SOUND_MENU_MUSIC,
    TEXTURE_PLAYER, TEXTURE_MENU_BG, TEXTURE_BG_LEVEL1, TEXTURE_BG_LEVEL2, TEXTURE_BG_LEVEL3,
    TEXTURE_BG_LEVEL4, TEXTURE_WOOD, TEXTURE_METAL, TEXTURE_LAVA, TEXTURE_AQUAMARINE, TEXTURE_SAND,
    TEXTURE_PORTAL, TEXTURE_BUTTON, TEXTURE_BUTTON_HOVER, TEXTURE_HINT
)

# Инициализация Pygame
pygame.init()
pygame.mixer.init()  # Инициализация микшера для звуков

# Константы
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
FPS = 120
FPS_SCALE = 4  # Коэффициент уменьшения для пиксельных эффектов


# Создание окна с оптимизациями
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags=pygame.RLEACCEL)
pygame.display.set_caption("Potato Runner")
clock = pygame.time.Clock()

# Получаем директорию скрипта
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)

# Звук прохождения уровня (ленивая загрузка)
LEVEL_COMPLETE_SOUND = None
LEVEL_COMPLETE_SOUND_LOADED = False

# Амбиент для 2 уровня (ленивая загрузка)
LEVEL2_AMBIENT = None
LEVEL2_AMBIENT_LOADED = False
LEVEL2_AMBIENT_PLAYING = False

# Громкость игры (глобальная настройка)
MASTER_VOLUME = 1.0

# Музыка меню (ленивая загрузка)
MENU_MUSIC = None
MENU_MUSIC_LOADED = False
MENU_MUSIC_PLAYING = False


def get_menu_music():
    """Ленивая загрузка музыки меню"""
    global MENU_MUSIC, MENU_MUSIC_LOADED

    if not MENU_MUSIC_LOADED:
        try:
            MENU_MUSIC = pygame.mixer.music.load(SOUND_MENU_MUSIC)
        except (FileNotFoundError, pygame.error):
            MENU_MUSIC = None
        MENU_MUSIC_LOADED = True

    return MENU_MUSIC


def start_menu_music():
    """Запуск музыки меню (бесконечный луп)"""
    global MENU_MUSIC_PLAYING
    if not MENU_MUSIC_PLAYING:
        music = get_menu_music()
        if music is not None:
            pygame.mixer.music.play(-1)  # Бесконечный повтор
            pygame.mixer.music.set_volume(MASTER_VOLUME)
            MENU_MUSIC_PLAYING = True


def stop_menu_music():
    """Остановка музыки меню"""
    global MENU_MUSIC_PLAYING
    if MENU_MUSIC_PLAYING:
        pygame.mixer.music.stop()
        MENU_MUSIC_PLAYING = False


def set_master_volume(volume):
    """Установка глобальной громкости"""
    global MASTER_VOLUME
    MASTER_VOLUME = volume
    pygame.mixer.music.set_volume(volume)
    # Обновляем громкость всех активных каналов
    for i in range(pygame.mixer.get_num_channels()):
        pygame.mixer.Channel(i).set_volume(volume)

    # Обновляем громкость в game.py
    game_module.set_master_volume(volume)

    # Обновляем громкость звука клика
    set_click_volume(volume)

    # Обновляем громкость музыки меню если она играет
    if MENU_MUSIC_PLAYING:
        pygame.mixer.music.set_volume(volume)


def get_level_complete_sound():
    """Ленивая загрузка звука прохождения уровня"""
    global LEVEL_COMPLETE_SOUND, LEVEL_COMPLETE_SOUND_LOADED

    if not LEVEL_COMPLETE_SOUND_LOADED:
        try:
            LEVEL_COMPLETE_SOUND = pygame.mixer.Sound(SOUND_LEVEL_COMPLETE)
            LEVEL_COMPLETE_SOUND.set_volume(MASTER_VOLUME)
        except (FileNotFoundError, pygame.error):
            LEVEL_COMPLETE_SOUND = None
        LEVEL_COMPLETE_SOUND_LOADED = True
    else:
        # Обновляем громкость если она изменилась
        if LEVEL_COMPLETE_SOUND:
            LEVEL_COMPLETE_SOUND.set_volume(MASTER_VOLUME)

    return LEVEL_COMPLETE_SOUND


def get_level2_ambient():
    """Ленивая загрузка амбиента для 2 уровня"""
    global LEVEL2_AMBIENT, LEVEL2_AMBIENT_LOADED

    if not LEVEL2_AMBIENT_LOADED:
        try:
            LEVEL2_AMBIENT = pygame.mixer.Sound(SOUND_AMBIENT_LEVEL2)
            LEVEL2_AMBIENT.set_volume(0.5 * MASTER_VOLUME)
        except (FileNotFoundError, pygame.error):
            LEVEL2_AMBIENT = None
        LEVEL2_AMBIENT_LOADED = True
    else:
        # Обновляем громкость если она изменилась
        if LEVEL2_AMBIENT:
            LEVEL2_AMBIENT.set_volume(0.5 * MASTER_VOLUME)

    return LEVEL2_AMBIENT


def start_level2_ambient():
    """Запуск амбиента для 2 уровня"""
    global LEVEL2_AMBIENT_PLAYING
    if not LEVEL2_AMBIENT_PLAYING:
        ambient = get_level2_ambient()
        if ambient:
            ambient.play(loops=-1)  # Бесконечный повтор
            LEVEL2_AMBIENT_PLAYING = True


def stop_level2_ambient():
    """Остановка амбиента для 2 уровня"""
    global LEVEL2_AMBIENT_PLAYING
    if LEVEL2_AMBIENT_PLAYING:
        ambient = get_level2_ambient()
        if ambient:
            ambient.stop()
            LEVEL2_AMBIENT_PLAYING = False

# Загрузка ресурсов
def load_assets():
    assets = {}

    # Кэш для пиксельных трансформаций
    pixel_cache = {}

    # Функция для создания пиксельной текстуры с кэшированием
    def make_pixel(surface, key=None):
        if surface is None:
            return None
        if key and key in pixel_cache:
            return pixel_cache[key]
        w, h = surface.get_width(), surface.get_height()
        small = pygame.transform.scale(surface, (w // FPS_SCALE, h // FPS_SCALE))
        result = pygame.transform.scale(small, (w, h))
        if key:
            pixel_cache[key] = result
        return result

    try:
        original_bg = pygame.image.load(TEXTURE_BG_LEVEL1)
        bg_width, bg_height = original_bg.get_size()
        scale = SCREEN_HEIGHT / bg_height
        new_width = int(bg_width * scale)
        background = pygame.transform.scale(original_bg, (new_width, SCREEN_HEIGHT)).convert()
        # Делаем пиксельный фон
        small_bg = pygame.transform.scale(background, (background.get_width() // FPS_SCALE, background.get_height() // FPS_SCALE))
        background = pygame.transform.scale(small_bg, (background.get_width(), background.get_height()))
        assets["background"] = background
    except FileNotFoundError:
        print("Не удалось загрузить фон, создаю заглушку")
        background = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
        background.fill((50, 50, 50))
        assets["background"] = background

    try:
        woodimg = pygame.image.load(TEXTURE_WOOD).convert_alpha()
        assets["woodimg"] = make_pixel(woodimg, "woodimg")
    except FileNotFoundError:
        print("Не удалось загрузить текстуру платформы")
        assets["woodimg"] = None

    try:
        playerimg = pygame.image.load(TEXTURE_PLAYER)
        assets["playerimg"] = make_pixel(playerimg, "playerimg")
    except FileNotFoundError:
        print("Не удалось загрузить текстуру игрока")
        assets["playerimg"] = None

    try:
        portalimg = pygame.image.load(TEXTURE_PORTAL).convert_alpha()
        assets["portalimg"] = make_pixel(portalimg, "portalimg")
    except FileNotFoundError:
        print("Не удалось загрузить текстуру портала")
        assets["portalimg"] = None

    # Текстуры для уровня 2 (завод)
    try:
        factory_bg_original = pygame.image.load(TEXTURE_BG_LEVEL2).convert()
        # Масштабируем фон под размер экрана
        factory_bg = pygame.transform.scale(factory_bg_original, (SCREEN_WIDTH, SCREEN_HEIGHT))
        # Делаем пиксельный
        small_bg = pygame.transform.scale(factory_bg, (SCREEN_WIDTH // FPS_SCALE, SCREEN_HEIGHT // FPS_SCALE))
        factory_bg = pygame.transform.scale(small_bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
        assets["factory_bg"] = factory_bg
    except FileNotFoundError:
        print("Не удалось загрузить фон завода")
        assets["factory_bg"] = None

    try:
        metallimg = pygame.image.load(TEXTURE_METAL).convert_alpha()
        assets["metallimg"] = make_pixel(metallimg, "metallimg")
    except FileNotFoundError:
        print("Не удалось загрузить текстуру металла")
        assets["metallimg"] = None

    # Текстура лавы для уровня 2
    try:
        lavaimg = pygame.image.load(TEXTURE_LAVA).convert_alpha()
        assets["lavaimg"] = make_pixel(lavaimg, "lavaimg")
    except FileNotFoundError:
        print("Не удалось загрузить текстуру лавы")
        assets["lavaimg"] = None

    # Текстуры для уровня 3 (подводный мир)
    try:
        underwater_bg_original = pygame.image.load(TEXTURE_BG_LEVEL3).convert()
        underwater_bg = pygame.transform.scale(underwater_bg_original, (SCREEN_WIDTH, SCREEN_HEIGHT))
        small_bg = pygame.transform.scale(underwater_bg, (SCREEN_WIDTH // FPS_SCALE, SCREEN_HEIGHT // FPS_SCALE))
        underwater_bg = pygame.transform.scale(small_bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
        assets["underwater_bg"] = underwater_bg
    except FileNotFoundError:
        print("Не удалось загрузить фон подводного мира")
        assets["underwater_bg"] = None

    try:
        aquamarineimg = pygame.image.load(TEXTURE_AQUAMARINE).convert_alpha()
        assets["aquamarineimg"] = make_pixel(aquamarineimg, "aquamarineimg")
    except FileNotFoundError:
        print("Не удалось загрузить текстуру аквамарина")
        assets["aquamarineimg"] = None

    # Текстура песка для уровня 4
    try:
        sandimg = pygame.image.load(TEXTURE_SAND).convert_alpha()
        assets["sandimg"] = make_pixel(sandimg, "sandimg")
    except FileNotFoundError:
        print("Не удалось загрузить текстуру песка")
        assets["sandimg"] = None

    # Фон для уровня 4 (пирамида)
    try:
        pyramid_bg_original = pygame.image.load(TEXTURE_BG_LEVEL4).convert()
        pyramid_bg = pygame.transform.scale(pyramid_bg_original, (SCREEN_WIDTH, SCREEN_HEIGHT))
        small_bg = pygame.transform.scale(pyramid_bg, (SCREEN_WIDTH // FPS_SCALE, SCREEN_HEIGHT // FPS_SCALE))
        pyramid_bg = pygame.transform.scale(small_bg, (SCREEN_WIDTH, SCREEN_HEIGHT))
        assets["pyramid_bg"] = pyramid_bg
    except FileNotFoundError:
        print("Не удалось загрузить фон пирамиды")
        assets["pyramid_bg"] = None

    return assets


# Состояния игры
STATE_MENU = "menu"
STATE_LEVEL_SELECT = "level_select"
STATE_GAME = "game"
STATE_WIN = "win"
STATE_SETTINGS = "settings"


class Game:
    def __init__(self):
        self.state = STATE_MENU
        self.assets = load_assets()
        self.current_level = 1
        self.platforms = []
        self.player = None
        self.portal = None
        self.camera = Camera(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.current_background = self.assets["background"]

        # UI компоненты
        self.menu = Menu(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.level_select = LevelSelect(SCREEN_WIDTH, SCREEN_HEIGHT, MAX_LEVEL)
        self.win_screen = WinScreen(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.settings = Settings(SCREEN_WIDTH, SCREEN_HEIGHT, initial_fps=FPS)

        # Установка громкости
        set_master_volume(self.settings.get_volume())

        # Надпись "ESC to exit"
        self.death_message = ""
        self.death_message_alpha = 0
        self.death_message_timer = 0

        # Пиксельный шрифт для сообщения
        from ui import create_pixel_font
        self.death_font = create_pixel_font(36)
        
        # Изображение "Новый проект.png"
        self.hint_image = None
        self.hint_image_alpha = 0
        self.hint_image_timer = 0.0
        try:
            hint_img = pygame.image.load(TEXTURE_HINT).convert_alpha()
            # Делаем менее пиксельное качество (уменьшаем + увеличиваем) X2
            small_img = pygame.transform.scale(hint_img, (hint_img.get_width() // 2, hint_img.get_height() // 2))
            self.hint_image = pygame.transform.scale(small_img, (hint_img.get_width(), hint_img.get_height()))
        except (FileNotFoundError, pygame.error):
            pass
        
        # Белая вспышка при смерти
        self.death_flash_alpha = 0
        self.death_flash_timer = 0
        # Предварительно создаём поверхность для вспышки с оптимизацией
        self.death_flash_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), flags=pygame.RLEACCEL)
        self.death_flash_surface.fill((255, 255, 255))
        self.death_flash_surface.set_alpha(0)  # Изначально невидимая

        # Шрифт для FPS счётчика (без пикселизации)
        self.fps_font = pygame.font.Font(None, 24)

        # Кэш для пиксельных фонов
        self.pixel_bg_cache = {}
        self.flipped_bg_cache = {}
        
        # Предзагрузка flipped фонов для уровней 2 и 3
        self._preload_flipped_backgrounds()

        # Запуск музыки меню
        start_menu_music()
    
    def _preload_flipped_backgrounds(self):
        """Предзагрузка отзеркаленных фонов для уровней 2 и 3"""
        # Это будет заполнено при загрузке уровня
        pass

    def _get_pixel_bg(self, bg):
        """Получить пиксельный фон с кэшированием"""
        bg_id = id(bg)
        if bg_id not in self.pixel_bg_cache:
            bg_w, bg_h = bg.get_width(), bg.get_height()
            small_bg = pygame.transform.scale(bg, (bg_w // FPS_SCALE, bg_h // FPS_SCALE))
            self.pixel_bg_cache[bg_id] = pygame.transform.scale(small_bg, (bg_w, bg_h))
        return self.pixel_bg_cache[bg_id]

    def _get_flipped_bg(self, pixel_bg):
        """Получить отзеркаленный фон с кэшированием"""
        bg_id = id(pixel_bg)
        if bg_id not in self.flipped_bg_cache:
            self.flipped_bg_cache[bg_id] = pygame.transform.flip(pixel_bg, True, False)
        return self.flipped_bg_cache[bg_id]

    def load_level(self, level_num):
        """Загрузка уровня"""
        if level_num not in LEVELS:
            return

        level_data = LEVELS[level_num]
        platform_data = level_data["data"]()

        # Выбор текстуры платформы в зависимости от уровня
        if level_num == 2:
            platform_image = self.assets.get("metallimg")
            background = self.assets.get("factory_bg")
            # Запускаем амбиент для 2 уровня
            start_level2_ambient()
        elif level_num == 3:
            platform_image = self.assets.get("aquamarineimg")
            background = self.assets.get("underwater_bg")
            # Останавливаем амбиент для других уровней
            stop_level2_ambient()
        elif level_num == 4:
            platform_image = self.assets.get("sandimg")
            background = self.assets.get("pyramid_bg")
            # Останавливаем амбиент для других уровней
            stop_level2_ambient()
        else:
            platform_image = self.assets.get("woodimg")
            background = self.assets.get("background")
            # Останавливаем амбиент для других уровней
            stop_level2_ambient()

        if background:
            self.current_background = background
        else:
            self.current_background = self.assets["background"]

        # Очистка старых платформ и портала
        self.platforms = []
        self.portal = None

        # Создание платформ
        for i, pdata in enumerate(platform_data):
            # Поддержка старого формата (x, y, w, h) и нового (x, y, w, h, type)
            if len(pdata) == 5:
                px, py, pw, ph, ptype = pdata
            else:
                px, py, pw, ph = pdata
                ptype = 'floor'
            
            # Последняя платформа - портал (только если это действительно портал)
            if ptype == 'portal':
                platform = GameObject(px, py, pw, ph, image=self.assets["portalimg"])
                self.portal = platform
            elif level_num == 2:
                # Для уровня 2 создаём текстуру нужного размера в зависимости от типа
                if ptype == 'lava':
                    # Лава - используем текстуру лавы
                    if self.assets.get("lavaimg"):
                        tex_image = pygame.transform.scale(self.assets["lavaimg"], (pw, ph))
                    else:
                        tex_image = None
                elif platform_image:
                    # Обычные платформы - используем металлическую текстуру
                    tex_image = pygame.transform.scale(platform_image, (pw, ph))
                else:
                    tex_image = None
                platform = GameObject(px, py, pw, ph, image=tex_image, platform_type=ptype)
            elif level_num == 3:
                # Для уровня 3 создаём текстуру нужного размера (аквамарин)
                if platform_image:
                    tex_image = pygame.transform.scale(platform_image, (pw, ph))
                else:
                    tex_image = None
                platform = GameObject(px, py, pw, ph, image=tex_image, platform_type=ptype)
            elif level_num == 4:
                # Для уровня 4 создаём текстуру нужного размера (песок)
                # Все платформы включая лаву используют текстуру песка
                if platform_image:
                    tex_image = pygame.transform.scale(platform_image, (pw, ph))
                else:
                    tex_image = None
                platform = GameObject(px, py, pw, ph, image=tex_image, platform_type=ptype)
            else:
                platform = GameObject(px, py, pw, ph, image=platform_image)
            self.platforms.append(platform)

        # Создание игрока
        # Загружаем точку спавна из файла уровня, если он существует
        spawn_x, spawn_y = 50, 300  # Значения по умолчанию
        try:
            level_file_map = {
                1: 'level_1.json',
                2: 'edited_level.json',
                3: 'level_3.json',
                4: 'level_4.json',
                5: 'level_5.json',
            }
            level_file = os.path.join(os.path.dirname(__file__), 'assets', level_file_map.get(level_num, 'edited_level.json'))
            if os.path.exists(level_file):
                with open(level_file, 'r') as f:
                    level_data = json.load(f)
                if isinstance(level_data, dict) and 'spawn_x' in level_data:
                    spawn_x = level_data['spawn_x']
                    spawn_y = level_data['spawn_y']
        except Exception as e:
            print(f"Не удалось загрузить точку спавна: {e}")
        
        self.player = Player(spawn_x, spawn_y, 50, 50, image=self.assets["playerimg"])
        self.player.level_width = LEVEL_WIDTH
        self.player.level_num = level_num  # Устанавливаем номер уровня для звука смерти

        # Сброс камеры
        self.camera.reset()
        
        # Показываем подсказку при заходе на 1 уровень
        if level_num == 1 and self.hint_image:
            self.hint_image_alpha = 255
            self.hint_image_timer = 16.7  # 16.7 секунд

    def run(self):
        """Главный игровой цикл"""
        global FPS
        running = True
        last_time = pygame.time.get_ticks()

        while running:
            # Вычисляем delta time в секундах
            current_time = pygame.time.get_ticks()
            dt = (current_time - last_time) / 1000.0  # конвертируем в секунды
            last_time = current_time
            
            clock.tick(FPS)  # Ограничение FPS
            events = pygame.event.get()

            for event in events:
                if event.type == pygame.QUIT:
                    running = False

                # Обработка состояния
                if self.state == STATE_MENU:
                    result = self.menu.handle_event(event)
                    if result == "play":
                        # Загружаем последний открытый уровень
                        stop_menu_music()
                        self.current_level = self.level_select.unlocked_levels
                        self.load_level(self.current_level)
                        self.state = STATE_GAME
                    elif result == "levels":
                        self.state = STATE_LEVEL_SELECT
                    elif result == "settings":
                        self.state = STATE_SETTINGS
                    elif result == "quit":
                        running = False

                elif self.state == STATE_SETTINGS:
                    result = self.settings.handle_event(event)
                    if result:
                        if "fps" in result:
                            # Обновляем FPS
                            FPS = result["fps"]
                        if "volume" in result:
                            # Обновляем громкость
                            set_master_volume(result["volume"])
                        if "back" in result:
                            self.state = STATE_MENU

                elif self.state == STATE_LEVEL_SELECT:
                    result = self.level_select.handle_event(event)
                    if result == "back":
                        start_menu_music()
                        self.state = STATE_MENU
                    elif isinstance(result, int):
                        stop_menu_music()
                        self.current_level = result
                        self.load_level(result)
                        self.state = STATE_GAME

                elif self.state == STATE_WIN:
                    result = self.win_screen.handle_event(event)
                    if result == "next":
                        next_level = self.current_level + 1
                        if next_level <= MAX_LEVEL:
                            self.load_level(next_level)
                            self.current_level = next_level
                            self.state = STATE_GAME
                        else:
                            stop_level2_ambient()
                            start_menu_music()
                            self.state = STATE_MENU  # Все уровни пройдены
                    elif result == "retry":
                        self.load_level(self.current_level)
                        self.state = STATE_GAME
                    elif result == "menu":
                        stop_level2_ambient()
                        start_menu_music()
                        self.state = STATE_MENU

                # Выход в меню из игры (ESC)
                elif self.state == STATE_GAME:
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        stop_level2_ambient()
                        start_menu_music()
                        self.state = STATE_MENU
                
                # Выход в меню из настроек (ESC)
                elif self.state == STATE_SETTINGS:
                    if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                        self.state = STATE_MENU

            # Обновление игры
            if self.state == STATE_GAME:
                # Обновление игрока
                self.player.update(self.platforms, dt)

                # Проверка смерти для сообщения
                if game_module.death_occurred:
                    self.death_message_alpha = 255
                    self.death_message_timer = 3.0  # 3 секунды
                    self.death_flash_alpha = 255
                    self.death_flash_timer = 1.0  # 1 секунда
                    game_module.death_occurred = False  # Сбрасываем флаг

                # Проверка портала
                if self.player.check_portal(self.portal):
                    self.level_select.unlock_level(self.current_level + 1)
                    # Воспроизводим звук прохождения уровня
                    level_sound = get_level_complete_sound()
                    if level_sound:
                        level_sound.play()
                    self.state = STATE_WIN

                # Обновление камеры
                self.camera.update(self.player.rect, dt)

                # Обновление таймера сообщения о смерти
                if self.death_message_timer > 0:
                    self.death_message_timer -= dt
                    self.death_message_alpha = int(255 * (self.death_message_timer / 3.0))

                # Обновление таймера подсказки
                if self.hint_image_timer > 0:
                    self.hint_image_timer -= dt
                    self.hint_image_alpha = int(255 * (self.hint_image_timer / 16.7))

                # Обновление таймера вспышки смерти
                if self.death_flash_timer > 0:
                    self.death_flash_timer -= dt
                    self.death_flash_alpha = int(255 * (self.death_flash_timer / 1.0))

            # Отрисовка
            screen.fill((50, 50, 50))

            if self.state == STATE_MENU:
                self.menu.draw(screen)

            elif self.state == STATE_LEVEL_SELECT:
                level_names = [LEVELS[i]["name"] for i in range(1, MAX_LEVEL + 1)]
                self.level_select.draw(screen, level_names)

            elif self.state == STATE_SETTINGS:
                self.settings.draw(screen)

            elif self.state == STATE_GAME:
                self.draw_game()

            elif self.state == STATE_WIN:
                self.draw_game()
                level_name = LEVELS[self.current_level]["name"]
                self.win_screen.draw(screen, self.current_level, level_name)
            
            # Отрисовка сообщения "ESC to exit"
            if self.death_message_timer > 0 and self.state == STATE_GAME:
                death_text = self.death_font.render("ESC to exit", True, (0, 0, 0))
                death_text.set_alpha(self.death_message_alpha)
                screen.blit(death_text, (20, 20))
            
            # Отрисовка подсказки "Новый проект.png" в правом верхнем углу
            if self.hint_image_timer > 0 and self.hint_image and self.state == STATE_GAME:
                hint_copy = self.hint_image.copy()
                hint_copy.set_alpha(self.hint_image_alpha)
                hint_rect = hint_copy.get_rect(topright=(SCREEN_WIDTH - 20, 20))
                screen.blit(hint_copy, hint_rect)
            
            # Отрисовка белой вспышки при смерти
            if self.death_flash_timer > 0 and self.state == STATE_GAME:
                self.death_flash_surface.set_alpha(self.death_flash_alpha)
                screen.blit(self.death_flash_surface, (0, 0))

            # Отрисовка FPS счётчика
            fps_text = self.fps_font.render(f"FPS: {int(clock.get_fps())}", True, (255, 255, 255))
            screen.blit(fps_text, (SCREEN_WIDTH - 150, 10))

            pygame.display.flip()

        # Останавливаем амбиент и музыку при выходе
        stop_level2_ambient()
        stop_menu_music()

        pygame.quit()

    def draw_game(self):
        """Отрисовка игры"""
        bg = self.current_background
        bg_w, bg_h = bg.get_width(), bg.get_height()

        # Получаем пиксельный фон из кэша
        pixel_bg = self._get_pixel_bg(bg)
        pixel_bg_w, pixel_bg_h = pixel_bg.get_width(), pixel_bg.get_height()

        # Отрисовка фона с тайлингом
        # Вычисляем начальный индекс тайла на основе позиции камеры
        start_tile = int(self.camera.x // pixel_bg_w) - 1
        end_tile = int((self.camera.x + SCREEN_WIDTH) // pixel_bg_w) + 2

        # Получаем отзеркаленный фон
        flipped_bg = self._get_flipped_bg(pixel_bg)

        for i in range(start_tile, end_tile):
            screen_x = i * pixel_bg_w - self.camera.x
            # На 2, 3 и 4 уровне каждая вторая копия фона отзеркалена по горизонтали
            # Чётность определяется абсолютной позицией тайла (i)
            if self.current_level in (2, 3, 4) and (i % 2 == 1):
                screen.blit(flipped_bg, (screen_x, 0))
            else:
                screen.blit(pixel_bg, (screen_x, 0))

        # Для уровня 2: отрисовка чёрного фона внутри здания
        if self.current_level == 2:
            # Отрисовка фона для каждой комнаты и коридора
            for platform in self.platforms:
                if hasattr(platform, 'platform_type') and platform.platform_type == 'roof':
                    # Чёрный фон под каждой крышей/потолком
                    interior_left = platform.rect.x
                    interior_right = platform.rect.x + platform.rect.width
                    interior_top = platform.rect.bottom
                    interior_bottom = interior_top + 1450  # Высота комнаты (увеличена на 1000)

                    interior_width = interior_right - interior_left
                    interior_height = interior_bottom - interior_top

                    interior_screen_x = interior_left - self.camera.x
                    interior_screen_y = interior_top - self.camera.y
                    pygame.draw.rect(screen, (20, 20, 25),
                                   (interior_screen_x, interior_screen_y,
                                    interior_width, interior_height))

        # Отрисовка только видимых платформ (отсечение невидимых)
        camera_left = self.camera.x
        camera_right = self.camera.x + SCREEN_WIDTH
        
        for platform in self.platforms:
            # Пропускаем платформы за пределами экрана
            if platform.rect.right < camera_left or platform.rect.left > camera_right:
                continue
            platform.draw(screen, self.camera.x, self.camera.y)

        # Отрисовка игрока
        self.player.draw(screen, self.camera.x, self.camera.y)


if __name__ == "__main__":
    game = Game()
    game.run()
