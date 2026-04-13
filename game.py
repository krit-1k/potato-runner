"""
Игрок, физика и камера для Potato Runner
"""

import pygame
import os
from assets import SOUND_DEATH, SOUND_DEATH_LEVEL3

# Константа для пиксельного масштабирования
FPS_SCALE = 4

# Звук смерти (ленивая загрузка)
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
DEATH_SOUND = None
DEATH_SOUND_LEVEL3 = None
DEATH_SOUND_LOADED = False

# Флаг смерти для отображения сообщения
death_occurred = False

# Глобальная громкость (синхронизируется с main.py)
_master_volume = 1.0

# Кэш для масштабированных изображений
_image_cache = {}


def set_master_volume(volume):
    """Установка глобальной громкости для звуков"""
    global _master_volume
    _master_volume = volume
    # Обновляем громкость существующих звуков
    if DEATH_SOUND:
        DEATH_SOUND.set_volume(0.75 * _master_volume)
    if DEATH_SOUND_LEVEL3:
        DEATH_SOUND_LEVEL3.set_volume(0.75 * _master_volume)


def get_death_sound(level_num=1):
    """Ленивая загрузка звука смерти"""
    global DEATH_SOUND, DEATH_SOUND_LEVEL3, DEATH_SOUND_LOADED

    if not DEATH_SOUND_LOADED:
        try:
            DEATH_SOUND = pygame.mixer.Sound(SOUND_DEATH)
            DEATH_SOUND.set_volume(0.75 * _master_volume)
        except (FileNotFoundError, pygame.error):
            DEATH_SOUND = None

        try:
            DEATH_SOUND_LEVEL3 = pygame.mixer.Sound(SOUND_DEATH_LEVEL3)
            DEATH_SOUND_LEVEL3.set_volume(0.75 * _master_volume)
        except (FileNotFoundError, pygame.error):
            DEATH_SOUND_LEVEL3 = None

        DEATH_SOUND_LOADED = True
    else:
        # Обновляем громкость если она изменилась
        if DEATH_SOUND:
            DEATH_SOUND.set_volume(0.75 * _master_volume)
        if DEATH_SOUND_LEVEL3:
            DEATH_SOUND_LEVEL3.set_volume(0.75 * _master_volume)

    if level_num == 3:
        return DEATH_SOUND_LEVEL3
    return DEATH_SOUND


def scale_image(surface, width, height):
    """Масштабирует поверхность с пиксельным эффектом и кэшированием"""
    if surface is None:
        return None
    
    cache_key = (id(surface), width, height)
    if cache_key in _image_cache:
        return _image_cache[cache_key]
    
    small = pygame.transform.scale(surface, (width // FPS_SCALE, height // FPS_SCALE))
    result = pygame.transform.scale(small, (width, height))
    _image_cache[cache_key] = result
    return result


class GameObject:
    def __init__(self, x, y, width, height, color=None, image=None, platform_type='floor'):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = color
        self.original_image = image  # Сохраняем оригинальное изображение
        self.platform_type = platform_type
        self.width = width
        self.height = height
        self._image_cache_key = None
        self._cached_image = None

        if self.original_image:
            self._update_image()
        else:
            self.image = None

    def _update_image(self):
        """Обновить масштабированное изображение с кэшированием"""
        cache_key = (id(self.original_image), self.width, self.height)
        if cache_key != self._image_cache_key:
            self._cached_image = scale_image(self.original_image, self.width, self.height)
            self._image_cache_key = cache_key
        self.image = self._cached_image

    def draw(self, surface, camera_x, camera_y):
        draw_x = self.rect.x - camera_x
        draw_y = self.rect.y - camera_y
        
        # Оптимизация: не рисовать за пределами экрана
        if draw_x + self.rect.width < 0 or draw_x > surface.get_width():
            return
        if draw_y + self.rect.height < 0 or draw_y > surface.get_height():
            return
            
        if self.image:
            surface.blit(self.image, (draw_x, draw_y))
        elif self.color:
            pygame.draw.rect(surface, self.color, (draw_x, draw_y, self.rect.width, self.rect.height))


class Player(GameObject):
    def __init__(self, x, y, width, height, color=None, image=None):
        super().__init__(x, y, width, height, color=color, image=image)
        self.spawn_x = x
        self.spawn_y = y
        self.vel_x = 0
        self.vel_y = 0
        self.speed = 5
        self.jump_power = -15
        self.gravity = 0.8
        self.on_ground = False
        self.rotation_angle = 0
        self.level_width = 15000
        self.level_num = 1  # Номер текущего уровня

        # Coyote time - время после схода с платформы, когда ещё можно прыгнуть
        self.coyote_time = 0.0
        self.coyote_time_max = 0.1  # 0.1 секунды
        
        # Кэш для повёрнутых изображений
        self._rotation_cache = {}
        self._last_angle = 0
        self._cached_rotated_image = None

    def _get_rotated_image(self):
        """Получить повёрнутое изображение с кэшированием"""
        # Округляем угол для кэширования (кэшируем каждые 5 градусов)
        cached_angle = round(self.rotation_angle / 5) * 5
        
        if cached_angle not in self._rotation_cache:
            # Уменьшаем изображение для вращения, затем увеличиваем
            small_img = pygame.transform.scale(self.image, (self.rect.width // FPS_SCALE, self.rect.height // FPS_SCALE))
            rotated_small = pygame.transform.rotate(small_img, self.rotation_angle)
            self._rotation_cache[cached_angle] = pygame.transform.scale(rotated_small, (self.rect.width, self.rect.height))
            
            # Очищаем старые записи кэша (оставляем только 3 ближайших угла)
            if len(self._rotation_cache) > 3:
                # Находим ближайший угол
                angles = sorted(self._rotation_cache.keys(), key=lambda a: abs(a - self.rotation_angle))
                for angle in angles[3:]:
                    del self._rotation_cache[angle]
        
        return self._rotation_cache[cached_angle]

    def _get_visible_platforms(self, platforms):
        """Быстрая фильтрация видимых платформ"""
        # Расширяем границы проверки на размер игрока
        margin = 100
        visible = []
        for p in platforms:
            if p.rect.right < self.rect.x - margin or p.rect.left > self.rect.x + self.rect.width + margin:
                continue
            visible.append(p)
        return visible

    def update(self, platforms, dt):
        """Обновление игрока с delta time для независимости от FPS"""
        keys = pygame.key.get_pressed()
        mouse_buttons = pygame.mouse.get_pressed()

        # Базовые значения (на кадр при 100 FPS)
        base_fps = 100.0
        frame_scale = dt * base_fps  # множитель для масштабирования
        
        self.vel_x = 0
        if keys[pygame.K_a]:
            self.vel_x = -self.speed
            self.rotation_angle += 10 * frame_scale
        if keys[pygame.K_d]:
            self.vel_x = self.speed
            self.rotation_angle -= 10 * frame_scale
        
        # Движение вперёд на ПКМ
        if mouse_buttons[2]:
            self.vel_x = self.speed
            self.rotation_angle -= 10 * frame_scale

        # Coyote time - уменьшаем таймер когда не на земле
        if not self.on_ground:
            self.coyote_time = max(0, self.coyote_time - frame_scale)

        # Прыжок с учётом coyote time
        can_jump = self.on_ground or self.coyote_time > 0
        if (keys[pygame.K_w] or keys[pygame.K_SPACE] or mouse_buttons[0]) and can_jump:
            self.vel_y = self.jump_power
            self.on_ground = False
            self.coyote_time = 0  # Сбрасываем coyote time после прыжка

        self.vel_y += self.gravity * frame_scale

        # Оптимизация: проверяем только платформы рядом с игроком
        nearby_platforms = self._get_visible_platforms(platforms)

        # ПРОВЕРКА ЛАВЫ ПЕРЕД ДВИЖЕНИЕМ
        for platform in nearby_platforms:
            if hasattr(platform, 'platform_type') and platform.platform_type == 'lava':
                # Проверяем касание ногами (низ игрока)
                feet_rect = pygame.Rect(
                    self.rect.x + 5,
                    self.rect.bottom - 5,
                    self.rect.width - 10,
                    10
                )
                if feet_rect.colliderect(platform.rect):
                    self.respawn(self.level_num)
                    return

        self.rect.x += self.vel_x * frame_scale

        for platform in nearby_platforms:
            if self.rect.colliderect(platform.rect):
                if self.vel_x > 0:
                    self.rect.right = platform.rect.left
                elif self.vel_x < 0:
                    self.rect.left = platform.rect.right

        self.rect.y += self.vel_y * frame_scale

        self.on_ground = False
        for platform in nearby_platforms:
            if self.rect.colliderect(platform.rect):
                if self.vel_y > 0:
                    self.rect.bottom = platform.rect.top
                    self.vel_y = 0
                    self.on_ground = True
                    self.coyote_time = self.coyote_time_max  # Устанавливаем coyote time
                elif self.vel_y < 0:
                    self.rect.top = platform.rect.bottom
                    self.vel_y = 0

        # Границы уровня
        if self.rect.right > self.level_width:
            self.rect.right = self.level_width
        if self.rect.left < 0:
            self.rect.left = 0
        # Нижняя граница зависит от уровня (для уровня 3 - ниже)
        death_y = 1700 if self.level_num == 3 else 800
        if self.rect.top > death_y:  # Упал слишком низко
            self.respawn(self.level_num)

    def check_portal(self, portal):
        """Проверка касания портала с увеличенной хитбокс зоной"""
        check_rect = pygame.Rect(
            self.rect.x - 10,
            self.rect.y - 10,
            self.rect.width + 20,
            self.rect.height + 20
        )
        return check_rect.colliderect(portal.rect)

    def respawn(self, level_num=1):
        self.rect.x = self.spawn_x
        self.rect.y = self.spawn_y
        self.vel_x = 0
        self.vel_y = 0
        self.rotation_angle = 0
        self.coyote_time = 0

        # Воспроизводим звук смерти
        death_sound = get_death_sound(level_num)
        if death_sound:
            death_sound.play()

        # Устанавливаем флаг смерти для отображения сообщения
        global death_occurred
        death_occurred = True

    def draw(self, surface, camera_x, camera_y):
        draw_x = self.rect.x - camera_x
        draw_y = self.rect.y - camera_y
        
        # Оптимизация: не рисовать за пределами экрана
        if draw_x + self.rect.width < 0 or draw_x > surface.get_width():
            return
        if draw_y + self.rect.height < 0 or draw_y > surface.get_height():
            return
            
        if self.image:
            # Используем кэшированное повёрнутое изображение
            rotated_image = self._get_rotated_image()
            new_rect = rotated_image.get_rect(center=self.rect.center)
            surface.blit(rotated_image, (draw_x + new_rect.x - self.rect.x, draw_y + new_rect.y - self.rect.y))
        elif self.color:
            pygame.draw.rect(surface, self.color, (draw_x, draw_y, self.rect.width, self.rect.height))


class Camera:
    def __init__(self, screen_width, screen_height, smoothness=0.08):
        self.x = 0
        self.y = 0
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.smoothness = smoothness
        self.level_width = 15000

    def update(self, player_rect, dt):
        """Плавное слежение за игроком с delta time"""
        # Масштабируем smoothness по времени (база 100 FPS)
        base_fps = 100.0
        frame_smoothness = self.smoothness * (dt * base_fps)
        
        target_x = player_rect.centerx - self.screen_width // 2
        target_y = player_rect.centery - self.screen_height // 2

        self.x += (target_x - self.x) * frame_smoothness
        self.y += (target_y - self.y) * frame_smoothness

        # Ограничение пределами уровня
        self.x = max(0, min(self.x, self.level_width - self.screen_width))

    def reset(self):
        self.x = 0
        self.y = 0
