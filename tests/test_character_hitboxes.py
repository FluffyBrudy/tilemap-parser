"""
Tests for character hitbox windows (detection shapes).

Covers:
- parse_character_hitboxes / load_character_hitboxes (windows, hull, scale, errors)
- CharacterHitboxes lookups (windows_at, hull_aabb)
- HitWindow/ClipHitboxes helpers (contains_frame, scaled)
- HitboxState (sync active/inactive, flip, origin, caching, attribution fields)
- ObjectCollisionManager attached-state lifecycle, hit-once, allow_shapeless
"""

import json
import sys
import warnings
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from tilemap_parser import (
    CharacterHitboxes,
    CircleShape,
    ClipHitboxes,
    CollisionCache,
    CollisionPolygon,
    CollisionParseError,
    HitboxState,
    HitWindow,
    ObjectCollisionManager,
    RectangleShape,
    load_character_hitboxes,
    parse_animation_dict,
    parse_character_hitboxes,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


class _DummyObject:
    """Minimal collidable object for tests."""

    def __init__(
        self,
        x: float = 0.0,
        y: float = 0.0,
        shape="DEFAULT",
        collision_layer: int = 1,
        collision_mask: int = 0xFFFFFFFF,
    ):
        self.x = x
        self.y = y
        self.collision_shape = (
            RectangleShape(width=10.0, height=10.0) if shape == "DEFAULT" else shape
        )
        self.collision_layer = collision_layer
        self.collision_mask = collision_mask


def _hit(id="slash_1", frames=(2, 4), shapes=None, layer=2, mask=4, props=None):
    return {
        "id": id,
        "frames": list(frames),
        "shapes": shapes or [{"type": "circle", "radius": 8.0, "offset": [20.0, 10.0]}],
        "collision_layer": layer,
        "collision_mask": mask,
        "properties": props or {"damage": 12},
    }


def _hitbox_data(clips=None, name="barbarian"):
    return {
        "character_name": name,
        "clips": clips
        if clips is not None
        else {"attack_sword": {"hits": [_hit()]}},
    }


def _anim_library():
    return parse_animation_dict(
        {
            "animations": {
                "attack_sword": {
                    "name": "attack_sword",
                    "frames": [{"variant_id": i} for i in range(6)],
                }
            }
        }
    )


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


class TestParseCharacterHitboxes:
    @pytest.mark.parametrize("kind", ["rectangle", "circle", "capsule"])
    @pytest.mark.parametrize("offset", [[1], [1, 2, 3], [float("inf"), 0], [0, "1"]])
    def test_offset_requires_two_finite_coordinates(self, kind, offset):
        data = _hitbox_data()
        data["clips"]["attack_sword"]["hits"][0]["shapes"] = [
            {"type": kind, "width": 2, "height": 2, "radius": 1, "offset": offset}
        ]
        with pytest.raises(CollisionParseError, match="offset"):
            parse_character_hitboxes(data)

    @pytest.mark.parametrize("flag", ["collision_layer", "collision_mask"])
    def test_fractional_flags_rejected_and_top_level_zero_overrides(self, flag):
        data = _hitbox_data()
        hit = data["clips"]["attack_sword"]["hits"][0]
        del hit[flag]
        hit["properties"][flag] = 1.5
        with pytest.raises(CollisionParseError, match=flag):
            parse_character_hitboxes(data)
        hit[flag] = 0
        window = parse_character_hitboxes(data).windows_at("attack_sword", 3)[0]
        assert getattr(window, flag) == 0
        hit[flag] = 1.5
        with pytest.raises(CollisionParseError, match=flag):
            parse_character_hitboxes(data)

    def test_render_scale_overflow_is_parse_error(self):
        with pytest.raises(CollisionParseError):
            parse_character_hitboxes(_hitbox_data(), render_scale=10**400)

    @pytest.mark.parametrize("radius, offset, scale, error", [
        (1e308, [0, 0], 2.0, "scaled hull"),
        (1.0, [1e308, 0], 2.0, "scaled hull"),
        (1e308, [0, 0], 1.5, None),
        (6e307, [6e307, 0], 2.0, "scaled hull"),
    ])
    def test_scaled_circle_and_hull_remain_finite(self, radius, offset, scale, error):
        data = _hitbox_data()
        data["clips"]["attack_sword"]["hits"][0]["shapes"] = [
            {"type": "circle", "radius": radius, "offset": offset}
        ]
        if error:
            with pytest.raises(CollisionParseError, match=error):
                parse_character_hitboxes(data, render_scale=scale)
        else:
            window = parse_character_hitboxes(data, render_scale=scale).windows_at("attack_sword", 3)[0]
            assert window.shapes[0].radius == 1.5e308

    def test_basic_window(self):
        hb = parse_character_hitboxes(_hitbox_data())
        assert hb.name == "barbarian"
        assert "attack_sword" in hb.clips
        window = hb.clips["attack_sword"].windows[0]
        assert window.id == "slash_1"
        assert window.frame_start == 2 and window.frame_end == 4
        assert window.collision_layer == 2
        assert window.collision_mask == 4
        assert window.properties == {"damage": 12}
        assert isinstance(window.shapes[0], CircleShape)

    def test_windows_at_sparse(self):
        hb = parse_character_hitboxes(_hitbox_data())
        assert len(hb.windows_at("attack_sword", 2)) == 1
        assert len(hb.windows_at("attack_sword", 3)) == 1
        assert len(hb.windows_at("attack_sword", 4)) == 1
        assert hb.windows_at("attack_sword", 1) == []
        assert hb.windows_at("attack_sword", 5) == []
        assert hb.windows_at("idle", 0) == []

    def test_hull_union(self):
        data = _hitbox_data(
            clips={
                "attack_sword": {
                    "hits": [
                        _hit(
                            id="a",
                            frames=(0, 1),
                            shapes=[{"type": "polygon", "vertices": [[12, 4], [30, 8], [28, 20]]}],
                        ),
                        _hit(
                            id="b",
                            frames=(3, 4),
                            shapes=[{"type": "circle", "radius": 8.0, "offset": [20.0, 10.0]}],
                        ),
                    ]
                }
            }
        )
        hb = parse_character_hitboxes(data)
        # polygon: (12,4,30,20); circle: (12,2,28,18) -> union (12,2,30,20)
        assert hb.hull_aabb("attack_sword") == (12.0, 2.0, 30.0, 20.0)
        assert hb.hull_aabb("idle") is None

    def test_empty_clip_no_hull(self):
        hb = parse_character_hitboxes(_hitbox_data(clips={"idle": {"hits": []}}))
        assert hb.clips["idle"].hull is None
        assert hb.windows_at("idle", 0) == []

    def test_layer_mask_from_properties_fallback(self):
        data = _hitbox_data()
        del data["clips"]["attack_sword"]["hits"][0]["collision_layer"]
        del data["clips"]["attack_sword"]["hits"][0]["collision_mask"]
        data["clips"]["attack_sword"]["hits"][0]["properties"] = {
            "collision_layer": 3,
            "collision_mask": 8,
        }
        window = parse_character_hitboxes(data).windows_at("attack_sword", 3)[0]
        assert window.collision_layer == 3
        assert window.collision_mask == 8

    def test_render_scale_scales_shapes_and_hull(self):
        hb = parse_character_hitboxes(_hitbox_data(), render_scale=2.0)
        window = hb.windows_at("attack_sword", 3)[0]
        assert window.shapes[0].radius == 16.0
        assert window.shapes[0].offset == (40.0, 20.0)
        assert hb.hull_aabb("attack_sword") == (24.0, 4.0, 56.0, 36.0)

    def test_invalid_render_scale_raises(self):
        with pytest.raises(CollisionParseError):
            parse_character_hitboxes(_hitbox_data(), render_scale=0.0)

    def test_missing_character_name_raises(self):
        data = _hitbox_data()
        del data["character_name"]
        with pytest.raises(CollisionParseError):
            parse_character_hitboxes(data)

    def test_invalid_frame_range_raises(self):
        for frames in ((4, 2), (-1, 3)):
            data = _hitbox_data()
            data["clips"]["attack_sword"]["hits"][0]["frames"] = list(frames)
            with pytest.raises(CollisionParseError):
                parse_character_hitboxes(data)

    def test_empty_shapes_raises(self):
        data = _hitbox_data()
        data["clips"]["attack_sword"]["hits"][0]["shapes"] = []
        with pytest.raises(CollisionParseError):
            parse_character_hitboxes(data)

    def test_unknown_shape_raises(self):
        data = _hitbox_data()
        data["clips"]["attack_sword"]["hits"][0]["shapes"] = [{"type": "triangle"}]
        with pytest.raises(CollisionParseError):
            parse_character_hitboxes(data)

    def test_concave_polygon_warns_but_parses(self):
        data = _hitbox_data()
        # L-shaped (concave) polygon
        data["clips"]["attack_sword"]["hits"][0]["shapes"] = [
            {"type": "polygon", "vertices": [[0, 0], [10, 0], [10, 10], [5, 10], [5, 4], [0, 4]]}
        ]
        with pytest.warns(UserWarning, match="concave"):
            hb = parse_character_hitboxes(data)
        assert len(hb.windows_at("attack_sword", 3)) == 1

    def test_duplicate_window_id_warns(self):
        data = _hitbox_data(clips={"attack_sword": {"hits": [_hit(id="x"), _hit(id="x", frames=(5, 5))]}})
        with pytest.warns(UserWarning, match="duplicate"):
            parse_character_hitboxes(data)

    def test_anim_library_validates_clip(self):
        data = _hitbox_data(clips={"nonexistent": {"hits": [_hit()]}})
        with pytest.raises(CollisionParseError, match="not found in animation library"):
            parse_character_hitboxes(data, anim_library=_anim_library())

    def test_anim_library_validates_frame_range(self):
        data = _hitbox_data()
        data["clips"]["attack_sword"]["hits"][0]["frames"] = [5, 6]  # clip has 6 frames (0..5)
        with pytest.raises(CollisionParseError, match="frame_end"):
            parse_character_hitboxes(data, anim_library=_anim_library())

    def test_anim_library_accepts_valid(self):
        data = _hitbox_data()
        data["clips"]["attack_sword"]["hits"][0]["frames"] = [5, 5]
        hb = parse_character_hitboxes(data, anim_library=_anim_library())
        assert len(hb.windows_at("attack_sword", 5)) == 1

    def test_anim_library_validates_empty_clips(self):
        unknown = _hitbox_data(clips={"nonexistent": {"hits": []}})
        with pytest.raises(CollisionParseError, match="not found in animation library"):
            parse_character_hitboxes(unknown, anim_library=_anim_library())

        known = _hitbox_data(clips={"attack_sword": {"hits": []}})
        hb = parse_character_hitboxes(known, anim_library=_anim_library())
        assert hb.windows_at("attack_sword", 0) == []


class TestLoadCharacterHitboxes:
    def test_load_missing_gives_none(self, tmp_path):
        assert load_character_hitboxes(tmp_path / "nope.hitbox.json") is None

    @pytest.mark.parametrize("contents", [b"\xff", b"{"])
    def test_load_reports_decoding_and_json_errors(self, tmp_path, contents):
        path = tmp_path / "bad.hitbox.json"
        path.write_bytes(contents)
        with pytest.raises(CollisionParseError, match="Cannot load"):
            load_character_hitboxes(path)

    def test_load_roundtrip(self, tmp_path):
        import json

        path = tmp_path / "barbarian.hitbox.json"
        path.write_text(json.dumps(_hitbox_data()), encoding="utf-8")
        hb = load_character_hitboxes(path)
        assert isinstance(hb, CharacterHitboxes)
        assert len(hb.windows_at("attack_sword", 3)) == 1


# ---------------------------------------------------------------------------
# Window helpers
# ---------------------------------------------------------------------------


class TestHitWindow:
    def test_contains_frame_inclusive(self):
        w = HitWindow(id="w", frame_start=2, frame_end=4)
        assert w.contains_frame(1) is False
        assert w.contains_frame(2) is True
        assert w.contains_frame(4) is True
        assert w.contains_frame(5) is False

    def test_scaled(self):
        w = HitWindow(id="w", frame_start=1, frame_end=3,
                      shapes=[RectangleShape(width=10.0, height=5.0, offset=(2.0, 3.0))])
        s = w.scaled(2.0)
        assert s.shapes[0].width == 20.0
        assert s.frame_start == 1 and s.frame_end == 3

    def test_clip_scaled_hull(self):
        c = ClipHitboxes(clip="c", windows=[], hull=(0.0, 0.0, 10.0, 20.0))
        assert c.scaled(3.0).hull == (0.0, 0.0, 30.0, 60.0)
        assert ClipHitboxes(clip="c").scaled(2.0).hull is None


# ---------------------------------------------------------------------------
# HitboxState
# ---------------------------------------------------------------------------


class TestHitboxState:
    def _state(self, flip_size=None):
        hb = parse_character_hitboxes(
            _hitbox_data(
                clips={
                    "attack_sword": {"hits": [_hit(shapes=[
                        {"type": "rectangle", "width": 10.0, "height": 6.0, "offset": [20.0, 4.0]},
                    ])]}
                }
            )
        )
        owner = _DummyObject(x=100.0, y=50.0)
        state = HitboxState(hb, owner, sprite_size=flip_size)
        return state, owner

    def test_active_sync_sets_fields(self):
        state, _ = self._state()
        state.sync("attack_sword", 3)
        assert state.active is True
        assert state.window_id == "slash_1"
        assert state.window is not None and state.window.id == "slash_1"
        assert state.collision_layer == 2
        assert state.collision_mask == 4
        assert state.properties == {"damage": 12}
        assert isinstance(state.collision_shapes[0], RectangleShape)
        assert state.collision_shapes[0].offset == (20.0, 4.0)

    def test_inactive_frames_clear_state(self):
        state, _ = self._state()
        state.sync("attack_sword", 3)
        state.sync("attack_sword", 5)
        assert state.active is False
        assert state.collision_shapes == []
        assert state.collision_layer == 0
        assert state.window_id is None
        assert state.window is None

    def test_none_clip_clears_state(self):
        state, _ = self._state()
        state.sync("attack_sword", 3)
        state.sync(None, 0)
        assert state.active is False

    def test_unknown_clip_is_inactive(self):
        state, _ = self._state()
        state.sync("idle", 0)
        assert state.active is False

    def test_sync_caches_by_key(self):
        state, _ = self._state()
        state.sync("attack_sword", 3)
        first = state.collision_shapes
        state.sync("attack_sword", 3)  # same key -> cached, same list object
        assert state.collision_shapes is first
        state.sync("attack_sword", 4)
        assert state.collision_shapes is not first

    def test_sync_does_not_mutate_parsed_shapes(self):
        state, _ = self._state(flip_size=(32.0, 16.0))
        state.sync("attack_sword", 3, flip_h=True)
        state.sync("attack_sword", 3)
        assert state.collision_shapes[0].offset == (20.0, 4.0)

    def test_flip_requires_sprite_size(self):
        state, _ = self._state()
        with pytest.raises(ValueError, match="sprite_size"):
            state.sync("attack_sword", 3, flip_h=True)

    def test_flip_mirrors_offset(self):
        state, _ = self._state(flip_size=(32.0, 16.0))
        state.sync("attack_sword", 3, flip_h=True)
        # sprite w=32: mirrored offset x = 32 - (20 + 10) = 2
        assert state.collision_shapes[0].offset == (2.0, 4.0)

    def test_first_window_wins_on_overlap(self):
        hb = parse_character_hitboxes(
            _hitbox_data(
                clips={
                    "c": {
                        "hits": [
                            _hit(id="first", frames=(0, 3), props={"damage": 1}),
                            _hit(id="second", frames=(2, 4), props={"damage": 2}),
                        ]
                    }
                }
            )
        )
        state = HitboxState(hb, _DummyObject())
        state.sync("c", 2)
        assert state.window_id == "first"
        state.sync("c", 4)
        assert state.window_id == "second"

    def test_origin_translates_shapes(self):
        state, _ = self._state()
        state.sync("attack_sword", 3, origin=(-10.0, 5.0))
        assert state.collision_shapes[0].offset == (10.0, 9.0)

    def test_origin_applies_after_flip(self):
        state, _ = self._state(flip_size=(32.0, 16.0))
        state.sync("attack_sword", 3, flip_h=True, origin=(5.0, -2.0))
        # mirrored offset is (2, 4); origin shifts it to (7, 2)
        assert state.collision_shapes[0].offset == (7.0, 2.0)

    def test_origin_is_part_of_the_cache_key(self):
        state, _ = self._state()
        state.sync("attack_sword", 3)
        first = state.collision_shapes
        state.sync("attack_sword", 3, origin=(2.0, 3.0))
        second = state.collision_shapes
        assert second is not first
        assert second[0].offset == (22.0, 7.0)
        state.sync("attack_sword", 3, origin=(2.0, 3.0))
        assert state.collision_shapes is second

    def test_zero_origin_is_the_default_key(self):
        state, _ = self._state()
        state.sync("attack_sword", 3)
        first = state.collision_shapes
        state.sync("attack_sword", 3, origin=(0.0, 0.0))
        assert state.collision_shapes is first

    def test_origin_does_not_mutate_parsed_shapes(self):
        state, _ = self._state()
        state.sync("attack_sword", 3, origin=(100.0, -50.0))
        state.sync("attack_sword", 3)
        assert state.collision_shapes[0].offset == (20.0, 4.0)

    def test_origin_translates_polygon_vertices(self):
        hb = parse_character_hitboxes(
            _hitbox_data(
                clips={
                    "c": {
                        "hits": [
                            _hit(
                                id="poly",
                                frames=(0, 0),
                                shapes=[
                                    {
                                        "type": "polygon",
                                        "vertices": [[1, 2], [5, 2], [3, 6]],
                                    }
                                ],
                            )
                        ]
                    }
                }
            )
        )
        state = HitboxState(hb, _DummyObject())
        state.sync("c", 0, origin=(10.0, -3.0))
        shape = state.collision_shapes[0]
        assert isinstance(shape, CollisionPolygon)
        assert shape.vertices == [(11.0, -1.0), (15.0, -1.0), (13.0, 3.0)]

    def test_origin_must_be_finite(self):
        state, _ = self._state()
        with pytest.raises(ValueError, match="origin"):
            state.sync("attack_sword", 3, origin=(float("nan"), 0.0))


# ---------------------------------------------------------------------------
# Frame size provenance
# ---------------------------------------------------------------------------


class TestFrameSizeContract:
    """Scale provenance: parse validates lib.render_scale == render_scale
    and publishes the authoritative frame_size for flip math."""

    def _scaled_lib(self, render_scale=3.0, tile=(48, 48)):
        lib = _anim_library()
        lib.render_scale = render_scale
        lib.tile_size = tile
        return lib

    def test_scaled_library_frame_size_propagates(self):
        hb = parse_character_hitboxes(
            _hitbox_data(), anim_library=self._scaled_lib(), render_scale=3.0
        )
        assert hb.frame_size == (48.0, 48.0)
        # shapes scaled to the same world units
        assert hb.clips["attack_sword"].windows[0].shapes[0].radius == 24.0

    def test_scale_mismatch_rejected_at_load(self):
        with pytest.raises(CollisionParseError, match="render_scale"):
            parse_character_hitboxes(
                _hitbox_data(), anim_library=_anim_library(), render_scale=3.0
            )

    def test_scaled_library_mismatch_rejected(self):
        with pytest.raises(CollisionParseError, match="render_scale"):
            parse_character_hitboxes(
                _hitbox_data(), anim_library=self._scaled_lib(), render_scale=1.0
            )

    def test_scaled_result_scales_frame_size_with_shapes(self):
        hb = parse_character_hitboxes(
            _hitbox_data(), anim_library=self._scaled_lib(2.0, (64, 64)), render_scale=2.0
        )
        assert hb.frame_size == (64.0, 64.0)
        doubled = hb.scaled(2.0)
        # frame_size lives in the same world units as the shapes; a stale
        # value would misalign flipped shapes.
        assert doubled.frame_size == (128.0, 128.0)
        assert doubled.clips["attack_sword"].windows[0].shapes[0].radius == 32.0

    def test_invalid_library_tile_size_rejected(self):
        lib = _anim_library()
        lib.tile_size = (0, 16)
        with pytest.raises(CollisionParseError, match="tile_size"):
            parse_character_hitboxes(_hitbox_data(), anim_library=lib)

    def test_non_finite_library_tile_size_rejected(self):
        for tile in ((float("inf"), 16), (16, float("nan"))):
            lib = _anim_library()
            lib.tile_size = tile
            with pytest.raises(CollisionParseError, match="tile_size"):
                parse_character_hitboxes(_hitbox_data(), anim_library=lib)


class TestHitboxStateFrameSize:
    def _lib_hitboxes(self, render_scale=3.0, tile=(48, 48), *, span=(1, 1)):
        lib = _anim_library()
        lib.render_scale = render_scale
        lib.tile_size = tile
        frame = lib.animations["attack_sword"].frames[3]
        frame.span_w, frame.span_h = span
        return parse_character_hitboxes(
            _hitbox_data(
                clips={
                    "attack_sword": {
                        "hits": [
                            _hit(
                                shapes=[
                                    {
                                        "type": "rectangle",
                                        "width": 10.0,
                                        "height": 6.0,
                                        "offset": [20.0, 4.0],
                                    }
                                ]
                            )
                        ]
                    }
                }
            ),
            anim_library=lib,
            render_scale=render_scale,
        )

    def _state(self, hb, sprite_size=None):
        owner = _DummyObject(x=100.0, y=50.0)
        return HitboxState(hb, owner, sprite_size=sprite_size), owner

    def test_flip_uses_frame_size_without_sprite_size(self):
        hb = self._lib_hitboxes()  # scaled x3: rect offset (60, 12), w 30
        state, _ = self._state(hb)  # no sprite_size at all
        state.sync("attack_sword", 3, flip_h=True)
        # frame w=48: mirrored offset x = 48 - (60 + 30) = -42
        assert state.collision_shapes[0].offset == (-42.0, 12.0)

    def test_flip_uses_selected_frame_span(self):
        hb = self._lib_hitboxes(span=(2, 1))
        state, _ = self._state(hb)
        state.sync("attack_sword", 2, flip_h=True)
        assert state.collision_shapes[0].offset == (-42.0, 12.0)
        state.sprite_size = (96, 48)
        state.sync("attack_sword", 3, flip_h=True)
        assert state.collision_shapes[0].offset == (6.0, 12.0)
        with pytest.raises(ValueError, match="frame_size"):
            state.sync("attack_sword", 4, flip_h=True)

    @pytest.mark.parametrize("size", [(float("nan"), 48), (48, float("inf")), (48, 0)])
    def test_invalid_sprite_size_raises_even_with_library(self, size):
        state, _ = self._state(self._lib_hitboxes(), sprite_size=size)
        with pytest.raises(ValueError, match="finite and positive"):
            state.sync("attack_sword", 3, flip_h=True)

    def test_flip_twice_is_identity(self):
        hb = self._lib_hitboxes()
        state, _ = self._state(hb)
        state.sync("attack_sword", 3, flip_h=True)
        state.sync("attack_sword", 3, flip_h=False)
        assert state.collision_shapes[0].offset == (60.0, 12.0)

    def test_mismatched_sprite_size_raises_loudly(self):
        hb = self._lib_hitboxes()
        state, _ = self._state(hb, sprite_size=(16.0, 16.0))  # wrong: unscaled size
        with pytest.raises(ValueError, match="frame_size"):
            state.sync("attack_sword", 3, flip_h=True)

    def test_failed_sync_can_be_retried_without_force(self):
        hb = self._lib_hitboxes()
        state, _ = self._state(hb, sprite_size=(16.0, 16.0))
        with pytest.raises(ValueError, match="frame_size"):
            state.sync("attack_sword", 3, flip_h=True)
        assert not state.active

        assert hb.frame_size is not None
        state.sprite_size = hb.frame_size
        state.sync("attack_sword", 3, flip_h=True)
        assert state.active

    def test_matching_sprite_size_accepted(self):
        hb = self._lib_hitboxes()
        state, _ = self._state(hb, sprite_size=(48, 48))
        state.sync("attack_sword", 3, flip_h=True)
        assert state.collision_shapes[0].offset == (-42.0, 12.0)

    def test_flip_without_frame_size_or_sprite_size_raises(self):
        hb = parse_character_hitboxes(_hitbox_data())  # no anim library
        state, _ = self._state(hb)
        with pytest.raises(ValueError, match="sprite_size"):
            state.sync("attack_sword", 3, flip_h=True)



# ---------------------------------------------------------------------------
# Manager allow_shapeless
# ---------------------------------------------------------------------------


class TestAllowShapeless:
    def test_default_refuses_shapeless(self):
        shapeless = _DummyObject(shape=None)
        manager = ObjectCollisionManager()
        with pytest.warns(UserWarning, match="no collision shapes"):
            manager.add_object(shapeless)
        assert len(manager) == 0

    def test_allow_shapeless_registers(self):
        shapeless = _DummyObject(shape=None)
        manager = ObjectCollisionManager()
        manager.add_object(shapeless, allow_shapeless=True)
        assert len(manager) == 1
        assert shapeless in manager

    def test_shapeless_inert_in_all_vs_all(self):
        shapeless = _DummyObject(shape=None)
        solid = _DummyObject(x=0.0, y=0.0, shape=RectangleShape(width=10.0, height=10.0))
        manager = ObjectCollisionManager()
        manager.add_object(shapeless, allow_shapeless=True)
        manager.add_object(solid)
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # any warning fails the test
            assert manager.check_all_collisions() == []


# ---------------------------------------------------------------------------
# Attached hitbox states — fixture model over ObjectCollisionManager
# ---------------------------------------------------------------------------


class TestAttachedHitboxes:
    """attach_hitboxes: the state is a broadphase entry beside its owner's
    body, hits are event-only and attributed via hitbox_a/hitbox_b."""

    def _manager(
        self,
        *,
        frame=3,
        clip="attack_sword",
        target_x=22.0,
        target_layer=4,  # window layer=2/mask=4: target offers layer 4, window layer 2
        target_mask=0xFFFFFFFF,
        window_x_off=20.0,
        window_y_off=10.0,
        owner_layer=1,
        window_mask=4,
    ):
        attacker = _DummyObject(
            x=0.0, y=0.0, collision_layer=owner_layer, collision_mask=0xFFFFFFFF
        )
        target = _DummyObject(
            x=target_x, y=0.0,
            collision_layer=target_layer, collision_mask=target_mask,
        )
        hitboxes = parse_character_hitboxes(
            _hitbox_data(
                clips={
                    clip: {
                        "hits": [
                            _hit(
                                mask=window_mask,
                                shapes=[
                                    {
                                        "type": "circle",
                                        "radius": 8.0,
                                        "offset": [window_x_off, window_y_off],
                                    }
                                ]
                            )
                        ]
                    }
                }
            )
        )
        state = HitboxState(hitboxes, attacker)
        state.sync(clip, frame)
        manager = ObjectCollisionManager()
        manager.add_object(attacker, hitbox_state=state)
        manager.add_object(target)
        return manager, attacker, target, state

    def test_active_window_hits_target(self):
        mgr, attacker, target, state = self._manager()
        hits = mgr.check_all_collisions()
        assert len(hits) == 1
        hit = hits[0]
        assert hit.via_hitbox
        assert hit.hitbox_a is state
        assert hit.hitbox_b is None
        assert hit.object_a is attacker and hit.object_b is target
        assert hit.other(attacker) is target
        assert hit.other(target) is attacker
        assert state.window_id == "slash_1"
        assert state.properties == {"damage": 12}

    def test_add_object_attaches_state_atomically(self):
        mgr, attacker, _, state = self._manager()
        assert mgr.attached_states(attacker) == (state,)

        other = _DummyObject()
        foreign_state = HitboxState(parse_character_hitboxes(_hitbox_data()), other)
        manager = ObjectCollisionManager()
        with pytest.raises(ValueError, match="does not match"):
            manager.add_object(attacker, hitbox_state=foreign_state)
        assert attacker not in manager
        assert manager.attached_states(attacker) == ()

        manager.add_object(attacker, hitbox_state=state)
        assert attacker in manager
        assert manager.attached_states(attacker) == (state,)

    def test_shapeless_owner_registers_with_attached_state(self):
        attacker = _DummyObject(x=0.0, y=0.0, shape=None)
        target = _DummyObject(x=22.0, y=0.0, collision_layer=4)
        state = HitboxState(parse_character_hitboxes(_hitbox_data()), attacker)
        state.sync("attack_sword", 3)

        manager = ObjectCollisionManager()
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            manager.add_object(attacker, hitbox_state=state)
        manager.add_object(target)

        assert attacker in manager
        assert manager.attached_states(attacker) == (state,)
        assert len(manager.check_all_collisions()) == 1

    def test_attach_rejects_owner_not_in_manager(self):
        attacker = _DummyObject()
        state = HitboxState(parse_character_hitboxes(_hitbox_data()), attacker)
        manager = ObjectCollisionManager()
        with pytest.raises(ValueError, match="not in the collision manager"):
            manager.attach_hitboxes(attacker, state)

    def test_attach_rejects_state_with_different_owner(self):
        owner = _DummyObject()
        other = _DummyObject()
        state = HitboxState(parse_character_hitboxes(_hitbox_data()), other)
        manager = ObjectCollisionManager([owner])
        with pytest.raises(ValueError, match="does not match"):
            manager.attach_hitboxes(owner, state)

    def test_attach_rejects_duplicate_state(self):
        mgr, attacker, _, state = self._manager()
        with pytest.raises(ValueError, match="already attached"):
            mgr.attach_hitboxes(attacker, state)

    def test_hit_once_suppresses_repeat_within_window(self):
        mgr, _, _, _ = self._manager()
        assert len(mgr.check_all_collisions(hit_once=True)) == 1
        assert mgr.check_all_collisions(hit_once=True) == []

    def test_hit_once_resets_when_state_leaves_and_reenters_window(self):
        mgr, _, _, state = self._manager()
        assert len(mgr.check_all_collisions(hit_once=True)) == 1
        assert mgr.check_all_collisions(hit_once=True) == []

        # Frame 5 is outside the default [2, 4] window.
        state.sync("attack_sword", 5)
        assert mgr.check_all_collisions(hit_once=True) == []
        state.sync("attack_sword", 3)
        assert len(mgr.check_all_collisions(hit_once=True)) == 1

    def test_hit_once_resets_when_window_reactivates_between_queries(self):
        mgr, _, _, state = self._manager()
        assert len(mgr.check_all_collisions(hit_once=True)) == 1
        state.sync("attack_sword", 5)
        state.sync("attack_sword", 3)
        assert len(mgr.check_all_collisions(hit_once=True)) == 1

    def test_remove_object_forgets_only_removed_target(self):
        mgr, _, removed, _ = self._manager(target_x=14.0)
        live = _DummyObject(x=25.0, collision_layer=4)
        mgr.add_object(live)
        assert len(mgr.check_all_collisions(hit_once=True)) == 2

        mgr.remove_object(removed)
        mgr.add_object(removed)
        hits = mgr.check_all_collisions(hit_once=True)
        assert len(hits) == 1
        assert removed in (hits[0].object_a, hits[0].object_b)

    def test_hit_once_resets_when_a_clip_reuses_the_same_window_id(self):
        hitboxes = parse_character_hitboxes(
            _hitbox_data(
                clips={
                    "attack_sword": {"hits": [_hit(id="slash_1", frames=(0, 0))]},
                    "attack_sword_2": {"hits": [_hit(id="slash_1", frames=(0, 0))]},
                }
            )
        )
        attacker = _DummyObject(x=0.0, y=0.0)
        target = _DummyObject(x=22.0, y=0.0, collision_layer=4)
        state = HitboxState(hitboxes, attacker)
        state.sync("attack_sword", 0)
        manager = ObjectCollisionManager()
        manager.add_object(attacker, hitbox_state=state)
        manager.add_object(target)

        assert len(manager.check_all_collisions(hit_once=True)) == 1
        state.sync("attack_sword_2", 0)
        assert len(manager.check_all_collisions(hit_once=True)) == 1

    def test_hit_once_does_not_suppress_body_hits(self):
        mgr, _, _, _ = self._manager(frame=0, target_x=5.0)
        assert len(mgr.check_all_collisions(hit_once=True)) == 1
        assert len(mgr.check_all_collisions(hit_once=True)) == 1

    def test_check_object_hit_once_is_consistent(self):
        mgr, attacker, target, _ = self._manager()
        assert len(mgr.check_object(attacker, hit_once=True)) == 1
        assert mgr.check_object(attacker, hit_once=True) == []
        assert mgr.check_object_first(target, hit_once=True) is None

    def test_detach_resets_hit_once_bookkeeping(self):
        mgr, attacker, _, state = self._manager()
        assert len(mgr.check_all_collisions(hit_once=True)) == 1
        mgr.detach_hitboxes(attacker, state)
        mgr.attach_hitboxes(attacker, state)
        assert len(mgr.check_all_collisions(hit_once=True)) == 1

    def test_event_only_hit_refuses_resolve(self):
        mgr, attacker, target, state = self._manager()
        hit = mgr.check_object_first(target)
        assert hit is not None and hit.via_hitbox
        attacker_x = attacker.x
        with pytest.raises(RuntimeError, match="event-only"):
            hit.resolve()
        assert attacker.x == attacker_x  # nothing moved

    def test_body_hits_still_resolve_normally(self):
        attacker = _DummyObject(x=0.0, y=0.0)
        target = _DummyObject(x=5.0, y=0.0, collision_layer=4)
        manager = ObjectCollisionManager()
        manager.add_object(attacker)
        manager.add_object(target)
        data = _hitbox_data()
        data["clips"]["attack_sword"]["hits"][0]["shapes"] = [
            {"type": "circle", "radius": 8.0, "offset": [60.0, 10.0]}
        ]
        state = HitboxState(parse_character_hitboxes(data), attacker)
        state.sync("attack_sword", 3)
        manager.attach_hitboxes(attacker, state)
        hits = manager.check_all_collisions()
        assert len(hits) == 1  # bodies overlap; window circle sits far away
        assert not hits[0].via_hitbox
        hits[0].resolve()  # body push-apart still allowed
        assert attacker.x < 0.0 and target.x > 5.0

    def test_inactive_window_is_silent_and_inert(self):
        mgr, attacker, target, state = self._manager(frame=0)
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            assert mgr.check_all_collisions() == []
            assert mgr.check_object(target) == []
        assert not state.active
        assert mgr.attached_states(attacker) == (state,)

    def test_window_layer_mask_respected(self):
        # window layer=2/mask=4: target must offer layer 4 and mask the
        # window's layer 2 back.
        mgr, attacker, target, state = self._manager(target_layer=8)
        assert mgr.check_all_collisions() == []  # window mask 4 & layer 8 == 0

        mgr, attacker, target, state = self._manager(target_layer=4)
        assert len(mgr.check_all_collisions()) == 1

        mgr, attacker, target, state = self._manager(target_mask=1)
        assert mgr.check_all_collisions() == []  # target mask 1 & window layer 2 == 0

    def test_check_object_covers_fixture_hits_both_directions(self):
        mgr, attacker, target, state = self._manager()
        hits_from_attacker = mgr.check_object(attacker)
        assert len(hits_from_attacker) == 1
        assert hits_from_attacker[0].hitbox_a is state
        assert hits_from_attacker[0].object_b is target

        hits_from_target = mgr.check_object(target)
        assert len(hits_from_target) == 1
        assert state in (hits_from_target[0].hitbox_a, hits_from_target[0].hitbox_b)
        assert hits_from_target[0].other(target) is attacker

        first = mgr.check_object_first(target)
        assert first is not None and first.via_hitbox

    def test_own_body_and_sibling_states_never_paired(self):
        # Window overlapping the owner's own body AND the target's body.
        # owner_layer=4 makes the window filters compatible with the owner,
        # so only the same-owner identity rule can keep them apart.
        mgr, attacker, target, state = self._manager(
            target_x=12.0,
            window_x_off=5.0,
            window_y_off=5.0,
            owner_layer=4,
            window_mask=6,
        )
        sibling = HitboxState(state.hitboxes, attacker)
        sibling.sync("attack_sword", 3)
        mgr.attach_hitboxes(attacker, sibling)

        hits = mgr.check_all_collisions()
        assert len(hits) == 2  # one cross-owner hit per sibling window
        for hit in hits:
            assert hit.via_hitbox
            assert attacker in (hit.object_a, hit.object_b)
            assert target in (hit.object_a, hit.object_b)
            assert hit.object_a is not hit.object_b

    def test_hitbox_vs_hitbox_across_owners(self):
        attacker_a = _DummyObject(x=0.0, y=0.0, collision_layer=1, collision_mask=0xFFFFFFFF)
        attacker_b = _DummyObject(x=14.0, y=0.0, collision_layer=1, collision_mask=0xFFFFFFFF)
        # Cross-compatible windows: A layer=2/mask=4, B layer=4/mask=2.
        hitboxes_a = parse_character_hitboxes(_hitbox_data(clips={"attack_sword": {"hits": [
            _hit(layer=2, mask=4, shapes=[{"type": "circle", "radius": 6.0, "offset": [10.0, 5.0]}])
        ]}}))
        hitboxes_b = parse_character_hitboxes(_hitbox_data(clips={"attack_sword": {"hits": [
            _hit(layer=4, mask=2, shapes=[{"type": "circle", "radius": 6.0, "offset": [0.0, 5.0]}])
        ]}}))
        state_a = HitboxState(hitboxes_a, attacker_a)
        state_b = HitboxState(hitboxes_b, attacker_b)
        state_a.sync("attack_sword", 3)
        state_b.sync("attack_sword", 3)
        mgr = ObjectCollisionManager()
        mgr.add_object(attacker_a)
        mgr.add_object(attacker_b)
        mgr.attach_hitboxes(attacker_a, state_a)
        mgr.attach_hitboxes(attacker_b, state_b)

        hits = mgr.check_all_collisions()
        # Window masks (4 vs 2) do not include the owner body layers (1),
        # so only the fixture-vs-fixture pair passes.
        assert len(hits) == 1
        hit = hits[0]
        assert hit.via_hitbox
        assert hit.hitbox_a is state_a
        assert hit.hitbox_b is state_b
        assert hit.object_a is attacker_a
        assert hit.object_b is attacker_b
        with pytest.raises(RuntimeError, match="event-only"):
            hit.resolve()

        # Hit-once is symmetric: the other owner's query must not repeat it.
        assert len(mgr.check_all_collisions(hit_once=True)) == 1
        assert mgr.check_object(attacker_b, hit_once=True) == []

    def test_fixture_tracks_owner_position_without_resync(self):
        mgr, attacker, target, state = self._manager()
        assert len(mgr.check_all_collisions()) == 1
        attacker.x = -40.0  # window now at (-20, 10): far from the target
        assert mgr.check_all_collisions() == []
        attacker.x = 0.0
        assert len(mgr.check_all_collisions()) == 1

    def test_check_object_covers_hitbox_only_owner(self):
        # Body shape removed: attached states stay answerable per-object,
        # matching what check_all_collisions already reports.
        mgr, attacker, target, state = self._manager()
        attacker.collision_shape = None
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            hits = mgr.check_object(attacker)
            first = mgr.check_object_first(attacker)
        assert len(hits) == 1
        assert hits[0].hitbox_a is state
        assert first is not None and first.via_hitbox

    def test_remove_owner_drops_attached_states_no_ghost(self):
        mgr, attacker, target, state = self._manager()
        mgr.remove_object(attacker)
        assert mgr.attached_states(attacker) == ()
        assert mgr.check_all_collisions() == []
        assert len(mgr) == 1  # only the target remains

    def test_detached_state_stops_contributing(self):
        mgr, attacker, target, state = self._manager()
        mgr.detach_hitboxes(attacker)
        assert mgr.check_all_collisions() == []

    def test_detach_state_from_foreign_owner_is_noop(self):
        mgr, attacker, _, state = self._manager()
        foreign_owner = _DummyObject()
        mgr.detach_hitboxes(foreign_owner, state)
        assert mgr.attached_states(attacker) == (state,)
        assert len(mgr.check_all_collisions()) == 1


# ---------------------------------------------------------------------------
# Malformed input wrapping
# ---------------------------------------------------------------------------


class TestMalformedHitboxData:
    def _data(self, hit):
        return {"character_name": "x", "clips": {"a": {"hits": [hit]}}}

    def _circle(self):
        return [{"type": "circle", "radius": 4.0}]

    def test_short_frames_rejected_as_parse_error(self):
        with pytest.raises(CollisionParseError, match="frames"):
            parse_character_hitboxes(
                self._data({"id": "h", "frames": [2], "shapes": self._circle()})
            )

    def test_scalar_frames_rejected_as_parse_error(self):
        with pytest.raises(CollisionParseError, match="frames"):
            parse_character_hitboxes(
                self._data({"id": "h", "frames": 2, "shapes": self._circle()})
            )

    def test_non_object_properties_rejected_as_parse_error(self):
        with pytest.raises(CollisionParseError, match="properties"):
            parse_character_hitboxes(
                self._data(
                    {
                        "id": "h",
                        "frames": [0, 1],
                        "properties": [1, 2],
                        "shapes": self._circle(),
                    }
                )
            )

    def test_non_list_hits_rejected_as_parse_error(self):
        with pytest.raises(CollisionParseError, match="hits"):
            parse_character_hitboxes(
                {"character_name": "x", "clips": {"a": {"hits": {"id": "h"}}}}
            )

    def test_fractional_frames_rejected_as_parse_error(self):
        for frames in ([-0.5, 2], [0, 2.9]):
            with pytest.raises(CollisionParseError, match="integer"):
                parse_character_hitboxes(
                    self._data(
                        {"id": "h", "frames": frames, "shapes": self._circle()}
                    )
                )

    def test_integral_float_frames_accepted(self):
        hb = parse_character_hitboxes(
            self._data(
                {"id": "h", "frames": [0.0, 2.0], "shapes": self._circle()}
            )
        )
        window = hb.windows_at("a", 1)[0]
        assert (window.frame_start, window.frame_end) == (0, 2)

    def test_non_string_window_id_rejected(self):
        with pytest.raises(CollisionParseError, match="id must be a string"):
            parse_character_hitboxes(
                self._data(
                    {"id": None, "frames": [0, 1], "shapes": self._circle()}
                )
            )

    def test_malformed_polygon_vertices_rejected(self):
        bad_vertices = (
            [[0, 0], [1]],
            [[0, 0, 0], [1, 0], [0, 1]],
            [["a", 0], [1, 0], [0, 1]],
            [[0, 0], [float("nan"), 0], [0, 1]],
        )
        for vertices in bad_vertices:
            with pytest.raises(CollisionParseError, match="vertex"):
                parse_character_hitboxes(
                    self._data(
                        {
                            "id": "h",
                            "frames": [0, 1],
                            "shapes": [{"type": "polygon", "vertices": vertices}],
                        }
                    )
                )

    def test_invalid_shape_dimensions_rejected(self):
        shapes = (
            {"type": "rectangle", "width": 0, "height": 1},
            {"type": "rectangle", "width": float("nan"), "height": 1},
            {"type": "circle", "radius": float("inf")},
            {"type": "capsule", "radius": 1, "height": -1},
        )
        for shape in shapes:
            with pytest.raises(CollisionParseError):
                parse_character_hitboxes(
                    self._data({"id": "h", "frames": [0, 1], "shapes": [shape]})
                )

    def test_non_finite_layer_overflow_is_parse_error(self):
        with pytest.raises(
            CollisionParseError, match="Invalid character hitbox data"
        ):
            parse_character_hitboxes(
                self._data(
                    {
                        "id": "h",
                        "frames": [0, 1],
                        "collision_layer": float("inf"),
                        "shapes": self._circle(),
                    }
                )
            )


# ---------------------------------------------------------------------------
# Hitbox cache: bound to the animation library instance
# ---------------------------------------------------------------------------


class TestHitboxCache:
    def _file(self, tmp_path):
        path = tmp_path / "hero.hitbox.json"
        path.write_text(
            json.dumps(
                {
                    "character_name": "hero",
                    "clips": {"attack": {"hits": [_hit(frames=(0, 2))]}},
                }
            )
        )
        return path

    def _lib(self, tile, frames=6):
        lib = parse_animation_dict(
            {
                "animations": {
                    "attack": {
                        "name": "attack",
                        "frames": [{"variant_id": i} for i in range(frames)],
                    }
                }
            }
        )
        lib.render_scale = 2.0
        lib.tile_size = tile
        return lib

    def test_same_library_hits_cache(self, tmp_path):
        cache = CollisionCache()
        path = self._file(tmp_path)
        lib = self._lib((48, 48))
        first = cache.get_character_hitboxes(path, anim_library=lib, render_scale=2.0)
        again = cache.get_character_hitboxes(path, anim_library=lib, render_scale=2.0)
        assert again is first
        assert first.frame_size == (48.0, 48.0)

    def test_different_library_reparses(self, tmp_path):
        cache = CollisionCache()
        path = self._file(tmp_path)
        first = cache.get_character_hitboxes(
            path, anim_library=self._lib((48, 48)), render_scale=2.0
        )
        second = cache.get_character_hitboxes(
            path, anim_library=self._lib((64, 64)), render_scale=2.0
        )
        assert second is not first
        assert second.frame_size == (64.0, 64.0)

    def test_swapped_library_revalidates(self, tmp_path):
        cache = CollisionCache()
        path = self._file(tmp_path)  # window frames 0..2
        cache.get_character_hitboxes(
            path, anim_library=self._lib((48, 48), frames=6), render_scale=2.0
        )
        with pytest.raises(CollisionParseError):
            cache.get_character_hitboxes(
                path, anim_library=self._lib((48, 48), frames=2), render_scale=2.0
            )

    def test_none_library_is_its_own_entry(self, tmp_path):
        cache = CollisionCache()
        path = self._file(tmp_path)
        bare = cache.get_character_hitboxes(path, render_scale=2.0)
        assert bare.frame_size is None
        with_lib = cache.get_character_hitboxes(
            path, anim_library=self._lib((48, 48)), render_scale=2.0
        )
        assert with_lib.frame_size == (48.0, 48.0)
