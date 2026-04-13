"""
Модуль ресурсов для Potato Runner
Все пути к файлам ресурсов
"""

import os

# Директория с ресурсами
ASSETS_DIR = os.path.dirname(os.path.abspath(__file__))

# === ЗВУКИ ===
SOUND_DEATH = os.path.join(ASSETS_DIR, "взрыв.ogg")
SOUND_DEATH_LEVEL3 = os.path.join(ASSETS_DIR, "взрыв(1).ogg")
SOUND_LEVEL_COMPLETE = os.path.join(ASSETS_DIR, "пикапКойн.ogg")
SOUND_CLICK = os.path.join(ASSETS_DIR, "blipSelect.ogg")
SOUND_AMBIENT_LEVEL2 = os.path.join(ASSETS_DIR, "whistlingwindstead54 (online-video-cutter.com).ogg")

# === МУЗЫКА ===
SOUND_MENU_MUSIC = os.path.join(ASSETS_DIR, "menu_music.ogg")

# === ТЕКСТУРЫ ===
# Игрок
TEXTURE_PLAYER = os.path.join(ASSETS_DIR, "potat.png")

# Фон меню
TEXTURE_MENU_BG = os.path.join(ASSETS_DIR, "potats.png")

# Фоны уровней
TEXTURE_BG_LEVEL1 = os.path.join(ASSETS_DIR, "psihushka_bg.png")
TEXTURE_BG_LEVEL2 = os.path.join(ASSETS_DIR, "sero.png")
TEXTURE_BG_LEVEL3 = os.path.join(ASSETS_DIR, "woda_bg.png")
TEXTURE_BG_LEVEL4 = os.path.join(ASSETS_DIR, "..", "пирамида.png")

# Текстуры платформ
TEXTURE_WOOD = os.path.join(ASSETS_DIR, "wood1.png")
TEXTURE_METAL = os.path.join(ASSETS_DIR, "metall.png")
TEXTURE_LAVA = os.path.join(ASSETS_DIR, "lava-magma-faktura-5.png")
TEXTURE_AQUAMARINE = os.path.join(ASSETS_DIR, "aquamarine.png")
TEXTURE_SAND = os.path.join(ASSETS_DIR, "..", "песокч.png")

# Текстуры UI
TEXTURE_PORTAL = os.path.join(ASSETS_DIR, "portal(1).png")
TEXTURE_BUTTON = os.path.join(ASSETS_DIR, "knopka-Photoroom.png")
TEXTURE_BUTTON_HOVER = os.path.join(ASSETS_DIR, "knopka_hovered.png")
TEXTURE_BUTTON_GREEN = os.path.join(ASSETS_DIR, "knopkagreen_hovered.png")
TEXTURE_BUTTON_GREY = os.path.join(ASSETS_DIR, "knopkagrey.png")
TEXTURE_BUTTON_GREY_2 = os.path.join(ASSETS_DIR, "knopkagrey(1)(1).png")

# Подсказка
TEXTURE_HINT = os.path.join(ASSETS_DIR, "Новый проект.png")

# === УРОВНИ ===
LEVEL_1_FILE = os.path.join(ASSETS_DIR, "level_1.json")
LEVEL_2_FILE = os.path.join(ASSETS_DIR, "edited_level.json")
LEVEL_3_FILE = os.path.join(ASSETS_DIR, "level_3.json")
LEVEL_4_FILE = os.path.join(ASSETS_DIR, "level_4.json")
LEVEL_5_FILE = os.path.join(ASSETS_DIR, "level_5.json")
