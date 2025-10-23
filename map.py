# -*- coding: utf-8 -*-
"""
map.py — Raycast-style world renderer, collision, stage logic (Story & Wave Arena).
Maps:
- graveyard (stage 1)
- minechapel (stage 2)
- monastery (stage 3)
- penitent (stage 4)
- catacomb_boss (final)
- wave_arena (endless mode)
"""
import os, math, random
import pygame

TEXTURES = os.path.join("assets", "textures")

def safe_load_image(path: str, size=None) -> pygame.Surface:
    try:
        img = pygame.image.load(path).convert()
        if size: img = pygame.transform.smoothscale(img, size)
        return img
    except Exception:
        size = size or (64, 64)
        surf = pygame.Surface(size)
        surf.fill((25, 25, 30))
        pygame.draw.rect(surf, (80, 80, 120), surf.get_rect(), 2)
        return surf

# Simple raycaster helper
class Raycaster:
    def __init__(self, grid, tex_wall, tex_floor, tex_ceil, tile=1.0):
        self.grid = grid
        self.W = len(grid[0])
        self.H = len(grid)
        self.tile = tile
        self.tex_wall = tex_wall
        self.tex_floor = tex_floor
        self.tex_ceil = tex_ceil

    def _cast_column(self, px, py, ang, fov, screen_h):
        # DDA on grid
        sin, cos = math.sin(ang), math.cos(ang)
        # unit step
        d = 0.0
        while d < 20.0:
            d += 0.02
            rx, ry = px + cos*d, py + sin*d
            gx, gy = int(rx), int(ry)
            if gx < 0 or gy < 0 or gx >= self.W or gy >= self.H:
                return d, True, 0.0
            if self.grid[gy][gx] == 1:
                # texture coordinate: use fractional part
                hitx = rx - gx
                hity = ry - gy
                # choose which face based on which side we entered more closely
                u = hitx if abs(hitx) > abs(hity) else hity
                u = abs(u)
                return d, False, u
        return 20.0, True, 0.0

    def draw(self, screen, player):
        w, h = screen.get_width(), screen.get_height()
        fov = player.fov
        px, py, pa = player.x, player.y, player.ang
        # clear with ceiling/floor colors
        screen.fill((10,10,14))
        # columns
        for x in range(w):
            ray_ang = (pa - fov/2.0) + (x / w) * fov
            dist, miss, u = self._cast_column(px, py, ray_ang, fov, h)
            # draw wall slice
            wall_h = int(h / max(0.0001, dist * math.cos(ray_ang - pa)))
            wall_h = max(1, min(h, wall_h))
            column = pygame.transform.smoothscale(self.tex_wall, (1, wall_h))
            screen.blit(column, (x, h//2 - wall_h//2 + int((player.mouse_pitch)*120)))

class StoryMapBase:
    is_wave = False
    has_boss_music = False
    prefer_catacomb_music = False

    def __init__(self, options):
        self.options = options
        self.grid = self._make_grid()
        self.ray = Raycaster(self.grid,
                             safe_load_image(os.path.join(TEXTURES, "wall_brick.jpg"), (1, 64)),
                             safe_load_image(os.path.join(TEXTURES, "floor_tile.jpg"), (64, 64)),
                             safe_load_image(os.path.join(TEXTURES, "ceiling_arch.jpg"), (64, 64)))
        self._spawn = (2.5, 2.5, 0.0)
        self.request_spawns = []

    def _make_grid(self):
        # default: small rectangle with some pillars
        W, H = 24, 18
        g = [[1 if x==0 or y==0 or x==W-1 or y==H-1 else 0 for x in range(W)] for y in range(H)]
        # inner obstacles
        for y in range(3, H-3, 3):
            for x in range(3, W-3, 5):
                g[y][x] = 1
        return g

    def player_spawn(self):
        return self._spawn

    def collide(self, x, y, nx, ny):
        # basic AABB radius
        r = 0.2
        if self.is_wall(nx, y): nx = x
        if self.is_wall(x, ny): ny = y
        return nx, ny

    def is_wall(self, x, y):
        gx, gy = int(x), int(y)
        if gx < 0 or gy < 0 or gy >= len(self.grid) or gx >= len(self.grid[0]):
            return True
        return self.grid[gy][gx] == 1

    def spawn_enemies(self, enemy_mod):
        # default: few enemies
        e = []
        for i in range(6):
            e.append(enemy_mod.EnemyFactory.make(random.choice(["vampire", "ghost", "demon"]),
                                                 random.randint(4, len(self.grid[0])-5),
                                                 random.randint(4, len(self.grid)-5)))
        return e

    def update(self, dt, player, weapon_mgr, enemies):
        # apply requested spawns (e.g., boss summons)
        if self.request_spawns:
            from enemy import EnemyFactory
            for kind, sx, sy in self.request_spawns:
                enemies.append(EnemyFactory.make(kind, sx, sy))
            self.request_spawns.clear()

    def is_cleared(self, enemies):
        return all(e.dead for e in enemies)

    def draw_world(self, screen, player):
        self.ray.draw(screen, player)

    def draw_sprites(self, screen, player, enemies, weapon_mgr):
        # sort by distance far->near to reduce overdraw issues
        things = []
        for e in enemies:
            d = (e.x - player.x)**2 + (e.y - player.y)**2
            things.append((d, e))
        for p in weapon_mgr.projectiles:
            d = (p.x - player.x)**2 + (p.y - player.y)**2
            things.append((d, p))
        for g in weapon_mgr.grenades:
            d = (g.x - player.x)**2 + (g.y - player.y)**2
            things.append((d, g))
        for pu in weapon_mgr.puddles:
            d = (pu.x - player.x)**2 + (pu.y - player.y)**2
            things.append((d, pu))
        things.sort(reverse=True, key=lambda t: t[0])
        for _, obj in things:
            if hasattr(obj, "draw_billboard"):
                obj.draw_billboard(screen, player, project_depth=480, fov=player.fov, tile_size=1.0)
            elif hasattr(obj, "draw"):
                obj.draw(screen, player, project_depth=480, fov=player.fov, tile_size=1.0)

class GraveyardMap(StoryMapBase):
    def _make_grid(self):
        W, H = 28, 22
        g = [[1 if x==0 or y==0 or x==W-1 or y==H-1 else 0 for x in range(W)] for y in range(H)]
        # graves layout
        for y in range(3, H-3, 2):
            for x in range(3, W-3, 3):
                if random.random() < 0.7:
                    g[y][x] = 1
        self._spawn = (2.5, H//2, 0.0)
        return g

class MineChapelMap(StoryMapBase):
    def _make_grid(self):
        W, H = 30, 22
        g = [[1 if x==0 or y==0 or x==W-1 or y==H-1 else 0 for x in range(W)] for y in range(H)]
        for x in range(4, W-4, 2):
            g[H//2][x] = 1
        self._spawn = (2.5, 2.5, 0.0)
        return g

class MonasteryMap(StoryMapBase):
    def _make_grid(self):
        W, H = 32, 24
        g = [[1 if x==0 or y==0 or x==W-1 or y==H-1 else 0 for x in range(W)] for y in range(H)]
        for y in range(3, H-3, 3):
            g[y][W//2] = 1
        self._spawn = (W-3.5, H-3.5, math.pi)
        return g

class PenitentFieldsMap(StoryMapBase):
    def _make_grid(self):
        W, H = 34, 26
        g = [[1 if x==0 or y==0 or x==W-1 or y==H-1 else 0 for x in range(W)] for y in range(H)]
        for x in range(4, W-4, 5):
            for y in range(4, H-4, 5):
                g[y][x] = 1
        self._spawn = (3.5, 3.5, 0.0)
        return g

class CatacombBossMap(StoryMapBase):
    has_boss_music = True
    def _make_grid(self):
        W, H = 26, 20
        g = [[1 if x==0 or y==0 or x==W-1 or y==H-1 else 0 for x in range(W)] for y in range(H)]
        # central arena ring
        for a in range(6, W-6):
            g[H//2-3][a] = 1
            g[H//2+3][a] = 1
        for b in range(H//2-3, H//2+4):
            g[b][6] = 1
            g[b][W-7] = 1
        self._spawn = (W//2, H//2+5, -math.pi/2)
        return g

    def spawn_enemies(self, enemy_mod):
        # boss only at start
        return [enemy_mod.EnemyFactory.make("boss", self._spawn[0], self._spawn[1]-4)]

class WaveArena(StoryMapBase):
    is_wave = True
    def __init__(self, options):
        super().__init__(options)
        self.wave = 1

    def _make_grid(self):
        W, H = 28, 20
        g = [[1 if x==0 or y==0 or x==W-1 or y==H-1 else 0 for x in range(W)] for y in range(H)]
        for i in range(6):
            g[random.randint(3, H-4)][random.randint(3, W-4)] = 1
        self._spawn = (W//2, H//2, 0.0)
        return g

    def spawn_enemies(self, enemy_mod):
        e = []
        n = min(6 + self.wave * 2, 30)
        kinds = ["vampire", "ghost", "demon"]
        for i in range(n):
            e.append(enemy_mod.EnemyFactory.make(random.choice(kinds),
                                                 random.randint(3, len(self.grid[0])-4),
                                                 random.randint(3, len(self.grid)-4)))
        return e

    def is_wave_clear(self, enemies):
        return all(e.dead for e in enemies)

    def next_wave(self, enemy_mod, player):
        self.wave += 1
        enemies = self.spawn_enemies(enemy_mod)
        # simple reward
        player.health = min(100, player.health + 15)
        player.armor = min(100, player.armor + 10)
        return enemies

# ----------------------------------------------------------------------
# Factory
# ----------------------------------------------------------------------
def make_map(map_id: str, options):
    if map_id == "graveyard":      return GraveyardMap(options)
    if map_id == "minechapel":     return MineChapelMap(options)
    if map_id == "monastery":      return MonasteryMap(options)
    if map_id == "penitent":       return PenitentFieldsMap(options)
    if map_id == "catacomb_boss":  return CatacombBossMap(options)
    if map_id == "wave_arena":     return WaveArena(options)
    return GraveyardMap(options)
