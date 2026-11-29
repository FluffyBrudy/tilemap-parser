import json

import pygame
import pytest

from tilemap_parser import MapParseError, TilemapData, parse_map_dict


def _payload(animation, *, area=None, variant=0):
    return {
        "meta": {"tile_size": "8;8", "map_size": "4;4", "version": "1.1"},
        "resources": {"tilesets": [{"path": "atlas.png", "type": "object"}]},
        "project_state": {"rules": [], "groups": []},
        "data": {
            "layers": [
                {
                    "name": "Objects", "type": "object", "visible": True, "locked": False,
                    "opacity": 1.0, "z_index": 0, "tiles": {},
                    "objects": {
                        "1": {
                            "area": area or {"x": 0, "y": 0, "w": 16, "h": 16},
                            "ttype": 0, "tileset_type": "object", "variant": variant,
                            "animation": animation,
                        }
                    },
                }
            ]
        },
    }


def test_region_parse_precedence_and_validation():
    parsed = parse_map_dict(
        _payload(
            {
                "frame_count": 2, "frame_duration_ms": 100,
                "frames": [7, 6], "frame_regions": [[0, 0], [2, 0]], "frame_span": [2, 2],
            }
        )
    )
    animation = parsed.layers[0].objects[1].animation
    assert animation.frame_regions == [(0, 0), (2, 0)]
    assert animation.frame_span == (2, 2)

    with pytest.raises(MapParseError, match="frame_regions.*exactly 2"):
        parse_map_dict(_payload({"frame_count": 2, "frame_duration_ms": 100, "frame_regions": [[0, 0]]}))


def test_region_crops_unscaled_then_scales_and_warns(tmp_path, monkeypatch):
    atlas = pygame.Surface((32, 16), pygame.SRCALPHA)
    atlas.fill((255, 0, 0), (0, 0, 16, 16))
    atlas.fill((0, 255, 0), (16, 0, 16, 16))
    pygame.image.save(atlas, tmp_path / "atlas.png")
    map_path = tmp_path / "map.json"
    map_path.write_text(
        json.dumps(
            _payload(
                {
                    "frame_count": 2, "frame_duration_ms": 100,
                    "frames": [3, 2], "frame_regions": [[0, 0], [3, 0]], "frame_span": [2, 2],
                }
            )
        )
    )
    data = TilemapData.load(map_path)
    obj = data.get_layer("Objects").objects[1]
    scale = pygame.transform.scale
    scaled_frames = []

    def record_scale(surface, size):
        scaled_frames.append(surface.get_size())
        return scale(surface, size)

    monkeypatch.setattr(pygame.transform, "scale", record_scale)
    frames = data.get_object_animation(obj, render_scale=2)["frames"]
    assert scaled_frames == [(16, 16)]  # the blank frame is allocated at its final size
    assert frames[0].get_size() == (32, 32)
    assert frames[0].get_at((4, 4))[:3] == (255, 0, 0)
    assert frames[1].get_size() == (32, 32)
    assert any("animation region" in warning for warning in data.warnings)


def test_regions_beat_frames_and_default_span_rounds_up(tmp_path):
    tile = 8
    atlas = pygame.Surface((tile * 4, tile * 4), pygame.SRCALPHA)
    for row in range(4):
        for col in range(4):
            atlas.fill(
                (col * 40, row * 40, 100, 255),
                (col * tile, row * tile, tile, tile),
            )
    pygame.image.save(atlas, tmp_path / "atlas.png")
    map_path = tmp_path / "map.json"
    map_path.write_text(
        json.dumps(
            _payload(
                {
                    "frame_count": 2,
                    "frame_duration_ms": 100,
                    "frames": [3, 3],
                    "frame_regions": [[0, 0], [1, 1]],
                },
                area={"x": 0, "y": 0, "w": 24, "h": 24},
            )
        )
    )
    data = TilemapData.load(map_path)
    obj = data.get_layer("Objects").objects[1]
    frames = data.get_object_animation(obj)["frames"]
    assert len(frames) == 2
    # 24x24 on an 8px grid rounds up to a 3x3 cell span.
    assert frames[0].get_size() == (24, 24)
    assert frames[1].get_size() == (24, 24)
    # frame_regions wins over frames: frame 0 is region (0,0), not variant 3.
    assert frames[0].get_at((0, 0))[:3] == (0, 0, 100)
    assert frames[1].get_at((0, 0))[:3] == (40, 40, 100)
