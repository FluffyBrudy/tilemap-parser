import json

import pygame
import pytest

from tilemap_parser import AnimationPlayer, AnimationParseError, SpriteAnimationSet, parse_animation_dict


def _write_atlas(tmp_path):
    tile = 8
    surface = pygame.Surface((tile * 4, tile * 2), pygame.SRCALPHA)
    for row in range(2):
        for col in range(4):
            surface.fill((20 + col * 40, 30 + row * 80, 100, 255), (col * tile, row * tile, tile, tile))
    image_path = tmp_path / "atlas.png"
    pygame.image.save(surface, image_path)
    animation_path = tmp_path / "atlas.anim.json"
    animation_path.write_text(
        json.dumps(
            {
                "spritesheet_path": "atlas.png",
                "tile_size": [tile, tile],
                "animations": {
                    "mixed": {
                        "frames": [
                            {"variant_id": 0, "duration_ms": 10},
                            {"variant_id": 0, "span": [2, 2], "duration_ms": 10},
                        ]
                    }
                },
            }
        )
    )
    return animation_path


def test_span_defaults_and_validation():
    library = parse_animation_dict(
        {"animations": {"idle": {"frames": [{"variant_id": 2}, {"variant_id": 3, "span": [2, 4]}]}}}
    )
    frames = library.get("idle").frames
    assert (frames[0].span_w, frames[0].span_h) == (1, 1)
    assert (frames[1].span_w, frames[1].span_h) == (2, 4)

    with pytest.raises(AnimationParseError, match=r"span: expected \[w, h\] with w,h >= 1"):
        parse_animation_dict(
            {"animations": {"idle": {"frames": [{"variant_id": 0, "span": [True, 1]}]}}}
        )


def test_span_crop_player_cache_and_scale(tmp_path):
    path = _write_atlas(tmp_path)
    animation_set = SpriteAnimationSet.load(path)
    assert animation_set.get_image(0, span_w=2, span_h=2).get_size() == (16, 16)

    player = AnimationPlayer(animation_set, "mixed")
    assert player.get_current_image().get_size() == (8, 8)
    player.update(10)
    assert player.get_current_image().get_size() == (16, 16)

    scaled = SpriteAnimationSet.load(path, render_scale=2)
    assert scaled.get_image(0, span_w=2, span_h=2).get_size() == (32, 32)
    assert scaled.get_content_bounds("mixed").size == (32, 32)
