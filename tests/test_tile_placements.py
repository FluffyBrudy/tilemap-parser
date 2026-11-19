from pathlib import Path

from tilemap_parser import TilemapData

FIXTURES = Path(__file__).parent / "fixtures"
LIGHT_POLE_MAP = FIXTURES / "light_pole_map.json"
SCALED_MAP = (
    Path(__file__).parent.parent
    / "examples"
    / "platformer-with-slide"
    / "data"
    / "maps"
    / "1.json"
)


def _load():
    return TilemapData.load(LIGHT_POLE_MAP)


def _pairs(placements):
    return [(layer.name, pos) for layer, pos, _ in placements]


def test_iter_tile_placements_covers_every_cell_in_layer_order():
    td = _load()
    placements = list(td.iter_tile_placements())

    assert len(placements) == 5
    assert [layer.name for layer, _, _ in placements] == [
        "other tiles",
        "props",
        "props",
        "props",
        "hidden props",
    ]
    assert _pairs(placements) == [
        ("other tiles", (5, 1)),
        ("props", (8, 4)),
        ("props", (17, 4)),
        ("props", (2, 1)),
        ("hidden props", (4, 2)),
    ]
    for layer, pos, tile in placements:
        assert layer.tiles[pos] is tile
        assert tile.pos == pos


def test_find_tile_placements_filters_by_local_variant():
    td = _load()

    light_poles = td.find_tile_placements(0, {63})
    assert _pairs(light_poles) == [
        ("other tiles", (5, 1)),
        ("props", (8, 4)),
        ("props", (17, 4)),
        ("hidden props", (4, 2)),
    ]
    assert all(tile.ttype == 0 and tile.variant == 63 for _, _, tile in light_poles)

    assert _pairs(td.find_tile_placements(0, [7])) == [("props", (2, 1))]
    assert td.find_tile_placements(0, []) == []
    assert td.find_tile_placements(1, {63}) == []


def test_find_tile_placements_none_means_every_variant_of_the_tileset():
    td = _load()
    all_tiles = td.find_tile_placements(0)

    assert len(all_tiles) == 5
    assert {tile.variant for _, _, tile in all_tiles} == {7, 63}


def test_find_tile_placements_respects_hidden_and_generator_variants():
    td = _load()
    visible = td.find_tile_placements(0, (v for v in (63,)), include_hidden=False)

    assert _pairs(visible) == [
        ("other tiles", (5, 1)),
        ("props", (8, 4)),
        ("props", (17, 4)),
    ]


def test_cell_world_rect_matches_light_pole_cells():
    td = _load()

    assert td.cell_world_rect((8, 4)) == (512, 256, 64, 64)
    assert td.cell_world_rect((17, 4)) == (1088, 256, 64, 64)
    for _, pos, _ in td.find_tile_placements(0, {63}):
        x, y, w, h = td.cell_world_rect(pos)
        assert (w, h) == (64, 64)
        assert (x, y) == (pos[0] * 64, pos[1] * 64)


def test_cell_world_rect_uses_render_scale_like_the_renderer():
    td = TilemapData.load(SCALED_MAP)
    layer = td.get_layers(layer_type="tile")[0]
    pos = next(iter(layer.tiles))

    x, y, w, h = td.cell_world_rect(pos)

    assert (w, h) == (
        int(td.tile_size[0] * td.render_scale),
        int(td.tile_size[1] * td.render_scale),
    )
    assert (x, y) == (pos[0] * w, pos[1] * h)
