"""Romantic Christmas (Noel) animated ASCII background rendered with Pygame.

Pure ASCII character art layered over soft volumetric lighting, aurora borealis,
moonlit clouds, a frozen lake with shimmering reflections, a cozy snow-covered
cabin with curling hearth smoke, a couple resting under a warm Victorian streetlamp,
a twinkling grand Christmas tree, and multi-layer parallax snowfall.

Controls:
    H       Toggle poetic greeting & minimal control hint
    A       Cycle aurora intensity (Soft / Vivid / Off)
    W       Cycle winter breeze strength (Calm / Gentle / Brisk)
    S       Save a PNG screenshot in the current folder
    F / F11 Toggle fullscreen
    Esc / Q Quit
"""

from __future__ import annotations

import argparse
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime
import math
import os
import random
import sys
from typing import Dict, List, Optional, Tuple

import pygame

# ---------------------------------------------------------------------------
# Grid & Display Constants
# ---------------------------------------------------------------------------
COLS = 144
ROWS = 45
CELL_W = 9
CELL_H = 16
WIDTH = COLS * CELL_W    # 1296
HEIGHT = ROWS * CELL_H   # 720
FPS = 60

# Aspect ratio correction so circular shapes look round in rectangular cells
ASPECT = CELL_H / CELL_W  # ~1.778

Color = Tuple[int, int, int]


def clamp(val: float, lo: float, hi: float) -> float:
    return lo if val < lo else hi if val > hi else val


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_color(c1: Color, c2: Color, t: float) -> Color:
    t = clamp(t, 0.0, 1.0)
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def add_color(c1: Color, c2: Color, weight: float = 1.0) -> Color:
    return (
        min(255, int(c1[0] + c2[0] * weight)),
        min(255, int(c1[1] + c2[1] * weight)),
        min(255, int(c1[2] + c2[2] * weight)),
    )


# ---------------------------------------------------------------------------
# Fast Quantized Glyph Cache
# ---------------------------------------------------------------------------
class GlyphCache:
    """Caches colored monospace character surfaces quantized for smooth 60 FPS."""

    def __init__(self, font: pygame.font.Font, max_entries: int = 24000) -> None:
        self.font = font
        self.max_entries = max_entries
        self._cache: OrderedDict[Tuple[str, int, int, int], pygame.Surface] = OrderedDict()

    def get(self, ch: str, color: Color) -> pygame.Surface:
        # Step of 6 gives ~43 shades per channel, visually seamless while keeping cache small
        qr = max(0, min(255, (int(color[0]) // 6) * 6))
        qg = max(0, min(255, (int(color[1]) // 6) * 6))
        qb = max(0, min(255, (int(color[2]) // 6) * 6))
        key = (ch, qr, qg, qb)
        surf = self._cache.get(key)
        if surf is not None:
            self._cache.move_to_end(key)
            return surf

        rendered = self.font.render(ch, True, (qr, qg, qb))
        cell = pygame.Surface((CELL_W, CELL_H), pygame.SRCALPHA).convert_alpha()
        rx = (CELL_W - rendered.get_width()) // 2
        ry = (CELL_H - rendered.get_height()) // 2
        cell.blit(rendered, (rx, ry))

        if len(self._cache) >= self.max_entries:
            # Drop oldest 25% to avoid per-frame churn
            for _ in range(self.max_entries // 4):
                self._cache.popitem(last=False)
        self._cache[key] = cell
        return cell


# ---------------------------------------------------------------------------
# Scene Particles & Entities
# ---------------------------------------------------------------------------
@dataclass
class Star:
    x: int
    y: int
    char: str
    phase: float
    speed: float
    base_color: Color
    brightness: float


@dataclass
class Snowflake:
    x: float
    y: float
    vx: float
    vy: float
    layer: int          # 0=far, 1=mid, 2=near
    phase: float
    sway_amp: float
    char: str


@dataclass
class SmokePuff:
    x: float
    y: float
    vx: float
    vy: float
    age: float
    max_age: float
    char: str


@dataclass
class Ember:
    x: float
    y: float
    vy: float
    phase: float
    age: float
    max_age: float
    color: Color
    char: str


@dataclass
class ShootingStar:
    x: float
    y: float
    vx: float
    vy: float
    age: float
    duration: float


@dataclass
class Cloud:
    x: float
    y: int
    speed: float
    lines: Tuple[str, ...]


@dataclass
class Ornament:
    x: int
    y: int
    char: str
    color: Color
    phase: float
    speed: float


# ---------------------------------------------------------------------------
# Romantic Christmas ASCII Scene
# ---------------------------------------------------------------------------
class RomanticNoelScene:
    """Builds and animates the layered ASCII + volumetric lighting Noel scene."""

    MOON_X = 86.0
    MOON_Y = 7.0
    MOON_R = 6.2  # in horizontal cell units

    CABIN_X = 10
    CABIN_Y = 23

    LAMP_X = 47
    LAMP_Y = 26

    BENCH_X = 53
    BENCH_Y = 29

    TREE_X = 109
    TREE_TOP_Y = 17
    TREE_BASE_Y = 35

    LAKE_Y0 = 23
    LAKE_Y1 = 30

    def __init__(self, seed: int = 20261225) -> None:
        self.rng = random.Random(seed)
        self.time = 0.0
        self.aurora_mode = 1   # 0=off, 1=soft, 2=vivid
        self.breeze_mode = 1   # 0=calm, 1=gentle, 2=brisk
        self.show_hud = True
        self.hud_hint_timer = 7.0

        # Character grid buffers (row-major [y][x])
        self.chars: List[List[str]] = [[" "] * COLS for _ in range(ROWS)]
        self.colors: List[List[Color]] = [[(0, 0, 0)] * COLS for _ in range(ROWS)]
        self.glow_flags: List[List[bool]] = [[False] * COLS for _ in range(ROWS)]

        # Precompute terrain, tree, stars, clouds, snow, and static details
        self.mountain_y: List[int] = [19] * COLS
        self.pine_horizon: List[int] = [22] * COLS
        self.ground_y: List[int] = [36] * COLS
        self._build_terrain()

        self.stars: List[Star] = self._create_stars()
        self.clouds: List[Cloud] = self._create_clouds()
        self.snowflakes: List[Snowflake] = self._create_snow(210)
        self.smoke: List[SmokePuff] = []
        self.smoke_timer = 0.0
        self.embers: List[Ember] = []
        self.ember_timer = 0.0
        self.shooting_star: Optional[ShootingStar] = None
        self.next_shooting_star = 3.5

        self.tree_cells: List[Tuple[int, int, str, Color, bool]] = []
        self.ornaments: List[Ornament] = []
        self._build_christmas_tree()

        # Pre-render static background sky + static volumetric light halos once at init
        self.base_backdrop = self._build_base_backdrop().convert()
        # Tiny surfaces for dynamic aurora wash & circular bokeh bloom
        self.aurora_low = pygame.Surface((COLS // 2, 18)).convert()
        self.bloom_q = pygame.Surface((WIDTH // 4, HEIGHT // 4)).convert()
        self.bloom_eighth = pygame.Surface((WIDTH // 8, HEIGHT // 8)).convert()
        self._aurora_upscaled = pygame.Surface((WIDTH, 18 * CELL_H)).convert()
        self._bloom_upscaled = pygame.Surface((WIDTH, HEIGHT)).convert()

    # -----------------------------------------------------------------------
    # Procedural Terrain & Assets
    # -----------------------------------------------------------------------
    def _build_terrain(self) -> None:
        for x in range(COLS):
            nx = x / (COLS - 1)
            # Twin mountain flanks framing a moonlit central valley over the lake
            left_peak = 6.8 * math.exp(-((nx - 0.12) / 0.13) ** 2)
            right_peak = 5.0 * math.exp(-((nx - 0.94) / 0.08) ** 2)
            mid_ridge = 2.0 * math.exp(-((nx - 0.48) / 0.17) ** 2)
            tree_valley = 3.0 * math.exp(-((nx - 0.76) / 0.10) ** 2)
            crag = 0.85 * math.sin(x * 0.24) + 0.45 * math.cos(x * 0.59)
            my = int(round(20.6 - left_peak - right_peak - mid_ridge + tree_valley + crag * 0.5))
            self.mountain_y[x] = int(clamp(my, 13, 22))

            # Distant treeline along the lakeshore/foothills
            tree_wave = abs(math.sin(x * 0.43 + 0.5)) * 1.4 + (x % 3 == 0) * 0.6
            self.pine_horizon[x] = int(clamp(22.2 - tree_wave * 0.7, 20, 23))

            # Rolling foreground snowbanks (slightly dipped in center for lake view)
            bank = (
                35.8
                - 1.9 * math.exp(-((nx - 0.13) / 0.16) ** 2)
                + 1.1 * math.sin(nx * math.pi * 2.5 + 0.4)
                + 0.6 * math.cos(nx * math.pi * 5.0)
            )
            self.ground_y[x] = int(clamp(round(bank), 33, 38))

    def _create_stars(self) -> List[Star]:
        stars: List[Star] = []
        palette: List[Color] = [
            (230, 238, 255),
            (255, 240, 210),
            (205, 225, 255),
            (255, 218, 232),
        ]
        for _ in range(135):
            x = self.rng.randint(0, COLS - 1)
            y = self.rng.randint(0, 18)
            if y >= self.mountain_y[x] - 1:
                continue
            dx = x - self.MOON_X
            dy = (y - self.MOON_Y) * ASPECT
            if math.hypot(dx, dy) < self.MOON_R + 2.2:
                continue
            r = self.rng.random()
            if r < 0.58:
                ch = "."
                bright = self.rng.uniform(0.45, 0.85)
            elif r < 0.84:
                ch = "," if self.rng.random() < 0.4 else ":"
                bright = self.rng.uniform(0.55, 0.9)
            elif r < 0.96:
                ch = "+"
                bright = self.rng.uniform(0.75, 1.0)
            else:
                ch = "*"
                bright = 1.0
            stars.append(
                Star(
                    x=x,
                    y=y,
                    char=ch,
                    phase=self.rng.uniform(0.0, math.tau),
                    speed=self.rng.uniform(1.1, 3.2),
                    base_color=self.rng.choice(palette),
                    brightness=bright,
                )
            )
        return stars

    def _create_clouds(self) -> List[Cloud]:
        shapes = [
            (
                "     .---.  .--.    ",
                "  .-(     `'    )-. ",
                "   `-.__.-'`-.__.-' ",
            ),
            (
                "    .--.   .---.   ",
                " .-(    `-'     )-.",
                "  `-.__.' `-.__.-' ",
            ),
            (
                "   .---.   .--.  ",
                " .(     )-(    ).",
                "  `-.__.'`-.__.' ",
            ),
        ]
        return [
            Cloud(x=12.0, y=5, speed=0.65, lines=shapes[0]),
            Cloud(x=68.0, y=8, speed=0.45, lines=shapes[1]),
            Cloud(x=118.0, y=4, speed=0.55, lines=shapes[2]),
        ]

    def _create_snow(self, count: int) -> List[Snowflake]:
        flakes: List[Snowflake] = []
        for _ in range(count):
            layer = self.rng.choices([0, 1, 2], weights=[0.48, 0.34, 0.18])[0]
            if layer == 0:
                ch = self.rng.choice([".", ","])
                vy = self.rng.uniform(1.4, 2.3)
                sway = self.rng.uniform(0.3, 0.8)
            elif layer == 1:
                ch = self.rng.choice(["*", "+", "."])
                vy = self.rng.uniform(2.5, 3.8)
                sway = self.rng.uniform(0.8, 1.5)
            else:
                ch = self.rng.choice(["*", "o", "+"])
                vy = self.rng.uniform(3.9, 5.4)
                sway = self.rng.uniform(1.2, 2.2)
            flakes.append(
                Snowflake(
                    x=self.rng.uniform(0, COLS),
                    y=self.rng.uniform(0, ROWS),
                    vx=self.rng.uniform(-0.3, 0.3),
                    vy=vy,
                    layer=layer,
                    phase=self.rng.uniform(0, math.tau),
                    sway_amp=sway,
                    char=ch,
                )
            )
        return flakes

    def _build_christmas_tree(self) -> None:
        """Sculpt a lush, multi-tiered Christmas tree with frosted boughs & ornaments."""
        ornament_palette: List[Color] = [
            (255, 92, 112),   # Ruby rose
            (255, 214, 112),  # Warm champagne gold
            (255, 165, 200),  # Romantic blush pink
            (145, 228, 255),  # Ice crystal blue
            (255, 145, 84),   # Warm amber
        ]
        cx = self.TREE_X
        top_y = self.TREE_TOP_Y + 2  # row 19 starts pine tiers under crown star
        base_y = self.TREE_BASE_Y - 2  # row 33 leaves clean space for trunk & gift bows
        height = base_y - top_y + 1  # 15 rows

        for dy in range(height):
            y = top_y + dy
            progress = dy / (height - 1)
            # 4 overlapping pine tiers create classic scalloped Christmas tree silhouette
            tier_local = (dy % 4) / 3.0
            half_w = int(round(1.5 + progress * 13.5 + tier_local * 2.1))
            is_tier_bottom = (dy % 4 == 3) or (dy == height - 1)

            for dx in range(-half_w, half_w + 1):
                x = cx + dx
                rel = abs(dx) / max(1, half_w)

                # Choose edge vs interior pine needle character
                if dx == -half_w:
                    ch = "/"
                    is_snow = (dy % 4 <= 1) or (self.rng.random() < 0.45)
                elif dx == half_w:
                    ch = "\\"
                    is_snow = (dy % 4 <= 1) or (self.rng.random() < 0.45)
                elif is_tier_bottom and abs(dx) % 2 == 1:
                    ch = "^" if rel > 0.55 else "v"
                    is_snow = rel > 0.65
                else:
                    # Subtle garland spiral across tree
                    garland_wave = math.sin(dy * 0.85 + dx * 0.27)
                    if garland_wave > 0.85 and rel < 0.88:
                        ch = "*" if dx % 2 == 0 else "."
                        self.tree_cells.append((x, y, ch, (250, 212, 128), True))
                        continue

                    # Ornament placement (spaced so they look intentional, not cluttered)
                    if (
                        dy >= 2
                        and rel < 0.82
                        and ((dx + dy * 3) % 5 == 0)
                        and self.rng.random() < 0.65
                    ):
                        och = self.rng.choice(["o", "@", "+", "*"])
                        ocol = self.rng.choice(ornament_palette)
                        self.ornaments.append(
                            Ornament(
                                x=x,
                                y=y,
                                char=och,
                                color=ocol,
                                phase=self.rng.uniform(0, math.tau),
                                speed=self.rng.uniform(1.8, 4.2),
                            )
                        )
                        ch = "#"
                        is_snow = False
                    else:
                        ch = self.rng.choice(["#", "*", "^", '"', "%"])
                        is_snow = (dy % 4 == 0 and rel > 0.4) or (rel > 0.84 and self.rng.random() < 0.5)

                if is_snow:
                    col = lerp_color((182, 218, 236), (242, 249, 255), self.rng.uniform(0.3, 1.0))
                else:
                    core_col = (38, 108, 70)
                    tip_col = (68, 162, 98)
                    col = lerp_color(core_col, tip_col, rel * 0.85 + self.rng.uniform(0.0, 0.25))
                self.tree_cells.append((x, y, ch, col, False))

    def _build_base_backdrop(self) -> pygame.Surface:
        """Create midnight sky gradient with pre-baked soft volumetric light halos."""
        grad = pygame.Surface((1, HEIGHT))
        stops: List[Tuple[float, Color]] = [
            (0.00, (7, 9, 24)),      # Deep zenith midnight
            (0.26, (13, 17, 42)),    # Velvet indigo
            (0.47, (26, 24, 58)),    # Soft twilight plum near horizon
            (0.56, (16, 22, 46)),    # Frozen lake basin
            (0.80, (12, 16, 34)),    # Snowy night shadow
            (1.00, (8, 11, 24)),     # Foreground framing
        ]
        for py in range(HEIGHT):
            t = py / max(1, HEIGHT - 1)
            c = stops[-1][1]
            for i in range(len(stops) - 1):
                t0, c0 = stops[i]
                t1, c1 = stops[i + 1]
                if t0 <= t <= t1:
                    local_t = (t - t0) / max(1e-6, t1 - t0)
                    c = lerp_color(c0, c1, local_t)
                    break
            grad.set_at((0, py), c)
        backdrop = pygame.transform.smoothscale(grad, (WIDTH, HEIGHT))

        # Pre-bake static volumetric glows (moon, cabin, streetlamp, Christmas tree)
        halo_low = pygame.Surface((COLS, ROWS))
        halo_low.fill((0, 0, 0))
        for y in range(ROWS):
            for x in range(COLS):
                r, g, b = 0.0, 0.0, 0.0
                dm = math.hypot(x - self.MOON_X, (y - self.MOON_Y) * ASPECT)
                if dm < 24.0:
                    w = math.exp(-(dm * dm) / 76.0) * 0.44
                    r += 215 * w
                    g += 224 * w
                    b += 255 * w

                dc = math.hypot(x - (self.CABIN_X + 10), (y - (self.CABIN_Y + 8)) * ASPECT)
                if dc < 18.0:
                    w = math.exp(-(dc * dc) / 48.0) * 0.50
                    r += 255 * w
                    g += 168 * w
                    b += 72 * w

                dl = math.hypot(x - self.LAMP_X, (y - (self.LAMP_Y + 2)) * ASPECT)
                if dl < 17.0:
                    w = math.exp(-(dl * dl) / 42.0) * 0.54
                    r += 255 * w
                    g += 188 * w
                    b += 86 * w

                dt_star = math.hypot(x - self.TREE_X, (y - self.TREE_TOP_Y) * ASPECT)
                if dt_star < 12.0:
                    w = math.exp(-(dt_star * dt_star) / 26.0) * 0.50
                    r += 255 * w
                    g += 215 * w
                    b += 110 * w

                dt_body = math.hypot(x - self.TREE_X, (y - (self.TREE_TOP_Y + 10)) * ASPECT)
                if dt_body < 18.0:
                    w = math.exp(-(dt_body * dt_body) / 68.0) * 0.34
                    r += 245 * w
                    g += 175 * w
                    b += 115 * w

                if r > 1 or g > 1 or b > 1:
                    halo_low.set_at(
                        (x, y),
                        (min(255, int(r)), min(255, int(g)), min(255, int(b))),
                    )

        halo_full = pygame.transform.smoothscale(halo_low, (WIDTH, HEIGHT))
        backdrop.blit(halo_full, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        return backdrop

    # -----------------------------------------------------------------------
    # Update Simulation
    # -----------------------------------------------------------------------
    def update(self, dt: float) -> None:
        self.time += dt
        if self.hud_hint_timer > 0.0:
            self.hud_hint_timer = max(0.0, self.hud_hint_timer - dt)

        breeze_map = (0.15, 0.85, 2.2)
        wind = breeze_map[self.breeze_mode] + 0.35 * math.sin(self.time * 0.35)

        # Drift clouds slowly
        for cloud in self.clouds:
            cloud.x += (cloud.speed + wind * 0.25) * dt
            if cloud.x > COLS + 4:
                cloud.x = -24.0

        # Snowfall parallax
        for f in self.snowflakes:
            speed_scale = 0.72 + f.layer * 0.35
            sway = math.sin(self.time * (1.2 + f.layer * 0.4) + f.phase) * f.sway_amp
            f.x += (f.vx + wind * speed_scale + sway * 0.45) * dt
            f.y += f.vy * dt
            if f.y >= ROWS:
                f.y -= ROWS
                f.x = self.rng.uniform(0, COLS)
            if f.x < 0:
                f.x += COLS
            elif f.x >= COLS:
                f.x -= COLS

        # Cabin chimney smoke
        self.smoke_timer += dt
        if self.smoke_timer >= 0.34:
            self.smoke_timer = 0.0
            self.smoke.append(
                SmokePuff(
                    x=self.CABIN_X + 7.5 + self.rng.uniform(-0.3, 0.3),
                    y=self.CABIN_Y - 1.0,
                    vx=0.45 + wind * 0.55,
                    vy=self.rng.uniform(-1.55, -1.15),
                    age=0.0,
                    max_age=self.rng.uniform(4.8, 6.8),
                    char=self.rng.choice(["o", "O", "~", "."]),
                )
            )
        next_smoke: List[SmokePuff] = []
        for p in self.smoke:
            p.age += dt
            if p.age < p.max_age:
                p.x += (p.vx + math.sin(self.time * 1.6 + p.age) * 0.35) * dt
                p.y += p.vy * dt
                next_smoke.append(p)
        self.smoke = next_smoke

        # Romantic warm embers / breath sparkles rising near couple & tree
        self.ember_timer += dt
        if self.ember_timer >= 0.38:
            self.ember_timer = 0.0
            if self.rng.random() < 0.72:
                # Near the couple under the streetlamp
                ex = self.BENCH_X + self.rng.uniform(2.0, 9.0)
                ey = self.BENCH_Y + self.rng.uniform(-0.5, 1.5)
                col = self.rng.choice([(255, 175, 195), (255, 215, 145), (255, 145, 170)])
                ch = self.rng.choice([".", "*", "'"])
            else:
                # Near the Christmas tree
                ex = self.TREE_X + self.rng.uniform(-9.0, 9.0)
                ey = self.TREE_BASE_Y - self.rng.uniform(1.0, 9.0)
                col = self.rng.choice([(255, 224, 140), (255, 185, 210)])
                ch = self.rng.choice([".", "*"])
            self.embers.append(
                Ember(
                    x=ex,
                    y=ey,
                    vy=self.rng.uniform(-1.1, -0.55),
                    phase=self.rng.uniform(0, math.tau),
                    age=0.0,
                    max_age=self.rng.uniform(2.2, 3.6),
                    color=col,
                    char=ch,
                )
            )
        next_embers: List[Ember] = []
        for e in self.embers:
            e.age += dt
            if e.age < e.max_age:
                e.x += math.sin(self.time * 2.2 + e.phase) * 0.45 * dt
                e.y += e.vy * dt
                next_embers.append(e)
        self.embers = next_embers

        # Shooting star
        if self.shooting_star is None:
            self.next_shooting_star -= dt
            if self.next_shooting_star <= 0.0:
                start_x = self.rng.uniform(18, 86)
                start_y = self.rng.uniform(1.5, 6.0)
                self.shooting_star = ShootingStar(
                    x=start_x,
                    y=start_y,
                    vx=self.rng.uniform(32.0, 44.0),
                    vy=self.rng.uniform(6.5, 10.5),
                    age=0.0,
                    duration=self.rng.uniform(0.85, 1.2),
                )
                self.next_shooting_star = self.rng.uniform(6.0, 12.0)
        else:
            self.shooting_star.age += dt
            self.shooting_star.x += self.shooting_star.vx * dt
            self.shooting_star.y += self.shooting_star.vy * dt
            if self.shooting_star.age >= self.shooting_star.duration:
                self.shooting_star = None

    # -----------------------------------------------------------------------
    # Grid Helpers
    # -----------------------------------------------------------------------
    def _clear_grid(self) -> None:
        for y in range(ROWS):
            row_c = self.chars[y]
            row_col = self.colors[y]
            row_g = self.glow_flags[y]
            for x in range(COLS):
                row_c[x] = " "
                row_col[x] = (0, 0, 0)
                row_g[x] = False

    def _put(self, x: int, y: int, ch: str, color: Color, glow: bool = False) -> None:
        if 0 <= x < COLS and 0 <= y < ROWS:
            self.chars[y][x] = ch
            self.colors[y][x] = color
            self.glow_flags[y][x] = glow

    def _put_text(self, x: int, y: int, text: str, color: Color, glow: bool = False) -> None:
        for i, ch in enumerate(text):
            if ch != " ":
                self._put(x + i, y, ch, color, glow)

    # -----------------------------------------------------------------------
    # Scene Layer Compositors
    # -----------------------------------------------------------------------
    def _aurora_sample(self, x: int, y: int) -> Tuple[float, Color]:
        """Return (intensity 0..1, rgb) for the aurora ribbon at cell (x, y)."""
        if self.aurora_mode == 0 or y > 16:
            return 0.0, (0, 0, 0)
        t = self.time * 0.42
        nx = x / COLS
        # Two intertwined gentle ribbons
        band1_y = 6.2 + 2.2 * math.sin(nx * 5.2 + t) + 1.1 * math.cos(nx * 10.4 - t * 0.7)
        band2_y = 9.0 + 1.8 * math.sin(nx * 4.1 - t * 0.8 + 1.3)

        d1 = abs(y - band1_y)
        d2 = abs(y - band2_y)
        i1 = math.exp(-(d1 * d1) / 3.4) * (0.65 + 0.35 * math.sin(nx * 9.0 + t * 1.4))
        i2 = math.exp(-(d2 * d2) / 4.2) * (0.60 + 0.40 * math.cos(nx * 7.5 - t * 1.1))

        # Curtain vertical fade
        fade = clamp(1.0 - abs(nx - 0.5) * 1.25, 0.15, 1.0)
        strength = (i1 + i2 * 0.8) * fade
        if self.aurora_mode == 1:
            strength *= 0.72
        else:
            strength *= 1.05

        c_teal = (62, 224, 185)
        c_violet = (158, 112, 245)
        c_rose = (232, 128, 182)
        mix = 0.5 + 0.5 * math.sin(nx * 6.0 + t * 0.9)
        base = lerp_color(c_teal, c_violet, mix)
        if i2 > i1 * 0.85:
            base = lerp_color(base, c_rose, 0.42)
        return clamp(strength, 0.0, 1.0), base

    def _draw_sky_and_aurora(self) -> None:
        # Stars
        for s in self.stars:
            twinkle = 0.55 + 0.45 * math.sin(self.time * s.speed + s.phase)
            lum = s.brightness * twinkle
            col = (
                int(s.base_color[0] * lum),
                int(s.base_color[1] * lum),
                int(s.base_color[2] * lum),
            )
            self._put(s.x, s.y, s.char, col, glow=(s.char in ("*", "+") and twinkle > 0.82))

        # Aurora ASCII shimmer over sky (airy silk wisps; smooth light carries the glow)
        if self.aurora_mode > 0:
            for y in range(1, 15):
                for x in range(COLS):
                    if y >= self.mountain_y[x] - 1:
                        continue
                    dx = x - self.MOON_X
                    dy = (y - self.MOON_Y) * ASPECT
                    if math.hypot(dx, dy) < self.MOON_R + 1.8:
                        continue
                    strength, col = self._aurora_sample(x, y)
                    if strength < 0.34:
                        continue
                    # Delicate scattered wisps; don't overwrite stars
                    if self.chars[y][x] != " ":
                        continue
                    shimmer = 0.5 + 0.5 * math.sin(x * 0.72 - self.time * 2.0 + y * 1.1)
                    hash_pick = (x * 13 + y * 29) % 7
                    if strength > 0.70 and shimmer > 0.65 and hash_pick in (0, 3):
                        ch = "~"
                    elif strength > 0.50 and shimmer > 0.58 and hash_pick in (1, 4):
                        ch = "'" if (x + y) % 2 == 0 else "."
                    elif shimmer > 0.72 and hash_pick == 2:
                        ch = "."
                    else:
                        continue
                    dim = 0.45 + 0.45 * strength
                    acol = (int(col[0] * dim), int(col[1] * dim), int(col[2] * dim))
                    self._put(x, y, ch, acol, glow=(strength > 0.66))

        # Shooting star
        if self.shooting_star is not None:
            st = self.shooting_star
            life = 1.0 - (st.age / st.duration)
            head_col = lerp_color((140, 170, 240), (255, 248, 225), life)
            self._put(int(round(st.x)), int(round(st.y)), "*", head_col, glow=True)
            for k in range(1, 7):
                tx = int(round(st.x - st.vx * 0.025 * k))
                ty = int(round(st.y - st.vy * 0.025 * k))
                fade = max(0.0, life * (1.0 - k / 7.0))
                if fade > 0.1:
                    tcol = (int(220 * fade), int(230 * fade), int(255 * fade))
                    self._put(tx, ty, "-" if k < 3 else ".", tcol, glow=(k < 2))

    def _draw_moon_and_clouds(self) -> None:
        # Soft lunar corona + sculpted full moon
        y_min = max(0, int(self.MOON_Y - 7))
        y_max = min(ROWS - 1, int(self.MOON_Y + 7))
        x_min = max(0, int(self.MOON_X - 13))
        x_max = min(COLS - 1, int(self.MOON_X + 13))

        for y in range(y_min, y_max + 1):
            for x in range(x_min, x_max + 1):
                dx = x - self.MOON_X
                dy = (y - self.MOON_Y) * ASPECT
                dist = math.hypot(dx, dy)

                if dist <= self.MOON_R:
                    # Aspect-normalized sphere coordinates
                    nx = dx / self.MOON_R
                    ny = dy / self.MOON_R
                    r2 = nx * nx + ny * ny
                    nz = math.sqrt(max(0.0, 1.0 - r2))
                    # Gentle crater modulation
                    crater = (
                        math.sin(nx * 4.8 + 0.7) * math.cos(ny * 4.2 - 0.4)
                        + 0.5 * math.sin((nx + ny) * 7.1)
                    )
                    shade = clamp(0.65 * nz + 0.25 + crater * 0.14, 0.0, 1.0)
                    if dist > self.MOON_R - 0.85:
                        ch = "." if ny < 0 else ":"
                        col = (242, 238, 224)
                    elif shade > 0.78:
                        ch = "@"
                        col = (255, 250, 232)
                    elif shade > 0.62:
                        ch = "O"
                        col = (246, 242, 226)
                    elif shade > 0.46:
                        ch = "o"
                        col = (224, 226, 232)
                    else:
                        ch = ":"
                        col = (196, 204, 220)
                    # Static halo already baked in base_backdrop; skip per-cell bloom box
                    self._put(x, y, ch, col, glow=False)
                elif dist <= self.MOON_R + 2.4:
                    # Delicate corona dust
                    if (x * 7 + y * 13) % 5 == 0:
                        pulse = 0.75 + 0.25 * math.sin(self.time * 1.1 + x * 0.3)
                        col = (int(145 * pulse), int(155 * pulse), int(190 * pulse))
                        self._put(x, y, ".", col, glow=False)

        # Drifting clouds gently lit by moonlight
        for cloud in self.clouds:
            cx0 = int(round(cloud.x))
            for dy, line in enumerate(cloud.lines):
                y = cloud.y + dy
                if y >= 17:
                    continue
                for dx, ch in enumerate(line):
                    if ch == " ":
                        continue
                    x = cx0 + dx
                    if not (0 <= x < COLS):
                        continue
                    dist_moon = math.hypot(x - self.MOON_X, (y - self.MOON_Y) * ASPECT)
                    moon_lit = clamp(1.0 - (dist_moon - 4.0) / 22.0, 0.0, 1.0)
                    col = lerp_color((72, 82, 122), (218, 224, 242), moon_lit)
                    # Partially veil moon edges softly
                    if dist_moon < self.MOON_R - 0.5:
                        col = lerp_color((236, 235, 226), (175, 185, 210), 0.35)
                    self._put(x, y, ch, col, glow=(moon_lit > 0.75))

    def _draw_mountains_and_horizon(self) -> None:
        for x in range(COLS):
            peak_y = self.mountain_y[x]
            base_y = self.pine_horizon[x]
            prev_y = self.mountain_y[max(0, x - 1)]
            next_y = self.mountain_y[min(COLS - 1, x + 1)]
            slope = next_y - prev_y

            for y in range(peak_y, base_y + 1):
                dy = y - peak_y
                # Moon is on the right (x=108), so right-facing slopes catch silver moonlight
                moon_side = slope > 0 or x > 76
                if dy == 0:
                    if prev_y > peak_y and next_y > peak_y:
                        ch = "^"
                    elif slope < 0:
                        ch = "/"
                    elif slope > 0:
                        ch = "\\"
                    else:
                        ch = "-" if (x % 2 == 0) else "."
                    col = (205, 222, 248) if moon_side else (142, 162, 206)
                elif dy == 1:
                    ch = "*" if (x + y) % 4 == 0 else (":" if moon_side else ".")
                    col = (158, 180, 218) if moon_side else (88, 108, 152)
                else:
                    ch = ":" if (x + y) % 3 == 0 else "."
                    col = (94, 114, 158) if moon_side else (52, 68, 108)
                self._put(x, y, ch, col)

            # Distant pine forest silhouette along the shoreline
            for y in range(base_y, self.LAKE_Y0):
                ch = "^" if (y == base_y and x % 2 == 0) else ("|" if (x % 3 == 0) else "#")
                col = (26, 46, 62) if (x % 2 == 0) else (20, 38, 54)
                self._put(x, y, ch, col)

    def _draw_frozen_lake(self) -> None:
        lake_left = 26
        lake_right = 118
        for y in range(self.LAKE_Y0, self.LAKE_Y1 + 1):
            depth = (y - self.LAKE_Y0) / max(1, self.LAKE_Y1 - self.LAKE_Y0)
            for x in range(COLS):
                if x < lake_left or x > lake_right:
                    # Snowy forested slopes flanking the lake
                    ch = "^" if (x + y * 3) % 5 == 0 else ("." if (x + y) % 2 == 0 else " ")
                    col = (44, 78, 86) if ch == "^" else (112, 132, 170)
                    if ch != " ":
                        self._put(x, y, ch, col)
                    continue

                # Shoreline edge snow
                if y == self.LAKE_Y0 and (x < lake_left + 3 or x > lake_right - 3):
                    self._put(x, y, "~", (158, 178, 212))
                    continue

                ripple = math.sin(x * 0.52 + self.time * 1.9 + y * 1.7)
                wave = math.cos(x * 0.25 - self.time * 1.2 + y * 0.9)

                # Base frozen-water color (avoid adjacent '~' runs so ripples look silky)
                col = lerp_color((24, 42, 74), (36, 58, 96), depth)
                if ripple > 0.55 and (x % 2 == 0):
                    ch = "-"
                elif wave > 0.72 and (x % 3 == 0):
                    ch = "~"
                elif (x + y) % 5 == 0:
                    ch = "."
                else:
                    ch = " "

                # 1) Moon shimmer column on the lake
                moon_sway = math.sin(self.time * 2.4 + y * 1.4) * (1.2 + depth * 1.6)
                moon_dx = abs(x - (self.MOON_X + moon_sway))
                moon_band = 3.2 + depth * 2.8
                if moon_dx < moon_band and (ripple > -0.15 or moon_dx < 1.3):
                    intensity = clamp(1.0 - moon_dx / moon_band, 0.0, 1.0)
                    ch = "=" if intensity > 0.65 else ("-" if intensity > 0.35 else ".")
                    col = lerp_color(col, (245, 240, 218), intensity * 0.85)
                    self._put(x, y, ch, col, glow=False)
                    continue

                # 2) Aurora reflection in center of lake
                if self.aurora_mode > 0 and 40 <= x <= 96:
                    a_str, a_col = self._aurora_sample(x, int(10 - depth * 4))
                    if a_str > 0.28 and ripple > 0.05:
                        col = lerp_color(col, a_col, a_str * 0.42)
                        if ch == " ":
                            ch = "-" if ripple > 0.5 else ":"

                # 3) Warm cabin & streetlamp reflection on left half of lake
                lamp_dx = abs(x - self.LAMP_X)
                if lamp_dx < 5.5 and y >= self.LAKE_Y0 + 2 and ripple > 0.0:
                    w_int = clamp(1.0 - lamp_dx / 5.5, 0.0, 1.0) * depth
                    col = lerp_color(col, (255, 194, 102), w_int * 0.68)
                    ch = "=" if (w_int > 0.45 and x % 2 == 0) else "-"

                # 4) Christmas tree reflection on right-ish lake edge
                tree_dx = abs(x - (self.TREE_X - 4))
                if tree_dx < 6.0 and y >= self.LAKE_Y0 + 2 and ripple > 0.1:
                    t_int = clamp(1.0 - tree_dx / 6.0, 0.0, 1.0) * depth
                    t_col = (255, 178, 120) if (x + int(self.time * 2)) % 3 else (120, 225, 175)
                    col = lerp_color(col, t_col, t_int * 0.52)
                    if ch == " ":
                        ch = ":"

                if ch != " ":
                    self._put(x, y, ch, col)

    def _draw_snowground_and_pines(self) -> None:
        # Distant small pines behind cabin (left) and right edge
        side_pines = [
            (3, 25, 5),
            (36, 26, 4),
            (131, 24, 6),
            (139, 26, 5),
        ]
        for px, py, ph in side_pines:
            for row in range(ph):
                y = py + row
                hw = row
                for dx in range(-hw, hw + 1):
                    if dx == -hw:
                        ch = "/"
                    elif dx == hw:
                        ch = "\\"
                    else:
                        ch = "^" if row % 2 == 0 else "#"
                    is_snow = row <= 1 or abs(dx) == hw
                    col = (205, 222, 244) if is_snow else (30, 68, 56)
                    self._put(px + dx, y, ch, col)
            self._put(px, py + ph, "|", (96, 68, 52))

        # Snowy terrain surface from LAKE_Y1+1 to bottom
        for x in range(COLS):
            top = max(self.LAKE_Y1 + 1, self.ground_y[x] - 4)
            for y in range(top, ROWS):
                # Warm light falloff from cabin, streetlamp, and Christmas tree
                d_cabin = math.hypot(x - (self.CABIN_X + 10), (y - 34) * ASPECT)
                d_lamp = math.hypot(x - self.LAMP_X, (y - 34) * ASPECT)
                d_tree = math.hypot(x - self.TREE_X, (y - 35) * ASPECT)

                warm_cabin = clamp(1.0 - d_cabin / 18.0, 0.0, 1.0)
                warm_lamp = clamp(1.0 - d_lamp / 15.0, 0.0, 1.0)
                warm_tree = clamp(1.0 - d_tree / 17.0, 0.0, 1.0)
                warm = max(warm_cabin * 0.72, warm_lamp * 0.92, warm_tree * 0.78)

                base_snow = lerp_color((148, 172, 212), (206, 222, 246), 1.0 - (y - top) / 14.0)
                lit_snow = lerp_color(base_snow, (255, 212, 146), warm * 0.75)

                # Rolling ridge contour line & soft snow texture (avoid ruler-flat line)
                ridge_y = self.ground_y[x]
                if y == ridge_y and (x % 3 != 1):
                    ch = "." if (x % 4 == 0) else ("-" if (x % 5 == 0) else "_")
                    self._put(x, y, ch, lit_snow)
                elif y == ridge_y + 4 and (x % 7 == 0):
                    self._put(x, y, "-", lerp_color(lit_snow, (95, 118, 164), 0.35))
                elif y > ridge_y and (x * 11 + y * 7) % 19 == 0:
                    self._put(x, y, ".", lerp_color(lit_snow, (235, 242, 255), 0.4))
                elif y < ridge_y and (x * 5 + y * 3) % 15 == 0:
                    self._put(x, y, ",", lerp_color(lit_snow, (120, 142, 185), 0.4))

        # Cozy snowy footpath with soft footprints from cabin door to bench & tree
        for x in range(21, 95, 3):
            path_y = int(round(35.8 + 0.7 * math.sin((x - 20) * 0.1)))
            if 44 <= x <= 64:
                continue  # covered by streetlamp & bench snow
            ch = "." if (x // 3) % 2 == 0 else ","
            self._put(x, path_y, ch, (118, 136, 174))

    def _draw_cabin(self) -> None:
        """Draw a cozy snow-laden timber cabin with flickering windows & smoke."""
        x0 = self.CABIN_X
        y0 = self.CABIN_Y
        flicker = 0.86 + 0.14 * math.sin(self.time * 6.5) * math.cos(self.time * 4.1)
        win_col = (
            int(255 * flicker),
            int(196 * flicker),
            int(92 * flicker),
        )
        roof_snow = (232, 242, 255)
        roof_edge = (182, 206, 236)
        wood_wall = (138, 88, 60)
        wood_dark = (96, 60, 42)
        door_col = (165, 102, 64)
        icicle_col = (185, 228, 252)

        # Animated rising hearth smoke
        for p in self.smoke:
            life = 1.0 - p.age / p.max_age
            c = int(195 * life + 35)
            col = lerp_color((90, 104, 138), (c, c + 6, min(255, c + 20)), life)
            ch = p.char if life > 0.45 else "."
            self._put(int(round(p.x)), int(round(p.y)), ch, col)

        # Chimney
        self._put_text(x0 + 6, y0 + 0, "|##|", (124, 108, 118))
        self._put_text(x0 + 5, y0 + 1, "_|##|_", (140, 122, 130))

        # Snow-capped gable roof (overhangs walls x0+2..x0+16 cleanly from x0+1..x0+17)
        roof_rows = [
            (5, "/******\\"),
            (4, "/********\\"),
            (3, "/**********\\"),
            (2, "/.*.***.**.*.\\"),
            (1, "/_______________\\"),
        ]
        for idx, (offset, txt) in enumerate(roof_rows):
            ry = y0 + 2 + idx
            for i, ch in enumerate(txt):
                if ch in ("/", "\\", "_"):
                    col = roof_edge
                elif ch == ".":
                    col = (206, 224, 246)
                else:
                    col = roof_snow
                self._put(x0 + offset + i, ry, ch, col)

        # Hanging icicles under outer eaves (outside the cabin walls)
        for ix in (1, 17):
            self._put(x0 + ix, y0 + 7, "v", icicle_col)

        # Log cabin body (exact width x0+2 .. x0+16)
        # Row 7: upper wall + glowing windows + hanging porch lantern
        self._put(x0 + 2, y0 + 7, "|", wood_wall)
        self._put_text(x0 + 4, y0 + 7, "[##]", win_col, glow=True)
        self._put_text(x0 + 10, y0 + 7, "[##]", win_col, glow=True)
        self._put(x0 + 16, y0 + 7, "|", wood_wall)
        self._put(x0 + 18, y0 + 7, "-", wood_dark)
        self._put(x0 + 19, y0 + 7, "o", (255, 210, 110), glow=True)  # porch lantern

        # Row 8: lower half of windows
        self._put(x0 + 2, y0 + 8, "|", wood_wall)
        self._put_text(x0 + 4, y0 + 8, "[++]", win_col, glow=True)
        self._put_text(x0 + 10, y0 + 8, "[++]", win_col, glow=True)
        self._put(x0 + 16, y0 + 8, "|", wood_wall)

        # Row 9: mid timber beam & door top
        self._put(x0 + 2, y0 + 9, "|", wood_wall)
        self._put_text(x0 + 4, y0 + 9, "__", wood_dark)
        self._put_text(x0 + 10, y0 + 9, "__", wood_dark)
        self._put(x0 + 16, y0 + 9, "|", wood_wall)

        # Row 10: arched cozy door + side window
        self._put(x0 + 2, y0 + 10, "|", wood_wall)
        self._put_text(x0 + 4, y0 + 10, "|..|", door_col)
        self._put_text(x0 + 10, y0 + 10, "[++]", win_col, glow=True)
        self._put(x0 + 16, y0 + 10, "|", wood_wall)

        # Row 11: foundation & doorknob (exact columns x0+2..x0+16)
        self._put_text(x0 + 2, y0 + 11, "|_|", wood_wall)
        self._put(x0 + 5, y0 + 11, "o", (255, 215, 115), glow=True)
        self._put_text(x0 + 6, y0 + 11, "_|________|", wood_wall)
        # Warm snow drift in front of cabin
        self._put_text(x0 + 1, y0 + 12, ".'-.'-.'-.'-.'-.'", (236, 216, 178))

    def _draw_streetlamp_and_couple(self) -> None:
        """Draw a Victorian streetlamp and a romantic couple sitting close on a bench."""
        lx = self.LAMP_X
        ly = self.LAMP_Y
        pulse = 0.90 + 0.10 * math.sin(self.time * 2.8)
        lamp_core = (int(255 * pulse), int(226 * pulse), int(142 * pulse))
        iron = (78, 86, 108)
        iron_lit = (158, 138, 118)

        # Ornate Victorian streetlamp
        self._put_text(lx - 1, ly + 0, ".-.", iron_lit)
        self._put(lx - 2, ly + 1, "(", iron_lit)
        self._put(lx, ly + 1, "*", lamp_core, glow=True)
        self._put(lx + 2, ly + 1, ")", iron_lit)
        self._put_text(lx - 1, ly + 2, "'-'", iron_lit)
        for dy in range(3, 8):
            self._put(lx, ly + dy, "|", iron if dy > 4 else iron_lit)
        self._put_text(lx - 1, ly + 8, "_|_", iron)

        # Cozy snowy bench + romantic couple leaning together
        bx = self.BENCH_X
        by = self.BENCH_Y

        # Couple heads leaning gently together, watching the lake & aurora
        self._put(bx + 4, by + 0, "o", (245, 212, 195))  # Left partner
        self._put(bx + 6, by + 0, "o", (248, 216, 200))  # Right partner

        # Warm winter coats & shared scarf
        self._put(bx + 2, by + 1, "/", (118, 136, 178))
        self._put(bx + 3, by + 1, "(", (118, 136, 178))
        self._put(bx + 4, by + 1, "#", (92, 112, 158))   # Coat A (midnight blue)
        self._put(bx + 5, by + 1, "~", (235, 115, 130))  # Shared crimson-rose scarf
        self._put(bx + 6, by + 1, "#", (182, 82, 104))   # Coat B (warm burgundy)
        self._put(bx + 7, by + 1, ")", (198, 98, 118))
        self._put(bx + 8, by + 1, "\\", (198, 98, 118))

        # Bench backrest & seated coats
        bench_wood = (146, 98, 68)
        bench_snow = (232, 224, 210)
        self._put_text(bx + 1, by + 2, "_|_", bench_wood)
        self._put_text(bx + 4, by + 2, "##", (84, 102, 146))
        self._put_text(bx + 6, by + 2, "##", (168, 76, 96))
        self._put_text(bx + 8, by + 2, "_|_", bench_wood)

        # Bench seat & legs
        self._put(bx + 0, by + 3, "[", bench_snow)
        self._put_text(bx + 1, by + 3, "==========", bench_wood)
        self._put(bx + 11, by + 3, "]", bench_snow)
        self._put(bx + 1, by + 4, "|", bench_wood)
        self._put_text(bx + 4, by + 4, "||", (72, 82, 112))
        self._put_text(bx + 7, by + 4, "||", (115, 62, 76))
        self._put(bx + 10, by + 4, "|", bench_wood)
        self._put_text(bx + 0, by + 5, ".-^-.-^-.-^.", (244, 220, 178))

        # Rising warm breath / romantic spark embers
        for e in self.embers:
            life = 1.0 - e.age / e.max_age
            alpha = math.sin(life * math.pi)
            if alpha > 0.15:
                col = (
                    int(e.color[0] * alpha),
                    int(e.color[1] * alpha),
                    int(e.color[2] * alpha),
                )
                self._put(int(round(e.x)), int(round(e.y)), e.char, col, glow=(alpha > 0.55))

    def _draw_christmas_tree(self) -> None:
        """Draw the grand Christmas tree, pulsing star, twinkling ornaments & gifts."""
        cx = self.TREE_X
        ty = self.TREE_TOP_Y

        # Draw pine boughs and garlands
        for x, y, ch, col, is_garland in self.tree_cells:
            if is_garland:
                shimmer = 0.78 + 0.22 * math.sin(self.time * 2.5 + x * 0.4 + y * 0.3)
                gcol = (int(col[0] * shimmer), int(col[1] * shimmer), int(col[2] * shimmer))
                self._put(x, y, ch, gcol, glow=(shimmer > 0.9))
            else:
                self._put(x, y, ch, col, glow=False)

        # Twinkling ornaments
        for o in self.ornaments:
            twinkle = 0.54 + 0.46 * math.sin(self.time * o.speed + o.phase)
            col = (
                int(o.color[0] * twinkle),
                int(o.color[1] * twinkle),
                int(o.color[2] * twinkle),
            )
            self._put(o.x, o.y, o.char, col, glow=(twinkle > 0.72))

        # Crown Golden Star
        star_pulse = 0.82 + 0.18 * math.sin(self.time * 3.4)
        star_core = (255, 242, 165)
        star_ray = (int(255 * star_pulse), int(208 * star_pulse), int(98 * star_pulse))
        self._put(cx - 2, ty - 1, "\\", star_ray, glow=True)
        self._put(cx, ty - 1, "|", star_ray, glow=True)
        self._put(cx + 2, ty - 1, "/", star_ray, glow=True)
        self._put_text(cx - 2, ty, "--*--", star_core, glow=True)
        self._put(cx, ty, "*", (255, 252, 220), glow=True)
        self._put(cx - 2, ty + 1, "/", star_ray, glow=True)
        self._put(cx, ty + 1, "|", star_ray, glow=True)
        self._put(cx + 2, ty + 1, "\\", star_ray, glow=True)

        # Trunk (starts cleanly at row 34 right under pine tier row 33)
        by = self.TREE_BASE_Y
        self._put_text(cx - 2, by - 1, "|###|", (112, 74, 52))
        self._put_text(cx - 2, by + 0, "|###|", (96, 62, 44))

        # Wrapped gifts nestled under the tree (bows on by-1..by, boxes on by..by+1)
        gifts = [
            (cx - 9, by + 0, "[=]", (218, 68, 88), (255, 218, 120)),
            (cx - 5, by + 1, "[+]", (64, 158, 118), (255, 232, 165)),
            (cx + 4, by + 1, "[#]", (226, 172, 68), (232, 78, 96)),
            (cx + 8, by + 0, "[*]", (166, 102, 212), (255, 228, 175)),
        ]
        for gx, gy, box, box_col, ribbon_col in gifts:
            self._put(gx, gy, box[0], box_col)
            self._put(gx + 1, gy, box[1], ribbon_col, glow=True)
            self._put(gx + 2, gy, box[2], box_col)
            self._put(gx + 1, gy - 1, "^", ribbon_col)

        # Soft golden snow rim under tree
        self._put_text(cx - 11, by + 2, ".-*-.-*-.-*-.-*-.-*-.-.", (236, 214, 172))

    def _draw_foreground_framing(self) -> None:
        # Subtle pine branches in bottom corners for depth framing
        left_boughs = [
            (0, ROWS - 4, "\\\\"),
            (0, ROWS - 3, "#\\\\\\"),
            (0, ROWS - 2, "##*\\\\"),
            (0, ROWS - 1, "###*#*\\"),
        ]
        right_boughs = [
            (COLS - 2, ROWS - 4, "//"),
            (COLS - 4, ROWS - 3, "///#"),
            (COLS - 5, ROWS - 2, "//*##"),
            (COLS - 7, ROWS - 1, "/*#*###"),
        ]
        for x, y, txt in left_boughs + right_boughs:
            for i, ch in enumerate(txt):
                col = (34, 72, 58) if ch in ("#", "/", "\\") else (188, 214, 238)
                self._put(x + i, y, ch, col)

    def _draw_snowfall(self) -> None:
        for f in self.snowflakes:
            x = int(f.x) % COLS
            y = int(f.y) % ROWS
            # Preserve solid hero silhouettes (moon, cabin body, tree star, couple)
            existing = self.chars[y][x]
            if f.layer < 2 and existing not in (" ", ".", ",", "~", "-"):
                continue
            if f.layer == 2 and existing in ("@", "O", "*", "["):
                continue

            # Flakes softly catch warm light near the streetlamp, cabin, or tree
            d_lamp = math.hypot(x - self.LAMP_X, (y - self.LAMP_Y) * ASPECT)
            d_tree = math.hypot(x - self.TREE_X, (y - (self.TREE_TOP_Y + 9)) * ASPECT)
            d_cabin = math.hypot(x - (self.CABIN_X + 9), (y - (self.CABIN_Y + 8)) * ASPECT)
            warmth = max(
                clamp(1.0 - d_lamp / 12.0, 0.0, 1.0),
                clamp(1.0 - d_tree / 14.0, 0.0, 1.0) * 0.7,
                clamp(1.0 - d_cabin / 12.0, 0.0, 1.0) * 0.7,
            )
            if f.layer == 0:
                base = (158, 178, 222)
            elif f.layer == 1:
                base = (212, 228, 250)
            else:
                base = (245, 250, 255)
            col = lerp_color(base, (255, 228, 178), warmth * 0.72)
            self._put(x, y, f.char, col, glow=(f.layer == 2 or warmth > 0.55))

    def _draw_hud(self) -> None:
        if not self.show_hud:
            return
        # Understated, romantic ASCII title at bottom-center
        twinkle = 0.78 + 0.22 * math.sin(self.time * 2.1)
        star_col = (int(255 * twinkle), int(218 * twinkle), int(128 * twinkle))
        msg = "  Giang Sinh An Lanh  "
        banner = f"*~.{msg}.~*"
        bx = (COLS - len(banner)) // 2
        by = ROWS - 2
        for i, ch in enumerate(banner):
            if ch in ("*", "~", "."):
                self._put(bx + i, by, ch, star_col, glow=(ch == "*"))
            elif ch != " ":
                self._put(bx + i, by, ch, (246, 232, 206), glow=False)

        if self.hud_hint_timer > 0.0:
            fade = clamp(self.hud_hint_timer / 2.0, 0.0, 1.0)
            hcol = (int(150 * fade), int(166 * fade), int(202 * fade))
            hint = "[H] Title  [A] Aurora  [W] Breeze  [S] Screenshot  [F] Fullscreen  [Q] Quit"
            self._put_text((COLS - len(hint)) // 2, ROWS - 1, hint, hcol)

    # -----------------------------------------------------------------------
    # Volumetric Lighting & Final Render
    # -----------------------------------------------------------------------
    def _paint_aurora_wash(self) -> None:
        """Paint half-res aurora ribbons on the upper sky surface."""
        self.aurora_low.fill((0, 0, 0))
        if self.aurora_mode == 0:
            return
        w_half = COLS // 2
        for y in range(18):
            for hx in range(w_half):
                x = hx * 2
                a_str, a_col = self._aurora_sample(x, y)
                if a_str > 0.08:
                    w = a_str * 0.34
                    self.aurora_low.set_at(
                        (hx, y),
                        (
                            min(255, int(a_col[0] * w)),
                            min(255, int(a_col[1] * w)),
                            min(255, int(a_col[2] * w)),
                        ),
                    )

    def render(self, target: pygame.Surface, glyph_cache: GlyphCache) -> None:
        self._clear_grid()
        self._draw_sky_and_aurora()
        self._draw_moon_and_clouds()
        self._draw_mountains_and_horizon()
        self._draw_frozen_lake()
        self._draw_snowground_and_pines()
        self._draw_cabin()
        self._draw_streetlamp_and_couple()
        self._draw_christmas_tree()
        self._draw_foreground_framing()
        self._draw_snowfall()
        self._draw_hud()

        # 1. Pre-baked sky & volumetric halos
        target.blit(self.base_backdrop, (0, 0))

        # 2. Dynamic aurora wash over upper sky
        if self.aurora_mode > 0:
            self._paint_aurora_wash()
            pygame.transform.smoothscale(
                self.aurora_low, (WIDTH, 18 * CELL_H), self._aurora_upscaled
            )
            target.blit(self._aurora_upscaled, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        # 3. Collect ASCII blits (executed in C via Surface.blits) & circular bokeh bloom
        self.bloom_q.fill((0, 0, 0))
        blit_list: List[Tuple[pygame.Surface, Tuple[int, int]]] = []
        has_glow = False

        for y in range(ROWS):
            py = y * CELL_H
            cy_q = (py + CELL_H // 2) // 4
            row_c = self.chars[y]
            row_col = self.colors[y]
            row_g = self.glow_flags[y]
            for x in range(COLS):
                ch = row_c[x]
                if ch == " ":
                    continue
                col = row_col[x]
                blit_list.append((glyph_cache.get(ch, col), (x * CELL_W, py)))
                if row_g[x]:
                    # Circular soft bokeh dot at quarter-res (avoids rectangular cell boxes)
                    cx_q = (x * CELL_W + CELL_W // 2) // 4
                    bcol = (int(col[0] * 0.34), int(col[1] * 0.34), int(col[2] * 0.34))
                    pygame.draw.circle(self.bloom_q, bcol, (cx_q, cy_q), 3)
                    has_glow = True

        target.blits(blit_list, doreturn=False)

        # 4. Silky circular bloom pass from glowing ASCII lights & ornaments
        if has_glow:
            pygame.transform.smoothscale(self.bloom_q, (WIDTH // 8, HEIGHT // 8), self.bloom_eighth)
            pygame.transform.smoothscale(self.bloom_eighth, (WIDTH, HEIGHT), self._bloom_upscaled)
            target.blit(self._bloom_upscaled, (0, 0), special_flags=pygame.BLEND_RGB_ADD)


# ---------------------------------------------------------------------------
# Font Selection & Application Entry Point
# ---------------------------------------------------------------------------
def load_best_monospace_font(size: int) -> pygame.font.Font:
    preferred = [
        "cascadiamono",
        "consolas",
        "dejavusansmono",
        "liberationmono",
        "lucidaconsole",
        "couriernew",
    ]
    available = set(pygame.font.get_fonts())
    for name in preferred:
        if name in available:
            path = pygame.font.match_font(name)
            if path:
                return pygame.font.Font(path, size)
    return pygame.font.SysFont("monospace", size)


def main() -> int:
    parser = argparse.ArgumentParser(description="Romantic ASCII Noel Background (Pygame)")
    parser.add_argument(
        "--screenshot",
        type=str,
        default=None,
        help="Render a live animated frame offscreen to PNG and exit.",
    )
    parser.add_argument(
        "--frames",
        type=int,
        default=35,
        help="Number of simulation steps before capturing --screenshot.",
    )
    args = parser.parse_args()

    if args.screenshot:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

    pygame.display.init()
    pygame.font.init()
    pygame.display.set_caption("Giang Sinh An Lanh - Romantic ASCII Noel")

    if args.screenshot:
        screen = pygame.display.set_mode((WIDTH, HEIGHT))
    else:
        screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

    canvas = pygame.Surface((WIDTH, HEIGHT))
    font = load_best_monospace_font(15)
    glyph_cache = GlyphCache(font)
    scene = RomanticNoelScene()

    if args.screenshot:
        for _ in range(max(1, args.frames)):
            scene.update(1.0 / 30.0)
        scene.hud_hint_timer = 0.0
        scene.render(canvas, glyph_cache)
        pygame.image.save(canvas, args.screenshot)
        pygame.quit()
        print(f"Saved screenshot to {args.screenshot}")
        return 0

    clock = pygame.time.Clock()
    fullscreen = False
    running = True

    while running:
        dt = min(0.05, clock.tick(FPS) / 1000.0)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_h:
                    scene.show_hud = not scene.show_hud
                    scene.hud_hint_timer = 4.0 if scene.show_hud else 0.0
                elif event.key == pygame.K_a:
                    scene.aurora_mode = (scene.aurora_mode + 1) % 3
                elif event.key == pygame.K_w:
                    scene.breeze_mode = (scene.breeze_mode + 1) % 3
                elif event.key == pygame.K_s:
                    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    out_name = f"noel_ascii_{stamp}.png"
                    pygame.image.save(canvas, out_name)
                    print(f"Saved screenshot: {out_name}")
                elif event.key in (pygame.K_f, pygame.K_F11):
                    fullscreen = not fullscreen
                    if fullscreen:
                        screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    else:
                        screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)

        scene.update(dt)
        scene.render(canvas, glyph_cache)

        # Aspect-preserving scale if user resizes or enters fullscreen
        sw, sh = screen.get_size()
        if (sw, sh) == (WIDTH, HEIGHT):
            screen.blit(canvas, (0, 0))
        else:
            scale = min(sw / WIDTH, sh / HEIGHT)
            nw, nh = int(WIDTH * scale), int(HEIGHT * scale)
            scaled = pygame.transform.smoothscale(canvas, (nw, nh))
            screen.fill((5, 7, 18))
            screen.blit(scaled, ((sw - nw) // 2, (sh - nh) // 2))

        pygame.display.flip()

    pygame.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
