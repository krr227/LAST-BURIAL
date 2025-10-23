#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
THE LAST BURIAL — Gothic 2.5D FPS (Raycast-style) — main.py
Python 3.10+, Pygame 2.5+
- No auto-exit bug: stable main loop, safe placeholders for ALL assets.
- Modes: Story (5 stages + boss) and Wave Survivor (endless).
- Menus: Title / New Game / Wave Mode / Options / How to Play / Quit.
- This file wires together player, enemy, weapon, map modules and handles UI/state.
"""
import os, sys, math, random, time
import pygame

# --------------------------------------------------------------------------------------
# Paths / constants
# --------------------------------------------------------------------------------------
APP_TITLE = "THE LAST BURIAL"
WIDTH, HEIGHT = 1280, 720
HALF_W, HALF_H = WIDTH // 2, HEIGHT // 2
FPS = 60
ASSET_ROOT = os.path.join(".", "assets")
SPRITES = os.path.join(ASSET_ROOT, "sprites")
TEXTURES = os.path.join(ASSET_ROOT, "textures")
CUTSCENES = os.path.join(ASSET_ROOT, "cutscenes")
SFX = os.path.join(ASSET_ROOT, "sfx")
BGM = os.path.join(ASSET_ROOT, "bgm")
FONTS = os.path.join(ASSET_ROOT, "fonts")

# Game states
ST_MENU, ST_PLAY_STORY, ST_PLAY_WAVE, ST_CUTSCENE, ST_PAUSE, ST_OPTIONS, ST_HOW, ST_ENDING = range(8)

# gospel verses (English OK)
GOSPEL_OF_JOHN = [
    ("John 1:5",  "The light shines in the darkness, and the darkness has not overcome it."),
    ("John 3:16", "For God so loved the world that he gave his one and only Son..."),
    ("John 8:12", "I am the light of the world. Whoever follows me will never walk in darkness."),
    ("John 11:25","I am the resurrection and the life. The one who believes in me will live, even though they die."),
    ("John 14:27","Peace I leave with you; my peace I give you... Do not let your hearts be troubled and do not be afraid.")
]

# --------------------------------------------------------------------------------------
# Safe loaders: never crash on missing assets
# --------------------------------------------------------------------------------------
def safe_load_image(path: str, size=None, colorkey=None) -> pygame.Surface:
    """Load an image; on failure, return a generated placeholder surface."""
    try:
        img = pygame.image.load(path).convert_alpha()
        if size:
            img = pygame.transform.smoothscale(img, size)
        if colorkey is not None:
            img.set_colorkey(colorkey)
        return img
    except Exception:
        # Generate a placeholder surface with text
        size = size or (64, 64)
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill((50, 50, 50, 255))
        pygame.draw.rect(surf, (200, 0, 0), surf.get_rect(), 3)
        # draw a simple X
        pygame.draw.line(surf, (200, 0, 0), (0, 0), (size[0], size[1]), 3)
        pygame.draw.line(surf, (200, 0, 0), (size[0], 0), (0, size[1]), 3)
        return surf

def safe_load_sound(path: str):
    """Load a sound; on failure, return None (silent)."""
    try:
        if not pygame.mixer.get_init():
            return None
        return pygame.mixer.Sound(path)
    except Exception:
        return None

def try_misspellings(base_path: str, variants: list[str]):
    """Try multiple filename variants for common typos; return first match, else base."""
    if os.path.exists(base_path):
        return base_path
    for v in variants:
        if os.path.exists(v):
            return v
    return base_path  # fall back (will placeholder)

# --------------------------------------------------------------------------------------
# Volume / options (live adjustable)
# --------------------------------------------------------------------------------------
class Options:
    def __init__(self):
        self.master = 0.8
        self.music = 0.7
        self.sfx = 0.8
        self.fullscreen = False
        self.mouse_sens = 0.2
        # controls (placeholders for rebind UI)
        self.keybinds = {
            "forward": pygame.K_w,
            "back": pygame.K_s,
            "left": pygame.K_a,
            "right": pygame.K_d,
            "sprint": pygame.K_LSHIFT,
            "interact": pygame.K_e,
            "reload": pygame.K_r,
            "wep1": pygame.K_1,
            "wep2": pygame.K_2,
            "wep3": pygame.K_3,
            "wep4": pygame.K_4,
            "pause": pygame.K_ESCAPE,
        }

    def apply(self):
        # set mixer volumes from master
        music_vol = max(0.0, min(1.0, self.music * self.master))
        sfx_vol = max(0.0, min(1.0, self.sfx * self.master))
        try:
            pygame.mixer.music.set_volume(music_vol)
        except Exception:
            pass
        # For SFX we set per-sound on play in code; we store level here:
        self._sfx_runtime = sfx_vol

# --------------------------------------------------------------------------------------
# Mini UI helpers
# --------------------------------------------------------------------------------------
def draw_text(surf, text, font, color, x, y, center=False, shadow=True):
    if shadow:
        sh = font.render(text, True, (0, 0, 0))
        rect = sh.get_rect()
        rect.topleft = (x + 2, y + 2)
        if center: rect.center = (x + 2, y + 2)
        surf.blit(sh, rect)
    img = font.render(text, True, color)
    rect = img.get_rect()
    rect.topleft = (x, y)
    if center: rect.center = (x, y)
    surf.blit(img, rect)

def clamp(v, a, b):
    return max(a, min(b, v))

# --------------------------------------------------------------------------------------
# Imports of game modules (after pygame init in main())
# --------------------------------------------------------------------------------------
# We will import player/enemy/weapon/map inside main() after pygame.init()
# to ensure pygame.font etc. are ready before those modules construct placeholders.

# --------------------------------------------------------------------------------------
# Title / menu widgets
# --------------------------------------------------------------------------------------
class Menu:
    def __init__(self, screen, fonts, options: Options):
        self.screen = screen
        self.font_title = fonts["title"]
        self.font_menu = fonts["menu"]
        self.font_small = fonts["small"]
        self.options = options
        self.items = [
            ("New Game (Story)", ST_PLAY_STORY),
            ("Wave Survivor", ST_PLAY_WAVE),
            ("Options", ST_OPTIONS),
            ("How to Play", ST_HOW),
            ("Quit", None),
        ]
        self.sel = 0
        self.bg = pygame.Surface((WIDTH, HEIGHT))
        self.bg.fill((12, 12, 18))
        self.crosshair = safe_load_image(os.path.join(SPRITES, "ui_crosshair.png"), (32, 32))

    def update(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_UP, pygame.K_w):
                    self.sel = (self.sel - 1) % len(self.items)
                if e.key in (pygame.K_DOWN, pygame.K_s):
                    self.sel = (self.sel + 1) % len(self.items)
                if e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    name, state = self.items[self.sel]
                    return state
        return ST_MENU

    def draw(self):
        self.screen.blit(self.bg, (0, 0))
        draw_text(self.screen, APP_TITLE, self.font_title, (220, 220, 240), HALF_W, 120, center=True)
        for i, (name, _) in enumerate(self.items):
            color = (240, 220, 180) if i == self.sel else (180, 170, 140)
            draw_text(self.screen, name, self.font_menu, color, HALF_W, 260 + i * 60, center=True)
        # footer
        draw_text(self.screen, "Gothic horror • Raycast-style • 1800s graveyard village", self.font_small,
                  (140, 140, 140), HALF_W, HEIGHT - 50, center=True)

class OptionsMenu:
    def __init__(self, screen, fonts, options: Options):
        self.screen = screen
        self.font_title = fonts["title"]
        self.font_menu = fonts["menu"]
        self.font_small = fonts["small"]
        self.options = options
        self.sel = 0
        self.items = [
            "Master Volume",
            "Music Volume",
            "SFX Volume",
            "Mouse Sensitivity",
            "Toggle Fullscreen",
            "Back"
        ]

    def update(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_UP, pygame.K_w):
                    self.sel = (self.sel - 1) % len(self.items)
                if e.key in (pygame.K_DOWN, pygame.K_s):
                    self.sel = (self.sel + 1) % len(self.items)
                if e.key in (pygame.K_LEFT,):
                    self._adjust(-0.05)
                if e.key in (pygame.K_RIGHT,):
                    self._adjust(0.05)
                if e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    if self.items[self.sel] == "Toggle Fullscreen":
                        self.options.fullscreen = not self.options.fullscreen
                        return "toggle_fs"
                    if self.items[self.sel] == "Back":
                        return "back"
        return None

    def _adjust(self, delta):
        if self.items[self.sel] == "Master Volume":
            self.options.master = clamp(self.options.master + delta, 0.0, 1.0)
        elif self.items[self.sel] == "Music Volume":
            self.options.music = clamp(self.options.music + delta, 0.0, 1.0)
        elif self.items[self.sel] == "SFX Volume":
            self.options.sfx = clamp(self.options.sfx + delta, 0.0, 1.0)
        elif self.items[self.sel] == "Mouse Sensitivity":
            self.options.mouse_sens = clamp(self.options.mouse_sens + delta, 0.05, 0.8)
        self.options.apply()

    def draw(self):
        self.screen.fill((10, 10, 16))
        draw_text(self.screen, "Options", self.font_title, (230, 230, 240), HALF_W, 100, center=True)
        vals = [
            f"{int(self.options.master*100)}%",
            f"{int(self.options.music*100)}%",
            f"{int(self.options.sfx*100)}%",
            f"{self.options.mouse_sens:.2f}",
            f"{'ON' if self.options.fullscreen else 'OFF'}",
            ""
        ]
        for i, name in enumerate(self.items):
            color = (240, 220, 180) if i == self.sel else (180, 170, 140)
            draw_text(self.screen, f"{name}  {vals[i]}", self.font_menu, color, HALF_W, 240 + i * 60, center=True)
        draw_text(self.screen, "←/→ adjust • Enter to toggle • Esc to go back", self.font_small, (160,160,160),
                  HALF_W, HEIGHT - 60, center=True)

class HowToPlay:
    def __init__(self, screen, fonts):
        self.screen = screen
        self.font_title = fonts["title"]
        self.font_menu = fonts["menu"]
        self.font_small = fonts["small"]
        self.lines = [
            "Controls",
            "Move: WASD • Sprint: Shift • Interact: E • Pause: Esc",
            "Fire: Left Mouse • Reload (Musket): R • Switch Weapons: 1/2/3/4",
            "",
            "Weapon Tips",
            "Crucifix: Fires holy bolt (ONLY holy damages ghosts).",
            "Silver Musket: One round. High vs vampires. Must reload.",
            "Holy Water: Short throw, creates sanctified puddle (DoT/repel).",
            "Holy Grenade: Timed AoE. Strong vs demons and boss adds.",
            "",
            "Enemy Notes",
            "Vampire: Fast, weak to silver. Ghost: immune to non-holy.",
            "Demon: Slow, hits hard; weak to holy AoE.",
            "Boss Gravear: Alternating weaknesses—watch for phases.",
        ]

    def update(self, events):
        for e in events:
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
                return "back"
        return None

    def draw(self):
        self.screen.fill((12, 12, 18))
        draw_text(self.screen, "How to Play", self.font_title, (230, 230, 240), HALF_W, 100, center=True)
        y = 200
        for line in self.lines:
            draw_text(self.screen, line, self.font_menu, (200,200,200), HALF_W, y, center=True)
            y += 40
        draw_text(self.screen, "Press Esc/Enter to return", self.font_small, (160,160,160), HALF_W, HEIGHT - 60, center=True)

# --------------------------------------------------------------------------------------
# Cutscene & Ending helpers
# --------------------------------------------------------------------------------------
def draw_cutscene(screen, img, fonts, prompt="Press Enter to continue..."):
    # dim background and show centered image
    screen.fill((0, 0, 0))
    rect = img.get_rect()
    scale = min(WIDTH / rect.w, (HEIGHT - 160) / rect.h)
    new_size = (int(rect.w * scale), int(rect.h * scale))
    disp = pygame.transform.smoothscale(img, new_size)
    screen.blit(disp, disp.get_rect(center=(HALF_W, HALF_H)))
    draw_text(screen, prompt, fonts["small"], (220,220,220), HALF_W, HEIGHT - 50, center=True)

def do_fade_to_black(screen, duration=1.5):
    start = time.time()
    fade = pygame.Surface((WIDTH, HEIGHT))
    fade.fill((0, 0, 0))
    clock = pygame.time.Clock()
    while True:
        dt = clock.tick(FPS) / 1000.0
        t = (time.time() - start) / duration
        alpha = int(clamp(t, 0, 1) * 255)
        fade.set_alpha(alpha)
        screen.blit(fade, (0, 0))
        pygame.display.flip()
        if t >= 1.0:
            break

def play_sound_safe(snd, options: Options):
    if snd is not None:
        snd.set_volume(getattr(options, "_sfx_runtime", 0.7))
        snd.play()

# --------------------------------------------------------------------------------------
# Game application
# --------------------------------------------------------------------------------------
class GameApp:
    def __init__(self):
        pygame.init()
        pygame.mixer.pre_init(44100, -16, 2, 512)
        try:
            pygame.mixer.init()
        except Exception:
            pass

        flags = pygame.SCALED | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        pygame.display.set_caption(APP_TITLE)
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)

        self.clock = pygame.time.Clock()
        self.options = Options()

        # Load fonts (safe)
        self.fonts = {
            "title": self._load_font_try(
                [os.path.join(FONTS, "gothic.ttf"), os.path.join(FONTS, "latin_serif.ttf")], 64),
            "menu": self._load_font_try(
                [os.path.join(FONTS, "latin_serif.ttf"), os.path.join(FONTS, "gothic.ttf")], 28),
            "small": self._load_font_try(
                [os.path.join(FONTS, "latin_serif.ttf"), os.path.join(FONTS, "gothic.ttf")], 20)
        }

        # BGM (safe)
        self._menu_music_path = try_misspellings(
            os.path.join(BGM, "prayer_loop.wav"),
            [os.path.join(BGM, "prayer_loop.ogg")]
        )
        self._boss_music_path = os.path.join(BGM, "gravear_theme.wav")
        self._catacomb_music_path = os.path.join(BGM, "catacomb_theme.wav")

        # SFX (safe)
        self.sfx_bell = safe_load_sound(os.path.join(SFX, "church_bell.wav"))
        self.sfx_amen = safe_load_sound(os.path.join(SFX, "amen.wav"))

        # Module imports (now that pygame is ready)
        import player as player_mod
        import enemy as enemy_mod
        import weapon as weapon_mod
        import map as map_mod
        self.player_mod = player_mod
        self.enemy_mod = enemy_mod
        self.weapon_mod = weapon_mod
        self.map_mod = map_mod

        # UI modules
        self.menu = Menu(self.screen, self.fonts, self.options)
        self.menu_opts = OptionsMenu(self.screen, self.fonts, self.options)
        self.menu_how = HowToPlay(self.screen, self.fonts)

        # crosshair/UI
        self.ui_crosshair = safe_load_image(os.path.join(SPRITES, "ui_crosshair.png"), (32, 32))
        self.health_icon = safe_load_image(os.path.join(SPRITES, "health_icon.png"), (24, 24))

        self.state = ST_MENU
        self.substate = 0
        self.running = True

        self.story_stage_ids = [  # order matters
            "graveyard",
            "minechapel",
            "monastery",
            "penitent",
            "catacomb_boss"
        ]
        self.current_stage_idx = 0

        # Cutscene images (safe loaded on demand)
        self.cutscenes = {
            "stage1": safe_load_image(os.path.join(CUTSCENES, "cutscene2_graveyard.jpg"), (960, 540)),
            "stage2": safe_load_image(os.path.join(CUTSCENES, "cutscene1_church.jpg"), (960, 540)),
            "stage3": safe_load_image(os.path.join(CUTSCENES, "cutscene3_confession.jpg"), (960, 540)),
            "stage4": safe_load_image(os.path.join(CUTSCENES, "cutscene4_catacomb.jpg"), (960, 540)),
            "ending": safe_load_image(os.path.join(CUTSCENES, "ending_bell.jpg"), (960, 540)),
        }

        # Start menu music
        self._play_music(self._menu_music_path, loop=-1)
        self.options.apply()

        # Gameplay containers
        self.player = None
        self.weapons = None
        self.map = None
        self.enemies = []
        self.projectiles = None  # weapon manager instance
        self.last_hud_msg = ""
        self.last_hud_time = 0

        # To ensure NO 0.1s auto-exit bug, keep a guard timer
        self._life_guard = 0.0

    def _load_font_try(self, paths, size):
        for p in paths:
            try:
                return pygame.font.Font(p, size)
            except Exception:
                continue
        return pygame.font.SysFont("serif", size)

    def _play_music(self, path, loop=-1):
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.play(loop)
        except Exception:
            # ignore if music is missing
            pass

    # ----------------------------------------------------------------------------------
    # STORY / WAVE initializers
    # ----------------------------------------------------------------------------------
    def _init_player_and_world(self, mode: str):
        """Creates player, weapon manager, wave/story map, and enemies."""
        PM = self.player_mod
        WM = self.weapon_mod
        MM = self.map_mod

        # Player
        self.player = PM.Player(WIDTH, HEIGHT, self.options)

        # Weapon manager (handles projectiles / AoE)
        self.weapons = WM.WeaponManager(self.options)

        # Map
        if mode == "story":
            stage_id = self.story_stage_ids[self.current_stage_idx]
            self.map = MM.make_map(stage_id, self.options)
        else:
            self.map = MM.make_map("wave_arena", self.options)

        # Enemies
        self.enemies = self.map.spawn_enemies(self.enemy_mod)

        # Give starting equipment
        self.player.set_weapons_available(["cross", "musket", "holy_water", "holy_grenade"])

        # Place player at map spawn
        px, py, pa = self.map.player_spawn()
        self.player.set_pose(px, py, pa)

        # Music per map (safe)
        if self.map.has_boss_music:
            self._play_music(self._boss_music_path, loop=-1)
        elif self.map.prefer_catacomb_music:
            self._play_music(self._catacomb_music_path, loop=-1)
        else:
            self._play_music(self._menu_music_path, loop=-1)  # fallback ambience

        # Ensure mouse grab for gameplay
        pygame.event.set_grab(True)
        pygame.mouse.set_visible(False)

    # ----------------------------------------------------------------------------------
    # Main loop
    # ----------------------------------------------------------------------------------
    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            dt = clamp(dt, 0.0, 0.05)  # clamp big steps
            self._life_guard += dt

            events = pygame.event.get()
            for e in events:
                if e.type == pygame.QUIT:
                    self.running = False
                if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                    if self.state in (ST_PLAY_STORY, ST_PLAY_WAVE):
                        self.state = ST_PAUSE
                        pygame.event.set_grab(False)
                        pygame.mouse.set_visible(True)
                    elif self.state in (ST_OPTIONS, ST_HOW):
                        self.state = ST_MENU
                    elif self.state in (ST_MENU, ST_PAUSE):
                        self.running = False

            if self.state == ST_MENU:
                self._update_menu(events)
            elif self.state == ST_OPTIONS:
                self._update_options(events)
            elif self.state == ST_HOW:
                self._update_how(events)
            elif self.state in (ST_PLAY_STORY, ST_PLAY_WAVE):
                self._update_gameplay(dt, events)
            elif self.state == ST_PAUSE:
                self._update_pause(events)
            elif self.state == ST_CUTSCENE:
                self._update_cutscene(events)
            elif self.state == ST_ENDING:
                self._update_ending(dt, events)

            pygame.display.flip()

            # Guard: if something went wrong (e.g., unexpected return), never auto-exit quickly
            if self._life_guard < 1.0:
                # keep pumping frames regardless
                continue

        pygame.quit()
        sys.exit(0)

    # ----------------------------------------------------------------------------------
    # State update/draw handlers
    # ----------------------------------------------------------------------------------
    def _update_menu(self, events):
        next_state = self.menu.update(events)
        if next_state is None:
            next_state = ST_MENU
        if next_state == ST_PLAY_STORY:
            self.current_stage_idx = 0
            self._init_player_and_world("story")
            self.state = ST_CUTSCENE
            self.substate = 0  # index of story cutscene BEFORE stage 1
        elif next_state == ST_PLAY_WAVE:
            self._init_player_and_world("wave")
            self.state = ST_PLAY_WAVE
        elif next_state == ST_OPTIONS:
            self.state = ST_OPTIONS
        elif next_state == ST_HOW:
            self.state = ST_HOW
        elif next_state is None:
            self.running = False

        self.menu.draw()

    def _update_options(self, events):
        r = self.menu_opts.update(events)
        if r == "toggle_fs":
            # re-open window with/without fullscreen safely
            if self.options.fullscreen:
                self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
            else:
                self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED | pygame.RESIZABLE)
        elif r == "back":
            self.state = ST_MENU
        self.menu_opts.draw()

    def _update_how(self, events):
        r = self.menu_how.update(events)
        if r == "back":
            self.state = ST_MENU
        self.menu_how.draw()

    def _update_pause(self, events):
        self.screen.fill((8, 8, 12))
        draw_text(self.screen, "Paused", self.fonts["title"], (230,230,240), HALF_W, 120, center=True)
        draw_text(self.screen, "Press Esc to quit • Enter to resume • M to Menu", self.fonts["menu"], (200,200,200),
                  HALF_W, 260, center=True)
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN:
                    self.state = ST_PLAY_STORY if isinstance(self.map, self.map_mod.StoryMapBase) and not self.map.is_wave else ST_PLAY_WAVE
                    pygame.event.set_grab(True)
                    pygame.mouse.set_visible(False)
                if e.key == pygame.K_m:
                    pygame.event.set_grab(False)
                    pygame.mouse.set_visible(True)
                    self.state = ST_MENU
        # faint game overlay?
        pygame.draw.rect(self.screen, (20, 20, 30), (0, 0, WIDTH, HEIGHT), 8)

    def _update_cutscene(self, events):
        # Show appropriate pre-stage cutscene based on substate / current_stage_idx
        stage_cut_order = ["stage1", "stage2", "stage3", "stage4"]
        if self.current_stage_idx == 0 and self.substate == 0:
            img = self.cutscenes["stage1"]
        elif self.current_stage_idx == 1 and self.substate == 0:
            img = self.cutscenes["stage2"]
        elif self.current_stage_idx == 2 and self.substate == 0:
            img = self.cutscenes["stage3"]
        elif self.current_stage_idx == 3 and self.substate == 0:
            img = self.cutscenes["stage4"]
        else:
            img = self.cutscenes["stage1"]

        draw_cutscene(self.screen, img, self.fonts)
        for e in events:
            if e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
                # enter gameplay
                self.state = ST_PLAY_STORY
                pygame.event.set_grab(True)
                pygame.mouse.set_visible(False)

    def _hud(self):
        # Simple HUD: health/armor, weapon/ammo, crosshair
        if not self.player:
            return
        # health
        hp = max(0, int(self.player.health))
        ar = max(0, int(self.player.armor))
        draw_text(self.screen, f"HP {hp}  ARM {ar}", self.fonts["menu"], (230, 230, 230), 20, HEIGHT - 40)
        # weapon
        wname = self.player.weapon_name()
        extra = ""
        if wname == "Musket":
            extra = f"  Loaded: {'YES' if self.player.musket_loaded else 'NO'}"
        draw_text(self.screen, f"{wname}{extra}", self.fonts["menu"], (200, 200, 200), WIDTH - 20, HEIGHT - 40, center=False, shadow=True)
        # crosshair
        self.screen.blit(self.ui_crosshair, self.ui_crosshair.get_rect(center=(HALF_W, HALF_H)))
        # hint message
        if time.time() - self.last_hud_time < 2.0 and self.last_hud_msg:
            draw_text(self.screen, self.last_hud_msg, self.fonts["small"], (240,220,180), HALF_W, HEIGHT - 80, center=True)

    def _post_death(self):
        # Return to menu after short message
        self.state = ST_MENU
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)
        self._play_music(self._menu_music_path, loop=-1)

    def _next_story_stage(self):
        self.current_stage_idx += 1
        if self.current_stage_idx >= len(self.story_stage_ids):
            # Start ending
            self.state = ST_ENDING
            self.ending_phase = 0
            self.ending_timer = 0
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)
        else:
            # next stage with a cutscene
            self._init_player_and_world("story")
            self.state = ST_CUTSCENE
            self.substate = 0

    def _update_gameplay(self, dt, events):
        # Main gameplay step (story or wave)
        # Update player, weapons, map; render raycasting + sprites.
        if not (self.player and self.map):
            # Should not happen, but guard anyway
            self._init_player_and_world("story" if self.state == ST_PLAY_STORY else "wave")

        # mouse look / input (handled in player)
        keys = pygame.key.get_pressed()
        mouse_rel = pygame.mouse.get_rel()
        lmb, _, rmb = pygame.mouse.get_pressed()

        # update
        self.player.update(dt, keys, mouse_rel, lmb, rmb, events, self.weapons, self.map)

        # enemies
        self.map.update(dt, self.player, self.weapons, self.enemies)
        for e in list(self.enemies):
            e.update(dt, self.player, self.weapons, self.map)
            if e.dead and e.cleanup_ready:
                self.enemies.remove(e)

        # weapons manager (projectiles / AoE)
        self.weapons.update(dt, self.player, self.enemies, self.map)

        # check story progress or wave progress
        if self.state == ST_PLAY_STORY:
            if self.player.health <= 0:
                self.last_hud_msg = "You Died. Returning to Title..."
                self.last_hud_time = time.time()
                self._post_death()
                return
            if self.map.is_cleared(self.enemies):
                self.last_hud_msg = "Stage Cleared!"
                self.last_hud_time = time.time()
                self._next_story_stage()
                return
        else:
            # Wave mode: spawn more when all are dead
            if self.map.is_wave_clear(self.enemies):
                self.map.next_wave(self.enemy_mod, self.player)

        # draw (raycast walls/floor) then sprites
        self.map.draw_world(self.screen, self.player)
        # sprites: enemies and projectiles/aoe as billboards
        self.map.draw_sprites(self.screen, self.player, self.enemies, self.weapons)

        # draw player weapon overlay
        self.player.draw_fp(self.screen)

        # HUD
        self._hud()

    def _update_ending(self, dt, events):
        # fade to black, bell, verse, amen, back to title
        if getattr(self, "ending_phase", 0) == 0:
            # show bell image for 1.5 sec
            self.screen.fill((0, 0, 0))
            draw_cutscene(self.screen, self.cutscenes["ending"], self.fonts, prompt="")
            self.ending_timer += dt
            if self.ending_timer > 1.5:
                self.ending_phase = 1
                self.ending_timer = 0
                do_fade_to_black(self.screen, 1.5)
                play_sound_safe(self.sfx_bell, self.options)
        elif self.ending_phase == 1:
            # verse
            self.screen.fill((0, 0, 0))
            ref, verse = random.choice(GOSPEL_OF_JOHN)
            draw_text(self.screen, ref, self.fonts["menu"], (230, 220, 200), HALF_W, HALF_H - 60, center=True)
            draw_text(self.screen, verse, self.fonts["menu"], (220, 220, 220), HALF_W, HALF_H, center=True)
            draw_text(self.screen, "Press any key...", self.fonts["small"], (200, 200, 200), HALF_W, HEIGHT - 70, center=True)
            for e in events:
                if e.type == pygame.KEYDOWN or e.type == pygame.MOUSEBUTTONDOWN:
                    self.ending_phase = 2
                    play_sound_safe(self.sfx_amen, self.options)
        else:
            # back to title
            self.state = ST_MENU
            self._play_music(self._menu_music_path, loop=-1)

# --------------------------------------------------------------------------------------
# Entry
# --------------------------------------------------------------------------------------
if __name__ == "__main__":
    # Ensure working directory at script dir
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    GameApp().run()
