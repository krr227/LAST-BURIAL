# -*- coding: utf-8 -*-
"""
enemy.py — Enemies, boss, pickups.
States: idle -> chase -> attack -> hit -> death
Weakness rules:
- Ghost: only takes damage from holy sources
- Vampire: weak vs silver musket
- Demon: weak vs holy AoE
- Gravear: boss with phases & add spawns
"""
import os, math, random, time
import pygame

SPRITES = os.path.join("assets", "sprites")
SFX = os.path.join("assets", "sfx")

def safe_load_image(path: str, size=None) -> pygame.Surface:
    try:
        img = pygame.image.load(path).convert_alpha()
        if size: img = pygame.transform.smoothscale(img, size)
        return img
    except Exception:
        size = size or (64, 64)
        surf = pygame.Surface(size, pygame.SRCALPHA)
        surf.fill((35, 30, 30, 255))
        pygame.draw.rect(surf, (230, 180, 60), surf.get_rect(), 3)
        return surf

def safe_load_sound(path: str):
    try:
        if not pygame.mixer.get_init():
            return None
        return pygame.mixer.Sound(path)
    except Exception:
        return None

def dist(a, b, x, y):
    return math.hypot(a - x, b - y)

class NPC:
    def __init__(self, x, y, img_idle, img_attack, img_hit, img_death, sfx_attack=None, sfx_death=None):
        self.x, self.y = float(x), float(y)
        self.img_idle = img_idle
        self.img_attack = img_attack
        self.img_hit = img_hit
        self.img_death = img_death
        self.sfx_attack = sfx_attack
        self.sfx_death = sfx_death

        self.health = 60
        self.dead = False
        self.cleanup_ready = False
        self.state = "idle"
        self.state_t = 0.0
        self.speed = 1.6
        self.attack_cool = 1.2
        self.attack_timer = random.uniform(0.0, self.attack_cool)
        self.range = 1.1
        self.hit_flash = 0.0

        self.kind = "npc"  # vampire/ghost/demon/boss

    def update(self, dt, player, weapon_mgr, game_map):
        if self.dead:
            self.state_t += dt
            if self.state_t > 1.5:
                self.cleanup_ready = True
            return
        self.state_t += dt
        self.attack_timer = max(0.0, self.attack_timer - dt)

        # simple chase
        dx = player.x - self.x
        dy = player.y - self.y
        d = math.hypot(dx, dy) + 1e-6
        if d > self.range:
            vx = (dx / d) * self.speed * dt
            vy = (dy / d) * self.speed * dt
            nx, ny = game_map.collide(self.x, self.y, self.x + vx, self.y + vy)
            self.x, self.y = nx, ny
            self.state = "chase"
        else:
            self.state = "attack"
            if self.attack_timer <= 0.0:
                player.take_damage(10)
                self.attack_timer = self.attack_cool
                if self.sfx_attack:
                    self._play(self.sfx_attack)

        # hit flash decay
        self.hit_flash = max(0.0, self.hit_flash - dt)

    def take_hit(self, dmg, tag=None):
        # override per subclass for immunities/weaknesses
        self.health -= int(max(0, dmg))
        self.hit_flash = 0.2
        if self.health <= 0:
            self.dead = True
            self.state = "death"
            self.state_t = 0.0
            if self.sfx_death:
                self._play(self.sfx_death)

    def draw_billboard(self, screen, player, project_depth, fov, tile_size, scale=1.0):
        # rudimentary billboard draw using distance scaling
        dx, dy = self.x - player.x, self.y - player.y
        ang = (math.atan2(dy, dx) - player.ang + math.tau) % math.tau
        # only draw if roughly in front
        if ang > math.pi and ang < math.tau - math.pi/8:
            return
        dist_to = max(0.0001, math.hypot(dx, dy))
        size = int( (tile_size * 1.2 / dist_to) * project_depth * scale )
        size = max(8, min(512, size))
        img = self.img_idle if self.state != "attack" else self.img_attack
        if self.dead:
            img = self.img_death
        if self.hit_flash > 0 and not self.dead:
            img = self.img_hit
        sprite = pygame.transform.smoothscale(img, (size, size))
        # screen X position (project)
        screen_x = int( (ang / player.fov) * (screen.get_width()/2) + screen.get_width()/2 )
        screen_y = screen.get_height()//2 + int((player.mouse_pitch)*80) + 40
        rect = sprite.get_rect(midbottom=(screen_x, screen_y))
        screen.blit(sprite, rect)

        # hp bar
        if not self.dead:
            w = int(size * 0.6)
            hp_ratio = max(0.0, self.health / 60.0)
            pygame.draw.rect(screen, (0,0,0), (rect.centerx - w//2, rect.top - 10, w, 5))
            pygame.draw.rect(screen, (200,30,30), (rect.centerx - w//2, rect.top - 10, int(w*hp_ratio), 5))

    def _play(self, snd):
        try:
            snd.set_volume(0.7)
            snd.play()
        except Exception:
            pass

# Specific types
class Vampire(NPC):
    def __init__(self, x, y):
        super().__init__(
            x, y,
            safe_load_image(os.path.join(SPRITES, "vampire_idle.png")),
            safe_load_image(os.path.join(SPRITES, "vampire_attack.png")),
            safe_load_image(os.path.join(SPRITES, "vampire_hit.png")),
            safe_load_image(os.path.join(SPRITES, "vampire_death.png")),
            safe_load_sound(os.path.join(SFX, "vampire_attack.wav")),
            safe_load_sound(os.path.join(SFX, "vampire_death.wav")),
        )
        self.kind = "vampire"
        self.speed = 2.2
        self.range = 1.2
        self.health = 80

    def take_hit(self, dmg, tag=None):
        # musket silver gets a multiplier
        if tag == "silver":
            dmg *= 1.8
        elif tag == "holy":
            dmg *= 1.2
        super().take_hit(dmg, tag)

class Ghost(NPC):
    def __init__(self, x, y):
        super().__init__(
            x, y,
            safe_load_image(os.path.join(SPRITES, "ghost_idle.png")),
            safe_load_image(os.path.join(SPRITES, "ghost_attack.png")),
            safe_load_image(os.path.join(SPRITES, "ghost_hit.png")),
            safe_load_image(os.path.join(SPRITES, "ghost_death.png")),
            safe_load_sound(os.path.join(SFX, "ghost_attack.wav")),
            safe_load_sound(os.path.join(SFX, "ghost_death.wav")),
        )
        self.kind = "ghost"
        self.speed = 1.8
        self.range = 1.0
        self.health = 70

    def take_hit(self, dmg, tag=None):
        # Ghosts immune to non-holy
        if tag != "holy":
            return
        super().take_hit(dmg, tag)

class Demon(NPC):
    def __init__(self, x, y):
        super().__init__(
            x, y,
            safe_load_image(os.path.join(SPRITES, "demon_idle.png")),
            safe_load_image(os.path.join(SPRITES, "demon_attack.png")),
            safe_load_image(os.path.join(SPRITES, "demon_hit.png")),
            safe_load_image(os.path.join(SPRITES, "demon_death.png")),
            safe_load_sound(os.path.join(SFX, "demon_attack.wav")),
            safe_load_sound(os.path.join(SFX, "demon_death.wav")),
        )
        self.kind = "demon"
        self.speed = 1.2
        self.range = 1.4
        self.health = 100

    def take_hit(self, dmg, tag=None):
        if tag == "holy_aoe":
            dmg *= 1.6
        super().take_hit(dmg, tag)

class GravearBoss(NPC):
    def __init__(self, x, y):
        super().__init__(
            x, y,
            safe_load_image(os.path.join(SPRITES, "boss_gravear.png")),
            safe_load_image(os.path.join(SPRITES, "boss_gravear.png")),
            safe_load_image(os.path.join(SPRITES, "boss_gravear.png")),
            safe_load_image(os.path.join(SPRITES, "boss_gravear.png")),
            None, None
        )
        self.kind = "boss"
        self.speed = 1.0
        self.range = 1.6
        self.health = 400
        self.phase = 1
        self.summon_timer = 4.0

    def update(self, dt, player, weapon_mgr, game_map):
        super().update(dt, player, weapon_mgr, game_map)
        # phases by health
        if self.health < 270 and self.phase == 1:
            self.phase = 2
        if self.health < 140 and self.phase == 2:
            self.phase = 3
        # summon adds
        self.summon_timer -= dt
        if self.summon_timer <= 0.0 and not self.dead:
            self.summon_timer = 6.5 if self.phase == 1 else (5.0 if self.phase == 2 else 3.5)
            # spawn mixture
            spawns = []
            if self.phase == 1:
                spawns = [("ghost", self.x+1.2, self.y), ("vampire", self.x-1.2, self.y)]
            elif self.phase == 2:
                spawns = [("demon", self.x+1.5, self.y+0.2), ("ghost", self.x-1.5, self.y-0.2)]
            else:
                spawns = [("demon", self.x+1.7, self.y), ("vampire", self.x-1.7, self.y)]
            game_map.request_spawns.extend(spawns)

    def take_hit(self, dmg, tag=None):
        # Alternate weaknesses per phase:
        # p1: holy better; p2: silver better; p3: holy aoe better
        if self.phase == 1:
            if tag == "holy": dmg *= 1.5
        elif self.phase == 2:
            if tag == "silver": dmg *= 1.5
        else:
            if tag in ("holy_aoe", "holy"): dmg *= 1.4
        super().take_hit(dmg, tag)

# Factory
class EnemyFactory:
    @staticmethod
    def make(kind, x, y):
        if kind == "vampire": return Vampire(x, y)
        if kind == "ghost": return Ghost(x, y)
        if kind == "demon": return Demon(x, y)
        if kind == "boss": return GravearBoss(x, y)
        return Vampire(x, y)  # fallback
