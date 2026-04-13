"""
Данные уровней для Potato Runner
Каждый уровень - список кортежей (x, y, width, height)
Последняя платформа - портал
"""

import math
from assets import LEVEL_1_FILE, LEVEL_2_FILE, LEVEL_3_FILE, LEVEL_4_FILE, LEVEL_5_FILE

# Характеристики игрока для расчёта доступности платформ
PLAYER_SPEED = 5
PLAYER_JUMP_POWER = -15
PLAYER_GRAVITY = 0.8
SAFE_JUMP_HEIGHT = abs(PLAYER_JUMP_POWER ** 2 / (2 * PLAYER_GRAVITY)) * 0.85
SAFE_JUMP_DISTANCE = PLAYER_SPEED * (2 * abs(PLAYER_JUMP_POWER) / PLAYER_GRAVITY) * 0.85


def generate_level_1():
    """Уровень 1: Warm-up - загружает из level_1.json"""
    import json

    try:
        with open(LEVEL_1_FILE, 'r') as f:
            data = json.load(f)

        platforms = []
        for p in data:
            platforms.append((p['x'], p['y'], p['w'], p['h'], p.get('type', 'floor')))

        return platforms
    except FileNotFoundError:
        print(f"Файл {LEVEL_1_FILE} не найден, используем стандартный уровень 1")
    except Exception as e:
        print(f"Ошибка загрузки уровня 1: {e}")

    # Стандартный уровень 1
    platforms = [(0, 400, 300, 60, 'floor')]

    level_data = []
    x = 350
    y = 380

    for i in range(25):
        width = 40 + (i % 2) * 20
        gap = 60 + (i % 4) * 20
        y_variation = (i % 5 - 2) * 30
        level_data.append((x, y + y_variation, width, 40, 'floor'))
        x += width + gap

    last_x, last_y, last_w, _, _ = level_data[-1]
    level_data.append((last_x + last_w + 100, last_y, 120, 120, 'portal'))

    return platforms + level_data


def generate_level_2():
    """Уровень 2: Завод - загружает из edited_level.json"""
    import json

    try:
        with open(LEVEL_2_FILE, 'r') as f:
            data = json.load(f)

        # Поддержка нового формата (с spawn_x/spawn_y) и старого (просто список)
        if isinstance(data, dict) and 'platforms' in data:
            level_data = data['platforms']
        else:
            level_data = data

        # Конвертируем данные в нужный формат
        platforms = []
        for p in level_data:
            platforms.append((p['x'], p['y'], p['w'], p['h'], p.get('type', 'floor')))

        return platforms
    except FileNotFoundError:
        print(f"Файл {LEVEL_2_FILE} не найден, используем стандартный уровень 2")
    except Exception as e:
        print(f"Ошибка загрузки уровня 2: {e}")
    
    # Если файл не найден или ошибка - возвращаем стандартный уровень
    platforms = []

    # === Секция 1: Паркур к зданию ===
    platforms.append((0, 400, 300, 60, 'floor'))

    x = 350
    prev_y = 400

    # Лесенка вверх (5 блоков)
    for i in range(5):
        platforms.append((x, int(prev_y - 25 - i * 25), 40, 35, 'floor'))
        prev_y = prev_y - 25 - i * 25
        x += 105

    # Зигзаг (6 блоков)
    for i in range(6):
        y_off = 50 if i % 2 == 0 else -40
        y_pos = max(180, min(420, prev_y + y_off))
        platforms.append((x, int(y_pos), 38, 35, 'floor'))
        prev_y = y_pos
        x += 108

    # Волна (8 блоков)
    for i in range(8):
        y_pos = prev_y + math.sin(i * 1.5) * 35
        platforms.append((x, int(y_pos), 35, 30, 'floor'))
        prev_y = y_pos
        x += 95

    # Точные прыжки (8 блоков)
    for i in range(8):
        y_pos = prev_y + math.cos(i * 1.2) * 40 - i * 3
        y_pos = max(180, min(420, y_pos))
        platforms.append((x, int(y_pos), 32 - i // 4, 30, 'floor'))
        prev_y = y_pos
        x += 102 + i * 3

    # Финальный рывок (6 блоков)
    for i in range(6):
        y_pos = min(400, prev_y + 10)
        platforms.append((x, int(y_pos), 35, 35, 'floor'))
        prev_y = y_pos
        x += 100

    # === Секция 2: ЗДАНИЕ ЗАВОДА (точное до пикселя) ===
    # Координаты основаны на скриншоте
    bsx = x + 100  # building_start_x - начало здания
    floor_y = 400   # Уровень пола комнат
    ceiling_y = 45  # Уровень потолка (Y=45)
    
    # Размеры комнат (по скриншоту)
    room1_w = 520   # Первая комната ширина
    pit_w = 140     # Пропасть ширина
    room2_w = 420   # Вторая комната ширина
    wall_t = 25     # Толщина стен
    
    # Глубина пропасти
    pit_floor = 850  # Пол пропасти (глубоко внизу)

    # ==================== ВХОДНОЙ КОРИДОР ====================
    corridor_y = 315  # Пол коридора (выше чем пол комнат)
    corridor_start = bsx - 180
    
    # Пол коридора
    platforms.append((corridor_start, corridor_y, 180, 20, 'floor'))
    # Потолок коридора
    platforms.append((corridor_start, ceiling_y, 180, 20, 'roof'))
    # Левая стена коридора (полная высота)
    platforms.append((corridor_start, ceiling_y, wall_t, corridor_y - ceiling_y + 20, 'wall'))
    # Правая стена коридора (переход к первой комнате)
    platforms.append((bsx - wall_t, ceiling_y, wall_t, floor_y - ceiling_y + 60, 'wall'))

    # ==================== ПЕРВАЯ КОМНАТА ====================
    # Пол с лавой
    platforms.append((bsx, floor_y, room1_w, 60, 'lava'))
    # Потолок
    platforms.append((bsx, ceiling_y, room1_w, wall_t, 'roof'))
    # Левая стена
    platforms.append((bsx, ceiling_y, wall_t, floor_y - ceiling_y + 60, 'wall'))
    # Правая стена (до пропасти)
    platforms.append((bsx + room1_w, ceiling_y, wall_t, pit_floor - ceiling_y + 60, 'wall'))

    # Паркур в первой комнате - ДВЕ линии зигзага
    # НИЖНЯЯ линия (идёт вниз слева направо) - 8 платформ
    for i in range(8):
        px = bsx + 55 + i * 58
        py = floor_y - 95 - (i % 4) * 42
        platforms.append((px, int(py), 32, 28, 'floor'))
    
    # ВЕРХНЯЯ линия (идёт вверх, затем вниз) - 7 платформ
    for i in range(7):
        px = bsx + 85 + i * 62
        py = floor_y - 200 + (i % 3) * 35
        platforms.append((px, int(py), 32, 28, 'floor'))
    
    # Горизонтальные платформы у потолка (3 шт как на скриншоте)
    platforms.append((bsx + 170, ceiling_y + 35, 55, 18, 'floor'))
    platforms.append((bsx + 245, ceiling_y + 35, 55, 18, 'floor'))
    platforms.append((bsx + 320, ceiling_y + 35, 55, 18, 'floor'))

    # ==================== ПРОПАСТЬ ====================
    pit_x = bsx + room1_w
    
    # Лава на дне пропасти
    platforms.append((pit_x, pit_floor, pit_w, 60, 'lava'))
    
    # Левая стена пропасти (уже создана выше)
    # Правая стена пропасти
    platforms.append((pit_x + pit_w, ceiling_y, wall_t, pit_floor - ceiling_y + 60, 'wall'))
    
    # 4 платформы через пропасть (лесенка ВНИЗ слева направо)
    platforms.append((pit_x + 20, floor_y - 130, 42, 18, 'floor'))
    platforms.append((pit_x + 52, floor_y - 185, 42, 18, 'floor'))
    platforms.append((pit_x + 84, floor_y - 240, 42, 18, 'floor'))
    platforms.append((pit_x + 116, floor_y - 295, 42, 18, 'floor'))

    # ==================== ВТОРАЯ КОМНАТА ====================
    room2_x = pit_x + pit_w
    
    # Пол с лавой
    platforms.append((room2_x, floor_y, room2_w, 60, 'lava'))
    # Потолок
    platforms.append((room2_x, ceiling_y, room2_w, wall_t, 'roof'))
    # Левая стена (от пропасти)
    platforms.append((room2_x, ceiling_y, wall_t, floor_y - ceiling_y + 60, 'wall'))
    # Правая стена с выходом
    platforms.append((room2_x + room2_w, ceiling_y, wall_t, floor_y - ceiling_y + 60, 'wall'))
    
    # Продолжение потолка справа
    platforms.append((room2_x + room2_w, ceiling_y, 80, wall_t, 'roof'))

    # Паркур во второй комнате - ОВАЛ/КРУГ (как на скриншоте)
    # 12 платформ образующих эллипс
    oval_cx = room2_x + 210  # Центр X
    oval_cy = floor_y - 180  # Центр Y
    oval_rx = 140  # Радиус X
    oval_ry = 100  # Радиус Y
    
    for i in range(12):
        angle = i * 30  # 30 градусов шаг
        rad = math.radians(angle)
        px = oval_cx + math.cos(rad) * oval_rx
        py = oval_cy + math.sin(rad) * oval_ry
        platforms.append((int(px), int(py), 30, 26, 'floor'))
    
    # Дополнительные платформы вверху овала
    platforms.append((room2_x + 140, ceiling_y + 40, 45, 18, 'floor'))
    platforms.append((room2_x + 200, ceiling_y + 40, 45, 18, 'floor'))
    platforms.append((room2_x + 260, ceiling_y + 40, 45, 18, 'floor'))

    # Выходная платформа
    platforms.append((room2_x + room2_w + 60, floor_y - 75, 90, 22, 'floor'))

    # ==================== СЕКЦИЯ 3: ВЫХОД И ФИНИШ ====================
    exit_x = room2_x + room2_w + 170
    exit_y = floor_y - 95

    # Лесенка вниз (6 блоков)
    for i in range(6):
        w = 35 - i // 2
        g = 75 + i * 5
        y = exit_y + i * 25
        platforms.append((exit_x, int(y), w, 30, 'floor'))
        exit_x += w + g

    # Зигзаг вверх (8 блоков)
    for i in range(8):
        w = 36
        g = 70 + (i % 3) * 8
        y = exit_y - 55 if i % 2 == 0 else exit_y + 30
        exit_y = y
        platforms.append((exit_x, int(y), w, 30, 'floor'))
        exit_x += w + g

    # Длинные прыжки (8 блоков)
    for i in range(8):
        w = 32
        g = 80 + (i % 4) * 6
        y = exit_y + math.cos(i * 1.3) * 40
        platforms.append((exit_x, int(y), w, 30, 'floor'))
        exit_y = y
        exit_x += w + g

    # Финальный спринт (8 блоков)
    for i in range(8):
        w = 35
        g = 85 + i * 3
        y = exit_y + 8 - (i % 3) * 10
        y = max(200, min(450, y))
        platforms.append((exit_x, int(y), w, 30, 'floor'))
        exit_y = y
        exit_x += w + g

    # Портал
    lx, ly, lw, _, _ = platforms[-1]
    platforms.append((lx + lw + 100, ly, 120, 120, 'portal'))

    return platforms


def generate_level_3():
    """Уровень 3: Saw - загружает из level_3.json"""
    import json

    try:
        with open(LEVEL_3_FILE, 'r') as f:
            data = json.load(f)

        # Поддержка нового формата (с spawn_x/spawn_y) и старого (просто список)
        if isinstance(data, dict) and 'platforms' in data:
            level_data = data['platforms']
        else:
            level_data = data

        platforms = []
        for p in level_data:
            platforms.append((p['x'], p['y'], p['w'], p['h'], p.get('type', 'floor')))

        return platforms
    except FileNotFoundError:
        print(f"Файл {LEVEL_3_FILE} не найден, используем стандартный уровень 3")
    except Exception as e:
        print(f"Ошибка загрузки уровня 3: {e}")

    # Стандартный уровень 3
    platforms = [(0, 400, 300, 60, 'floor')]

    level_data = []
    x = 350
    y = 400
    direction = -1

    for i in range(20):
        width = 70 + (i % 4) * 15
        gap = 70 + (i % 3) * 30
        level_data.append((x, y, width, 40, 'floor'))
        x += width + gap
        y += direction * 25
        y = max(120, min(420, y))

        if y <= 120 or y >= 420:
            direction *= -1

    last_x, last_y, last_w, _, _ = level_data[-1]
    level_data.append((last_x + last_w + 100, last_y, 120, 120, 'portal'))

    return platforms + level_data


def generate_level_4():
    """Уровень 4: Tutorial - загружает из level_4.json"""
    import json

    try:
        with open(LEVEL_4_FILE, 'r') as f:
            data = json.load(f)

        platforms = []
        # Поддержка нового формата (с spawn_x/spawn_y) и старого (просто список)
        if isinstance(data, dict) and 'platforms' in data:
            level_data = data['platforms']
        else:
            level_data = data

        for p in level_data:
            platforms.append((p['x'], p['y'], p['w'], p['h'], p.get('type', 'floor')))

        return platforms
    except FileNotFoundError:
        print(f"Файл {LEVEL_4_FILE} не найден, используем стандартный уровень 4")
    except Exception as e:
        print(f"Ошибка загрузки уровня 4: {e}")

    # Стандартный уровень 4
    platforms = [(0, 400, 300, 60, 'floor')]

    level_data = [
        (350, 400, 150, 40, 'floor'),
        (550, 400, 150, 40, 'floor'),
        (750, 380, 150, 40, 'floor'),
        (950, 360, 150, 40, 'floor'),
        (1150, 340, 150, 40, 'floor'),
        (1350, 320, 150, 40, 'floor'),
        (1550, 300, 150, 40, 'floor'),
        (1750, 280, 150, 40, 'floor'),
        (1950, 260, 150, 40, 'floor'),
    ]

    last_x, last_y, last_w, _, _ = level_data[-1]
    level_data.append((last_x + last_w + 100, last_y, 120, 120, 'portal'))

    return platforms + level_data


def generate_level_5():
    """Уровень 5: Chaos - загружает из level_5.json"""
    import json

    try:
        with open(LEVEL_5_FILE, 'r') as f:
            data = json.load(f)

        # Поддержка нового формата (с spawn_x/spawn_y) и старого (просто список)
        if isinstance(data, dict) and 'platforms' in data:
            level_data = data['platforms']
        else:
            level_data = data

        platforms = []
        for p in level_data:
            platforms.append((p['x'], p['y'], p['w'], p['h'], p.get('type', 'floor')))

        return platforms
    except FileNotFoundError:
        print(f"Файл {LEVEL_5_FILE} не найден, используем стандартный уровень 5")
    except Exception as e:
        print(f"Ошибка загрузки уровня 5: {e}")

    # Стандартный уровень 5
    platforms = [(0, 400, 300, 60, 'floor')]

    x = 350
    prev_y = 400
    prev_x = 0
    prev_width = 300

    for i in range(30):
        chaos = math.sin(x * 0.01) * math.cos(x * 0.03) + math.sin(x * 0.007 + 1) * 2
        seed = abs(math.sin(x * 0.1) * 100)

        width = int(50 + (seed % 70))
        y = prev_y + int(chaos * 40 + (seed % 80) - 40)
        y = max(100, min(450, y))
        gap = int(60 + (seed % 80))

        if gap > SAFE_JUMP_DISTANCE * 0.8:
            gap = int(SAFE_JUMP_DISTANCE * 0.7)
        if abs(y - prev_y) > SAFE_JUMP_HEIGHT * 0.8:
            y = prev_y + int(SAFE_JUMP_HEIGHT * 0.5 * (1 if y > prev_y else -1))

        platforms.append((x, y, width, 40, 'floor'))
        prev_x = x
        prev_y = y
        prev_width = width
        x += width + gap

    last_x, last_y, last_w, _, _ = platforms[-1]
    platforms.append((last_x + last_w + 100, last_y, 120, 120, 'portal'))

    return platforms


# Словарь уровней
LEVELS = {
    1: {"name": "Warm-up", "data": generate_level_1, "color": (200, 100, 100)},
    2: {"name": "Factory", "data": generate_level_2, "color": (150, 150, 150)},
    3: {"name": "Aqua", "data": generate_level_3, "color": (200, 150, 50)},
    4: {"name": "INDEV", "data": generate_level_4, "color": (100, 200, 100)},
    5: {"name": "INDEV", "data": generate_level_5, "color": (150, 50, 200)},
}

# Информация об игре
MAX_LEVEL = len(LEVELS)
LEVEL_WIDTH = 15000
