# -*- coding: utf-8 -*-
"""
weapon.py — Projectiles, AoE fields, and the WeaponManager orchestrating them.
- Tags:
  'holy' (crucifix bolt)
  'silver' (musket)
  'holy_aoe' (holy water puddle & grenade explosion)
"""
import os, math, random
import pygame

SPRITES = os.path.join("assets", "sprites")
SFX = os.path.join("assets", "sfx")

def safe_load_image(path: str, size=None) -> pygame.Surface:
    try:
        img = pygame.image.load(path).convert_alpha()
        if size: img = pygame.transform.smoothscale(img, size)
        return img
    except Exception:
        size = size or (24, 24)
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill((40, 40, 40, 255))
        pygame.draw.circle(surf, (230, 230, 50), (size[0]//2, size[1]//2), min(size)//3, 2)
        return surf

def safe_load_sound(path: str):
    try:
        if not pygame.mixer.get_init():
            return None
        return pygame.mixer.Sound(path)
    except Exception:
        return None

def _play(snd, options):
    if snd is not None:
        snd.set_volume(getattr(options, "_sfx_runtime", 0.7))
        snd.play()

class Projectile:
    def __init__(self, x, y, ang, speed, life, dmg, tag, sprite):
        self.x, self.y, self.ang = float(x), float(y), float(ang)
        self.speed = speed
        self.life = life
        self.dmg = dmg
        self.tag = tag
        self.sprite = sprite
        self.dead = False

    def update(self, dt, enemies, game_map):
        if self.dead:
            return
        # move
        nx = self.x + math.cos(self.ang) * self.speed * dt
        ny = self.y + math.sin(self.ang) * self.speed * dt
        # collide with walls (simple)
        if game_map.is_wall(nx, ny):
            self.dead = True
            return
        self.x, self.y = nx, ny
        self.life -= dt
        if self.life <= 0:
            self.dead = True
            return
        # check enemy hit
        r = 0.25
        for e in enemies:
            if e.dead: 
                continue
            if (e.x - self.x)**2 + (e.y - self.y)**2 < r*r:
                e.take_hit(self.dmg, self.tag)
                self.dead = True
                break

    def draw(self, screen, player, project_depth, fov, tile_size):
        # small billboard
        dx, dy = self.x - player.x, self.y - player.y
        ang = (math.atan2(dy, dx) - player.ang + math.tau) % math.tau
        if ang > math.pi and ang < math.tau - math.pi/8:
            return
        dist_to = max(0.0001, math.hypot(dx, dy))
        size = int((tile_size * 0.6 / dist_to) * project_depth)
        size = max(6, min(64, size))
        sprite = pygame.transform.smoothscale(self.sprite, (size, size))
        screen_x = int((ang / player.fov) * (screen.get_width()/2) + screen.get_width()/2 )
        screen_y = screen.get_height()//2 + int((player.mouse_pitch)*80)
        rect = sprite.get_rect(center=(screen_x, screen_y))
        screen.blit(sprite, rect)

class HolyPuddle:
    def __init__(self, x, y, life=3.0, radius=1.2, dps=25):
        self.x, self.y = float(x), float(y)
        self.life = life
        self.radius = radius
        self.dps = dps
        self.dead = False

    def update(self, dt, enemies):
        if self.dead: return
        self.life -= dt
        if self.life <= 0:
            self.dead = True
            return
        # damage demons/ghosts strongly, others lightly
        for e in enemies:
            if e.dead: continue
            d2 = (e.x - self.x)**2 + (e.y - self.y)**2
            if d2 < self.radius*self.radius:
                if e.kind == "ghost":
                    e.take_hit(self.dps*dt, "holy")
                elif e.kind == "demon":
                    e.take_hit(self.dps*dt*1.4, "holy_aoe")
                else:
                    e.take_hit(self.dps*dt*0.3, "holy_aoe")

    def draw(self, screen, player, project_depth, fov, tile_size):
        # draw luminous ring
        dx, dy = self.x - player.x, self.y - player.y
        ang = (math.atan2(dy, dx) - player.ang + math.tau) % math.tau
        if ang > math.pi and ang < math.tau - math.pi/8:
            return
        dist_to = max(0.0001, math.hypot(dx, dy))
        r_px = int((tile_size * self.radius / dist_to) * project_depth)
        screen_x = int((ang / player.fov) * (screen.get_width()/2) + screen.get_width()/2 )
        screen_y = screen.get_height()//2 + int((player.mouse_pitch)*80)
        pygame.draw.circle(screen, (160, 200, 255), (screen_x, screen_y), max(2, r_px), 2)

class HolyGrenade:
    def __init__(self, x, y, ang, fuse=1.8, radius=2.2, dmg=140):
        self.x, self.y, self.ang = float(x), float(y), float(ang)
        self.vx = math.cos(self.ang) * 4.0
        self.vy = math.sin(self.ang) * 4.0
        self.fuse = fuse
        self.radius = radius
        self.dmg = dmg
        self.dead = False
        self.sprite = safe_load_image(os.path.join(SPRITES, "holy_grenade.png"), (24, 24))

    def update(self, dt, enemies, game_map):
        if self.dead: return
        # basic travel + simple wall bounce
        nx = self.x + self.vx * dt
        ny = self.y + self.vy * dt
        if game_map.is_wall(nx, self.y):
            self.vx *= -0.6
        else:
            self.x = nx
        if game_map.is_wall(self.x, ny):
            self.vy *= -0.6
        else:
            self.y = ny

        self.fuse -= dt
        if self.fuse <= 0:
            # explode
            for e in enemies:
                if e.dead: continue
                d2 = (e.x - self.x)**2 + (e.y - self.y)**2
                if d2 < self.radius*self.radius:
                    e.take_hit(self.dmg * (1.0 - d2/(self.radius*self.radius)), "holy_aoe")
            self.dead = True

    def draw(self, screen, player, project_depth, fov, tile_size):
        dx, dy = self.x - player.x, self.y - player.y
        ang = (math.atan2(dy, dx) - player.ang + math.tau) % math.tau
        if ang > math.pi and ang < math.tau - math.pi/8:
            return
        dist_to = max(0.0001, math.hypot(dx, dy))
        size = int((tile_size * 0.6 / dist_to) * project_depth)
        size = max(6, min(48, size))
        sprite = pygame.transform.smoothscale(self.sprite, (size, size))
        screen_x = int((ang / player.fov) * (screen.get_width()/2) + screen.get_width()/2 )
        screen_y = screen.get_height()//2 + int((player.mouse_pitch)*80)
        rect = sprite.get_rect(center=(screen_x, screen_y))
        screen.blit(sprite, rect)

class WeaponManager:
    def __init__(self, options):
        self.options = options
        # sprites
        self.spr_holy_bolt = safe_load_image(os.path.join(SPRITES, "holy_bolt.png"), (20, 20))
        self.spr_musket_bullet = safe_load_image(os.path.join(SPRITES, "holy_bolt.png"), (10, 10))  # placeholder
        # sounds
        self.snd_explosion = safe_load_sound(os.path.join(SFX, "holy_explosion.wav"))
        self.snd_holy_sizzle = safe_load_sound(os.path.join(SFX, "holywater_sizzle.wav"))
        self.snd_tick = safe_load_sound(os.path.join(SFX, "grenade_tick.wav"))

        self.projectiles: list[Projectile] = []
        self.puddles: list[HolyPuddle] = []
        self.grenades: list[HolyGrenade] = []

    # --------------------------------------------------------------
    def fire_holy_bolt(self, x, y, ang):
        p = Projectile(x, y, ang, speed=10.0, life=1.5, dmg=40, tag="holy", sprite=self.spr_holy_bolt)
        self.projectiles.append(p)

    def fire_musket(self, x, y, ang):
        p = Projectile(x, y, ang, speed=14.0, life=1.2, dmg=95, tag="silver", sprite=self.spr_musket_bullet)
        self.projectiles.append(p)

    def throw_holy_water(self, x, y, ang):
        # short lob -> instantly create puddle slightly ahead
        px = x + math.cos(ang) * 0.8
        py = y + math.sin(ang) * 0.8
        self.puddles.append(HolyPuddle(px, py, life=3.5, radius=1.1, dps=30))
        _play(self.snd_holy_sizzle, self.options)

    def throw_holy_grenade(self, x, y, ang):
        g = HolyGrenade(x, y, ang, fuse=1.6, radius=2.2, dmg=150)
        self.grenades.append(g)
        _play(self.snd_tick, self.options)

    # --------------------------------------------------------------
    def update(self, dt, player, enemies, game_map):
        # projectiles
        for p in list(self.projectiles):
            p.update(dt, enemies, game_map)
            if p.dead:
                self.projectiles.remove(p)
        # puddles
        for pu in list(self.puddles):
            pu.update(dt, enemies)
            if pu.dead:
                self.puddles.remove(pu)
        # grenades
        before = len(self.grenades)
        for g in list(self.grenades):
            alive_before = not g.dead
            g.update(dt, enemies, game_map)
            if g.dead:
                self.grenades.remove(g)
        after = len(self.grenades)
        if after < before:
            # an explosion happened
            _play(self.snd_explosion, self.options)

    def draw(self, screen, player, project_depth=480, fov=math.radians(70), tile_size=1.0):
        for p in self.projectiles:
            p.draw(screen, player, project_depth, fov, tile_size)
        for pu in self.puddles:
            pu.draw(screen, player, project_depth, fov, tile_size)
        for g in self.grenades:
            g.draw(screen, player, project_depth, fov, tile_size)
