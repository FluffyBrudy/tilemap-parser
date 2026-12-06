from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple, Union, cast, get_args

from .map_parse import (
    JsonDict,
    MapParseError,
    _coerce_float,
    _coerce_int,
    _ctx,
    _optional_dict,
    _require_dict,
    _require_list,
    _require_str,
)

EmissionShape = Literal["point", "rect", "circle", "ring", "line"]
ParticleShape = Literal["circle", "square", "diamond", "star", "sparkle", "smoke", "heart", "line", "fog"]
AlphaFadeMode = Literal["none", "fade_out", "fade_in", "fade_both"]
FieldQuality = Literal["low", "medium", "high"]
EmitterMode = Literal["continuous", "burst", "field"]

EMISSION_SHAPES = ["point", "rect", "circle", "ring", "line"]
RING_INNER_RATIO = 0.78  # annulus inner radius / outer radius
PARTICLE_SHAPES = list(get_args(ParticleShape))
ALPHA_FADE_MODES = list(get_args(AlphaFadeMode))
EMISSION_MODES = ["continuous", "burst", "field"]
FIELD_QUALITIES = ["low", "medium", "high"]
QUALITY_DENSITY = {"low": 0.72, "medium": 1.0, "high": 1.25}


def _to_int(raw: Any, default: int) -> int:
    # Best-effort for forward-tolerant keys; never raises on data.
    if isinstance(raw, bool):
        return default
    try:
        return int(raw)
    except (TypeError, ValueError, OverflowError):
        return default


def _to_float(raw: Any, default: float) -> float:
    # Best-effort for forward-tolerant keys; never raises on data.
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return default
    if isinstance(raw, bool) or not math.isfinite(value):
        return default
    return value


@dataclass
class EmitterTiming:
    """Duration 0 is infinite; loop restarts on expiry; clock gates
    stream spawning only; unknown keys dropped, bad blocks defaulted."""

    emitter_duration: float = 0.0
    start_delay: float = 0.0
    loop: bool = True
    burst_interval: float = 0.0

    @staticmethod
    def _num(raw: Any, default: float) -> float:
        return max(0.0, _to_float(raw, default))

    @classmethod
    def from_dict(cls, raw: Any) -> "EmitterTiming":
        if not isinstance(raw, dict):
            return cls()
        loop_raw = raw.get("loop", True)
        loop = loop_raw if isinstance(loop_raw, bool) else True
        return cls(
            emitter_duration=cls._num(raw.get("emitter_duration", 0.0), 0.0),
            start_delay=cls._num(raw.get("start_delay", 0.0), 0.0),
            loop=loop,
            burst_interval=cls._num(raw.get("burst_interval", 0.0), 0.0),
        )

    def to_dict(self) -> JsonDict:
        return {
            "emitter_duration": self.emitter_duration,
            "start_delay": self.start_delay,
            "loop": self.loop,
            "burst_interval": self.burst_interval,
        }


@dataclass
class ParticleSystemConfig:
    name: str
    # Library metadata: ``id`` is stable across renames, ``source`` is the
    # library file stem. Keyword-only so positional tuning arguments keep
    # their historical order. Both stay out of ``to_dict``.
    id: str = field(default="", kw_only=True)
    source: str = field(default="", kw_only=True)
    emission_shape: EmissionShape = "point"
    particle_shape: ParticleShape = "circle"
    particle_size_min: int = 2
    particle_size_max: int = 6
    spawn_rate: int = 20
    max_particles: int = 100
    lifetime_min: float = 0.5
    lifetime_max: float = 2.0
    speed_min: float = 20.0
    speed_max: float = 60.0
    direction: float = -1.0
    spread: float = 45.0
    gravity_x: float = 0.0
    gravity_y: float = 30.0
    start_color_r: int = 255
    start_color_g: int = 200
    start_color_b: int = 100
    start_color_a: int = 255
    end_color_r: int = 255
    end_color_g: int = 100
    end_color_b: int = 50
    end_color_a: int = 0
    start_scale: float = 1.0
    end_scale: float = 0.3
    rotation_speed: float = 0.0
    alpha_fade: AlphaFadeMode = "fade_out"
    fade_peak_alpha: Optional[int] = None
    wrap: bool = False
    mode: EmitterMode = "continuous"
    burst_count: int = 30
    coverage: float = 1.0
    field_quality: FieldQuality = "medium"
    ground_bias: bool = False
    timing: EmitterTiming = field(default_factory=EmitterTiming)
    # Visual size multiplier: editor JSON configs default to the editor's 100%
    # unit (4x); programmatic/field configs keep the historical pixel unit (1x).
    visual_scale: float = 1.0

    def apply_render_scale(self, scale: float) -> None:
        """Scales sizes/speeds/gravity in place, once; counts/colors/angles kept."""
        self.particle_size_min = max(1, int(self.particle_size_min * scale))
        self.particle_size_max = max(1, int(self.particle_size_max * scale))
        self.speed_min *= scale
        self.speed_max *= scale
        self.gravity_x *= scale
        self.gravity_y *= scale

    def fill_area(self, w: float, h: float) -> float:
        """Circle counts the inscribed disc, rest the full band; point raises."""
        if self.emission_shape == "circle":
            radius = min(w, h) / 2
            return math.pi * radius * radius
        if self.emission_shape == "ring":
            radius = min(w, h) / 2
            inner = radius * RING_INNER_RATIO
            return math.pi * (radius * radius - inner * inner)
        if self.emission_shape == "point":
            raise ValueError("emission_shape 'point' has no fill area; use rect/circle/ring/line or a wider emission rect")
        return w * h

    def count_for_coverage(self, coverage: float, w: float, h: float) -> int:
        """Dimensionless coverage to count; circle uses pi/4 fill; uncapped."""
        if coverage <= 0:
            raise ValueError(f"coverage must be > 0, got {coverage}")
        mean_size = (self.particle_size_min + self.particle_size_max) / 2
        if mean_size <= 0:
            return 0
        fill = math.pi / 4 if self.particle_shape == "circle" else 1.0
        area = self.fill_area(w, h)
        return max(0, round(coverage * area / (mean_size * mean_size * fill)))

    def to_dict(self) -> JsonDict:
        d = {
            "emission_shape": self.emission_shape,
            "particle_shape": self.particle_shape,
            "particle_size_min": self.particle_size_min,
            "particle_size_max": self.particle_size_max,
            "spawn_rate": self.spawn_rate,
            "max_particles": self.max_particles,
            "lifetime_min": self.lifetime_min,
            "lifetime_max": self.lifetime_max,
            "speed_min": self.speed_min,
            "speed_max": self.speed_max,
            "direction": self.direction,
            "spread": self.spread,
            "gravity_x": self.gravity_x,
            "gravity_y": self.gravity_y,
            "start_color_r": self.start_color_r,
            "start_color_g": self.start_color_g,
            "start_color_b": self.start_color_b,
            "start_color_a": self.start_color_a,
            "end_color_r": self.end_color_r,
            "end_color_g": self.end_color_g,
            "end_color_b": self.end_color_b,
            "end_color_a": self.end_color_a,
            "start_scale": self.start_scale,
            "end_scale": self.end_scale,
            "rotation_speed": self.rotation_speed,
            "alpha_fade": self.alpha_fade,
            "wrap": self.wrap,
            "mode": self.mode,
            "burst_count": self.burst_count,
            "coverage": self.coverage,
            "field_quality": self.field_quality,
            "ground_bias": self.ground_bias,
            "timing": self.timing.to_dict(),
            "visual_scale": self.visual_scale,
        }
        if self.fade_peak_alpha is not None:
            d["fade_peak_alpha"] = self.fade_peak_alpha
        return d

    @classmethod
    def from_dict(cls, d: JsonDict, name: str = "") -> "ParticleSystemConfig":
        def g(key: str, default: Any = 0) -> Any:
            return d.get(key, default)

        cfg = cls(name=name)
        cfg.emission_shape = cast(EmissionShape, str(g("emission_shape", "point")))
        if cfg.emission_shape not in EMISSION_SHAPES:
            cfg.emission_shape = "point"
        cfg.particle_shape = cast(ParticleShape, str(g("particle_shape", "circle")))
        if cfg.particle_shape not in PARTICLE_SHAPES:
            cfg.particle_shape = "circle"
        cfg.alpha_fade = cast(AlphaFadeMode, str(g("alpha_fade", "fade_out")))
        if cfg.alpha_fade not in ALPHA_FADE_MODES:
            cfg.alpha_fade = "fade_out"
        cfg.particle_size_min = max(1, int(g("particle_size_min", 2)))
        cfg.particle_size_max = max(cfg.particle_size_min, int(g("particle_size_max", 6)))
        cfg.spawn_rate = max(0, int(g("spawn_rate", 20)))
        cfg.max_particles = max(1, int(g("max_particles", 100)))
        cfg.lifetime_min = max(0.1, float(g("lifetime_min", 0.5)))
        cfg.lifetime_max = max(cfg.lifetime_min, float(g("lifetime_max", 2.0)))
        cfg.speed_min = max(0.0, float(g("speed_min", 20)))
        cfg.speed_max = max(cfg.speed_min, float(g("speed_max", 60)))
        cfg.direction = float(g("direction", -1))
        cfg.spread = max(0.0, min(360.0, float(g("spread", 45))))
        cfg.gravity_x = float(g("gravity_x", 0))
        cfg.gravity_y = float(g("gravity_y", 30))
        cfg.start_color_r = max(0, min(255, int(g("start_color_r", 255))))
        cfg.start_color_g = max(0, min(255, int(g("start_color_g", 200))))
        cfg.start_color_b = max(0, min(255, int(g("start_color_b", 100))))
        cfg.start_color_a = max(0, min(255, int(g("start_color_a", 255))))
        cfg.end_color_r = max(0, min(255, int(g("end_color_r", 255))))
        cfg.end_color_g = max(0, min(255, int(g("end_color_g", 100))))
        cfg.end_color_b = max(0, min(255, int(g("end_color_b", 50))))
        cfg.end_color_a = max(0, min(255, int(g("end_color_a", 0))))
        cfg.start_scale = max(0.1, float(g("start_scale", 1.0)))
        cfg.end_scale = max(0.1, float(g("end_scale", 0.3)))
        cfg.rotation_speed = float(g("rotation_speed", 0))
        cfg.wrap = bool(g("wrap", False))
        raw_peak = d.get("fade_peak_alpha")
        if raw_peak is None:
            cfg.fade_peak_alpha = None
        else:
            cfg.fade_peak_alpha = max(0, min(255, int(raw_peak)))
        raw_mode = str(g("mode", "continuous"))
        cfg.mode = cast(EmitterMode, raw_mode if raw_mode in EMISSION_MODES else "continuous")
        # The old field auto-set (rect + no fade + wrap + zero spawn) could
        # leak into continuous or burst configs when leaving field mode.
        # Repair only that exact signature so a legitimate burst-only config
        # with wrap and spawn_rate=0 stays silent until explicitly triggered.
        if (
            cfg.mode != "field"
            and cfg.wrap
            and cfg.spawn_rate == 0
            and cfg.emission_shape == "rect"
            and cfg.alpha_fade == "none"
        ):
            cfg.spawn_rate = 20
        cfg.burst_count = max(0, _to_int(g("burst_count", 30), 30))
        cfg.coverage = _to_float(g("coverage", 1.0), 1.0)
        if cfg.coverage < 0.05:
            cfg.coverage = 0.05
        raw_quality = str(g("field_quality", "medium"))
        cfg.field_quality = cast(FieldQuality, raw_quality if raw_quality in FIELD_QUALITIES else "medium")
        cfg.ground_bias = bool(g("ground_bias", False))
        cfg.timing = EmitterTiming.from_dict(d.get("timing"))
        # JSON configs come from the particle editor, whose 100% view is 4x the
        # raw size. Programmatic configs keep the dataclass default (1x = px).
        cfg.visual_scale = max(0.01, _to_float(g("visual_scale", 4.0), 4.0))
        return cfg


def _parse_system(
    raw: Any, ctx: str, source: str = ""
) -> ParticleSystemConfig:
    d = _require_dict(raw, ctx)
    name = str(d.get("name", ""))
    system_id = d.get("id")
    cfg_raw = _optional_dict(d.get("config"), f"{ctx}.config")
    if cfg_raw is None:
        cfg_raw = {}
    cfg = ParticleSystemConfig.from_dict(cfg_raw, name=name)
    cfg.id = str(system_id) if isinstance(system_id, str) else ""
    cfg.source = source
    return cfg


def parse_particle_dict(
    root: JsonDict, source: str = ""
) -> List[ParticleSystemConfig]:
    root = _require_dict(root, "root")
    raw_systems = _require_list(root.get("particle_systems", []), "root.particle_systems")
    return [
        _parse_system(item, f"root.particle_systems[{i}]", source=source)
        for i, item in enumerate(raw_systems)
    ]


def _library_stem(path: Path) -> str:
    name = path.name
    suffix = ".particles.json"
    return name[: -len(suffix)] if name.endswith(suffix) else path.stem


def parse_particle_file(path: Union[str, Path]) -> List[ParticleSystemConfig]:
    p = Path(path)
    if not p.is_file():
        raise MapParseError(f"Not a file: {p}")
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as e:
        raise MapParseError(f"Cannot read {p}: {e}") from e
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as e:
        raise MapParseError(f"Invalid JSON in {p}: {e}") from e
    return parse_particle_dict(payload, source=_library_stem(p))


def parse_particle_libraries(data_root: Union[str, Path]) -> List[ParticleSystemConfig]:
    """Parse every ``<data_root>/particles/*.particles.json``.

    Only the guaranteed project folder is scanned; arbitrary paths are never
    loaded implicitly. Order is stable (file name, then file order) so callers
    that key by ``(source, id)`` get deterministic results.
    """
    folder = Path(data_root) / "particles"
    if not folder.is_dir():
        return []
    systems: List[ParticleSystemConfig] = []
    for path in sorted(folder.glob("*.particles.json")):
        systems.extend(parse_particle_file(path))
    return systems
