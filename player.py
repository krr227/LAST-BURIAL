# -*- coding: utf-8 -*-
"""
player.py — Player, input, first-person weapon overlay, health/armor and damage.
- Mouse look with sensitivity from options
- WASD + sprint, step sounds (safe)
- Weapons: cross / musket / holy_water / holy_grenade
- Musket has one round, must reload (overlay + sound)
"""
import os, math, time
import pygame

SPRITES = os.path.join("assets", "sprites")
SFX = os.path.join("assets", "sfx")

def safe_load_image(path: str, size=None) -> pygame.Surface:
    try:
        img = pygame.image.load(path).convert_alpha()
        if size: img = pygame.transform.smoothscale(img, size)
        return img
    except Exception:
        size = size or (128, 64)
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill((30, 30, 35, 255))
        pygame.draw.rect(surf, (220, 50, 50), surf.get_rect(), 3)
        return surf

def safe_load_sound(path: str):
    try:
        if not pygame.mixer.get_init():
            return None
        return pygame.mixer.Sound(path)
    except Exception:
        return None

def clamp(v, a, b): return max(a, min(b, v))

class Player:
    def __init__(self, scr_w, scr_h, options):
        self.w, self.h = scr_w, scr_h
        self.x, self.y, self.ang = 3.5, 3.5, 0.0
        self.speed = 3.2
        self.sprint_mult = 1.5
        self.health = 100
        self.armor = 25
        self.hurt_timer = 0
        self.options = options

        # head bob / sway
        self.step_accum = 0.0
        self.sway = 0.0

        # weapon state
        self.weapons_available = ["cross", "musket", "holy_water", "holy_grenade"]
        self.current_weapon = "cross"

        # musket
        self.musket_loaded = True
        self.musket_reloading = False
        self.musket_reload_t = 0.0
        self.musket_reload_time = 1.6

        # Overlays
        self.sprite_cross = safe_load_image(os.path.join(SPRITES, "player_hand_cross.png"), (480, 240))
        self.sprite_musket = safe_load_image(os.path.join(SPRITES, "musket.png"), (640, 300))
        self.sprite_musket_recoil = safe_load_image(os.path.join(SPRITES, "musket_recoil.png"), (640, 300))
        self.sprite_musket_reload = safe_load_image(os.path.join(SPRITES, "musket_reload.png"), (640, 300))
        self.sprite_holywater = safe_load_image(os.path.join(SPRITES, "holy_water.png"), (360, 220))
        self.sprite_grenade = safe_load_image(os.path.join(SPRITES, "holy_grenade.png"), (360, 220))

        # Sounds
        self.snd_step = safe_load_sound(os.path.join(SFX, "player_step.wav"))
        self.snd_hurt = safe_load_sound(os.path.join(SFX, "player_hurt.wav"))
        self.snd_musket_fire = safe_load_sound(os.path.join(SFX, "musket_fire.wav"))
        self.snd_musket_reload = safe_load_sound(os.path.join(SFX, "musket_reload.wav"))
        self.snd_holy_throw = safe_load_sound(os.path.join(SFX, "holy_throw.wav"))

        # recoil visuals
        self.recoil_time = 0.12
        self.recoil_timer = 0.0

        # camera/FOV
        self.fov = math.radians(70)
        self.mouse_pitch = 0.0  # for subtle sway only
        self.sens = self.options.mouse_sens

    # ----------------------------------------------------------------------------------
    def set_pose(self, x, y, ang):
        self.x, self.y, self.ang = float(x), float(y), float(ang)

    def set_weapons_available(self, arr):
        self.weapons_available = list(arr)
        if self.current_weapon not in self.weapons_available:
            self.current_weapon = self.weapons_available[0]

    def weapon_name(self):
        return {
            "cross":"Crucifix",
            "musket":"Musket",
            "holy_water":"Holy Water",
            "holy_grenade":"Holy Grenade",
        }.get(self.current_weapon, self.current_weapon)

    # ----------------------------------------------------------------------------------
    def update(self, dt, keys, mouse_rel, lmb, rmb, events, weapon_mgr, game_map):
        # mouse look
        mx, my = mouse_rel
        self.ang += mx * 0.0025 / (0.2 / clamp(self.sens, 0.05, 0.8))
        self.ang %= math.tau
        self.mouse_pitch = clamp(self.mouse_pitch + my * 0.001, -0.2, 0.2)

        # movement
        spd = self.speed * (self.sprint_mult if keys[self.options.keybinds["sprint"]] else 1.0)
        dx = dy = 0.0
        if keys[self.options.keybinds["forward"]]:  dy += 1
        if keys[self.options.keybinds["back"]]:     dy -= 1
        if keys[self.options.keybinds["left"]]:     dx -= 1
        if keys[self.options.keybinds["right"]]:    dx += 1
        if dx or dy:
            ang = math.atan2(dy, dx) + self.ang - math.pi/2
            nx = self.x + math.cos(ang) * spd * dt
            ny = self.y + math.sin(ang) * spd * dt
            nx, ny = game_map.collide(self.x, self.y, nx, ny)
            self.x, self.y = nx, ny
            self.step_accum += (abs(dx)+abs(dy)) * dt
            if self.step_accum > 0.4:
                self._play(self.snd_step)
                self.step_accum = 0.0

        # weapon switching
        for e in events:
            if e.type == pygame.KEYDOWN:
                if e.key == self.options.keybinds["wep1"]: self.current_weapon = "cross"
                if e.key == self.options.keybinds["wep2"]: self.current_weapon = "musket"
                if e.key == self.options.keybinds["wep3"]: self.current_weapon = "holy_water"
                if e.key == self.options.keybinds["wep4"]: self.current_weapon = "holy_grenade"
                if e.key == self.options.keybinds["reload"]:
                    if self.current_weapon == "musket" and not self.musket_loaded and not self.musket_reloading:
                        self.musket_reloading = True
                        self.musket_reload_t = 0.0
                        self._play(self.snd_musket_reload)

        # firing
        if lmb:
            self._fire_primary(weapon_mgr)

        # musket reload logic
        if self.musket_reloading:
            self.musket_reload_t += dt
            if self.musket_reload_t >= self.musket_reload_time:
                self.musket_loaded = True
                self.musket_reloading = False

        # recoil timer
        self.recoil_timer = max(0.0, self.recoil_timer - dt)

        # damage flash
        self.hurt_timer = max(0.0, self.hurt_timer - dt)

    def _fire_primary(self, weapon_mgr):
        if self.current_weapon == "cross":
            weapon_mgr.fire_holy_bolt(self.x, self.y, self.ang)
        elif self.current_weapon == "musket":
            if self.musket_loaded and not self.musket_reloading:
                weapon_mgr.fire_musket(self.x, self.y, self.ang)
                self.musket_loaded = False
                self.recoil_timer = self.recoil_time
                self._play(self.snd_musket_fire)
        elif self.current_weapon == "holy_water":
            weapon_mgr.throw_holy_water(self.x, self.y, self.ang)
            self._play(self.snd_holy_throw)
        elif self.current_weapon == "holy_grenade":
            weapon_mgr.throw_holy_grenade(self.x, self.y, self.ang)
            self._play(self.snd_holy_throw)

    def take_damage(self, dmg):
        if self.armor > 0:
            absorbed = min(self.armor, int(dmg * 0.6))
            self.armor -= absorbed
            dmg -= absorbed
        self.health -= int(max(0, dmg))
        self._play(self.snd_hurt)
        self.hurt_timer = 0.25

    # ----------------------------------------------------------------------------------
    def draw_fp(self, screen):
        # draw weapon overlay with sway/recoil/reload
        base_y = screen.get_height() - 260
        sway_x = int(math.sin(time.time()*4.0) * 6)
        y = base_y + int(self.mouse_pitch * 40)

        if self.current_weapon == "cross":
            img = self.sprite_cross
        elif self.current_weapon == "musket":
            if self.musket_reloading:
                img = self.sprite_musket_reload
            elif self.recoil_timer > 0.0:
                img = self.sprite_musket_recoil
            else:
                img = self.sprite_musket
        elif self.current_weapon == "holy_water":
            img = self.sprite_holywater
        else:
            img = self.sprite_grenade

        rect = img.get_rect()
        rect.midbottom = (screen.get_width()//2 + sway_x, screen.get_height() - 10)
        rect.y = y
        screen.blit(img, rect)

        # damage flash overlay
        if self.hurt_timer > 0:
            alpha = int(self.hurt_timer / 0.25 * 120)
            ov = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
            ov.fill((200, 0, 0, alpha))
            screen.blit(ov, (0, 0))

    # ----------------------------------------------------------------------------------
    def _play(self, snd):
        if snd is not None:
            snd.set_volume(getattr(self.options, "_sfx_runtime", 0.7))
            snd.play()
