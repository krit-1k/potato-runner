"""
Интерфейс: меню, выбор уровней, экран победы
"""

import pygame
import os
from assets import (
    TEXTURE_BUTTON, TEXTURE_BUTTON_HOVER, TEXTURE_BUTTON_GREEN,
    TEXTURE_BUTTON_GREY, TEXTURE_BUTTON_GREY_2, TEXTURE_MENU_BG,
    SOUND_CLICK
)
from version import VERSION_DISPLAY

# Получаем директорию проекта
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)

# Константа для пиксельного масштабирования
FPS_SCALE = 4

# Загрузка текстуры кнопки (ленивая - при первом использовании)
BUTTON_TEXTURE = None
BUTTON_TEXTURE_HOVER = None
BUTTON_TEXTURE_LOADED = False

# Звук клика (ленивая загрузка)
CLICK_SOUND = None
CLICK_SOUND_LOADED = False

# Глобальная громкость для звука клика
_click_volume = 1.0

# Глобальный кэш шрифтов
_font_cache = {}


def set_click_volume(volume):
    """Установка громкости звука клика"""
    global _click_volume
    _click_volume = volume
    if CLICK_SOUND:
        CLICK_SOUND.set_volume(_click_volume)


def get_click_sound():
    """Ленивая загрузка звука клика"""
    global CLICK_SOUND, CLICK_SOUND_LOADED

    if not CLICK_SOUND_LOADED:
        try:
            CLICK_SOUND = pygame.mixer.Sound(SOUND_CLICK)
            CLICK_SOUND.set_volume(_click_volume)
        except (FileNotFoundError, pygame.error):
            CLICK_SOUND = None
        CLICK_SOUND_LOADED = True
    else:
        # Обновляем громкость если она изменилась
        if CLICK_SOUND:
            CLICK_SOUND.set_volume(_click_volume)

    return CLICK_SOUND


def get_button_texture():
    """Ленивая загрузка текстур кнопки"""
    global BUTTON_TEXTURE, BUTTON_TEXTURE_HOVER, BUTTON_TEXTURE_LOADED

    if not BUTTON_TEXTURE_LOADED:
        try:
            btn_img = pygame.image.load(TEXTURE_BUTTON).convert_alpha()
            BUTTON_TEXTURE = btn_img
        except pygame.error as e:
            print(f"Текстура кнопки не найдена: {e}")
            BUTTON_TEXTURE = None
        except FileNotFoundError:
            print("Текстура кнопки не найдена, используем цветные прямоугольники")
            BUTTON_TEXTURE = None

        try:
            btn_hover = pygame.image.load(TEXTURE_BUTTON_HOVER).convert_alpha()
            BUTTON_TEXTURE_HOVER = btn_hover
        except pygame.error as e:
            print(f"Текстура кнопки (hover) не найдена: {e}")
            BUTTON_TEXTURE_HOVER = None
        except FileNotFoundError:
            print("Текстура кнопки (hover) не найдена, используем основную")
            BUTTON_TEXTURE_HOVER = BUTTON_TEXTURE

        BUTTON_TEXTURE_LOADED = True

    return BUTTON_TEXTURE, BUTTON_TEXTURE_HOVER


# Пиксельный шрифт (создаётся из маленького шрифта с масштабированием)
def create_pixel_font(size):
    """Создаёт пиксельный шрифт путём масштабирования маленького шрифта с кэшированием"""
    if size in _font_cache:
        return _font_cache[size]
    
    small_font = pygame.font.Font(None, size // FPS_SCALE)
    font = PixelFont(small_font, size)
    _font_cache[size] = font
    return font


class PixelFont:
    """Класс для рендеринга текста в пиксельном стиле"""
    def __init__(self, small_font, target_size):
        self.small_font = small_font
        self.scale = 3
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


class Button:
    def __init__(self, x, y, width, height, text, color=(100, 100, 100), hover_color=(150, 150, 150)):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.is_hovered = False
        self.font = create_pixel_font(54)
        self.button_texture = None
        self.hover_texture = None

        btn_texture, btn_hover_texture = get_button_texture()
        if btn_texture:
            # Кэшируем масштабированные текстуры
            cache_key = (id(btn_texture), width, height)
            if not hasattr(Button, '_texture_cache'):
                Button._texture_cache = {}
            if cache_key not in Button._texture_cache:
                Button._texture_cache[cache_key] = pygame.transform.scale(btn_texture, (width, height))
            self.button_texture = Button._texture_cache[cache_key]
            
        if btn_hover_texture:
            cache_key = (id(btn_hover_texture), width, height)
            if cache_key not in Button._texture_cache:
                Button._texture_cache[cache_key] = pygame.transform.scale(btn_hover_texture, (width, height))
            self.hover_texture = Button._texture_cache[cache_key]
        else:
            self.hover_texture = self.button_texture

    def draw(self, surface):
        texture = self.hover_texture if (self.is_hovered and self.hover_texture) else self.button_texture
        
        if texture:
            surface.blit(texture, self.rect)
        else:
            color = self.hover_color if self.is_hovered else self.color
            pygame.draw.rect(surface, color, self.rect, border_radius=10)
            pygame.draw.rect(surface, (255, 255, 255), self.rect, 3, border_radius=10)

        text_surface = self.font.render(self.text, True, (255, 255, 255))
        text_rect = text_surface.get_rect(center=self.rect.center)
        surface.blit(text_surface, text_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.is_hovered and event.button == 1:
                click_sound = get_click_sound()
                if click_sound:
                    click_sound.play()
                return True
        return False


class LevelButton(Button):
    def __init__(self, x, y, level_num, level_name, unlocked=True):
        color = (50, 150, 50) if unlocked else (80, 80, 80)
        hover_color = (70, 180, 70) if unlocked else (100, 100, 100)
        super().__init__(x, y, 400, 100, f"{level_num}. {level_name}", color, hover_color)
        self.level_num = level_num
        self.unlocked = unlocked

        # Загрузка серой текстуры для закрытых уровней с кэшированием
        self.locked_texture = None
        self.unlocked_texture = None
        self.hover_texture = None
        
        # Кэш текстур для уровня кнопок
        if not hasattr(LevelButton, '_texture_cache'):
            LevelButton._texture_cache = {}

        if not unlocked:
            try:
                grey_btn = pygame.image.load(TEXTURE_BUTTON_GREY).convert_alpha()
                cache_key = ('locked', 400, 100)
                if cache_key not in LevelButton._texture_cache:
                    LevelButton._texture_cache[cache_key] = pygame.transform.scale(grey_btn, (400, 100))
                self.locked_texture = LevelButton._texture_cache[cache_key]
            except (FileNotFoundError, pygame.error):
                pass
        else:
            # Для открытых уровней - используем knopkagrey(1)(1).png
            try:
                unlocked_btn = pygame.image.load(TEXTURE_BUTTON_GREY_2).convert_alpha()
                cache_key = ('unlocked', 400, 100)
                if cache_key not in LevelButton._texture_cache:
                    LevelButton._texture_cache[cache_key] = pygame.transform.scale(unlocked_btn, (400, 100))
                self.unlocked_texture = LevelButton._texture_cache[cache_key]
            except (FileNotFoundError, pygame.error):
                pass

            # Текстура при наведении
            try:
                hover_btn = pygame.image.load(TEXTURE_BUTTON_GREEN).convert_alpha()
                cache_key = ('hover', 400, 100)
                if cache_key not in LevelButton._texture_cache:
                    LevelButton._texture_cache[cache_key] = pygame.transform.scale(hover_btn, (400, 100))
                self.hover_texture = LevelButton._texture_cache[cache_key]
            except (FileNotFoundError, pygame.error):
                pass

    def draw(self, surface):
        # Если уровень закрыт и есть серая текстура - используем её
        if not self.unlocked and self.locked_texture:
            surface.blit(self.locked_texture, self.rect)
        elif self.unlocked and self.hover_texture and self.is_hovered:
            surface.blit(self.hover_texture, self.rect)
        elif self.unlocked and self.unlocked_texture:
            surface.blit(self.unlocked_texture, self.rect)
        else:
            color = self.hover_color if (self.is_hovered and self.unlocked) else self.color
            pygame.draw.rect(surface, color, self.rect, border_radius=10)
            border_color = (255, 255, 255) if self.unlocked else (150, 150, 150)
            pygame.draw.rect(surface, border_color, self.rect, 3, border_radius=10)

        text_surface = self.font.render(self.text, True, (255, 255, 255))
        text_rect = text_surface.get_rect(center=self.rect.center)
        surface.blit(text_surface, text_rect)

        if not self.unlocked:
            # Рисуем замок
            lock_font = create_pixel_font(24)
            lock_text = lock_font.render("Locked", True, (200, 200, 200))
            lock_rect = lock_text.get_rect(center=(self.rect.centerx, self.rect.centery + 15))
            surface.blit(lock_text, lock_rect)


class Menu:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.title_font = create_pixel_font(96)
        self.subtitle_font = create_pixel_font(48)

        # Загрузка фона меню с кэшированием
        self.bg_image = None
        self.overlay = None
        try:
            bg = pygame.image.load(TEXTURE_MENU_BG).convert()
            bg = pygame.transform.scale(bg, (screen_width, screen_height))
            # Делаем пиксельный фон (уменьшаем + увеличиваем) X6
            small_bg = pygame.transform.scale(bg, (screen_width // FPS_SCALE, screen_height // FPS_SCALE))
            self.bg_image = pygame.transform.scale(small_bg, (screen_width, screen_height))
            # Создаём затемнение один раз
            self.overlay = pygame.Surface((screen_width, screen_height))
            self.overlay.set_alpha(100)
            self.overlay.fill((0, 0, 0))
        except FileNotFoundError:
            print("Фон меню не найден")

        # Кнопки
        self.play_button = Button(screen_width // 2 - 200, 300, 400, 90, "Play")
        self.levels_button = Button(screen_width // 2 - 200, 410, 400, 90, "Levels")
        self.settings_button = Button(screen_width // 2 - 200, 520, 400, 90, "Settings")
        self.quit_button = Button(screen_width // 2 - 200, 650, 400, 90, "Quit")

    def draw(self, surface):
        # Фон меню
        if self.bg_image:
            surface.blit(self.bg_image, (0, 0))
            # Затемнение (используем заранее созданное)
            surface.blit(self.overlay, (0, 0))

        # Заголовок
        title = self.title_font.render("Potato Runner", True, (255, 200, 50))
        title_rect = title.get_rect(center=(self.screen_width // 2, 100))
        surface.blit(title, title_rect)

        subtitle = self.subtitle_font.render("remastered", True, (200, 200, 200))
        subtitle_rect = subtitle.get_rect(center=(self.screen_width // 2, 150))
        surface.blit(subtitle, subtitle_rect)

        # Кнопки
        self.play_button.draw(surface)
        self.levels_button.draw(surface)
        self.settings_button.draw(surface)
        self.quit_button.draw(surface)

        # Версия в левом нижнем углу (без пикселизации, крупнее)
        version_font_normal = pygame.font.Font(None, 48)  # Обычный шрифт, размер 48
        version_text = version_font_normal.render(VERSION_DISPLAY, True, (255, 255, 255))
        surface.blit(version_text, (10, self.screen_height - 50))

    def handle_event(self, event):
        if self.play_button.handle_event(event):
            return "play"
        if self.levels_button.handle_event(event):
            return "levels"
        if self.settings_button.handle_event(event):
            return "settings"
        if self.quit_button.handle_event(event):
            return "quit"
        return None


class LevelSelect:
    def __init__(self, screen_width, screen_height, max_levels=5):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.title_font = create_pixel_font(80)
        self.max_levels = max_levels
        self.unlocked_levels = 4  # Начинаем с 1 уровня

        # Кнопки уровней (красивая симметричная сетка)
        self.level_buttons = []
        
        # Расположение: 2 слева, 2 справа, 1 снизу по центру
        positions = [
            # Левая колонка - 2 кнопки (2 и 3 поменяны местами)
            (screen_width // 2 - 500, 250),  # Уровень 1 - верхний слева
            (screen_width // 2 - 500, 380),  # Уровень 3 - нижний слева
            
            # Правая колонка - 2 кнопки
            (screen_width // 2 + 100, 250),  # Уровень 2 - верхний справа
            (screen_width // 2 + 100, 380),  # Уровень 4 - нижний справа
            
            # Нижняя кнопка - по центру
            (screen_width // 2 - 200, 530),  # Уровень 5 - центр снизу
        ]
        
        for i in range(max_levels):
            x, y = positions[i]
            unlocked = i + 1 <= self.unlocked_levels
            self.level_buttons.append(LevelButton(x, y, i + 1, "", unlocked))

        # Кнопка назад
        self.back_button = Button(screen_width // 2 - 200, screen_height - 150, 400, 90, "Back")

    def draw(self, surface, level_names):
        # Заголовок
        title = self.title_font.render("Select Level", True, (255, 200, 50))
        title_rect = title.get_rect(center=(self.screen_width // 2, 120))
        surface.blit(title, title_rect)

        # Кнопки уровней
        for i, button in enumerate(self.level_buttons):
            if i < len(level_names):
                button.text = f"{i + 1}. {level_names[i]}"
            button.draw(surface)

        # Кнопка назад
        self.back_button.draw(surface)

    def handle_event(self, event):
        # Проверка кнопок уровней
        for i, button in enumerate(self.level_buttons):
            if button.handle_event(event) and button.unlocked:
                return i + 1  # Номер уровня

        # Кнопка назад
        if self.back_button.handle_event(event):
            return "back"

        return None

    def unlock_level(self, level_num):
        if level_num > self.unlocked_levels and level_num <= self.max_levels:
            self.unlocked_levels = level_num
            for i, button in enumerate(self.level_buttons):
                button.unlocked = i + 1 <= self.unlocked_levels


class WinScreen:
    def __init__(self, screen_width, screen_height):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.title_font = create_pixel_font(96)
        self.text_font = create_pixel_font(48)

        # Кнопки - расположены по центру как в меню
        self.next_button = Button(screen_width // 2 - 200, 350, 400, 90, "Next Level")
        self.retry_button = Button(screen_width // 2 - 200, 460, 400, 90, "Retry")
        self.menu_button = Button(screen_width // 2 - 200, 570, 400, 90, "Menu")
        
        # Создаём overlay один раз
        self.overlay = pygame.Surface((screen_width, screen_height))
        self.overlay.set_alpha(200)
        self.overlay.fill((0, 0, 0))
        
        # Кэш для текстов заголовков
        self._text_cache = {}

    def draw(self, surface, level_num, level_name):
        # Полупрозрачный фон
        overlay = pygame.Surface((self.screen_width, self.screen_height))
        overlay.set_alpha(200)
        overlay.fill((0, 0, 0))
        surface.blit(self.overlay, (0, 0))

        # Заголовок
        title = self.title_font.render("Level Complete!", True, (100, 255, 100))
        title_rect = title.get_rect(center=(self.screen_width // 2, 200))
        surface.blit(title, title_rect)

        # Номер уровня (кэшируем текст)
        cache_key = (level_num, level_name)
        if cache_key not in self._text_cache:
            self._text_cache[cache_key] = self.text_font.render(f"Level {level_num}: {level_name}", True, (255, 255, 255))
        text = self._text_cache[cache_key]
        text_rect = text.get_rect(center=(self.screen_width // 2, 280))
        surface.blit(text, text_rect)

        # Кнопки
        self.next_button.draw(surface)
        self.retry_button.draw(surface)
        self.menu_button.draw(surface)

    def handle_event(self, event):
        if self.next_button.handle_event(event):
            return "next"
        if self.retry_button.handle_event(event):
            return "retry"
        if self.menu_button.handle_event(event):
            return "menu"
        return None


class Settings:
    def __init__(self, screen_width, screen_height, initial_fps=120, initial_volume=1.0):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.title_font = create_pixel_font(80)
        self.text_font = create_pixel_font(48)
        
        # Настройки
        self.fps_options = [30, 60, 120]
        self.current_fps_index = self.fps_options.index(initial_fps) if initial_fps in self.fps_options else 2
        self.volume = initial_volume
        
        # Полупрозрачный фон
        self.overlay = pygame.Surface((screen_width, screen_height))
        self.overlay.set_alpha(200)
        self.overlay.fill((0, 0, 0))
        
        # Кнопки
        self.fps_prev_button = Button(screen_width // 2 - 350, 350, 100, 70, "<")
        self.fps_next_button = Button(screen_width // 2 + 250, 350, 100, 70, ">")
        self.volume_down_button = Button(screen_width // 2 - 350, 470, 100, 70, "-")
        self.volume_up_button = Button(screen_width // 2 + 250, 470, 100, 70, "+")
        self.back_button = Button(screen_width // 2 - 200, screen_height - 150, 400, 90, "Back")
        
        # Кэш для текста
        self._text_cache = {}

    def draw(self, surface):
        # Полупрозрачный фон
        surface.blit(self.overlay, (0, 0))
        
        # Заголовок
        title = self.title_font.render("Settings", True, (255, 200, 50))
        title_rect = title.get_rect(center=(self.screen_width // 2, 150))
        surface.blit(title, title_rect)
        
        # FPS настройка
        fps_label = self.text_font.render("Max FPS:", True, (255, 255, 255))
        fps_label_rect = fps_label.get_rect(center=(self.screen_width // 2, 330))
        surface.blit(fps_label, fps_label_rect)
        
        fps_value = self.text_font.render(str(self.fps_options[self.current_fps_index]), True, (100, 255, 100))
        fps_value_rect = fps_value.get_rect(center=(self.screen_width // 2, 385))
        surface.blit(fps_value, fps_value_rect)
        
        # Кнопки FPS
        self.fps_prev_button.draw(surface)
        self.fps_next_button.draw(surface)
        
        # Громкость
        volume_label = self.text_font.render("Volume:", True, (255, 255, 255))
        volume_label_rect = volume_label.get_rect(center=(self.screen_width // 2, 450))
        surface.blit(volume_label, volume_label_rect)
        
        volume_value = self.text_font.render(f"{int(self.volume * 100)}%", True, (100, 255, 100))
        volume_value_rect = volume_value.get_rect(center=(self.screen_width // 2, 505))
        surface.blit(volume_value, volume_value_rect)
        
        # Ползунок громкости
        slider_width = 400
        slider_height = 20
        slider_x = self.screen_width // 2 - slider_width // 2
        slider_y = 540
        
        # Фон слайдера
        pygame.draw.rect(surface, (100, 100, 100), (slider_x, slider_y, slider_width, slider_height), border_radius=10)
        # Заполнение слайдера
        fill_width = int(slider_width * self.volume)
        pygame.draw.rect(surface, (100, 255, 100), (slider_x, slider_y, fill_width, slider_height), border_radius=10)
        # Граница слайдера
        pygame.draw.rect(surface, (255, 255, 255), (slider_x, slider_y, slider_width, slider_height), 3, border_radius=10)
        
        # Кнопки громкости
        self.volume_down_button.draw(surface)
        self.volume_up_button.draw(surface)
        
        # Кнопка назад
        self.back_button.draw(surface)

    def handle_event(self, event):
        # Кнопки FPS
        if self.fps_prev_button.handle_event(event):
            self.current_fps_index = (self.current_fps_index - 1) % len(self.fps_options)
            return {"fps": self.fps_options[self.current_fps_index]}
        if self.fps_next_button.handle_event(event):
            self.current_fps_index = (self.current_fps_index + 1) % len(self.fps_options)
            return {"fps": self.fps_options[self.current_fps_index]}
        
        # Кнопки громкости
        if self.volume_down_button.handle_event(event):
            self.volume = max(0.0, self.volume - 0.1)
            return {"volume": self.volume}
        if self.volume_up_button.handle_event(event):
            self.volume = min(1.0, self.volume + 0.1)
            return {"volume": self.volume}
        
        # Кнопка назад
        if self.back_button.handle_event(event):
            return {"back": True}
        
        return None

    def get_fps(self):
        return self.fps_options[self.current_fps_index]

    def get_volume(self):
        return self.volume
