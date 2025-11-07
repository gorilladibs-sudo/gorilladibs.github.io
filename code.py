"""
Minimalist Procedural Roguelike (Rectangles + Text Only)
- No sprites, no sounds
- Player and enemies are rectangles
- Health bars, score, waves, pause menu, help screen, high score persistence
- Multiple weapons and enemy types
- Difficulty selection (Easy, Normal, Hard, Insane)
- Display mode selection (Windowed, Borderless, Fullscreen)

Controls:
- Arrow keys or WASD: Move
- Space: Attack
- P: Pause menu
- H: Help screen (in-game)
- Enter: Confirm/Start/Restart
- Esc: Quit
"""

import pygame
import random
import sys
import math
import os

# --- Setup ---
pygame.init()

# Default to windowed; will be replaced by menu choice
WIDTH, HEIGHT = 800, 600
DISPLAY_MODE = "Windowed"  # or "Borderless", "Fullscreen"
FLAGS = 0
win = pygame.display.set_mode((WIDTH, HEIGHT), FLAGS)
pygame.display.set_caption("Procedural Roguelike (Rectangles Only)")

FONT = pygame.font.Font(None, 24)
BIGFONT = pygame.font.Font(None, 48)
SMALLFONT = pygame.font.Font(None, 20)

# --- Colors ---
WHITE = (255, 255, 255)
RED = (200, 0, 0)
GREEN = (0, 200, 0)
BLACK = (0, 0, 0)
YELLOW = (255, 255, 0)
GRAY = (100, 100, 100)
DARKGRAY = (60, 60, 60)
BLUE = (0, 120, 255)
PURPLE = (140, 0, 140)
ORANGE = (255, 140, 0)

# --- High score storage ---
HIGHSCORE_FILE = "highscore.txt"

def load_high_score():
    if not os.path.exists(HIGHSCORE_FILE):
        return 0
    try:
        with open(HIGHSCORE_FILE, "r") as f:
            return int(f.read().strip() or "0")
    except Exception:
        return 0

def save_high_score(score):
    try:
        with open(HIGHSCORE_FILE, "w") as f:
            f.write(str(score))
    except Exception:
        pass

# --- Weapons ---
BASE_WEAPONS = {
    "sword":     {"range": 60,  "damage": 10, "cooldown": 18, "knockback": 6},
    "axe":       {"range": 45,  "damage": 16, "cooldown": 22, "knockback": 8},
    "spear":     {"range": 80,  "damage": 9,  "cooldown": 16, "knockback": 4},
    "dagger":    {"range": 35,  "damage": 7,  "cooldown": 10, "knockback": 2},
    "hammer":    {"range": 40,  "damage": 20, "cooldown": 26, "knockback": 10},
    "bow":       {"range": 110, "damage": 7,  "cooldown": 20, "knockback": 0},
    "staff":     {"range": 70,  "damage": 11, "cooldown": 18, "knockback": 5},
    "whip":      {"range": 90,  "damage": 8,  "cooldown": 14, "knockback": 7},
    "crossbow":  {"range": 120, "damage": 10, "cooldown": 24, "knockback": 0}
}

def generate_weapon(name):
    base = BASE_WEAPONS[name]
    return {
        "name": name,
        "range": int(base["range"] * random.uniform(0.9, 1.2)),
        "damage": int(base["damage"] * random.uniform(1.0, 1.5)),
        "cooldown": int(base["cooldown"] * random.uniform(0.8, 1.25)),
        "knockback": int(base["knockback"] * random.uniform(0.8, 1.3))
    }

# --- Difficulties ---
DIFFICULTIES = {
    "Easy": {
        "enemy_count_min": 2,
        "enemy_count_max": 4,
        "enemy_speed_mult": 0.9,
        "enemy_damage_mult": 0.8,
        "ranged_rate_mult": 1.2,   # slower shooting
        "player_heal_min": 20,
        "player_heal_max": 35
    },
    "Normal": {
        "enemy_count_min": 3,
        "enemy_count_max": 6,
        "enemy_speed_mult": 1.0,
        "enemy_damage_mult": 1.0,
        "ranged_rate_mult": 1.0,
        "player_heal_min": 10,
        "player_heal_max": 30
    },
    "Hard": {
        "enemy_count_min": 5,
        "enemy_count_max": 8,
        "enemy_speed_mult": 1.15,
        "enemy_damage_mult": 1.2,
        "ranged_rate_mult": 0.9,   # faster shooting
        "player_heal_min": 8,
        "player_heal_max": 20
    },
    "Insane": {
        "enemy_count_min": 7,
        "enemy_count_max": 11,
        "enemy_speed_mult": 1.3,
        "enemy_damage_mult": 1.5,
        "ranged_rate_mult": 0.8,   # much faster shooting
        "player_heal_min": 5,
        "player_heal_max": 15
    }
}

# --- Utility drawing helpers ---
def draw_text(text, x, y, color=WHITE, font=FONT):
    surf = font.render(text, True, color)
    win.blit(surf, (x, y))

def draw_centered_text(text, y, color=WHITE, font=FONT):
    surf = font.render(text, True, color)
    rect = surf.get_rect(center=(WIDTH // 2, y))
    win.blit(surf, rect.topleft)

def draw_health_bar(x, y, hp, max_hp, width, color_fg=GREEN, color_bg=RED, height=6):
    ratio = max(0, min(hp / max_hp, 1.0))
    pygame.draw.rect(win, color_bg, (x, y, width, height))
    pygame.draw.rect(win, color_fg, (x, y, int(width * ratio), height))

def clamp_rect_to_window(rect):
    rect.x = max(0, min(rect.x, WIDTH - rect.width))
    rect.y = max(0, min(rect.y, HEIGHT - rect.height))

def non_overlapping_spawn(existing_rects, w=40, h=40, max_tries=200):
    for _ in range(max_tries):
        r = pygame.Rect(random.randint(0, WIDTH - w), random.randint(0, HEIGHT - h), w, h)
        if all(not r.colliderect(o) for o in existing_rects):
            return r
    return pygame.Rect(random.randint(0, WIDTH - w), random.randint(0, HEIGHT - h), w, h)

# --- Weapon effect geometry ---
def draw_weapon_effect(player):
    weapon = player.weapon
    dir_ = player.direction
    x, y, w, h = player.rect.x, player.rect.y, player.rect.width, player.rect.height
    range_ = weapon["range"]

    if weapon["name"] in ("sword", "staff"):
        if dir_ == "up":
            r = pygame.Rect(x - 12, y - range_, w + 24, range_)
        elif dir_ == "down":
            r = pygame.Rect(x - 12, y + h, w + 24, range_)
        elif dir_ == "left":
            r = pygame.Rect(x - range_, y - 12, range_, h + 24)
        else:
            r = pygame.Rect(x + w, y - 12, range_, h + 24)

    elif weapon["name"] == "axe":
        pad = 20
        if dir_ == "up":
            r = pygame.Rect(x - pad, y - range_, w + pad * 2, range_)
        elif dir_ == "down":
            r = pygame.Rect(x - pad, y + h, w + pad * 2, range_)
        elif dir_ == "left":
            r = pygame.Rect(x - range_, y - pad, range_, h + pad * 2)
        else:
            r = pygame.Rect(x + w, y - pad, range_, h + pad * 2)

    elif weapon["name"] in ("spear", "crossbow"):
        core_w = w // 2
        core_h = h // 2
        if dir_ == "up":
            r = pygame.Rect(x + w // 4, y - range_, core_w, range_)
        elif dir_ == "down":
            r = pygame.Rect(x + w // 4, y + h, core_w, range_)
        elif dir_ == "left":
            r = pygame.Rect(x - range_, y + h // 4, range_, core_h)
        else:
            r = pygame.Rect(x + w, y + h // 4, range_, core_h)

    elif weapon["name"] == "dagger":
        if dir_ == "up":
            r = pygame.Rect(x, y - range_, w, range_)
        elif dir_ == "down":
            r = pygame.Rect(x, y + h, w, range_)
        elif dir_ == "left":
            r = pygame.Rect(x - range_, y, range_, h)
        else:
            r = pygame.Rect(x + w, y, range_, h)

    elif weapon["name"] == "hammer":
        r = pygame.Rect(x - 12, y - 12, w + 24, h + 24)

    elif weapon["name"] in ("bow", "whip"):
        thin = 10
        if dir_ == "up":
            r = pygame.Rect(x + w // 2 - thin // 2, y - range_, thin, range_)
        elif dir_ == "down":
            r = pygame.Rect(x + w // 2 - thin // 2, y + h, thin, range_)
        elif dir_ == "left":
            r = pygame.Rect(x - range_, y + h // 2 - thin // 2, range_, thin)
        else:
            r = pygame.Rect(x + w, y + h // 2 - thin // 2, range_, thin)
    else:
        r = pygame.Rect(x + w, y, range_, h)

    pygame.draw.rect(win, YELLOW, r, 2)
    return r

# --- Entities ---
class Player:
    def __init__(self, weapon):
        self.rect = pygame.Rect(WIDTH//2 - 20, HEIGHT//2 - 20, 40, 40)
        self.hp = 100
        self.max_hp = 100
        self.level = 1
        self.direction = "right"
        self.weapon = weapon
        self.speed = 5

    def upgrade(self, heal_min=10, heal_max=30):
        self.hp = min(self.max_hp, self.hp + random.randint(heal_min, heal_max))
        self.weapon["damage"] += random.randint(1, 3)

    def draw(self):
        pygame.draw.rect(win, GREEN, self.rect)
        draw_health_bar(self.rect.x, self.rect.y - 10, self.hp, self.max_hp, 40)

class EnemyBase:
    color = RED
    def __init__(self, level, existing_rects=None, size=(40, 40)):
        existing_rects = existing_rects or []
        self.rect = non_overlapping_spawn(existing_rects, size[0], size[1])
        self.hp = random.randint(20, 40) + level * 10
        self.max_hp = self.hp
        self.attack = random.randint(5, 10) + level * 2
        self.speed = random.uniform(1.5, 3.5)
        self.cooldown = 0

    def move_toward(self, target_rect):
        dx = target_rect.x - self.rect.x
        dy = target_rect.y - self.rect.y
        dist = math.hypot(dx, dy)
        if dist != 0:
            dx, dy = dx / dist, dy / dist
            self.rect.x += int(dx * self.speed)
            self.rect.y += int(dy * self.speed)
        clamp_rect_to_window(self.rect)

    def try_attack(self, player):
        if self.cooldown == 0 and self.rect.colliderect(player.rect):
            player.hp -= self.attack
            self.cooldown = 30
        elif self.cooldown > 0:
            self.cooldown -= 1

    def draw(self):
        pygame.draw.rect(win, self.color, self.rect)
        draw_health_bar(self.rect.x, self.rect.y - 8, self.hp, self.max_hp, 40)

class FastEnemy(EnemyBase):
    color = BLUE
    def __init__(self, level, existing_rects=None):
        super().__init__(level, existing_rects, size=(30, 30))
        self.speed *= 1.4
        self.attack = int(self.attack * 0.8)
        self.hp = int(self.hp * 0.8)
        self.max_hp = self.hp

class TankEnemy(EnemyBase):
    color = PURPLE
    def __init__(self, level, existing_rects=None):
        super().__init__(level, existing_rects, size=(50, 50))
        self.speed *= 0.7
        self.attack = int(self.attack * 1.2)
        self.hp = int(self.hp * 1.6)
        self.max_hp = self.hp

class RangedEnemy(EnemyBase):
    color = ORANGE
    def __init__(self, level, existing_rects=None):
        super().__init__(level, existing_rects, size=(36, 36))
        self.speed *= 1.0
        self.attack = int(self.attack * 0.9)
        self.hp = int(self.hp * 1.0)
        self.max_hp = self.hp
        self.shoot_cooldown = random.randint(45, 80)

    def move_toward(self, target_rect):
        dx = target_rect.x - self.rect.x
        dy = target_rect.y - self.rect.y
        dist = math.hypot(dx, dy)
        if dist > 160:
            super().move_toward(target_rect)
        elif dist < 120 and dist != 0:
            dx, dy = dx / dist, dy / dist
            self.rect.x -= int(dx * self.speed)
            self.rect.y -= int(dy * self.speed)
        clamp_rect_to_window(self.rect)

    def update_ranged(self, player, bullets):
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
        else:
            bx = self.rect.centerx
            by = self.rect.centery
            dx = player.rect.centerx - bx
            dy = player.rect.centery - by
            dist = math.hypot(dx, dy) or 0.0001
            velx = dx / dist * 6
            vely = dy / dist * 6
            bullets.append({"rect": pygame.Rect(bx, by, 6, 6), "vel": (velx, vely), "dmg": 6})
            self.shoot_cooldown = random.randint(50, 90)

# --- Pause and Help ---
def pause_menu():
    paused = True
    clock = pygame.time.Clock()
    while paused:
        win.fill(DARKGRAY)
        draw_centered_text("PAUSED", HEIGHT//2 - 40, YELLOW, BIGFONT)
        draw_centered_text("Press P to resume, ESC to quit to desktop", HEIGHT//2 + 10, WHITE, FONT)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    paused = False
                elif event.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()
        pygame.display.update()
        clock.tick(30)

def help_screen():
    clock = pygame.time.Clock()
    viewing = True
    while viewing:
        win.fill(BLACK)
        draw_centered_text("HELP", 80, YELLOW, BIGFONT)
        lines = [
            "Move: Arrow keys or WASD",
            "Attack: Space",
            "Pause: P",
            "Show Help: H",
            "Clear waves to level up. Different weapons have different ranges and damage.",
            "Enemies: Fast (blue), Tank (purple), Ranged (orange), Regular (red).",
            "Ranged enemies shoot orange bullets. Don't touch them!",
            "On wave clear, you heal and your weapon gets stronger.",
            "Pick difficulty in the main menu to change enemy count and strength.",
            "Choose display mode in the main menu: Windowed, Borderless, or Fullscreen."
        ]
        for i, t in enumerate(lines):
            draw_centered_text(t, 140 + i * 28, WHITE, FONT)
        draw_centered_text("Press H to return", HEIGHT - 60, GRAY, SMALLFONT)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN and event.key == pygame.K_h:
                viewing = False

        pygame.display.update()
        clock.tick(30)

# --- Main menu without animations; includes display mode selection ---
def main_menu():
    global WIDTH, HEIGHT, win, FLAGS, DISPLAY_MODE

    weapons = list(BASE_WEAPONS.keys())
    difficulties = list(DIFFICULTIES.keys())
    display_modes = ["Windowed", "Borderless", "Fullscreen"]

    selected_weapon_idx = 0
    selected_diff_idx = 1  # default Normal
    selected_display_idx = 0  # default Windowed

    clock = pygame.time.Clock()
    high_score = load_high_score()

    # Layout constants
    header_h = 70
    panel_padding = 16
    col_gap = 24

    # Panels
    panel_weapon = pygame.Rect(40, header_h + 30, WIDTH//2 - 60, 250)
    panel_diff = pygame.Rect(WIDTH//2 + 20, header_h + 30, WIDTH//2 - 60, 250)
    panel_display = pygame.Rect(40, header_h + 300, WIDTH - 80, 120)
    panel_preview = pygame.Rect(40, header_h + 430, WIDTH - 80, 120)
    footer_y = HEIGHT - 50

    def draw_header():
        pygame.draw.rect(win, DARKGRAY, (0, 0, WIDTH, header_h))
        draw_centered_text("Procedural Roguelike", header_h//2 + 6, YELLOW, BIGFONT)
        draw_text(f"High Score: {high_score}", 10, 10, WHITE, FONT)

    def draw_panel_outline(rect, title):
        pygame.draw.rect(win, GRAY, rect, 2)
        draw_text(title, rect.x + 10, rect.y - 24, WHITE, FONT)

    def draw_weapon_list():
        draw_panel_outline(panel_weapon, "Weapons")
        # Column layout for weapons
        col_w = (panel_weapon.width - col_gap) // 2
        col1_x = panel_weapon.x + panel_padding
        col2_x = panel_weapon.x + panel_padding + col_w + col_gap
        start_y = panel_weapon.y + panel_padding

        for i, wname in enumerate(weapons):
            is_sel = (i == selected_weapon_idx)
            color = GREEN if is_sel else WHITE
            col_x = col1_x if i % 2 == 0 else col2_x
            row_y = start_y + (i // 2) * 28
            draw_text(wname.capitalize(), col_x, row_y, color, FONT)
            if is_sel:
                text_w = FONT.size(wname.capitalize())[0]
                pygame.draw.line(win, YELLOW, (col_x, row_y + 18), (col_x + text_w, row_y + 18), 2)

    def draw_difficulty_list():
        draw_panel_outline(panel_diff, "Difficulty")
        start_y = panel_diff.y + panel_padding
        for j, dname in enumerate(difficulties):
            is_sel = (j == selected_diff_idx)
            color = ORANGE if is_sel else WHITE
            row_y = start_y + j * 30
            draw_text(dname, panel_diff.x + panel_padding, row_y, color, FONT)

            conf = DIFFICULTIES[dname]
            count = (conf["enemy_count_min"] + conf["enemy_count_max"]) // 2
            bar_len = min(120, 12 * count)
            pygame.draw.rect(win, DARKGRAY, (panel_diff.x + panel_padding, row_y + 18, 120, 6))
            pygame.draw.rect(win, ORANGE if is_sel else GRAY, (panel_diff.x + panel_padding, row_y + 18, bar_len, 6))

            if is_sel:
                pygame.draw.rect(win, ORANGE, (panel_diff.x + 6, row_y - 6, panel_diff.width - 12, 34), 1)

    def draw_display_mode():
        draw_panel_outline(panel_display, "Display mode")
        x = panel_display.x + panel_padding
        y = panel_display.y + panel_padding
        for k, mode in enumerate(display_modes):
            is_sel = (k == selected_display_idx)
            color = YELLOW if is_sel else WHITE
            draw_text(mode, x + k * 180, y, color, FONT)
            if is_sel:
                tw = FONT.size(mode)[0]
                pygame.draw.line(win, YELLOW, (x + k * 180, y + 18), (x + k * 180 + tw, y + 18), 2)

        draw_text("Windowed: 800x600 | Borderless: desktop-sized no border | Fullscreen: exclusive full screen", x, y + 40, GRAY, SMALLFONT)
        draw_text("Use A/D or Left/Right to change; applies on Start", x, y + 62, GRAY, SMALLFONT)

    def draw_preview():
        draw_panel_outline(panel_preview, "Preview")
        preview = generate_weapon(weapons[selected_weapon_idx])
        conf = DIFFICULTIES[difficulties[selected_diff_idx]]
        x = panel_preview.x + panel_padding
        y = panel_preview.y + panel_padding

        draw_text("Weapon:", x, y, WHITE, FONT)
        draw_text(preview["name"].capitalize(), x + 120, y, GREEN, FONT)
        draw_text("Range:", x, y + 26, WHITE, FONT)
        draw_text(str(preview["range"]), x + 120, y + 26, GREEN, FONT)
        draw_text("Damage:", x, y + 52, WHITE, FONT)
        draw_text(str(preview["damage"]), x + 120, y + 52, GREEN, FONT)
        draw_text("Cooldown:", x, y + 78, WHITE, FONT)
        draw_text(str(preview["cooldown"]), x + 120, y + 78, GREEN, FONT)

        draw_text("Difficulty:", x + 320, y, WHITE, FONT)
        draw_text(difficulties[selected_diff_idx], x + 420, y, ORANGE, FONT)
        draw_text(f"Enemy count: {conf['enemy_count_min']}–{conf['enemy_count_max']}", x + 320, y + 26, ORANGE, FONT)
        draw_text(f"Enemy speed x{conf['enemy_speed_mult']}", x + 320, y + 52, ORANGE, FONT)
        draw_text(f"Enemy damage x{conf['enemy_damage_mult']}", x + 320, y + 78, ORANGE, FONT)

    def draw_footer():
        pygame.draw.rect(win, DARKGRAY, (0, footer_y - 10, WIDTH, 60))
        draw_centered_text(
            "W/S or Up/Down: Weapon • A/D or Left/Right: Difficulty • Q/E or Left/Right on Display Mode • ENTER: Start • H: Help • ESC: Quit",
            footer_y + 10, WHITE, SMALLFONT
        )

    while True:
        win.fill(BLACK)
        draw_header()
        draw_weapon_list()
        draw_difficulty_list()
        draw_display_mode()
        draw_preview()
        draw_footer()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                # Weapon navigation
                if event.key in (pygame.K_DOWN, pygame.K_s):
                    selected_weapon_idx = (selected_weapon_idx + 1) % len(weapons)
                elif event.key in (pygame.K_UP, pygame.K_w):
                    selected_weapon_idx = (selected_weapon_idx - 1) % len(weapons)
                # Difficulty navigation
                elif event.key in (pygame.K_RIGHT, pygame.K_d):
                    selected_diff_idx = (selected_diff_idx + 1) % len(difficulties)
                elif event.key in (pygame.K_LEFT, pygame.K_a):
                    selected_diff_idx = (selected_diff_idx - 1) % len(difficulties)
                # Display mode navigation (reuse Left/Right, or Q/E if you prefer separate)
                elif event.key == pygame.K_q:
                    selected_display_idx = (selected_display_idx - 1) % len(display_modes)
                elif event.key == pygame.K_e:
                    selected_display_idx = (selected_display_idx + 1) % len(display_modes)
                elif event.key == pygame.K_h:
                    help_screen()
                elif event.key == pygame.K_RETURN:
                    # Apply display mode
                    DISPLAY_MODE = display_modes[selected_display_idx]
                    if DISPLAY_MODE == "Windowed":
                        FLAGS = 0
                        WIDTH, HEIGHT = 800, 600
                        win = pygame.display.set_mode((WIDTH, HEIGHT), FLAGS)
                        pygame.display.set_caption("Procedural Roguelike (Rectangles Only)")
                    elif DISPLAY_MODE == "Borderless":
                        info = pygame.display.Info()
                        WIDTH, HEIGHT = info.current_w, info.current_h
                        FLAGS = pygame.NOFRAME
                        win = pygame.display.set_mode((WIDTH, HEIGHT), FLAGS)
                        pygame.display.set_caption("Procedural Roguelike (Rectangles Only) — Borderless")
                    elif DISPLAY_MODE == "Fullscreen":
                        info = pygame.display.Info()
                        WIDTH, HEIGHT = info.current_w, info.current_h
                        FLAGS = pygame.FULLSCREEN
                        win = pygame.display.set_mode((WIDTH, HEIGHT), FLAGS)
                        pygame.display.set_caption("Procedural Roguelike (Rectangles Only) — Fullscreen")

                    weapon = generate_weapon(weapons[selected_weapon_idx])
                    difficulty_name = difficulties[selected_diff_idx]
                    return weapon, difficulty_name
                elif event.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()

        pygame.display.update()
        clock.tick(60)

# --- Game Loop ---
def game_loop(weapon, difficulty_name):
    clock = pygame.time.Clock()
    player = Player(weapon)

    diff = DIFFICULTIES[difficulty_name]

    def spawn_wave(level):
        count = random.randint(diff["enemy_count_min"], diff["enemy_count_max"])
        enemies = []
        existing_rects = [player.rect] + [e.rect for e in enemies]
        for _ in range(count):
            etype = random.choice([EnemyBase, FastEnemy, TankEnemy, RangedEnemy])
            e = etype(level, existing_rects)
            e.speed *= diff["enemy_speed_mult"]
            e.attack = int(e.attack * diff["enemy_damage_mult"])
            if isinstance(e, RangedEnemy):
                e.shoot_cooldown = int(e.shoot_cooldown * diff["ranged_rate_mult"])
            enemies.append(e)
            existing_rects.append(e.rect)
        return enemies

    enemies = spawn_wave(player.level)
    bullets = []

    swing = False
    swing_timer = 0
    cooldown = 0
    game_over = False
    score = 0

    while True:
        win.fill(BLACK)

        # HUD
        draw_text(f"HP: {player.hp}", 10, 10)
        draw_text(f"Weapon: {weapon['name'].capitalize()} (DMG {player.weapon['damage']})", 10, 34)
        draw_text(f"LVL: {player.level}", 10, 58)
        draw_text(f"Score: {score}", 10, 82)
        draw_text(f"Difficulty: {difficulty_name}", 10, 106)
        draw_text(f"Display: {DISPLAY_MODE}", 10, 130)

        # Player draw
        player.draw()

        # Input
        keys = pygame.key.get_pressed()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    pause_menu()
                elif event.key == pygame.K_h:
                    help_screen()

        if not game_over:
            dx = (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])
            dy = (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])
            player.rect.x += player.speed * dx
            player.rect.y += player.speed * dy
            if dx < 0: player.direction = "left"
            elif dx > 0: player.direction = "right"
            elif dy < 0: player.direction = "up"
            elif dy > 0: player.direction = "down"
            clamp_rect_to_window(player.rect)

            # Attack
            if keys[pygame.K_SPACE] and cooldown == 0:
                swing = True
                swing_timer = 5
                cooldown = player.weapon["cooldown"]

        # Cooldown tick
        if cooldown > 0:
            cooldown -= 1

        # Enemies update/draw
        for e in enemies:
            e.draw()
            if not game_over:
                e.move_toward(player.rect)
                if isinstance(e, RangedEnemy):
                    e.update_ranged(player, bullets)
                e.try_attack(player)

        # Bullets update/draw
        for b in bullets:
            b["rect"].x += b["vel"][0]
            b["rect"].y += b["vel"][1]
        bullets = [b for b in bullets if 0 <= b["rect"].x <= WIDTH and 0 <= b["rect"].y <= HEIGHT]
        for b in bullets:
            pygame.draw.rect(win, ORANGE, b["rect"])

        if not game_over:
            for b in bullets[:]:
                if b["rect"].colliderect(player.rect):
                    player.hp -= b["dmg"]
                    bullets.remove(b)

        # Weapon effect & damage
        if swing and swing_timer > 0:
            effect_rect = draw_weapon_effect(player)
            for e in enemies:
                if effect_rect.colliderect(e.rect):
                    e.hp -= player.weapon["damage"]
                    kb = player.weapon.get("knockback", 0)
                    if player.direction == "left":
                        e.rect.x -= kb
                    elif player.direction == "right":
                        e.rect.x += kb
                    elif player.direction == "up":
                        e.rect.y -= kb
                    else:
                        e.rect.y += kb
            swing_timer -= 1
        else:
            swing = False

        # Cleanup dead enemies and score
        alive = []
        for e in enemies:
            if e.hp > 0:
                alive.append(e)
            else:
                score += 10
        enemies = alive

        # Level up and spawn new wave
        if not enemies and not game_over:
            player.level += 1
            heal_min = diff["player_heal_min"]
            heal_max = diff["player_heal_max"]
            player.upgrade(heal_min, heal_max)
            enemies = spawn_wave(player.level)

        # Game over
        if player.hp <= 0 and not game_over:
            game_over = True
            high_score = load_high_score()
            if score > high_score:
                save_high_score(score)

        if game_over:
            draw_centered_text("GAME OVER", HEIGHT//2 - 40, RED, BIGFONT)
            draw_centered_text("Press ENTER to restart or ESC to quit", HEIGHT//2 + 10, WHITE, FONT)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()
                    if event.key == pygame.K_RETURN:
                        return  # back to main menu

        pygame.display.update()
        clock.tick(60)

# --- Entry Point ---
if __name__ == "__main__":
    while True:
        selected_weapon, difficulty_name = main_menu()
        game_loop(selected_weapon, difficulty_name)
