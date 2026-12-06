from __future__ import annotations

import math
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import ClassVar, Dict, List, Literal, Optional, Tuple, Union

import pygame
from pygame import Rect, Surface

_COLOR_QUANT = 16
_MAX_TINTED_CACHE = 500
_MAX_SCALED_CACHE = 2000

from ..parser.node_parse import ParsedNode
from ..parser.particle import (
    RING_INNER_RATIO,
    FieldQuality,
    ParticleShape,
    ParticleSystemConfig,
)

PARTICLE_TEXTURE_SIZE = 24
MAX_DT = 0.05

CLOCK_EPS = 1e-9
BURST_POPS = 10
QUALITY_DENSITY = {"low": 0.72, "medium": 1.0, "high": 1.25}

_SYMMETRIC_SHAPES = frozenset({"circle", "square", "diamond", "star", "sparkle", "smoke", "fog"})

#: Field drift direction: compass degrees (0 = right, 90 = down, 180 = left,
#: 270 = up) or the string "random" for omnidirectional drift. The low-level
#: ``ParticleSystemConfig.direction < 0`` sentinel is hidden behind "random".
Direction = Union[float, Literal["random"]]

_ALPHA_FADE_MAP = {
    "none": 0,
    "fade_out": 1,
    "fade_in": 2,
    "fade_both": 3,
}


class ParticleEmitterNode:
    def __init__(self, parsed: ParsedNode, render_scale: float = 1.0) -> None:
        self.node_id = parsed.node_id
        self.name = parsed.name
        self.node_type = parsed.node_type
        # Sidecar areas are stored unscaled, like ``AreaNode``; the runtime
        # needs world pixels, so apply the map's render scale to every edge.
        rs = render_scale
        self.render_scale = rs
        self._rect = Rect(
            int(parsed.area.x * rs),
            int(parsed.area.y * rs),
            int(parsed.area.w * rs),
            int(parsed.area.h * rs),
        )
        self.layer_name = parsed.layer_name
        self.group = parsed.group
        raw_source = parsed.properties.get("_source")
        self.source: dict | None = dict(raw_source) if isinstance(raw_source, dict) else None
        source_id = self.source.get("id") if self.source else None
        self.system_id = str(source_id) if isinstance(source_id, str) else ""
        self.config = ParticleSystemConfig.from_dict(parsed.properties, name=parsed.name)
        self.config.id = self.system_id
        library = self.source.get("library") if self.source else None
        self.config.source = str(library) if isinstance(library, str) else ""

    @property
    def rect(self) -> Rect:
        return self._rect

    @rect.setter
    def rect(self, r: Rect) -> None:
        self._rect = r

    def __repr__(self) -> str:
        return (
            f"ParticleEmitterNode(id={self.node_id!r}, name={self.name!r}, "
            f"rect={self._rect}, layer={self.layer_name!r})"
        )


_TEXTURE_CACHE: Dict[str, Surface] = {}


def _make_circle_texture() -> Surface:
    s = Surface((PARTICLE_TEXTURE_SIZE, PARTICLE_TEXTURE_SIZE), pygame.SRCALPHA)
    cx = cy = PARTICLE_TEXTURE_SIZE // 2
    r = PARTICLE_TEXTURE_SIZE // 2 - 1
    for i in range(r, 0, -1):
        t = i / r
        alpha = int(255 * (1 - t * t))
        pygame.draw.circle(s, (255, 255, 255, alpha), (cx, cy), i)
    return s


def _make_square_texture() -> Surface:
    s = Surface((PARTICLE_TEXTURE_SIZE, PARTICLE_TEXTURE_SIZE), pygame.SRCALPHA)
    pygame.draw.rect(
        s,
        (255, 255, 255, 255),
        Rect(2, 2, PARTICLE_TEXTURE_SIZE - 4, PARTICLE_TEXTURE_SIZE - 4),
        border_radius=2,
    )
    return s


def _make_diamond_texture() -> Surface:
    s = Surface((PARTICLE_TEXTURE_SIZE, PARTICLE_TEXTURE_SIZE), pygame.SRCALPHA)
    cx = PARTICLE_TEXTURE_SIZE // 2
    cy = PARTICLE_TEXTURE_SIZE // 2
    r = PARTICLE_TEXTURE_SIZE // 2 - 2
    points = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    pygame.draw.polygon(s, (255, 255, 255, 255), points)
    return s


def _make_star_texture() -> Surface:
    s = Surface((PARTICLE_TEXTURE_SIZE, PARTICLE_TEXTURE_SIZE), pygame.SRCALPHA)
    cx = cy = PARTICLE_TEXTURE_SIZE // 2
    r = PARTICLE_TEXTURE_SIZE // 2 - 2
    points: List[Tuple[float, float]] = []
    for i in range(8):
        angle = math.pi * 2 * i / 8 - math.pi / 2
        radius = r if i % 2 == 0 else r * 0.4
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    pygame.draw.polygon(s, (255, 255, 255, 255), points)
    return s


def _make_sparkle_texture() -> Surface:
    s = Surface((PARTICLE_TEXTURE_SIZE, PARTICLE_TEXTURE_SIZE), pygame.SRCALPHA)
    cx = cy = PARTICLE_TEXTURE_SIZE // 2
    half = PARTICLE_TEXTURE_SIZE // 2
    for dx in range(-half, half):
        dist = abs(dx)
        alpha = max(0, int(180 * (1 - dist / half)))
        if alpha > 0:
            s.set_at((cx + dx, cy), (255, 255, 255, alpha))
            s.set_at((cx, cy + dx), (255, 255, 255, alpha))
    for r in range(2, 0, -1):
        alpha = int(200 * (1 - r / 3))
        pygame.draw.circle(s, (255, 255, 255, alpha), (cx, cy), r)
    return s


def _make_smoke_texture() -> Surface:
    s = Surface((PARTICLE_TEXTURE_SIZE, PARTICLE_TEXTURE_SIZE), pygame.SRCALPHA)
    half = PARTICLE_TEXTURE_SIZE / 2
    r_max = PARTICLE_TEXTURE_SIZE / 2 - 1
    for y in range(PARTICLE_TEXTURE_SIZE):
        dy = (y + 0.5 - half) / r_max
        for x in range(PARTICLE_TEXTURE_SIZE):
            dx = (x + 0.5 - half) / r_max
            d = math.hypot(dx, dy)
            if d >= 1.0:
                continue
            alpha = int(110 * (1.0 - d) ** 1.9)
            if alpha > 0:
                s.set_at((x, y), (255, 255, 255, alpha))
    return s


def _make_fog_texture() -> Surface:
    """Soft radial cloud; overlapping particles tile into one haze."""
    s = Surface((PARTICLE_TEXTURE_SIZE, PARTICLE_TEXTURE_SIZE), pygame.SRCALPHA)
    half = PARTICLE_TEXTURE_SIZE / 2
    for y in range(PARTICLE_TEXTURE_SIZE):
        dy = (y + 0.5 - half) / half
        for x in range(PARTICLE_TEXTURE_SIZE):
            dx = (x + 0.5 - half) / half
            d = math.hypot(dx, dy)
            # Radial falloff plus a gentle wobble, so the silhouette reads as a
            # cloud instead of a box (Chebyshev distance made a square).
            wobble = (
                math.sin(dx * 3.7 + dy * 1.9)
                + math.sin(dx * 1.3 - dy * 4.1) * 0.6
            ) / 1.6
            d = max(0.0, d * (1.0 + 0.18 * wobble))
            if d >= 1.0:
                continue
            alpha = int(120 * (1.0 - d) ** 1.6 * (1.0 + 0.15 * wobble))
            if alpha > 0:
                s.set_at((x, y), (255, 255, 255, min(255, alpha)))
    return s


def _make_heart_texture() -> Surface:
    s = Surface((PARTICLE_TEXTURE_SIZE, PARTICLE_TEXTURE_SIZE), pygame.SRCALPHA)
    cx = PARTICLE_TEXTURE_SIZE // 2
    cy = PARTICLE_TEXTURE_SIZE // 2
    points: List[Tuple[float, float]] = []
    for i in range(60):
        t = math.pi * 2 * i / 60
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append((cx + x * 0.7, cy - y * 0.7))
    pygame.draw.polygon(s, (255, 255, 255, 255), points)
    return s


def _make_line_texture() -> Surface:
    """Axis-aligned vertical streak (renderer rotates only on demand)."""
    s = Surface((PARTICLE_TEXTURE_SIZE, PARTICLE_TEXTURE_SIZE), pygame.SRCALPHA)
    w = max(1, PARTICLE_TEXTURE_SIZE // 6)
    x = (PARTICLE_TEXTURE_SIZE - w) // 2
    pygame.draw.rect(s, (255, 255, 255, 255), Rect(x, 2, w, PARTICLE_TEXTURE_SIZE - 4))
    pygame.draw.rect(s, (255, 255, 255, 140), Rect(x, 0, w, 2))
    pygame.draw.rect(s, (255, 255, 255, 140), Rect(x, PARTICLE_TEXTURE_SIZE - 2, w, 2))
    return s


def _get_base_texture(shape: str) -> Surface:
    if shape not in _TEXTURE_CACHE:
        makers = {
            "circle": _make_circle_texture,
            "square": _make_square_texture,
            "diamond": _make_diamond_texture,
            "star": _make_star_texture,
            "sparkle": _make_sparkle_texture,
            "smoke": _make_smoke_texture,
            "fog": _make_fog_texture,
            "heart": _make_heart_texture,
            "line": _make_line_texture,
        }
        maker = makers.get(shape, _make_circle_texture)
        _TEXTURE_CACHE[shape] = maker()
    return _TEXTURE_CACHE[shape]


_SCALED_CACHE: Dict[Tuple[str, int], Surface] = {}
_TINTED_CACHE: Dict[Tuple[str, int, Tuple[int, int, int, int], bool], Surface] = {}


def _interp_color(
    sc: Tuple[int, int, int, int],
    ec: Tuple[int, int, int, int],
    t: float,
    alpha_fade: int,
    peak_alpha: Optional[int] = None,
    max_life: Optional[float] = None,
) -> Tuple[int, int, int, int]:
    r = int(sc[0] + (ec[0] - sc[0]) * t)
    g = int(sc[1] + (ec[1] - sc[1]) * t)
    b = int(sc[2] + (ec[2] - sc[2]) * t)
    a_start = sc[3]
    a_end = ec[3]
    if alpha_fade == 0:
        a = a_start
        # Soften spawn/death pops without changing the flat "no fade" middle.
        if max_life is not None and max_life > 0:
            fade_frac = min(0.3 / max_life, 0.25)
            if fade_frac > 0:
                if t < fade_frac:
                    a = int(a_start * t / fade_frac)
                elif (1.0 - t) < fade_frac:
                    a = int(a_start * (1.0 - t) / fade_frac)
    elif alpha_fade == 1:
        a = int(a_start + (a_end - a_start) * t)
    elif alpha_fade == 2:
        a = int(a_end + (a_start - a_end) * t)
    else:
        mid = 0.5
        peak = peak_alpha if peak_alpha is not None else max(a_start, a_end)
        if t < mid:
            a = int(a_start + (peak - a_start) * (t / mid))
        else:
            a = int(peak + (a_end - peak) * ((t - mid) / mid))
    return (
        max(0, min(255, r)),
        max(0, min(255, g)),
        max(0, min(255, b)),
        max(0, min(255, a)),
    )


def _get_scaled_texture(shape: str, size_px: int) -> Surface:
    key = (shape, size_px)
    cached = _SCALED_CACHE.get(key)
    if cached is not None:
        return cached
    if len(_SCALED_CACHE) >= _MAX_SCALED_CACHE:
        _SCALED_CACHE.pop(next(iter(_SCALED_CACHE)))
    base = _get_base_texture(shape)
    w = max(1, size_px)
    scaled = pygame.transform.smoothscale(base, (w, w))
    _SCALED_CACHE[key] = scaled
    return scaled


def _sprite_size(current_size: float, zoom: float, visual_scale: float = 1.0) -> int:
    """On-screen sprite edge in pixels, rounded down like the editor preview.

    ``visual_scale`` is the config's size unit: editor JSON configs carry 4x so
    a 100% editor view matches the runtime; programmatic configs stay at 1x.
    No bucketing: a 2px particle stays 2px instead of snapping to 8px (or 0,
    which ``_get_scaled_texture`` would clamp to a 1x1 speck).
    """
    return max(1, int(current_size * visual_scale * zoom))


def _quantize_color(c: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
    q = _COLOR_QUANT
    half = q // 2
    return (
        (c[0] + half) // q * q,
        (c[1] + half) // q * q,
        (c[2] + half) // q * q,
        (c[3] + half) // q * q,
    )


def clear_texture_caches() -> None:
    _SCALED_CACHE.clear()
    _TINTED_CACHE.clear()
    _TEXTURE_CACHE.clear()


class Particle:
    __slots__ = (
        "x",
        "y",
        "vx",
        "vy",
        "life",
        "max_life",
        "size",
        "start_size",
        "end_size",
        "start_color",
        "end_color",
        "rotation",
        "rotation_speed",
        "alpha_fade",
        "peak_alpha",
        "shape",
    )

    def __init__(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        lifetime: float,
        size: float,
        start_color: Tuple[int, int, int, int],
        end_color: Tuple[int, int, int, int],
        start_scale: float,
        end_scale: float,
        rotation_speed: float,
        alpha_fade: int,
        shape: str,
        peak_alpha: Optional[int] = None,
    ):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = lifetime
        self.max_life = lifetime
        self.size = size
        self.start_size = size * start_scale
        self.end_size = size * end_scale
        self.start_color = start_color
        self.end_color = end_color
        self.rotation = random.uniform(0, 360)
        self.rotation_speed = rotation_speed
        self.alpha_fade = alpha_fade
        self.peak_alpha = peak_alpha
        self.shape = shape

    def update(self, dt: float, grav_x: float, grav_y: float) -> bool:
        self.life -= dt
        if self.life <= 0:
            return False
        self.vx += grav_x * dt
        self.vy += grav_y * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rotation += self.rotation_speed * dt
        return True

    @property
    def progress(self) -> float:
        if self.max_life <= 0:
            return 1.0
        # Wrap mode ticks past zero without dying; clamp stops extrapolation.
        return min(1.0, max(0.0, 1.0 - self.life / self.max_life))

    @property
    def current_size(self) -> float:
        t = self.progress
        return self.start_size + (self.end_size - self.start_size) * t

    @property
    def current_color(self) -> Tuple[int, int, int, int]:
        return _interp_color(
            self.start_color,
            self.end_color,
            self.progress,
            self.alpha_fade,
            self.peak_alpha,
            max_life=self.max_life,
        )


class ParticleEmitter:
    def __init__(self, config: ParticleSystemConfig):
        self.config = config
        self.particles: List[Particle] = []
        self._pool: List[Particle] = []
        self.spawn_timer: float = 0.0

    def set_config(self, config: ParticleSystemConfig) -> None:
        self.config = config
        self.clear()

    def clear(self) -> None:
        self._pool.extend(self.particles)
        self.particles.clear()
        self.spawn_timer = 0.0

    def emit_burst(self, count: int, x: float, y: float, w: float, h: float) -> None:
        for _ in range(count):
            if len(self.particles) >= self.config.max_particles:
                break
            p = self._spawn(x, y, w, h)
            if p is not None:
                self.particles.append(p)

    def update(
        self,
        dt: float,
        area_x: float,
        area_y: float,
        area_w: float,
        area_h: float,
        *,
        spawn_enabled: bool = True,
    ) -> None:
        """spawn_enabled gates stream spawns only; bursts always fire."""
        cfg = self.config
        if dt > MAX_DT:
            dt = MAX_DT
        if cfg.particle_size_min > cfg.particle_size_max:
            return

        max_p = cfg.max_particles
        if spawn_enabled:
            self.spawn_timer += dt * cfg.spawn_rate
            while self.spawn_timer >= 1.0 and len(self.particles) < max_p:
                self.spawn_timer -= 1.0
                p = self._spawn(area_x, area_y, area_w, area_h)
                if p is not None:
                    self.particles.append(p)

        grav_x = cfg.gravity_x
        grav_y = cfg.gravity_y

        alive = 0
        for i in range(len(self.particles)):
            p = self.particles[i]
            if p.update(dt, grav_x, grav_y):
                if cfg.wrap:
                    self._wrap_particle(p, area_x, area_y, area_w, area_h)
                if alive != i:
                    self.particles[alive], self.particles[i] = (
                        self.particles[i],
                        self.particles[alive],
                    )
                alive += 1

        for i in range(alive, len(self.particles)):
            self._pool.append(self.particles[i])
        del self.particles[alive:]
        if len(self._pool) > cfg.max_particles:
            del self._pool[: len(self._pool) - cfg.max_particles]

    def _wrap_particle(self, p: Particle, area_x: float, area_y: float, area_w: float, area_h: float) -> None:
        """Half-size offset fold; modulo preserves offset, deterministic.

        Uses the displayed sprite size (``visual_scale`` included) so scaled
        particles wrap only after their full extent leaves the area.
        """
        visual_scale = getattr(self.config, "visual_scale", 1.0)
        half = p.current_size * visual_scale / 2
        span_x = area_w + 2 * half
        span_y = area_h + 2 * half
        if span_x <= 0 or span_y <= 0:
            return
        min_x = area_x - half
        max_x = area_x + area_w + half
        min_y = area_y - half
        max_y = area_y + area_h + half
        p.x = min_x + (p.x - min_x) % (max_x - min_x)
        p.y = min_y + (p.y - min_y) % (max_y - min_y)

    def _spawn(self, area_x: float, area_y: float, area_w: float, area_h: float) -> Optional[Particle]:
        cfg = self.config
        emission = cfg.emission_shape

        if emission == "point":
            x = area_x + area_w / 2
            y = area_y + area_h / 2
        elif emission == "rect":
            x = area_x + random.uniform(0, area_w)
            y = area_y + random.uniform(0, area_h)
        elif emission == "circle":
            cx, cy = area_x + area_w / 2, area_y + area_h / 2
            radius = min(area_w, area_h) / 2
            angle = random.uniform(0, math.pi * 2)
            dist = random.uniform(0, radius)
            x = cx + math.cos(angle) * dist
            y = cy + math.sin(angle) * dist
        elif emission == "ring":
            cx, cy = area_x + area_w / 2, area_y + area_h / 2
            radius = min(area_w, area_h) / 2
            angle = random.uniform(0, math.pi * 2)
            dist = radius * random.uniform(RING_INNER_RATIO, 1.0)
            x = cx + math.cos(angle) * dist
            y = cy + math.sin(angle) * dist
        else:
            x = area_x + random.uniform(0, area_w)
            y = area_y

        dir_val = cfg.direction
        half_spread = cfg.spread / 2
        if dir_val < 0:
            angle = random.uniform(0, math.pi * 2)
        else:
            angle = math.radians(dir_val + random.uniform(-half_spread, half_spread))

        speed = random.uniform(cfg.speed_min, cfg.speed_max)
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed

        lifetime = random.uniform(cfg.lifetime_min, cfg.lifetime_max)
        size = random.uniform(cfg.particle_size_min, cfg.particle_size_max)

        sc = (
            cfg.start_color_r,
            cfg.start_color_g,
            cfg.start_color_b,
            cfg.start_color_a,
        )
        ec = (cfg.end_color_r, cfg.end_color_g, cfg.end_color_b, cfg.end_color_a)
        alpha_int = _ALPHA_FADE_MAP.get(cfg.alpha_fade, 1)
        peak_alpha = cfg.fade_peak_alpha

        p = self._pool.pop() if self._pool else None
        if p is not None:
            p.x = x
            p.y = y
            p.vx = vx
            p.vy = vy
            p.life = lifetime
            p.max_life = lifetime
            p.size = size
            p.start_size = size * cfg.start_scale
            p.end_size = size * cfg.end_scale
            p.start_color = sc
            p.end_color = ec
            p.rotation = random.uniform(0, 360)
            p.rotation_speed = cfg.rotation_speed
            p.alpha_fade = alpha_int
            p.peak_alpha = peak_alpha
            p.shape = cfg.particle_shape
        else:
            p = Particle(
                x=x,
                y=y,
                vx=vx,
                vy=vy,
                lifetime=lifetime,
                size=size,
                start_color=sc,
                end_color=ec,
                start_scale=cfg.start_scale,
                end_scale=cfg.end_scale,
                rotation_speed=cfg.rotation_speed,
                alpha_fade=alpha_int,
                shape=cfg.particle_shape,
                peak_alpha=peak_alpha,
            )
        return p


class ParticleRenderer(ABC):
    @abstractmethod
    def prepare(self, particles: List[Particle], config: ParticleSystemConfig) -> None: ...

    @abstractmethod
    def draw(
        self,
        screen: Surface,
        offset_x: float,
        offset_y: float,
        zoom: float,
        blend: int = 0,
    ) -> None: ...

    @abstractmethod
    def on_config_change(self, config: ParticleSystemConfig) -> None: ...

    def clear(self) -> None: ...


class SpriteBatchRenderer(ParticleRenderer):
    def __init__(self) -> None:
        self._shape: str = ""
        self._tint_surf: Optional[Surface] = None
        self._tint_size: int = 0
        self._particles: List[Particle] = []
        self._batch: List[Tuple[Surface, Rect]] = []
        self._visual_scale: float = 1.0

    def on_config_change(self, config: ParticleSystemConfig) -> None:
        self._shape = config.particle_shape
        self._visual_scale = getattr(config, "visual_scale", 1.0)
        self._tint_surf = None

    def clear(self) -> None:
        self._tint_surf = None

    def prepare(self, particles: List[Particle], config: ParticleSystemConfig) -> None:
        self._particles = particles
        shape = config.particle_shape
        if shape != self._shape:
            self._shape = shape
            self._tint_surf = None

    def draw(
        self,
        screen: Surface,
        offset_x: float,
        offset_y: float,
        zoom: float,
        blend: int = 0,
    ) -> None:
        shape = self._shape
        if not shape:
            return
        particles = self._particles
        if not particles:
            return

        premul = blend == pygame.BLEND_PREMULTIPLIED
        screen_rect = screen.get_rect()
        batch = self._batch
        batch.clear()

        needs_rotation = shape not in _SYMMETRIC_SHAPES

        for p in particles:
            sx = int((p.x - offset_x) * zoom)
            sy = int((p.y - offset_y) * zoom)
            size_px = _sprite_size(p.current_size, zoom, self._visual_scale)
            half = size_px // 2 + 1
            if sx + half < 0 or sx - half > screen_rect.right or sy + half < 0 or sy - half > screen_rect.bottom:
                continue

            color = p.current_color
            if color[3] <= 0:
                continue

            cache_key = (shape, size_px, _quantize_color(color), premul)
            draw_surf = _TINTED_CACHE.pop(cache_key, None)
            if draw_surf is None:
                if len(_TINTED_CACHE) >= _MAX_TINTED_CACHE:
                    _TINTED_CACHE.pop(next(iter(_TINTED_CACHE)))
                tex = _get_scaled_texture(shape, size_px)
                draw_surf = tex.copy()
                draw_surf.fill(color, special_flags=pygame.BLEND_RGBA_MULT)
                if premul:
                    draw_surf = draw_surf.premul_alpha()
            _TINTED_CACHE[cache_key] = draw_surf

            if p.rotation_speed != 0 and needs_rotation:
                rotated = pygame.transform.rotate(draw_surf, p.rotation)
                dr = rotated.get_rect(center=(sx, sy))
                screen.blit(rotated, dr, special_flags=blend)
            else:
                dr = draw_surf.get_rect(center=(sx, sy))
                batch.append((draw_surf, dr))

        if batch:
            if blend:
                screen.fblits(batch, blend)
            else:
                screen.blits(batch)


class ParticleSystem:
    """Clock gates stream spawning only; bursts and fills always fire."""

    def __init__(self, config: ParticleSystemConfig, renderer: Optional[ParticleRenderer] = None):
        self.config = config
        self.emitter = ParticleEmitter(config)
        self.renderer = renderer if renderer is not None else SpriteBatchRenderer()
        self.renderer.on_config_change(config)
        self.clock: float = 0.0
        self._burst_queue: list = []
        self._burst_tick: float = 0.0
        self._last_area: Tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)

    def set_config(self, config: ParticleSystemConfig) -> None:
        self.config = config
        self.emitter.set_config(config)
        self.renderer.on_config_change(config)
        self.clock = 0.0
        self._burst_queue = []
        self._burst_tick = 0.0

    @property
    def phase(self) -> str:
        timing = self.config.timing
        if self.clock + CLOCK_EPS < timing.start_delay:
            return "delay"
        if timing.emitter_duration > 0 and self.clock + CLOCK_EPS >= timing.start_delay + timing.emitter_duration:
            return "expired"
        return "active"

    def is_field_mode(self) -> bool:
        return self.config.mode == "field"

    def is_field_contract(self) -> bool:
        return self.is_field_mode() and bool(self.config.wrap) and self.config.spawn_rate == 0

    def update(self, dt: float, area_x: float, area_y: float, area_w: float, area_h: float) -> None:
        clock_dt = max(0.0, dt)
        phys_dt = min(clock_dt, MAX_DT)
        self.clock += clock_dt
        self._last_area = (area_x, area_y, area_w, area_h)
        self._pump_clock()
        spawn_open = self.phase == "active" and not self.is_field_mode()
        self._pump_burst_pops(clock_dt, area_x, area_y, area_w, area_h)
        self.emitter.update(phys_dt, area_x, area_y, area_w, area_h, spawn_enabled=spawn_open)
        if self.is_field_mode():
            self.refill_if_field(area_x, area_y, area_w, area_h)

    def _pump_clock(self) -> None:
        timing = self.config.timing
        if timing.emitter_duration <= 0 or self.clock + CLOCK_EPS < timing.start_delay + timing.emitter_duration:
            return
        if timing.loop:
            self.emitter.clear()
            self.clock -= timing.start_delay + timing.emitter_duration
            self._burst_queue = []
            self._burst_tick = 0.0
            self.refill_if_field(*self._last_area)

    def _pump_burst_pops(self, dt: float, area_x: float, area_y: float, area_w: float, area_h: float) -> None:
        """Interval-spread pops; manual triggers ignore phase."""
        if not self._burst_queue:
            return
        interval = self.config.timing.burst_interval
        if interval <= 0:
            return
        self._burst_tick += dt
        while self._burst_tick >= interval and self._burst_queue:
            self._burst_tick -= interval
            head = self._burst_queue[0]
            chunk = max(1, math.ceil(head[1] / BURST_POPS))
            want = min(chunk, head[0])
            before = len(self.emitter.particles)
            self.emitter.emit_burst(want, *head[2])
            fired = len(self.emitter.particles) - before
            head[0] -= fired
            if head[0] <= 0:
                self._burst_queue.pop(0)
            elif fired < want:
                self._burst_queue.clear()

    def trigger_burst(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        count: Optional[int] = None,
    ) -> int:
        """Fires outside the active window too; interval spreads pops with
        first immediate, remainder queued in trigger order; else all at once."""
        if count is None:
            count = self.config.burst_count
        count = max(0, int(count))
        interval = self.config.timing.burst_interval
        if interval > 0 and count > 0:
            chunk = max(1, math.ceil(count / BURST_POPS))
            before = len(self.emitter.particles)
            self.emitter.emit_burst(min(chunk, count), x, y, w, h)
            fired = len(self.emitter.particles) - before
            self._burst_tick = 0.0
            if fired < count:
                self._burst_queue.append([count - fired, count, (x, y, w, h)])
            return fired
        self._burst_queue.clear()
        before = len(self.emitter.particles)
        self.emitter.emit_burst(count, x, y, w, h)
        return len(self.emitter.particles) - before

    def refill_if_field(self, x: float, y: float, w: float, h: float) -> int:
        """Top a field pool up to its coverage target, driven by mode."""
        if not self.is_field_mode():
            return 0
        cfg = self.config
        if cfg.ground_bias:
            top = y + h * 0.35
            y, h = top, h * 0.65
        density = QUALITY_DENSITY.get(cfg.field_quality, 1.0)
        try:
            target = cfg.count_for_coverage(cfg.coverage * density, w, h)
        except (ValueError, TypeError):
            return 0
        missing = target - len(self.emitter.particles)
        if missing <= 0:
            return 0
        before = len(self.emitter.particles)
        self.emitter.emit_burst(missing, x, y, w, h)
        return len(self.emitter.particles) - before

    def draw(
        self,
        screen: Surface,
        offset_x: float,
        offset_y: float,
        zoom: float,
        blend: int = 0,
    ) -> None:
        self.renderer.prepare(self.emitter.particles, self.config)
        self.renderer.draw(screen, offset_x, offset_y, zoom, blend)

    def emit_burst(self, count: int, x: float, y: float, w: float, h: float) -> None:
        self.emitter.emit_burst(count, x, y, w, h)

    def emit_field(self, coverage: float, x: float, y: float, w: float, h: float) -> None:
        """Fill once; requires wrap + rate 0, errors name the missing field.

        Persistent replacement needs ``config.mode = "field"``; without it this
        is a one-shot fill and expired particles are not replaced.
        """
        cfg = self.config
        if not cfg.wrap:
            raise ValueError(
                "emit_field() needs a persistent field: set config.wrap=True (particles wrap at the edges)"
            )
        if cfg.spawn_rate != 0:
            raise ValueError(
                "emit_field() fills once: set config.spawn_rate=0 so update() " + "does not spawn on top of the field"
            )
        count = cfg.count_for_coverage(coverage, w, h)
        self.emitter.emit_burst(count, x, y, w, h)

    def clear(self) -> None:
        self.emitter.clear()
        self.renderer.clear()
        self._burst_queue = []
        self._burst_tick = 0.0


@dataclass(frozen=True)
class FieldLayerSpec:
    """One layer tuning; ground_layer sits in the lower band when biased."""

    name: str
    size_min: int
    size_max: int
    speed_min_mul: float
    speed_max_mul: float
    alpha: int
    coverage: float
    ground_layer: bool = False


@dataclass(frozen=True)
class FieldProfile:
    """Named layer specs; copy and tweak numbers for your own mood."""

    name: str
    presets: Tuple[FieldLayerSpec, ...]

    def with_alpha(self, factor: float, name: Optional[str] = None) -> "FieldProfile":
        """Copy with scaled alphas; immutable, live fading uses global_alpha."""
        scale = max(0.0, float(factor))
        return FieldProfile(
            name if name is not None else self.name,
            tuple(
                FieldLayerSpec(
                    spec.name,
                    spec.size_min,
                    spec.size_max,
                    spec.speed_min_mul,
                    spec.speed_max_mul,
                    max(0, min(255, round(spec.alpha * scale))),
                    spec.coverage,
                    spec.ground_layer,
                )
                for spec in self.presets
            ),
        )


@dataclass
class ParticleFieldLayer:

    name: str
    system: ParticleSystem
    area: Tuple[float, float, float, float]


class ParticleField:
    """Persistent wrapped field from dials or a profile; fill, drift, top up."""

    shape: ParticleShape
    quality: FieldQuality
    direction: Direction

    _QUALITY: ClassVar[Dict[str, Tuple[float, int]]] = {
        "low": (0.72, 260),
        "medium": (1.0, 500),
        "high": (1.25, 800),
    }

    def __init__(
        self,
        area: Tuple[float, float, float, float],
        *,
        shape: ParticleShape = "fog",
        color: Tuple[int, int, int] = (200, 205, 215),
        alpha: int = 14,
        global_alpha: float = 1.0,
        density: float = 1.0,
        direction: Direction = 0.0,
        speed: Tuple[float, float] = (6.0, 14.0),
        size: Tuple[int, int] = (70, 120),
        spread: float = 30.0,
        layers: int = 1,
        quality: FieldQuality = "medium",
        ground_bias: bool = True,
        render_scale: float = 1.0,
        profile: Optional[FieldProfile] = None,
        blend: int = 0,
    ) -> None:
        if quality not in self._QUALITY:
            raise ValueError("quality must be 'low', 'medium', or 'high'")
        self.area = area
        self.shape = shape
        self.color = color
        self.alpha = self._clamp_channel(alpha)
        self._global_alpha = self._clamp_alpha(global_alpha)
        self.density = max(0.01, float(density))
        self.direction = self._normalize_direction(direction)
        self.speed = (max(0.0, float(speed[0])), max(0.0, float(speed[1])))
        if self.speed[1] < self.speed[0]:
            self.speed = (self.speed[1], self.speed[0])
        self.size = (max(1, int(size[0])), max(1, int(size[1])))
        if self.size[1] < self.size[0]:
            self.size = (self.size[1], self.size[0])
        self.spread = max(0.0, min(360.0, float(spread)))
        self.layer_count = max(1, int(layers))
        self.quality = quality
        self.ground_bias = ground_bias
        self.render_scale = max(0.01, float(render_scale))
        self.profile = profile
        self.blend = int(blend)
        self.layers: List[ParticleFieldLayer] = []
        self._layer_base_alpha: List[int] = []
        self.refill()

    @staticmethod
    def _clamp_channel(value: float) -> int:
        return max(0, min(255, int(value)))

    @staticmethod
    def _clamp_alpha(value: float) -> float:
        return max(0.0, min(1.0, float(value)))

    @staticmethod
    def _normalize_direction(value: Direction) -> Direction:
        if value == "random":
            return "random"
        if isinstance(value, str):
            raise ValueError("direction must be degrees (float) or 'random'")
        return float(value)

    @property
    def global_alpha(self) -> float:
        return self._global_alpha

    @global_alpha.setter
    def global_alpha(self, value: float) -> None:
        """Restyles live layers in place (no rebuild)."""
        self._global_alpha = self._clamp_alpha(value)
        for layer, base in zip(self.layers, self._layer_base_alpha, strict=True):
            alpha = self._clamp_channel(base * self._global_alpha)
            cfg = layer.system.config
            cfg.start_color_a = alpha
            cfg.end_color_a = alpha

    @staticmethod
    def _ground_area(area: Tuple[float, float, float, float]) -> Tuple[float, float, float, float]:
        x, y, w, h = area
        top = y + h * 0.35
        return (x, top, w, h * 0.65)

    def _generic_presets(self) -> Tuple[FieldLayerSpec, ...]:
        size_min, size_max = self.size
        alpha = self.alpha
        if self.layer_count == 1:
            return (FieldLayerSpec("field", size_min, size_max, 1.0, 1.0, alpha, 1.0),)

        presets: List[FieldLayerSpec] = []
        for i in range(self.layer_count):
            t = i / max(1, self.layer_count - 1)
            speed_min_mul = 0.75 + t * 0.5
            speed_max_mul = 0.85 + t * 0.5
            size_mul = 1.2 - t * 0.35
            layer_alpha = max(1, round(alpha * (0.8 + t * 0.25)))
            presets.append(
                FieldLayerSpec(
                    f"layer-{i + 1}",
                    max(1, round(size_min * size_mul)),
                    max(1, round(size_max * size_mul)),
                    speed_min_mul,
                    speed_max_mul,
                    layer_alpha,
                    1.0 / self.layer_count,
                )
            )
        return tuple(presets)

    def _make_config(self, preset: FieldLayerSpec, max_particles: int) -> ParticleSystemConfig:
        r, g, b = (self._clamp_channel(c) for c in self.color)
        end_r = self._clamp_channel(r - 10)
        end_g = self._clamp_channel(g - 10)
        end_b = self._clamp_channel(b - 10)
        alpha = self._clamp_channel(preset.alpha * self.global_alpha)
        speed_min, speed_max = self.speed

        cfg = ParticleSystemConfig(
            name=preset.name,
            particle_shape=self.shape,
            emission_shape="rect",
            wrap=True,
            spawn_rate=0,
            mode="field",
            particle_size_min=preset.size_min,
            particle_size_max=preset.size_max,
            speed_min=speed_min * preset.speed_min_mul,
            speed_max=speed_max * preset.speed_max_mul,
            direction=self.direction if self.direction != "random" else -1.0,
            spread=self.spread,
            gravity_x=0.0,
            gravity_y=0.0,
            lifetime_min=60.0,
            lifetime_max=120.0,
            start_color_r=r,
            start_color_g=g,
            start_color_b=b,
            start_color_a=alpha,
            end_color_r=end_r,
            end_color_g=end_g,
            end_color_b=end_b,
            end_color_a=alpha,
            alpha_fade="none",
            start_scale=0.9,
            end_scale=1.2,
            rotation_speed=0.0,
            max_particles=max_particles,
        )
        if self.render_scale != 1.0:
            cfg.apply_render_scale(self.render_scale)
        return cfg

    def refill(self) -> None:
        quality_density, max_particles = self._QUALITY[self.quality]
        presets = self.profile.presets if self.profile is not None else self._generic_presets()
        self._layer_base_alpha = [preset.alpha for preset in presets]
        layers: List[ParticleFieldLayer] = []
        for preset in presets:
            area = self._ground_area(self.area) if preset.ground_layer and self.ground_bias else self.area
            cfg = self._make_config(preset, max_particles)
            # Keep the base coverage on the config so replacement fills use
            # the same target as the initial fill; quality is applied once here.
            cfg.coverage = preset.coverage * self.density
            cfg.field_quality = self.quality
            system = ParticleSystem(cfg)
            system.emit_field(cfg.coverage * quality_density, *area)
            layers.append(ParticleFieldLayer(preset.name, system, area))
        self.layers = layers

    def set_area(self, area: Tuple[float, float, float, float]) -> None:
        self.area = area
        self.refill()

    def set_density(self, density: float) -> None:
        self.density = max(0.01, float(density))
        self.refill()

    def set_motion(
        self,
        *,
        direction: Optional[Direction] = None,
        speed: Optional[Tuple[float, float]] = None,
        spread: Optional[float] = None,
    ) -> None:
        if direction is not None:
            self.direction = self._normalize_direction(direction)
        if speed is not None:
            self.speed = (max(0.0, float(speed[0])), max(0.0, float(speed[1])))
            if self.speed[1] < self.speed[0]:
                self.speed = (self.speed[1], self.speed[0])
        if spread is not None:
            self.spread = max(0.0, min(360.0, float(spread)))
        self.refill()

    def set_color(self, color: Tuple[int, int, int]) -> None:
        """Recolors in place; keeps positions, profile, and alphas."""
        self.color = color
        r, g, b = (self._clamp_channel(c) for c in color)
        end_r, end_g, end_b = (self._clamp_channel(c - 10) for c in (r, g, b))
        for layer in self.layers:
            cfg = layer.system.config
            cfg.start_color_r = r
            cfg.start_color_g = g
            cfg.start_color_b = b
            cfg.end_color_r = end_r
            cfg.end_color_g = end_g
            cfg.end_color_b = end_b

    def clear(self) -> None:
        for layer in self.layers:
            layer.system.clear()

    def update(self, dt: float) -> None:
        for layer in self.layers:
            layer.system.update(dt, *layer.area)

    def draw(
        self,
        screen: Surface,
        offset_x: float = 0.0,
        offset_y: float = 0.0,
        zoom: float = 1.0,
    ) -> None:
        for layer in self.layers:
            layer.system.draw(screen, offset_x, offset_y, zoom, self.blend)


# Starting point: layered fog look. Copy it and tweak the numbers.
FOG_PROFILE = FieldProfile(
    "fog",
    (
        FieldLayerSpec("far", 90, 140, 0.38, 0.75, 10, 4.4),
        FieldLayerSpec("mid", 60, 95, 0.62, 1.12, 16, 2.67),
        FieldLayerSpec("near", 40, 65, 1.00, 1.75, 10, 1.85, True),
    ),
)
