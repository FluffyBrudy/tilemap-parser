"""
Tests for ParticleEmitter behavior — spawn_rate and manual emission.
"""

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import pytest

import pygame

from tilemap_parser.parser.map_parse import ParsedObjectArea
from tilemap_parser.parser.node_parse import ParsedNode
from tilemap_parser.parser.particle import (
    RING_INNER_RATIO,
    EmitterTiming,
    ParticleSystemConfig,
    parse_particle_libraries,
)
from tilemap_parser.runtime.map_loader import TilemapData
from tilemap_parser.runtime.particles import (
    FOG_PROFILE,
    FieldLayerSpec,
    FieldProfile,
    ParticleEmitter,
    ParticleEmitterNode,
    ParticleField,
    ParticleRenderer,
    ParticleSystem,
    _interp_color,
    _sprite_size,
)


class TestInterpColorFadeModes:
    def test_fade_out_goes_start_to_end(self):
        c = _interp_color((10, 10, 10, 200), (10, 10, 10, 0), 0.0, 1)
        assert c[3] == 200
        c = _interp_color((10, 10, 10, 200), (10, 10, 10, 0), 1.0, 1)
        assert c[3] == 0

    def test_fade_in_goes_end_to_start(self):
        c = _interp_color((10, 10, 10, 80), (10, 10, 10, 0), 0.0, 2)
        assert c[3] == 0
        c = _interp_color((10, 10, 10, 80), (10, 10, 10, 0), 1.0, 2)
        assert c[3] == 80

    def test_fade_both_peaks_at_max_start_end(self):
        """fade_both must never exceed the configured peak alpha."""
        c = _interp_color((10, 10, 10, 26), (10, 10, 10, 0), 0.5, 3)
        assert c[3] == 26

    def test_fade_both_midpoints(self):
        c = _interp_color((10, 10, 10, 30), (10, 10, 10, 0), 0.25, 3)
        assert c[3] == 30
        c = _interp_color((10, 10, 10, 30), (10, 10, 10, 0), 0.75, 3)
        assert c[3] == 15

    def test_fade_both_opaque_still_peaks_255(self):
        """Existing fire/spark style (255 -> 0) keeps peaking at 255."""
        c = _interp_color((255, 200, 100, 255), (255, 100, 50, 0), 0.5, 3)
        assert c[3] == 255

    def test_fade_both_explicit_peak_bell_curve(self):
        """A configured peak allows a smooth 0 -> peak -> 0 bell, ideal for fog."""
        c = _interp_color((10, 10, 10, 0), (10, 10, 10, 0), 0.0, 3, peak_alpha=44)
        assert c[3] == 0
        c = _interp_color((10, 10, 10, 0), (10, 10, 10, 0), 0.25, 3, peak_alpha=44)
        assert c[3] == 22
        c = _interp_color((10, 10, 10, 0), (10, 10, 10, 0), 0.5, 3, peak_alpha=44)
        assert c[3] == 44
        c = _interp_color((10, 10, 10, 0), (10, 10, 10, 0), 0.75, 3, peak_alpha=44)
        assert c[3] == 22
        c = _interp_color((10, 10, 10, 0), (10, 10, 10, 0), 1.0, 3, peak_alpha=44)
        assert c[3] == 0

    def test_fade_peak_alpha_roundtrip(self):
        cfg = ParticleSystemConfig(name="fog", fade_peak_alpha=44)
        d = cfg.to_dict()
        assert d["fade_peak_alpha"] == 44
        again = ParticleSystemConfig.from_dict(d, name="fog")
        assert again.fade_peak_alpha == 44

    def test_fade_peak_alpha_omitted_when_unset(self):
        cfg = ParticleSystemConfig(name="fog")
        assert "fade_peak_alpha" not in cfg.to_dict()

    def test_alpha_none_softens_spawn_and_death_edges(self):
        start = (10, 10, 10, 200)
        end = (10, 10, 10, 0)
        assert _interp_color(start, end, 0.0, 0, max_life=2.0)[3] == 0
        assert _interp_color(start, end, 0.15, 0, max_life=2.0)[3] == 200
        assert _interp_color(start, end, 0.95, 0, max_life=2.0)[3] < 200


class TestWrapMode:
    def _emitter(self, wrap=True, lifetime=5.0, count=50):
        cfg = ParticleSystemConfig(
            name="test",
            wrap=wrap,
            spawn_rate=0,
            max_particles=1000,
            particle_size_min=10,
            particle_size_max=10,
            speed_min=20,
            speed_max=20,
            direction=0,
            spread=0,
            lifetime_min=lifetime,
            lifetime_max=lifetime,
        )
        emitter = ParticleEmitter(cfg)
        emitter.emit_burst(count, 0, 0, 100, 100)
        return emitter

    def test_wrap_particles_expire(self):
        """Wrapping repositions particles; it does not make them immortal."""
        emitter = self._emitter(lifetime=0.001)
        for _ in range(200):
            emitter.update(0.016, 0, 0, 100, 100)
        assert len(emitter.particles) == 0

    def test_wrap_count_stable_over_many_updates(self):
        emitter = self._emitter(lifetime=1000.0)
        for _ in range(2000):
            emitter.update(0.016, 0, 0, 100, 100)
        assert len(emitter.particles) == 50

    def test_wrap_uses_visual_scale_for_displayed_extent(self):
        cfg = ParticleSystemConfig(
            name="test",
            wrap=True,
            spawn_rate=0,
            visual_scale=4.0,
            particle_size_min=10,
            particle_size_max=10,
            start_scale=1.0,
            end_scale=1.0,
            lifetime_min=100.0,
            lifetime_max=100.0,
            max_particles=10,
        )
        emitter = ParticleEmitter(cfg)
        emitter.emit_burst(1, 0, 0, 100, 100)
        p = emitter.particles[0]
        p.x, p.y = 115.0, 50.0
        emitter._wrap_particle(p, 0, 0, 100, 100)
        # Displayed half-extent is 10 * 4 / 2 = 20, so 115 is still inside.
        assert p.x == 115.0

    def test_wrap_progress_clamped_so_size_plateaus(self):
        """progress stays in [0, 1] even if life is forced past zero."""
        emitter = self._emitter(lifetime=0.5)
        for _ in range(10):
            emitter.update(0.016, 0, 0, 100, 100)
        for p in emitter.particles:
            p.life = -1.0
            assert 0.0 <= p.progress <= 1.0
            assert p.current_size <= p.end_size + 1e-6

    def test_wrap_keeps_particles_inside_bounds(self):
        emitter = self._emitter(lifetime=1000.0)
        for _ in range(1000):
            emitter.update(0.016, 0, 0, 100, 100)
        for p in emitter.particles:
            assert -p.current_size / 2 - 1 <= p.x <= 100 + p.current_size / 2 + 1
            assert -p.current_size / 2 - 1 <= p.y <= 100 + p.current_size / 2 + 1

    def test_wrap_reentry_preserves_velocity_and_offset(self):
        """A right-drifting particle exits right and re-enters left at the
        same y offset, keeping its velocity untouched."""
        cfg = ParticleSystemConfig(
            name="test",
            wrap=True,
            spawn_rate=0,
            max_particles=100,
            particle_size_min=10,
            particle_size_max=10,
            speed_min=30,
            speed_max=30,
            direction=0,
            spread=0,
            gravity_x=0,
            gravity_y=0,
            lifetime_min=100,
            lifetime_max=100,
        )
        emitter = ParticleEmitter(cfg)
        emitter.emit_burst(1, 0, 0, 100, 100)
        p = emitter.particles[0]
        p.x = 95.0
        p.y = 40.0
        p.vx = 30.0
        p.vy = 0.0
        for _ in range(100):
            emitter.update(0.1, 0, 0, 100, 100)
        assert abs(p.vx - 30.0) < 1e-9
        assert abs(p.vy) < 1e-9
        assert p.x <= 50  # wrapped back to the left half
        assert abs(p.y - 40.0) < 1.0  # exact offset preserved

    def test_wrap_preserves_color_and_size(self):
        emitter = self._emitter(lifetime=1000.0)
        for _ in range(500):
            emitter.update(0.016, 0, 0, 100, 100)
        for p in emitter.particles:
            assert p.alpha_fade == 1
            assert p.start_size == p.size * 1.0

    def test_wrap_config_roundtrip(self):
        cfg = ParticleSystemConfig(name="w", wrap=True)
        d = cfg.to_dict()
        assert d["wrap"] is True
        assert ParticleSystemConfig.from_dict(d, name="w").wrap is True
        assert ParticleSystemConfig(name="w").to_dict()["wrap"] is False

    def test_continuous_wrap_particles_expire(self):
        """A stream that wraps must still recycle dead particles."""
        cfg = ParticleSystemConfig(
            name="stream",
            wrap=True,
            spawn_rate=20,
            max_particles=100,
            particle_size_min=10,
            particle_size_max=10,
            lifetime_min=0.05,
            lifetime_max=0.05,
        )
        emitter = ParticleEmitter(cfg)
        emitter.emit_burst(10, 0, 0, 100, 100)
        for _ in range(20):
            emitter.update(0.016, 0, 0, 100, 100, spawn_enabled=False)
        assert len(emitter.particles) == 0

    def test_spawn_rate_zero_survives_roundtrip(self):
        """from_dict must not clamp spawn_rate to >= 1: 0 is the field mode."""
        cfg = ParticleSystemConfig(name="f", spawn_rate=0)
        assert cfg.to_dict()["spawn_rate"] == 0
        assert ParticleSystemConfig.from_dict(cfg.to_dict(), name="f").spawn_rate == 0


class TestFieldDensity:
    def _cfg(self, **over):
        base = dict(
            name="f",
            emission_shape="rect",
            particle_shape="fog",
            particle_size_min=100,
            particle_size_max=100,
        )
        base.update(over)
        return ParticleSystemConfig(**base)

    def test_count_for_coverage_rect(self):
        cfg = self._cfg()
        assert cfg.count_for_coverage(1.0, 1000, 1000) == 100
        assert cfg.count_for_coverage(0.5, 1000, 1000) == 50
        assert cfg.count_for_coverage(0.1, 1000, 1000) == 10

    def test_count_for_coverage_circle_emission_uses_disc_area(self):
        cfg = self._cfg(emission_shape="circle")
        # fill area is pi * 500^2, not 1000^2 -> ~78.5 sheets
        assert cfg.count_for_coverage(1.0, 1000, 1000) == 79

    def test_count_for_coverage_circle_particle_uses_disc_fill(self):
        cfg = self._cfg(particle_shape="circle")
        # sheet area pi/4 of the square -> needs ~127 to cover fully
        assert cfg.count_for_coverage(1.0, 1000, 1000) == 127

    def test_count_for_coverage_via_mean_size(self):
        cfg = self._cfg(particle_size_min=40, particle_size_max=60)
        assert cfg.count_for_coverage(1.0, 1000, 1000) == 400

    def test_count_for_coverage_rejects_point_and_bad_coverage(self):
        cfg = self._cfg(emission_shape="point")
        with pytest.raises(ValueError):
            cfg.count_for_coverage(0.5, 100, 100)
        with pytest.raises(ValueError):
            self._cfg().count_for_coverage(0, 100, 100)
        with pytest.raises(ValueError):
            self._cfg().count_for_coverage(-1, 100, 100)


class TestEmitField:
    def _field_system(self, **cfg_over):
        base = dict(
            name="field",
            wrap=True,
            spawn_rate=0,
            emission_shape="rect",
            particle_shape="fog",
            particle_size_min=100,
            particle_size_max=100,
            speed_min=5,
            speed_max=10,
            max_particles=1000,
        )
        base.update(cfg_over)
        return ParticleSystem(ParticleSystemConfig(**base))

    def test_emit_field_fills_coverage_count(self):
        ps = self._field_system()
        ps.emit_field(1.0, 0, 0, 1000, 1000)
        assert len(ps.emitter.particles) == 100
        ps.emit_field(0.5, 0, 0, 1000, 1000)
        assert len(ps.emitter.particles) == 150

    def test_emit_field_caps_at_max_particles(self):
        ps = self._field_system(max_particles=50)
        ps.emit_field(1.0, 0, 0, 1000, 1000)
        assert len(ps.emitter.particles) == 50

    def test_emit_field_requires_wrap(self):
        ps = ParticleSystem(ParticleSystemConfig(
            name="field", spawn_rate=0, particle_size_min=10,
            particle_size_max=10, max_particles=10))
        with pytest.raises(ValueError, match="wrap"):
            ps.emit_field(0.5, 0, 0, 100, 100)

    def test_emit_field_requires_spawn_rate_zero(self):
        ps = ParticleSystem(ParticleSystemConfig(
            name="field", wrap=True, spawn_rate=10, particle_size_min=10,
            particle_size_max=10, max_particles=10))
        with pytest.raises(ValueError, match="spawn_rate"):
            ps.emit_field(0.5, 0, 0, 100, 100)



class TestParticleEmitterSpawnRate:
    def test_spawn_rate_zero_prevents_auto_spawn(self):
        """With spawn_rate=0, update() never auto-spawns particles."""
        config = ParticleSystemConfig(
            name="test",
            spawn_rate=0,
            max_particles=100,
            speed_min=10,
            speed_max=100,
            lifetime_min=0.5,
            lifetime_max=2.0,
        )
        emitter = ParticleEmitter(config)

        for _ in range(100):
            emitter.update(0.016, 0, 0, 100, 100)

        assert len(emitter.particles) == 0

    def test_emit_burst_still_works_with_spawn_rate_zero(self):
        """emit_burst() creates particles regardless of spawn_rate=0."""
        config = ParticleSystemConfig(
            name="test",
            spawn_rate=0,
            max_particles=100,
            speed_min=10,
            speed_max=100,
            lifetime_min=0.5,
            lifetime_max=2.0,
        )
        emitter = ParticleEmitter(config)

        emitter.emit_burst(5, 0, 0, 100, 100)

        assert len(emitter.particles) == 5

    def test_spawn_rate_zero_particles_die_naturally(self):
        """Particles created via emit_burst with spawn_rate=0 live and die.

        After burst, particles exist. After their max lifetime passes,
        all are gone and the emitter returns to zero.
        """
        config = ParticleSystemConfig(
            name="test",
            spawn_rate=0,
            max_particles=100,
            speed_min=0,
            speed_max=0,
            lifetime_min=0.5,
            lifetime_max=0.5,
        )
        emitter = ParticleEmitter(config)

        emitter.emit_burst(3, 0, 0, 100, 100)
        assert len(emitter.particles) == 3

        for _ in range(30):
            emitter.update(0.05, 0, 0, 100, 100)
        assert len(emitter.particles) == 0


class _SpyRenderer(ParticleRenderer):
    def __init__(self) -> None:
        self.calls: list[int] = []

    def prepare(self, particles, config) -> None:  # type: ignore[no-untyped-def]
        pass

    def draw(self, screen, offset_x, offset_y, zoom, blend=0) -> None:  # type: ignore[no-untyped-def]
        self.calls.append(blend)

    def on_config_change(self, config) -> None:  # type: ignore[no-untyped-def]
        pass


class TestParticleField:
    def _counts(self, field):
        return [len(layer.system.emitter.particles) for layer in field.layers]

    def test_particle_field_uses_persistent_field_contract(self):
        field = ParticleField(area=(0, 0, 1000, 600))
        assert len(field.layers) == 1
        for layer in field.layers:
            cfg = layer.system.config
            assert cfg.wrap is True
            assert cfg.spawn_rate == 0
            assert cfg.particle_shape == "fog"
            assert cfg.emission_shape == "rect"
            assert cfg.alpha_fade == "none"
            assert cfg.gravity_x == 0
            assert cfg.gravity_y == 0

    def test_particle_field_counts_stay_stable(self):
        field = ParticleField(area=(0, 0, 1000, 600))
        before = self._counts(field)
        for _ in range(300):
            field.update(0.016)
        assert self._counts(field) == before

    def test_replacement_fill_matches_initial_coverage(self):
        field = ParticleField(area=(0, 0, 1000, 600), density=0.5, quality="high")
        layer = field.layers[0]
        cfg = layer.system.config
        assert cfg.coverage == pytest.approx(0.5)
        assert cfg.field_quality == "high"
        initial = len(layer.system.emitter.particles)
        assert initial > 0
        layer.system.emitter.clear()
        assert layer.system.refill_if_field(*layer.area) == initial

    def test_density_controls_particle_count(self):
        sparse = ParticleField(area=(0, 0, 1000, 600), density=0.5)
        dense = ParticleField(area=(0, 0, 1000, 600), density=1.5)
        assert sum(self._counts(dense)) > sum(self._counts(sparse))

    def test_alpha_and_color_clamp_safely(self):
        field = ParticleField(area=(0, 0, 1000, 600), color=(999, -5, 30), alpha=999)
        cfg = field.layers[0].system.config
        assert cfg.start_color_r == 255
        assert cfg.start_color_g == 0
        assert cfg.start_color_b == 30
        assert cfg.start_color_a == 255
        assert cfg.end_color_a == 255

    def test_set_density_refills_count(self):
        field = ParticleField(area=(0, 0, 1000, 600), density=0.5)
        before = sum(self._counts(field))
        field.set_density(1.5)
        assert sum(self._counts(field)) > before

    def test_set_area_updates_layer_areas(self):
        field = ParticleField(area=(0, 0, 1000, 600))
        field.set_area((10, 20, 300, 200))
        assert field.layers[0].area == (10, 20, 300, 200)

    def test_set_motion_updates_config(self):
        field = ParticleField(area=(0, 0, 1000, 600))
        field.set_motion(direction=180, speed=(3, 8), spread=45)
        cfg = field.layers[0].system.config
        assert cfg.direction == 180
        assert cfg.speed_min == 3
        assert cfg.speed_max == 8
        assert cfg.spread == 45

    def test_set_color_updates_config(self):
        field = ParticleField(area=(0, 0, 1000, 600))
        field.set_color((180, 150, 100))
        cfg = field.layers[0].system.config
        assert (cfg.start_color_r, cfg.start_color_g, cfg.start_color_b) == (180, 150, 100)
        assert cfg.start_color_a == 14  # color only: alpha untouched

    def test_set_color_keeps_profile_layers(self):
        field = ParticleField(area=(0, 0, 1000, 600), profile=FOG_PROFILE)
        field.set_color((180, 150, 100))
        assert [layer.name for layer in field.layers] == ["far", "mid", "near"]
        assert field.layers[1].system.config.start_color_a == 16

    def test_quality_is_a_budget_dial_not_a_layer_trimmer(self):
        low = ParticleField(area=(0, 0, 1000, 600), profile=FOG_PROFILE, quality="low")
        high = ParticleField(area=(0, 0, 1000, 600), profile=FOG_PROFILE, quality="high")
        assert len(low.layers) == 3  # layer structure belongs to the profile
        assert len(high.layers) == 3
        assert sum(self._counts(high)) > sum(self._counts(low))
        assert high.layers[0].system.config.max_particles > low.layers[0].system.config.max_particles

    def test_global_alpha_scales_preset_alphas_and_clamps(self):
        low = ParticleField(area=(0, 0, 1000, 600), profile=FOG_PROFILE, global_alpha=0.5)
        high = ParticleField(area=(0, 0, 1000, 600), profile=FOG_PROFILE, global_alpha=99)
        assert low.layers[1].system.config.start_color_a == 8  # 16 * 0.5
        assert high.layers[1].system.config.start_color_a == 16  # clamped to 1.0

    def test_global_alpha_property_refills(self):
        field = ParticleField(area=(0, 0, 1000, 600), profile=FOG_PROFILE)
        field.global_alpha = 0.5
        assert field.global_alpha == 0.5
        assert field.layers[1].system.config.start_color_a == 8
        assert field.layers[2].system.config.start_color_a == 5  # 10 * 0.5

    def test_fog_profile_preserves_layer_names_and_defaults(self):
        field = ParticleField(
            area=(0, 0, 1000, 600), profile=FOG_PROFILE, direction=0, speed=(8, 8)
        )
        assert [layer.name for layer in field.layers] == ["far", "mid", "near"]
        assert field.layers[0].system.config.particle_size_min == 90
        assert field.layers[1].system.config.particle_size_min == 60
        assert field.layers[2].system.config.particle_size_min == 40
        assert field.layers[0].system.config.speed_min == pytest.approx(8 * 0.38)

    def test_field_emits_hand_verified_count(self):
        field = ParticleField(area=(0, 0, 100, 100), size=(10, 10), speed=(2, 2))
        assert self._counts(field) == [100]

    def test_quality_orders_counts_high_medium_low(self):
        def total(q):
            field = ParticleField(area=(0, 0, 1000, 600), profile=FOG_PROFILE, quality=q)
            return sum(self._counts(field))

        assert total("high") > total("medium") > total("low")

    def test_custom_profile_drives_layers(self):
        profile = FieldProfile(
            "dust",
            (
                FieldLayerSpec("blown", 50, 80, 1.0, 1.0, 12, 2.0),
                FieldLayerSpec("settled", 20, 30, 0.5, 0.7, 8, 3.0, True),
            ),
        )
        field = ParticleField(area=(10, 20, 1000, 600), profile=profile, ground_bias=True)
        assert [layer.name for layer in field.layers] == ["blown", "settled"]
        assert field.layers[0].system.config.particle_size_min == 50
        assert field.layers[1].area == (10, 230.0, 1000, 390.0)

    def test_ground_bias_moves_near_layer_to_lower_band(self):
        field = ParticleField(area=(10, 20, 1000, 600), profile=FOG_PROFILE, ground_bias=True)
        near = field.layers[-1]
        assert near.name == "near"
        assert near.area == (10, 230.0, 1000, 390.0)

        full = ParticleField(area=(10, 20, 1000, 600), profile=FOG_PROFILE, ground_bias=False)
        assert full.layers[-1].area == (10, 20, 1000, 600)

    def test_invalid_quality_errors(self):
        with pytest.raises(ValueError, match="quality"):
            ParticleField(area=(0, 0, 100, 100), quality="ultra")

    def test_with_alpha_returns_new_profile_with_scaled_alpha(self):
        light = FOG_PROFILE.with_alpha(0.5)
        assert light.name == FOG_PROFILE.name
        assert [p.alpha for p in light.presets] == [5, 8, 5]
        for scaled, source in zip(light.presets, FOG_PROFILE.presets, strict=True):
            assert (
                source.name,
                source.size_min,
                source.size_max,
                source.speed_min_mul,
                source.speed_max_mul,
                source.coverage,
                source.ground_layer,
            ) == (
                scaled.name,
                scaled.size_min,
                scaled.size_max,
                scaled.speed_min_mul,
                scaled.speed_max_mul,
                scaled.coverage,
                scaled.ground_layer,
            )

    def test_with_alpha_does_not_mutate_original(self):
        original = FOG_PROFILE.presets
        FOG_PROFILE.with_alpha(2.0)
        assert FOG_PROFILE.presets == original

    def test_with_alpha_clamps_and_sets_name(self):
        assert FOG_PROFILE.with_alpha(20.0).presets[1].alpha == 255
        assert FOG_PROFILE.with_alpha(0.0).presets[1].alpha == 0
        assert FOG_PROFILE.with_alpha(0.5, name="mist").name == "mist"
        assert FOG_PROFILE.with_alpha(0.5).name == "fog"

    def test_global_alpha_never_mutates_profile_data(self):
        before = tuple(p.alpha for p in FOG_PROFILE.presets)
        field = ParticleField(area=(0, 0, 1000, 600), profile=FOG_PROFILE)
        field.global_alpha = 0.5
        field.refill()
        assert tuple(p.alpha for p in FOG_PROFILE.presets) == before
        assert field.layers[1].system.config.start_color_a == 8

    def test_blend_flags_reach_renderer(self):
        spy = _SpyRenderer()
        field = ParticleField(area=(0, 0, 200, 150), profile=FOG_PROFILE, blend=pygame.BLEND_RGB_ADD)
        for layer in field.layers:
            layer.system.renderer = spy
        field.draw(pygame.Surface((200, 150), pygame.SRCALPHA), 0, 0, 1.0)
        assert len(spy.calls) == len(field.layers)
        assert all(blend == pygame.BLEND_RGB_ADD for blend in spy.calls)

    def test_default_blend_zero_reaches_renderer(self):
        spy = _SpyRenderer()
        field = ParticleField(area=(0, 0, 200, 150), profile=FOG_PROFILE)
        for layer in field.layers:
            layer.system.renderer = spy
        field.draw(pygame.Surface((200, 150), pygame.SRCALPHA), 0, 0, 1.0)
        assert len(spy.calls) == len(field.layers)
        assert all(blend == 0 for blend in spy.calls)

    def test_blend_kwarg_accepted_and_stored(self):
        for flag in (0, pygame.BLEND_RGB_ADD, pygame.BLEND_RGBA_ADD, pygame.BLEND_PREMULTIPLIED):
            field = ParticleField(area=(0, 0, 200, 150), blend=flag)
            assert field.blend == flag

    def test_draw_with_blend_flags_produces_pixels(self):
        field = ParticleField(area=(0, 0, 200, 150), profile=FOG_PROFILE, direction=0, speed=(4, 4))
        for _ in range(6):
            field.update(0.05)  # let the soft alpha fade-in finish
        flags = (0, pygame.BLEND_RGB_ADD, pygame.BLEND_RGBA_ADD, pygame.BLEND_PREMULTIPLIED)
        for flag in flags:
            field.blend = flag
            surf = pygame.Surface((200, 150), pygame.SRCALPHA)
            field.draw(surf, 0, 0, 1.0)
            raw = pygame.image.tobytes(surf, "RGBA")
            covered = sum(1 for i in range(0, len(raw), 4) if raw[i] or raw[i + 1] or raw[i + 2])
            assert covered > 200, f"blend {flag}: nothing drawn"

    def test_additive_composite_trick_brightens_scene(self):
        field = ParticleField(area=(0, 0, 200, 150), profile=FOG_PROFILE, direction=0, speed=(4, 4))
        for _ in range(6):
            field.update(0.05)  # let the soft alpha fade-in finish
        rgb = pygame.Surface((200, 150))
        field.draw(rgb, 0, 0, 1.0)
        scene = pygame.Surface((200, 150))
        scene.fill((10, 10, 10))
        scene.blit(rgb, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        raw = pygame.image.tobytes(scene, "RGB")
        total = sum(raw[i] for i in range(0, len(raw), 3))
        assert total > 200 * 150 * 10

    def test_direction_random_maps_to_omnidirectional_sentinel(self):
        field = ParticleField(area=(0, 0, 200, 150), direction="random")
        assert field.direction == "random"
        assert all(layer.system.config.direction == -1.0 for layer in field.layers)

    def test_direction_random_via_set_motion(self):
        field = ParticleField(area=(0, 0, 200, 150), direction=90)
        field.set_motion(direction="random")
        assert field.direction == "random"
        assert field.layers[0].system.config.direction == -1.0

    def test_direction_random_particles_move_every_way(self):
        import random

        random.seed(1234)
        field = ParticleField(area=(0, 0, 1000, 600), direction="random", size=(10, 12), speed=(2, 2))
        system = field.layers[0].system
        assert len(system.emitter.particles) >= 500, "guard needs a large sample"
        vx_signs = {1 if p.vx >= 0 else -1 for p in system.emitter.particles}
        vy_signs = {1 if p.vy >= 0 else -1 for p in system.emitter.particles}
        assert vx_signs == {-1, 1}, "random drift must cover both horizontal directions"
        assert vy_signs == {-1, 1}, "random drift must cover both vertical directions"

    def test_invalid_direction_string_errors(self):
        with pytest.raises(ValueError, match="direction"):
            ParticleField(area=(0, 0, 200, 150), direction="up")


class TestEditorKeyRoundTrip:
    """Editor-authored keys (mode/burst/timing/field) survive the parser."""

    def _editor_dict(self, **over):
        d = dict(
            emission_shape="rect",
            particle_shape="circle",
            particle_size_min=2,
            particle_size_max=6,
            spawn_rate=20,
            max_particles=100,
            lifetime_min=0.5,
            lifetime_max=2.0,
            speed_min=20,
            speed_max=60,
            direction=-1,
            spread=45,
            gravity_x=0,
            gravity_y=30,
            start_scale=1.0,
            end_scale=0.3,
            rotation_speed=0,
            alpha_fade="fade_out",
            wrap=False,
            fade_peak_alpha=None,
            mode="burst",
            burst_count=30,
            coverage=1.0,
            field_quality="high",
            ground_bias=True,
            timing={"emitter_duration": 2.0, "start_delay": 0.5, "loop": False, "burst_interval": 0.1},
        )
        d.update(over)
        return d

    def test_all_editor_keys_parsed_and_round_tripped(self):
        cfg = ParticleSystemConfig.from_dict(self._editor_dict(), name="ed")
        assert cfg.mode == "burst"
        assert cfg.burst_count == 30
        assert cfg.coverage == 1.0
        assert cfg.field_quality == "high"
        assert cfg.ground_bias is True
        assert cfg.timing.emitter_duration == 2.0
        assert cfg.timing.start_delay == 0.5
        assert cfg.timing.loop is False
        assert cfg.timing.burst_interval == 0.1
        # Editor JSON defaults to the 100% preview unit (4x).
        assert cfg.visual_scale == 4.0
        again = ParticleSystemConfig.from_dict(cfg.to_dict(), name="ed")
        assert again == cfg

    def test_programmatic_config_keeps_pixel_visual_scale(self):
        assert ParticleSystemConfig(name="px").visual_scale == 1.0

    def test_unknown_mode_and_quality_fall_back(self):
        cfg = ParticleSystemConfig.from_dict(self._editor_dict(mode="party", field_quality="ultra"))
        assert cfg.mode == "continuous"
        assert cfg.field_quality == "medium"

    def test_metadata_fields_are_keyword_only(self):
        cfg = ParticleSystemConfig("named", "rect", "circle")
        assert cfg.name == "named"
        assert cfg.emission_shape == "rect"
        assert cfg.particle_shape == "circle"
        assert cfg.id == "" and cfg.source == ""

    def test_legacy_wrap_zero_spawn_repaired_on_load(self):
        cfg = ParticleSystemConfig.from_dict(
            self._editor_dict(
                wrap=True,
                spawn_rate=0,
                mode="continuous",
                alpha_fade="none",
            )
        )
        assert cfg.spawn_rate == 20

    def test_wrapped_burst_zero_spawn_is_not_repaired(self):
        cfg = ParticleSystemConfig.from_dict(
            self._editor_dict(wrap=True, spawn_rate=0, mode="burst")
        )
        assert cfg.spawn_rate == 0

    def test_field_wrap_zero_spawn_kept_on_load(self):
        cfg = ParticleSystemConfig.from_dict(
            self._editor_dict(wrap=True, spawn_rate=0, mode="field")
        )
        assert cfg.spawn_rate == 0

    def test_bad_timing_falls_back_to_defaults(self):
        cfg = ParticleSystemConfig.from_dict(self._editor_dict(timing="nope"))
        assert cfg.timing == EmitterTiming()
        cfg = ParticleSystemConfig.from_dict(self._editor_dict(
            timing={"emitter_duration": -3, "start_delay": -1, "burst_interval": -0.5}))
        assert cfg.timing.emitter_duration == 0.0
        assert cfg.timing.start_delay == 0.0
        assert cfg.timing.loop is True  # absent -> default
        assert cfg.timing.burst_interval == 0.0
        # Non-bool loop normalizes to True, mirroring the editor.
        cfg = ParticleSystemConfig.from_dict(self._editor_dict(timing={"loop": "yes"}))
        assert cfg.timing.loop is True
        cfg = ParticleSystemConfig.from_dict(self._editor_dict(timing={"loop": 0}))
        assert cfg.timing.loop is True

    def test_malformed_new_keys_fall_back_silently(self):
        cfg = ParticleSystemConfig.from_dict(
            self._editor_dict(burst_count="30.5", coverage="bad", field_quality=None)
        )
        assert cfg.burst_count == 30
        assert cfg.coverage == 1.0
        assert cfg.field_quality == "medium"


class TestRingEmission:
    def test_ring_fill_area_is_annulus(self):
        cfg = ParticleSystemConfig(
            name="ring",
            emission_shape="ring",
            particle_size_min=10,
            particle_size_max=10,
        )
        radius = 10.0
        inner = radius * RING_INNER_RATIO
        expected = math.pi * (radius * radius - inner * inner)
        assert cfg.fill_area(20, 20) == pytest.approx(expected)

    def test_ring_emission_spawns_in_annulus(self):
        cfg = ParticleSystemConfig(
            name="ring",
            emission_shape="ring",
            particle_size_min=10,
            particle_size_max=10,
            speed_min=0,
            speed_max=0,
            max_particles=100,
        )
        emitter = ParticleEmitter(cfg)
        emitter.emit_burst(100, 0, 0, 200, 200)
        radius = 100.0
        inner = radius * RING_INNER_RATIO
        assert emitter.particles
        for p in emitter.particles:
            dist = math.hypot(p.x - 100.0, p.y - 100.0)
            assert inner - 1.0 <= dist <= radius + 1.0


class TestSpriteSize:
    def test_small_particle_keeps_its_size(self):
        assert _sprite_size(2.0, 1.0) == 2

    def test_subpixel_particle_is_one_pixel(self):
        assert _sprite_size(0.4, 1.0) == 1

    def test_zoom_scales_sprite(self):
        assert _sprite_size(4.0, 2.0) == 8

    def test_visual_scale_multiplies_sprite(self):
        assert _sprite_size(2.0, 1.0, 4.0) == 8

    def test_size_sweep_has_no_eight_pixel_jump(self):
        # Regression: sizes 1-7 used to collapse to 1 or 8, leaving a visual gap.
        assert [_sprite_size(float(n), 1.0) for n in range(1, 11)] == list(range(1, 11))

    def test_renderer_requests_exact_small_size(self, monkeypatch):
        import tilemap_parser.runtime.particles as particles_mod

        particles_mod.clear_texture_caches()
        requested = []
        real = particles_mod._get_scaled_texture

        def spy(shape, size_px):
            requested.append(size_px)
            return real(shape, size_px)

        monkeypatch.setattr(particles_mod, "_get_scaled_texture", spy)
        cfg = ParticleSystemConfig(
            name="tiny",
            particle_shape="square",
            particle_size_min=4,
            particle_size_max=4,
        )
        # size 4 * start_scale 0.5 -> current_size 2, which must stay 2px.
        p = particles_mod.Particle(
            10,
            10,
            0,
            0,
            1.0,
            4,
            (255, 255, 255, 255),
            (255, 255, 255, 255),
            0.5,
            0.5,
            0,
            1,
            "square",
        )
        renderer = particles_mod.SpriteBatchRenderer()
        renderer.on_config_change(cfg)
        renderer.prepare([p], cfg)
        renderer.draw(pygame.Surface((40, 40), pygame.SRCALPHA), 0, 0, 1.0)
        assert requested == [2]

    def test_renderer_applies_visual_scale(self, monkeypatch):
        import tilemap_parser.runtime.particles as particles_mod

        particles_mod.clear_texture_caches()
        requested = []
        real = particles_mod._get_scaled_texture

        def spy(shape, size_px):
            requested.append(size_px)
            return real(shape, size_px)

        monkeypatch.setattr(particles_mod, "_get_scaled_texture", spy)
        cfg = ParticleSystemConfig(
            name="tiny",
            particle_shape="square",
            particle_size_min=4,
            particle_size_max=4,
            visual_scale=4.0,
        )
        # size 4 * start_scale 0.5 * visual_scale 4 -> 8px.
        p = particles_mod.Particle(
            10,
            10,
            0,
            0,
            1.0,
            4,
            (255, 255, 255, 255),
            (255, 255, 255, 255),
            0.5,
            0.5,
            0,
            1,
            "square",
        )
        renderer = particles_mod.SpriteBatchRenderer()
        renderer.on_config_change(cfg)
        renderer.prepare([p], cfg)
        renderer.draw(pygame.Surface((40, 40), pygame.SRCALPHA), 0, 0, 1.0)
        assert requested == [8]


class TestParticleTextures:
    def test_fog_texture_is_radial_not_square(self):
        from tilemap_parser.runtime.particles import _get_base_texture

        tex = _get_base_texture("fog")
        # (4, 12) and (4, 4) share a Chebyshev radius; a square texture would
        # give them the same alpha. Radial fog must be fainter on the diagonal.
        edge = tex.get_at((4, 12)).a
        diagonal = tex.get_at((4, 4)).a
        assert tex.get_at((12, 12)).a > edge > diagonal

    def test_smoke_texture_fades_to_zero_at_edge(self):
        from tilemap_parser.runtime.particles import _get_base_texture

        tex = _get_base_texture("smoke")
        assert tex.get_at((2, 12)).a <= 4
        assert tex.get_at((12, 12)).a > 60


class TestEmitterClock:
    def _sys(self, **over):
        base = dict(
            name="clock", wrap=True, spawn_rate=60, max_particles=1000,
            particle_size_min=4, particle_size_max=4,
            lifetime_min=30.0, lifetime_max=30.0,
        )
        base.update(over)
        return ParticleSystem(ParticleSystemConfig(**base))

    def _step(self, ps, secs, area=(0, 0, 200, 200)):
        n = int(secs / (1.0 / 60.0))
        for _ in range(n):
            ps.update(1.0 / 60.0, *area)

    def test_default_timing_always_active(self):
        ps = self._sys()
        assert ps.phase == "active"
        self._step(ps, 1.0)
        assert ps.phase == "active"
        assert len(ps.emitter.particles) > 0

    def test_start_delay_gates_spawning(self):
        ps = self._sys(timing=EmitterTiming(start_delay=1.0))
        assert ps.phase == "delay"
        self._step(ps, 0.5)
        assert len(ps.emitter.particles) == 0
        self._step(ps, 0.7)
        assert ps.phase == "active"
        assert len(ps.emitter.particles) > 0

    def test_expiry_stops_spawning_without_loop(self):
        ps = self._sys(timing=EmitterTiming(emitter_duration=0.5, loop=False))
        self._step(ps, 1.0)
        assert ps.phase == "expired"
        before = len(ps.emitter.particles)
        assert before > 0
        self._step(ps, 0.5)
        assert len(ps.emitter.particles) == before

    def test_loop_restarts_clock(self):
        ps = self._sys(timing=EmitterTiming(emitter_duration=0.3, loop=True))
        self._step(ps, 0.5)
        assert ps.phase == "active"
        assert ps.clock < 0.3


class TestTriggerBurst:
    def _sys(self, **over):
        base = dict(
            name="burst", wrap=False, spawn_rate=0, max_particles=1000,
            particle_size_min=4, particle_size_max=4,
            lifetime_min=30.0, lifetime_max=30.0,
        )
        base.update(over)
        return ParticleSystem(ParticleSystemConfig(**base))

    def test_trigger_uses_config_burst_count(self):
        ps = self._sys(burst_count=25)
        assert ps.trigger_burst(0, 0, 100, 100) == 25

    def test_trigger_explicit_count(self):
        ps = self._sys()
        assert ps.trigger_burst(0, 0, 100, 100, count=7) == 7

    def test_trigger_fires_while_expired(self):
        ps = self._sys(timing=EmitterTiming(emitter_duration=0.2, loop=False))
        for _ in range(30):
            ps.update(1.0 / 60.0, 0, 0, 100, 100)
        assert ps.phase == "expired"
        assert ps.trigger_burst(0, 0, 100, 100, count=5) == 5

    def test_interval_spread_pops(self):
        ps = self._sys(timing=EmitterTiming(burst_interval=0.1))
        first = ps.trigger_burst(0, 0, 100, 100, count=30)
        assert first == 3  # ceil(30/10) immediate
        for _ in range(70):
            ps.update(1.0 / 60.0, 0, 0, 100, 100)
        assert len(ps.emitter.particles) == 30

    def test_rapid_triggers_queue_in_order(self):
        ps = self._sys(timing=EmitterTiming(burst_interval=0.1), speed_min=0, speed_max=0)
        assert ps.trigger_burst(0, 0, 10, 10, count=30) == 3
        assert ps.trigger_burst(200, 200, 10, 10, count=20) == 2
        for _ in range(200):
            ps.update(1.0 / 60.0, 0, 0, 400, 400)
        assert len(ps.emitter.particles) == 50
        xs = [p.x for p in ps.emitter.particles]
        assert min(xs) < 11
        assert max(xs) > 199


class TestRefillIfField:
    def _sys(self, **over):
        base = dict(
            name="refill", wrap=True, spawn_rate=0, mode="field",
            emission_shape="rect",
            particle_shape="square", particle_size_min=10, particle_size_max=10,
            speed_min=5, speed_max=10, max_particles=500,
            lifetime_min=30.0, lifetime_max=30.0,
        )
        base.update(over)
        return ParticleSystem(ParticleSystemConfig(**base))

    def test_first_update_auto_fills_field(self):
        ps = self._sys()
        assert len(ps.emitter.particles) == 0
        ps.update(1.0 / 60.0, 0, 0, 200, 200)
        assert len(ps.emitter.particles) == 400  # 200*200/100, medium density

    def test_non_field_never_fills(self):
        ps = self._sys(spawn_rate=20, mode="continuous")
        assert ps.refill_if_field(0, 0, 200, 200) == 0

    def test_field_tops_up_after_expiry(self):
        ps = self._sys(lifetime_min=0.05, lifetime_max=0.05)
        ps.update(1.0 / 60.0, 0, 0, 200, 200)
        assert len(ps.emitter.particles) == 400
        for _ in range(10):
            ps.update(1.0 / 60.0, 0, 0, 200, 200)
        assert len(ps.emitter.particles) == 400

    def test_ground_bias_fills_lower_band(self):
        ps = self._sys(ground_bias=True)
        ps.update(1.0 / 60.0, 0, 0, 200, 200)
        assert len(ps.emitter.particles) == 260  # 200*130/100

    def test_quality_scales_fill(self):
        ps = self._sys(field_quality="low")
        ps.update(1.0 / 60.0, 0, 0, 200, 200)
        assert len(ps.emitter.particles) == 288  # 400 * 0.72

    def test_set_config_refills_field(self):
        ps = self._sys()
        ps.update(1.0 / 60.0, 0, 0, 200, 200)
        assert len(ps.emitter.particles) == 400
        ps.set_config(ParticleSystemConfig(
            name="refill", wrap=True, spawn_rate=0, mode="field",
            emission_shape="rect",
            particle_shape="square", particle_size_min=10, particle_size_max=10,
            speed_min=5, speed_max=10, max_particles=500,
            lifetime_min=30.0, lifetime_max=30.0))
        ps.update(1.0 / 60.0, 0, 0, 200, 200)
        assert len(ps.emitter.particles) == 400


class TestParticleIdentityAndLookup:
    @staticmethod
    def _emitter(node_id: str, name: str, system_id: str) -> ParticleEmitterNode:
        parsed = ParsedNode(
            node_id=node_id,
            name=name,
            node_type="particle_emitter",
            area=ParsedObjectArea(x=1, y=2, w=3, h=4),
            layer_name="Objects",
            properties={
                "emission_shape": "point",
                "_source": {"library": "custom", "id": system_id, "name": name},
            },
        )
        return ParticleEmitterNode(parsed)

    def test_emitter_exposes_source_and_system_id(self):
        emitter = self._emitter("n1", "Spark", "8f2c1a7d")
        assert emitter.system_id == "8f2c1a7d"
        assert emitter.source["library"] == "custom"
        assert emitter.config.id == "8f2c1a7d"
        assert emitter.config.source == "custom"

    def test_emitter_rect_applies_render_scale(self):
        parsed = ParsedNode(
            node_id="n1",
            name="Spark",
            node_type="particle_emitter",
            area=ParsedObjectArea(x=408, y=43, w=72, h=114),
            layer_name="Objects",
            properties={"emission_shape": "point"},
        )
        emitter = ParticleEmitterNode(parsed, render_scale=4.5)
        assert emitter.rect == pygame.Rect(1836, 193, 324, 513)

    def test_find_returns_every_matching_placement(self):
        first = self._emitter("n1", "Spark", "a1")
        second = self._emitter("n2", "Spark", "a1")
        other = self._emitter("n3", "Spark", "b2")
        td = TilemapData.__new__(TilemapData)
        td.particle_emitters = [first, second, other]

        assert td.find_particle_emitters(name="Spark") == [first, second, other]
        assert td.find_particle_emitters(system_id="a1") == [first, second]
        assert td.find_particle_emitters(name="Spark", system_id="b2") == [other]
        assert td.find_particle_emitters(node_id="n2") == [second]
        assert td.find_particle_emitters(name="Nope") == []
        assert td.get_particle_emitter(node_id="n2") is second
        with pytest.raises(LookupError):
            td.get_particle_emitter(name="Spark")

    def test_parse_particle_libraries_only_scans_particles_folder(self, tmp_path):
        folder = tmp_path / "particles"
        folder.mkdir()
        (folder / "a.particles.json").write_text(
            json.dumps(
                {
                    "particle_systems": [
                        {"id": "a1", "name": "Spark", "config": {"spawn_rate": 5}}
                    ]
                }
            ),
            encoding="utf-8",
        )
        (folder / "b.particles.json").write_text(
            json.dumps(
                {
                    "particle_systems": [
                        {"id": "b1", "name": "Spark", "config": {"spawn_rate": 9}}
                    ]
                }
            ),
            encoding="utf-8",
        )
        ignored = tmp_path / "other"
        ignored.mkdir()
        (ignored / "c.particles.json").write_text("{not json", encoding="utf-8")

        systems = parse_particle_libraries(tmp_path)
        assert [(s.source, s.id, s.name) for s in systems] == [
            ("a", "a1", "Spark"),
            ("b", "b1", "Spark"),
        ]
