import pygame
import os
import math

pygame.init()

SCREEN_WIDTH = 1100
SCREEN_HEIGHT = 600
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption("Potato Runner")

# Получаем директорию скрипта
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)

clock = pygame.time.Clock()
FPS = 100


class Lava:
    """Класс для управления лавой"""
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.color = (255, 80, 0)  # Основной цвет лавы
        self.glow_color = (255, 150, 0)  # Цвет свечения
        self.wave_color = (255, 200, 50)  # Цвет волн
        self.animation_timer = 0
    
    def update(self, dt):
        """Обновление анимации"""
        self.animation_timer += dt
    
    def draw(self, surface, camera_x, camera_y):
        """Отрисовка лавы"""
        draw_x = self.rect.x - camera_x
        draw_y = self.rect.y - camera_y
        
        # Основная поверхность лавы
        pygame.draw.rect(surface, self.color, (draw_x, draw_y, self.rect.width, self.rect.height))
        
        # Волны на поверхности (анимированные)
        wave_speed = 2
        wave_offset = (self.animation_timer * wave_speed) % 25
        num_waves = int(self.rect.width // 25) + 1
        
        for i in range(num_waves):
            wave_x = draw_x + i * 25 - wave_offset
            pygame.draw.arc(surface, self.wave_color,
                          (wave_x, draw_y - 5, 25, 15),
                          0, 3.14, 2)
        
        # Светящаяся кайма сверху
        pygame.draw.rect(surface, self.glow_color, (draw_x, draw_y, self.rect.width, 3))
    
    def check_collision(self, player_rect):
        """Проверка коллизии с игроком"""
        return player_rect.colliderect(self.rect)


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
        mouse_buttons = pygame.mouse.get_pressed()

        self.vel_x = 0
        if keys[pygame.K_a]:
            self.vel_x = -self.speed
            self.rotation_angle += 10
        if keys[pygame.K_d]:
            self.vel_x = self.speed
            self.rotation_angle -= 10
        # Прыжок на W, Пробел или ЛКМ (левая кнопка мыши)
        if (keys[pygame.K_w] or keys[pygame.K_SPACE] or mouse_buttons[0]) and self.on_ground:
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
    
    def check_death(self, lava_pools):
        """Проверка касания лавы"""
        for lava in lava_pools:
            if lava.check_collision(self.rect):
                return True
        return False

    def check_win(self, portal):
        """Проверка достижения портала (с увеличенной хитбокс зоной)"""
        # Создаём увеличенную хитбокс зону для игрока
        check_rect = pygame.Rect(
            self.rect.x - 10,
            self.rect.y - 10,
            self.rect.width + 20,
            self.rect.height + 20
        )
        return check_rect.colliderect(portal.rect)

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

try:
    portalimg = pygame.image.load(os.path.join(project_dir, "portal(1).png")).convert_alpha()
except FileNotFoundError:
    print("Не удалось загрузить текстуру портала")
    portalimg = None

# Текстуры для завода
try:
    factory_bg_original = pygame.image.load(os.path.join(project_dir, "sero.png")).convert()
    factory_bg = pygame.transform.scale(factory_bg_original, (SCREEN_WIDTH, SCREEN_HEIGHT))
except FileNotFoundError:
    print("Не удалось загрузить фон завода")
    factory_bg = background

try:
    metallimg = pygame.image.load(os.path.join(project_dir, "metall.png")).convert_alpha()
except FileNotFoundError:
    print("Не удалось загрузить текстуру металла")
    metallimg = woodimg

# Создание уровня (паркур на 10000 пикселей)
# Хаотичная формула генерации платформ
LEVEL_WIDTH = 10000

# Характеристики игрока для проверки доступности платформ
PLAYER_SPEED = 5
PLAYER_JUMP_POWER = -15
PLAYER_GRAVITY = 0.8
PLAYER_WIDTH = 50

# Максимальные параметры прыжка (рассчитанные физически)
MAX_JUMP_HEIGHT = abs(PLAYER_JUMP_POWER ** 2 / (2 * PLAYER_GRAVITY))  # ~140 пикселей
MAX_JUMP_DISTANCE = PLAYER_SPEED * (2 * abs(PLAYER_JUMP_POWER) / PLAYER_GRAVITY)  # ~187 пикселей

# Безопасные лимиты (с запасом для комфортной игры)
SAFE_JUMP_HEIGHT = MAX_JUMP_HEIGHT * 0.85  # ~120 пикселей
SAFE_JUMP_DISTANCE = MAX_JUMP_DISTANCE * 0.85  # ~160 пикселей


def generate_factory_level():
    """Генерация уровня с заводом - паркур к зданию, внутри, выход и финиш"""
    platforms = []

    # === Секция 1: Паркур к зданию завода ===
    # Стартовая платформа
    platforms.append((0, 400, 300, 60))

    x = 350
    y = 400

    # Платформы к зданию (8 платформ)
    for i in range(8):
        width = 70 + (i % 2) * 10  # 70-80 пикселей
        gap = 90 + (i % 2) * 10    # 90-100 пикселей
        # Небольшие перепады высот
        y_pos = y - (i % 3) * 25
        platforms.append((x, y_pos, width, 40))
        x += width + gap

    # === Секция 2: Здание завода (увеличенное) ===
    # Пол здания (с "окнами" - проёмами для прохода снизу)
    building_start_x = x + 80
    building_floor_y = 400
    building_width = 1200  # Увеличенная ширина
    
    # Пол здания с проёмами (чтобы нельзя было просто пройти снизу)
    platforms.append((building_start_x, building_floor_y, 200, 60))  # Левая часть
    platforms.append((building_start_x + 350, building_floor_y, 200, 60))  # Средняя левая
    platforms.append((building_start_x + 700, building_floor_y, 200, 60))  # Средняя правая
    platforms.append((building_start_x + 1000, building_floor_y, 200, 60))  # Правая часть

    # Левая стена здания (с проёмом для входа)
    wall_height = 400  # Увеличенная высота
    door_height = 300  # Большая дверь
    # Верхняя часть стены над дверью
    platforms.append((building_start_x - 30, building_floor_y - wall_height, 30, wall_height - door_height))
    # Нижняя часть стены (порожек)
    platforms.append((building_start_x - 30, building_floor_y - 10, 30, 10))

    # Правая стена здания (с выходом)
    exit_door_height = 250
    platforms.append((building_start_x + building_width, building_floor_y - wall_height, 30, wall_height - exit_door_height))
    platforms.append((building_start_x + building_width, building_floor_y - 10, 30, 10))

    # Крыша здания (сплошная)
    platforms.append((building_start_x - 30, building_floor_y - wall_height - 30, building_width + 60, 30))

    # Пандус перед входом
    platforms.append((building_start_x - 120, building_floor_y, 120, 20))
    
    # === Лава в проёмах пола (смертельные зоны) ===
    # Лава под проёмами в полу (не стекает, просто зоны смерти)
    lava_pools = [
        (building_start_x + 210, building_floor_y + 10, 130, 30),  # В первом проёме
        (building_start_x + 560, building_floor_y + 10, 130, 30),  # Во втором проёме
        (building_start_x + 910, building_floor_y + 10, 100, 30),  # В третьем проёме
    ]
    for lx, ly, lw, lh in lava_pools:
        platforms.append((lx, ly, lw, lh))

    # === Секция 3: Паркур внутри здания (подъём зигзагом) ===
    inside_x = building_start_x + 100
    inside_y = building_floor_y - 90

    for i in range(12):  # Увеличенное количество платформ
        width = 75
        # Чередование влево-вправо
        if i % 2 == 0:
            plat_x = building_start_x + 120 + (i // 2) * 160
        else:
            plat_x = building_start_x + 1000 - (i // 2) * 160

        plat_y = building_floor_y - 90 - i * 32
        plat_y = max(building_floor_y - wall_height + 60, plat_y)

        platforms.append((plat_x, plat_y, width, 40))

    # === Секция 4: Выход из здания и паркур к финишу ===
    exit_x = building_start_x + building_width + 100
    exit_y = building_floor_y - 120

    for i in range(8):
        width = 70 + (i % 2) * 10
        gap = 85 + (i % 2) * 10
        exit_y -= (i % 2) * 20  # Подъём
        platforms.append((exit_x, exit_y, width, 40))
        exit_x += width + gap

    # === Финишная платформа с порталом ===
    last_x, last_y, last_w, _ = platforms[-1]
    platforms.append((last_x + last_w + 100, last_y, 120, 120))

    return platforms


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

    # Создаём квадратный портал (120x120 пикселей)
    # Размещаем так, чтобы нижняя часть была на уровне платформы
    portal_size = 120
    platforms.append((finish_x, finish_y - portal_size + 40, portal_size, portal_size))

    return platforms


platform_data = generate_factory_level()

woodgroup = []
portal_index = len(platform_data) - 1  # Индекс портала

# Находим здание для отрисовки фона
building_floor = None
building_roof = None
building_left_wall = None
building_right_wall = None

# Список объектов лавы
lava_pools = []

for i, (px, py, pw, ph) in enumerate(platform_data):
    # Последняя платформа - портал
    if i == portal_index:
        platform = GameObject(px, py, pw, ph, image=portalimg)
    else:
        # Проверяем, является ли платформа лавой
        is_lava = (80 <= pw <= 150 and 20 <= ph <= 50 and py > 400)

        if is_lava:
            # Создаём объект лавы
            lava = Lava(px, py, pw, ph)
            lava_pools.append(lava)
            # Не добавляем лаву в woodgroup как платформу
            platform = None  # Лава не является физической платформой
        else:
            # Используем текстуру металла для всех остальных платформ
            if metallimg:
                tex_image = pygame.transform.scale(metallimg, (pw, ph))
            else:
                tex_image = None
            platform = GameObject(px, py, pw, ph, image=tex_image)

            # Определяем части здания
            if pw >= 800 and py > 350:  # Пол здания
                building_floor = platform
            elif ph >= 300 and pw <= 50:  # Стены
                if px < 1000:
                    building_left_wall = platform
                else:
                    building_right_wall = platform
            elif pw >= 800 and ph <= 50:  # Крыша
                building_roof = platform

    if platform:  # Добавляем только физические платформы
        woodgroup.append(platform)

# Получаем портал для проверки коллизии
portal = woodgroup[-1]

# Создание игрока на старте
player = Player(50, 300, 50, 50, image=playerimg)

# Камера
camera_x = 0
camera_y = 0

# Плавность камеры (0.01 - очень плавно, 0.1 - средне, 1.0 - мгновенно)
camera_smoothness = 0.05

game = True
while game:
    # Обновление таймера для анимации лавы
    dt = clock.tick(FPS) / 1000.0  # Дельта времени в секундах
    
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            game = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                game = False

    player.update(woodgroup)

    # Обновление анимации лавы
    for lava in lava_pools:
        lava.update(dt)

    # Проверка смерти (лава)
    if player.check_death(lava_pools):
        print("Hit lava! Respawning!")
        player.respawn()

    # Проверка победы (достижение портала - телепортация на старт)
    if player.check_win(portal):
        print("Portal hit! Teleporting to start!")
        player.respawn()
        camera_x = 0
        camera_y = 0

    # Плавное движение камеры (линейная интерполяция)
    target_x = player.rect.centerx - SCREEN_WIDTH // 2
    target_y = player.rect.centery - SCREEN_HEIGHT // 2
    camera_x += (target_x - camera_x) * camera_smoothness
    camera_y += (target_y - camera_y) * camera_smoothness

    # Ограничение камеры пределами уровня
    camera_x = max(0, min(camera_x, LEVEL_WIDTH - SCREEN_WIDTH))

    # Отрисовка фона завода
    bg_w, bg_h = factory_bg.get_width(), factory_bg.get_height()

    # Фон двигается только по горизонтали с камерой
    start_x = max(0, int(camera_x // bg_w) - 1)
    end_x = int((camera_x + SCREEN_WIDTH) // bg_w) + 2

    for i in range(start_x, end_x):
        screen_x = i * bg_w - camera_x
        screen_y = 0
        # Каждая вторая копия фона отзеркалена
        if i % 2 == 1:
            flipped_bg = pygame.transform.flip(factory_bg, True, False)
            screen.blit(flipped_bg, (screen_x, screen_y))
        else:
            screen.blit(factory_bg, (screen_x, screen_y))

    # Отрисовка чёрного фона внутри здания
    if building_floor and building_roof:
        interior_left = building_floor.rect.x
        interior_right = building_floor.rect.x + building_floor.rect.width
        interior_top = building_roof.rect.bottom
        interior_bottom = building_floor.rect.top

        interior_width = interior_right - interior_left
        interior_height = interior_bottom - interior_top

        interior_screen_x = interior_left - camera_x
        interior_screen_y = interior_top - camera_y
        pygame.draw.rect(screen, (20, 20, 25),
                        (interior_screen_x, interior_screen_y,
                         interior_width, interior_height))

    # Отрисовка платформ
    for platform in woodgroup:
        platform.draw(screen, camera_x, camera_y)

    # Отрисовка лавы
    for lava in lava_pools:
        lava.draw(screen, camera_x, camera_y)

    # Отрисовка игрока
    player.draw(screen, camera_x, camera_y)

    pygame.display.flip()
    clock.tick(FPS)

pygame.quit()