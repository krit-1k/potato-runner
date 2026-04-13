import pygame
import os

pygame.init()

SCREEN_WIDTH = 1100
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Potato Runner")

# Получаем директорию скрипта
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)

clock = pygame.time.Clock()
FPS = 60


class GameObject:
    def __init__(self, x, y, width, height, color=None, image=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = color
        self.image = image
        if self.image:
            self.image = pygame.transform.scale(self.image, (width, height))

    def draw(self, surface, camera_x, camera_y):
        draw_x = self.rect.x - camera_x
        draw_y = self.rect.y - camera_y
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

    def update(self, platforms):
        keys = pygame.key.get_pressed()
        self.vel_x = 0
        if keys[pygame.K_a]:
            self.vel_x = -self.speed
            self.rotation_angle += 10
        if keys[pygame.K_d]:
            self.vel_x = self.speed
            self.rotation_angle -= 10
        if (keys[pygame.K_w] or keys[pygame.K_SPACE]) and self.on_ground:
            self.vel_y = self.jump_power
            self.on_ground = False

        self.vel_y += self.gravity
        self.rect.x += self.vel_x

        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.vel_x > 0:
                    self.rect.right = platform.rect.left
                elif self.vel_x < 0:
                    self.rect.left = platform.rect.right

        self.rect.y += self.vel_y

        self.on_ground = False
        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.vel_y > 0:
                    self.rect.bottom = platform.rect.top
                    self.vel_y = 0
                    self.on_ground = True
                elif self.vel_y < 0:
                    self.rect.top = platform.rect.bottom
                    self.vel_y = 0

        # Границы экрана (только по вертикали и правой границе уровня)
        if self.rect.right > LEVEL_WIDTH:
            self.rect.right = LEVEL_WIDTH
        if self.rect.left < 0:
            self.rect.left = 0
        if self.rect.top > SCREEN_HEIGHT + 200:
            self.respawn()

    def respawn(self):
        self.rect.x = self.spawn_x
        self.rect.y = self.spawn_y
        self.vel_x = 0
        self.vel_y = 0
        self.rotation_angle = 0

    def draw(self, surface, camera_x, camera_y):
        draw_x = self.rect.x - camera_x
        draw_y = self.rect.y - camera_y
        if self.image:
            # Поворот изображения (качение)
            rotated_image = pygame.transform.rotate(self.image, self.rotation_angle)
            new_rect = rotated_image.get_rect(center=self.rect.center)
            surface.blit(rotated_image, (draw_x + new_rect.x - self.rect.x, draw_y + new_rect.y - self.rect.y))
        elif self.color:
            pygame.draw.rect(surface, self.color, (draw_x, draw_y, self.rect.width, self.rect.height))


# Загрузка ресурсов
try:
    original_bg = pygame.image.load(os.path.join(project_dir, "psihushka_bg.png"))
    bg_width, bg_height = original_bg.get_size()
    # Подгоняем фон по высоте экрана
    scale = SCREEN_HEIGHT / bg_height
    new_width = int(bg_width * scale)
    new_height = SCREEN_HEIGHT
    background = pygame.transform.scale(original_bg, (new_width, new_height)).convert()
except FileNotFoundError:
    print("Не удалось загрузить фон, создаю заглушку")
    background = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    background.fill((50, 50, 50))

try:
    woodimg = pygame.image.load(os.path.join(project_dir, "wood1.png")).convert_alpha()
except FileNotFoundError:
    print("Не удалось загрузить текстуру платформы")
    woodimg = None

try:
    playerimg = pygame.image.load(os.path.join(project_dir, "potat.png"))
except FileNotFoundError:
    print("Не удалось загрузить текстуру игрока")
    playerimg = None

# Создание уровня (паркур на 10000 пикселей)
# Хаотичная формула генерации платформ
LEVEL_WIDTH = 10000

import math

# Характеристики игрока для проверки доступности платформ
PLAYER_SPEED = 5
PLAYER_JUMP_POWER = -15
PLAYER_GRAVITY = 0.8
PLAYER_WIDTH = 50

# Максимальные параметры прыжка (рассчитанные физически)
# Время прыжка: 2 * |jump_power| / gravity
# Максимальная высота: (jump_power^2) / (2 * gravity)
MAX_JUMP_HEIGHT = abs(PLAYER_JUMP_POWER ** 2 / (2 * PLAYER_GRAVITY))  # ~140 пикселей
MAX_JUMP_DISTANCE = PLAYER_SPEED * (2 * abs(PLAYER_JUMP_POWER) / PLAYER_GRAVITY)  # ~187 пикселей

# Безопасные лимиты (с запасом для комфортной игры)
SAFE_JUMP_HEIGHT = MAX_JUMP_HEIGHT * 0.85  # ~120 пикселей
SAFE_JUMP_DISTANCE = MAX_JUMP_DISTANCE * 0.85  # ~160 пикселей

def generate_chaotic_platforms():
    """Генерация платформ по хаотичной формуле с проверкой доступности"""
    platforms = []
    
    # Стартовая платформа
    platforms.append((0, 400, 300, 60))
    
    x = 350
    prev_y = 400
    prev_x = 0
    prev_width = 300
    
    attempt = 0
    max_attempts = 100
    
    # Специальные секции для усложнения
    stop_sections = [2000, 4000, 6000, 8000]  # Места где нужно остановиться
    no_jump_sections = [3000, 5000, 7000]  # Места где нельзя прыгать
    
    while x < LEVEL_WIDTH - 200 and attempt < max_attempts:
        # Хаотичная формула на основе синусов и косинусов
        chaos_factor = math.sin(x * 0.01) * math.cos(x * 0.03) + math.sin(x * 0.007 + 1) * 2
        
        # Случайный разброс на основе позиции
        random_seed = abs(math.sin(x * 0.1) * 100)
        
        # Проверка на специальные секции
        is_stop_section = any(abs(x - sx) < 300 for sx in stop_sections)
        is_no_jump_section = any(abs(x - nx) < 400 for nx in no_jump_sections)
        
        # Ширина платформы (40-120 пикселей)
        if is_stop_section:
            # Маленькие платформы для остановки
            width = int(40 + (random_seed % 30))  # 40-70 пикселей
        elif is_no_jump_section:
            # Длинные платформы для бега без прыжков
            width = int(150 + (random_seed % 100))  # 150-250 пикселей
        else:
            width = int(40 + (random_seed % 80))  # 40-120 пикселей
        
        # Высота платформы (всегда 40)
        height = 40
        
        # Y позиция с хаотичными колебаниями
        y_variation = int(chaos_factor * 50 + (random_seed % 100) - 50)
        y = prev_y + y_variation
        
        # Ограничение Y в пределах экрана
        y = max(100, min(y, 450))
        
        # Промежуток между платформами
        if is_stop_section:
            # Требует точного прыжка
            gap = int(80 + (random_seed % 60))  # 80-140 пикселей
        elif is_no_jump_section:
            # Минимальный разрыв или его отсутствие
            gap = int(20 + (random_seed % 40))  # 20-60 пикселей
        else:
            gap = int(50 + (random_seed % 100))  # 50-150 пикселей
        
        # Проверка доступности платформы
        distance_from_prev = x - (prev_x + prev_width)
        height_diff = abs(y - prev_y)
        
        # Если платформа недоступна, корректируем параметры
        if distance_from_prev > SAFE_JUMP_DISTANCE or height_diff > SAFE_JUMP_HEIGHT:
            if distance_from_prev > SAFE_JUMP_DISTANCE:
                gap = int(SAFE_JUMP_DISTANCE * 0.7)
                x = prev_x + prev_width + gap
            
            if height_diff > SAFE_JUMP_HEIGHT:
                if y > prev_y:
                    y = prev_y + int(SAFE_JUMP_HEIGHT * 0.7)
                else:
                    y = prev_y - int(SAFE_JUMP_HEIGHT * 0.7)
                y = max(100, min(y, 450))
        
        # Финальная проверка
        final_distance = x - (prev_x + prev_width)
        final_height_diff = abs(y - prev_y)
        
        if final_distance > SAFE_JUMP_DISTANCE or final_height_diff > SAFE_JUMP_HEIGHT:
            x = prev_x + prev_width + int(SAFE_JUMP_DISTANCE * 0.6)
            y = prev_y
            gap = int(SAFE_JUMP_DISTANCE * 0.6)
        
        platforms.append((x, y, width, height))
        
        prev_x = x
        prev_y = y
        prev_width = width
        x += width + gap
        attempt += 1
    
    # Финишная платформа - размещаем с учётом последней платформы
    last_platform = platforms[-1]
    last_x, last_y, last_width, last_h = last_platform
    
    # Вычисляем безопасное расстояние до финиша
    finish_gap = int(SAFE_JUMP_DISTANCE * 0.7)
    finish_x = last_x + last_width + finish_gap
    finish_y = last_y  # Та же высота для гарантированной доступности
    
    platforms.append((finish_x, finish_y, 150, 40))
    
    return platforms

platform_data = generate_chaotic_platforms()

woodgroup = []
for px, py, pw, ph in platform_data:
    platform = GameObject(px, py, pw, ph, image=woodimg)
    woodgroup.append(platform)

# Создание игрока на старте
player = Player(50, 300, 50, 50, image=playerimg)

# Камера
camera_x = 0
camera_y = 0

game = True
while game:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            game = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                game = False

    player.update(woodgroup)

    # Обновление камеры (следит за игроком с ограничениями)
    camera_x = player.rect.centerx - SCREEN_WIDTH // 2
    camera_y = player.rect.centery - SCREEN_HEIGHT // 2
    
    # Ограничение камеры пределами уровня
    camera_x = max(0, min(camera_x, LEVEL_WIDTH - SCREEN_WIDTH))

    # Отрисовка фона с тайлингом
    bg_w, bg_h = background.get_width(), background.get_height()

    # Фон двигается только по горизонтали с камерой
    # По вертикали зафиксирован
    start_x = max(0, int(camera_x // bg_w) - 1)
    end_x = int((camera_x + SCREEN_WIDTH) // bg_w) + 2
    
    for i in range(start_x, end_x):
        for j in range(-3, 4):  # 7 копий по вертикали
            screen_x = i * bg_w - camera_x
            screen_y = j * bg_h - 425
            screen.blit(background, (screen_x, screen_y))

    # Отрисовка платформ
    for platform in woodgroup:
        platform.draw(screen, camera_x, camera_y)

    # Отрисовка игрока
    player.draw(screen, camera_x, camera_y)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()
