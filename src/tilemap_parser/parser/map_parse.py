from __future__ import annotations

import json
import math
import re
import string
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple, Union

if TYPE_CHECKING:
    from .node_parse import ParsedNode

JsonDict = Dict[str, Any]
Point = Tuple[int, int]
TilesetRef = Union[int, str]


class MapParseError(ValueError):
    pass


def _ctx(path: str, detail: str) -> str:
    return f"{path}: {detail}"


def _require_dict(value: Any, path: str) -> JsonDict:
    if not isinstance(value, dict):
        raise MapParseError(_ctx(path, "expected object"))
    return value


def _require_list(value: Any, path: str) -> List[Any]:
    if not isinstance(value, list):
        raise MapParseError(_ctx(path, "expected array"))
    return value


def _require_str(value: Any, path: str) -> str:
    if not isinstance(value, str):
        raise MapParseError(_ctx(path, "expected string"))
    return value


def _coerce_int(value: Any, path: str) -> int:
    if isinstance(value, bool):
        raise MapParseError(_ctx(path, "expected int (got bool)"))
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 10)
        except ValueError as e:
            raise MapParseError(_ctx(path, "expected int")) from e
    raise MapParseError(_ctx(path, "expected int"))


def _coerce_float(value: Any, path: str) -> float:
    if isinstance(value, bool):
        raise MapParseError(_ctx(path, "expected number (got bool)"))
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError as e:
            raise MapParseError(_ctx(path, "expected number")) from e
    raise MapParseError(_ctx(path, "expected number"))


def _coerce_bool(value: Any, path: str) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    raise MapParseError(_ctx(path, "expected bool"))


def _optional_dict(value: Any, path: str) -> Optional[JsonDict]:
    if value is None:
        return None
    return _require_dict(value, path)


def _parse_point(text: str, path: str) -> Point:
    if not isinstance(text, str):
        raise MapParseError(_ctx(path, "expected point string"))
    matched = re.search(rf"(-?\d+)[{re.escape(string.punctuation)}](-?\d+)$", text.strip())
    if matched is None:
        raise MapParseError(_ctx(path, f"invalid point {text!r}"))
    return int(matched.group(1)), int(matched.group(2))


def _parse_point_field(raw: Any, path: str, default: Optional[str] = None) -> Point:
    if raw is None and default is not None:
        return _parse_point(default, path)
    if not isinstance(raw, str):
        raise MapParseError(_ctx(path, "expected serialized point string"))
    return _parse_point(raw, path)


@dataclass
class ParsedTile:
    pos: Point
    ttype: TilesetRef
    variant: int
    gid: Optional[int] = None
    properties: Optional[JsonDict] = None
    flip_h: bool = False
    flip_v: bool = False
    flip_d: bool = False
    rotated_hex120: bool = False


@dataclass
class ParsedObjectArea:
    x: int
    y: int
    w: int
    h: int


@dataclass
class ObjectAnimation:
    frame_count: int
    frame_duration_ms: float
    speed: float = 1.0
    loop: bool = True
    animation_mode: str = "default"
    random_phase: bool = False
    frames: List[int] = field(default_factory=list)
    frame_stride: int = 1
    frame_w: Optional[int] = None
    frame_h: Optional[int] = None
    frame_regions: List[Tuple[int, int]] = field(default_factory=list)
    frame_span: Optional[Tuple[int, int]] = None


@dataclass
class ParsedObject:
    area: ParsedObjectArea
    ttype: int
    tileset_type: str
    variant: int
    properties: Optional[JsonDict] = None
    animation: Optional[ObjectAnimation] = None


@dataclass
class TilesetAnimation:
    frame_count: int
    frame_duration_ms: float
    frame_stride: int = 1
    loop: bool = True
    animation_mode: str = "default"
    frame_w: Optional[int] = None
    frame_h: Optional[int] = None


@dataclass
class ParsedTileset:
    path: str
    type: str
    tile_count: int = 0
    firstgid: int = 0
    properties: JsonDict = field(default_factory=dict)
    tile_properties: Dict[str, JsonDict] = field(default_factory=dict)
    animation: Optional[TilesetAnimation] = None


@dataclass
class ParsedImagePlacement:
    """Paint order is list order; pid unique per layer, never reused."""

    pid: int
    x: int
    y: int
    w: int
    h: int
    mode: str = "stretch"


@dataclass
class ParsedLayer:
    id: int
    name: str
    layer_type: str
    visible: bool
    locked: bool
    opacity: float
    z_index: int
    y_sort: bool = False
    y_sort_origin: int = 0

    collision_enabled: bool = True
    properties: JsonDict = field(default_factory=dict)
    tiles: Dict[Point, ParsedTile] = field(default_factory=dict)
    objects: Dict[int, ParsedObject] = field(default_factory=dict)
    next_object_id: Optional[int] = None
    ttypes: set[int] = field(default_factory=set)
    image_path: Optional[str] = None
    image_rect: Optional[Tuple[int, int, int, int]] = None
    image_placements: List[ParsedImagePlacement] = field(default_factory=list)
    next_placement_id: Optional[int] = None


@dataclass
class ParsedAutotileRule:
    name: str
    neighbors: List[Point]
    tileset_path: str
    tileset_index: Optional[int]
    variant_ids: List[int]
    group_id: Optional[Any] = None
    raw: JsonDict = field(default_factory=dict)


@dataclass
class ParsedAutotileGroup:
    name: str
    rules: List[ParsedAutotileRule]


@dataclass
class ParsedMeta:
    tile_size: Point
    map_size: Point
    initial_map_size: Point
    zoom_level: float
    scroll: Point
    version: str
    render_scale: float = 1.0


@dataclass
class ParsedProjectState:
    rules: List[ParsedAutotileRule]
    groups: List[ParsedAutotileGroup]
    automap_rules: Any


@dataclass
class ParsedMap:
    meta: ParsedMeta
    layers: List[ParsedLayer]
    tilesets: List[ParsedTileset]
    project_state: ParsedProjectState
    raw: JsonDict
    nodes: List["ParsedNode"] = field(default_factory=list)
    node_groups: List[str] = field(default_factory=list)


def _parse_tile(tile_data: JsonDict, ctx: str) -> ParsedTile:
    pos = _parse_point(_require_str(tile_data.get("pos"), f"{ctx}.pos"), f"{ctx}.pos")
    variant = _coerce_int(tile_data.get("variant"), f"{ctx}.variant")
    ttype_raw = tile_data.get("ttype", 0)
    if isinstance(ttype_raw, str):
        ttype: TilesetRef = ttype_raw
    else:
        ttype = _coerce_int(ttype_raw, f"{ctx}.ttype")
    props = _optional_dict(tile_data.get("properties"), f"{ctx}.properties")
    gid_raw = tile_data.get("gid")
    gid = _coerce_int(gid_raw, f"{ctx}.gid") if gid_raw is not None else None
    return ParsedTile(
        pos=pos,
        ttype=ttype,
        variant=variant,
        gid=gid,
        properties=props,
        flip_h=tile_data.get("flip_h", False),
        flip_v=tile_data.get("flip_v", False),
        flip_d=tile_data.get("flip_d", False),
        rotated_hex120=tile_data.get("rotated_hex120", False),
    )


def _parse_tiles(tiles_obj: JsonDict, ctx: str) -> Dict[Point, ParsedTile]:
    result: Dict[Point, ParsedTile] = {}
    for key, value in tiles_obj.items():
        tile_dict = _require_dict(value, f"{ctx}[{key!r}]")
        tile = _parse_tile(tile_dict, f"{ctx}[{key!r}]")
        result[tile.pos] = tile
    return result


def _parse_object_area(area_obj: JsonDict, ctx: str) -> ParsedObjectArea:
    return ParsedObjectArea(
        x=_coerce_int(area_obj.get("x"), f"{ctx}.x"),
        y=_coerce_int(area_obj.get("y"), f"{ctx}.y"),
        w=_coerce_int(area_obj.get("w"), f"{ctx}.w"),
        h=_coerce_int(area_obj.get("h"), f"{ctx}.h"),
    )


def _parse_object_animation(anim_obj: JsonDict, ctx: str) -> ObjectAnimation:
    frame_count = _coerce_int(anim_obj.get("frame_count"), f"{ctx}.frame_count")
    if frame_count < 1:
        raise MapParseError(_ctx(f"{ctx}.frame_count", "must be >= 1"))
    frame_duration_ms = _coerce_float(anim_obj.get("frame_duration_ms"), f"{ctx}.frame_duration_ms")
    if not math.isfinite(frame_duration_ms) or frame_duration_ms <= 0:
        raise MapParseError(_ctx(f"{ctx}.frame_duration_ms", "must be > 0 and finite"))
    frames_raw = anim_obj.get("frames")
    frames: List[int] = []
    if frames_raw is not None:
        frames_list = _require_list(frames_raw, f"{ctx}.frames")
        if len(frames_list) != frame_count:
            raise MapParseError(
                _ctx(
                    f"{ctx}.frames",
                    f"must contain exactly {frame_count} entries (got {len(frames_list)})",
                )
            )
        frames = [_coerce_int(f, f"{ctx}.frames[{i}]") for i, f in enumerate(frames_list)]
        for i, frame_idx in enumerate(frames):
            if frame_idx < 0:
                raise MapParseError(_ctx(f"{ctx}.frames[{i}]", f"must be non-negative (got {frame_idx})"))
    frame_regions_raw = anim_obj.get("frame_regions")
    frame_regions: List[Tuple[int, int]] = []
    if frame_regions_raw is not None:
        regions_list = _require_list(frame_regions_raw, f"{ctx}.frame_regions")
        if len(regions_list) != frame_count:
            raise MapParseError(
                _ctx(
                    f"{ctx}.frame_regions",
                    f"must contain exactly {frame_count} entries (got {len(regions_list)})",
                )
            )
        for i, region_raw in enumerate(regions_list):
            region = _require_list(region_raw, f"{ctx}.frame_regions[{i}]")
            if len(region) != 2:
                raise MapParseError(_ctx(f"{ctx}.frame_regions[{i}]", "expected [col, row]"))
            col = _coerce_int(region[0], f"{ctx}.frame_regions[{i}][0]")
            row = _coerce_int(region[1], f"{ctx}.frame_regions[{i}][1]")
            if col < 0 or row < 0:
                raise MapParseError(_ctx(f"{ctx}.frame_regions[{i}]", "values must be >= 0"))
            frame_regions.append((col, row))
    frame_span_raw = anim_obj.get("frame_span")
    frame_span: Optional[Tuple[int, int]] = None
    if frame_span_raw is not None:
        span = _require_list(frame_span_raw, f"{ctx}.frame_span")
        if len(span) != 2:
            raise MapParseError(_ctx(f"{ctx}.frame_span", "expected [w, h] with w,h >= 1"))
        span_w = _coerce_int(span[0], f"{ctx}.frame_span[0]")
        span_h = _coerce_int(span[1], f"{ctx}.frame_span[1]")
        if span_w < 1 or span_h < 1:
            raise MapParseError(_ctx(f"{ctx}.frame_span", "expected [w, h] with w,h >= 1"))
        frame_span = (span_w, span_h)
    frame_stride = _coerce_int(anim_obj.get("frame_stride", 1), f"{ctx}.frame_stride")
    if frame_stride < 1:
        raise MapParseError(_ctx(f"{ctx}.frame_stride", "must be >= 1"))
    frame_w_raw = anim_obj.get("frame_w")
    frame_h_raw = anim_obj.get("frame_h")
    frame_w = _coerce_int(frame_w_raw, f"{ctx}.frame_w") if frame_w_raw is not None else None
    frame_h = _coerce_int(frame_h_raw, f"{ctx}.frame_h") if frame_h_raw is not None else None
    if frame_w is not None and frame_w < 1:
        raise MapParseError(_ctx(f"{ctx}.frame_w", "must be >= 1"))
    if frame_h is not None and frame_h < 1:
        raise MapParseError(_ctx(f"{ctx}.frame_h", "must be >= 1"))
    return ObjectAnimation(
        frame_count=frame_count,
        frame_duration_ms=frame_duration_ms,
        speed=_coerce_float(anim_obj.get("speed", 1.0), f"{ctx}.speed"),
        loop=_coerce_bool(anim_obj.get("loop", True), f"{ctx}.loop"),
        animation_mode=_require_str(anim_obj.get("animation_mode", "default"), f"{ctx}.animation_mode"),
        random_phase=_coerce_bool(anim_obj.get("random_phase", False), f"{ctx}.random_phase"),
        frames=frames,
        frame_stride=frame_stride,
        frame_w=frame_w,
        frame_h=frame_h,
        frame_regions=frame_regions,
        frame_span=frame_span,
    )


def _parse_objects(objs_obj: JsonDict, ctx: str) -> Dict[int, ParsedObject]:
    result: Dict[int, ParsedObject] = {}
    for key, value in objs_obj.items():
        oid = _coerce_int(key, f"{ctx}.<id>")
        obj_dict = _require_dict(value, f"{ctx}.{key}")
        area_dict = _require_dict(obj_dict.get("area"), f"{ctx}.{key}.area")
        area = _parse_object_area(area_dict, f"{ctx}.{key}.area")
        ttype = _coerce_int(obj_dict.get("ttype"), f"{ctx}.{key}.ttype")
        tileset_type = _require_str(obj_dict.get("tileset_type", "object"), f"{ctx}.{key}.tileset_type")
        variant = _coerce_int(obj_dict.get("variant"), f"{ctx}.{key}.variant")
        props = _optional_dict(obj_dict.get("properties"), f"{ctx}.{key}.properties")
        animation_raw = obj_dict.get("animation")
        animation = (
            _parse_object_animation(
                _require_dict(animation_raw, f"{ctx}.{key}.animation"),
                f"{ctx}.{key}.animation",
            )
            if animation_raw is not None
            else None
        )
        result[oid] = ParsedObject(
            area=area,
            ttype=ttype,
            tileset_type=tileset_type,
            variant=variant,
            properties=props,
            animation=animation,
        )
    return result


def _parse_layer(layer_obj: JsonDict, layer_id: int, ctx: str) -> ParsedLayer:
    props = _optional_dict(layer_obj.get("properties"), f"{ctx}.properties") or {}
    collision_enabled: bool = True
    if "collision_enabled" in layer_obj:
        collision_enabled = _coerce_bool(layer_obj.get("collision_enabled"), f"{ctx}.collision_enabled")
    elif "collision_enabled" in props:
        collision_enabled = _coerce_bool(props.get("collision_enabled"), f"{ctx}.properties.collision_enabled")
    layer = ParsedLayer(
        id=layer_id,
        name=_require_str(layer_obj.get("name"), f"{ctx}.name"),
        layer_type=_require_str(layer_obj.get("type"), f"{ctx}.type"),
        visible=_coerce_bool(layer_obj.get("visible", True), f"{ctx}.visible"),
        locked=_coerce_bool(layer_obj.get("locked", False), f"{ctx}.locked"),
        opacity=_coerce_float(layer_obj.get("opacity", 1.0), f"{ctx}.opacity"),
        z_index=_coerce_int(layer_obj.get("z_index", layer_id), f"{ctx}.z_index"),
        y_sort=_coerce_bool(layer_obj.get("y_sort", False), f"{ctx}.y_sort"),
        y_sort_origin=layer_obj.get("y_sort_origin", 0),
        collision_enabled=collision_enabled,
        properties=dict(props),
    )
    layer.tiles = _parse_tiles(_require_dict(layer_obj.get("tiles", {}), f"{ctx}.tiles"), f"{ctx}.tiles")

    if layer.layer_type == "object":
        layer.objects = _parse_objects(
            _require_dict(layer_obj.get("objects", {}), f"{ctx}.objects"),
            f"{ctx}.objects",
        )
        for obj in layer.objects.values():
            layer.ttypes.add(obj.ttype)
        if "next_object_id" in layer_obj and layer_obj["next_object_id"] is not None:
            layer.next_object_id = _coerce_int(layer_obj["next_object_id"], f"{ctx}.next_object_id")

    image_path_raw = layer_obj.get("image_path")
    if image_path_raw is not None:
        layer.image_path = _require_str(image_path_raw, f"{ctx}.image_path")
        # Normalize background/background_layer types with images to "image" type
        if layer.layer_type in ("background", "background_layer"):
            layer.layer_type = "image"

    image_rect_raw = layer_obj.get("image_rect")
    if image_rect_raw is not None:
        rect_obj = _require_dict(image_rect_raw, f"{ctx}.image_rect")
        layer.image_rect = (
            _coerce_int(rect_obj.get("x"), f"{ctx}.image_rect.x"),
            _coerce_int(rect_obj.get("y"), f"{ctx}.image_rect.y"),
            _coerce_int(rect_obj.get("w"), f"{ctx}.image_rect.w"),
            _coerce_int(rect_obj.get("h"), f"{ctx}.image_rect.h"),
        )

    placements_raw = layer_obj.get("image_placements")
    if placements_raw is not None:
        placements_list = _require_list(placements_raw, f"{ctx}.image_placements")
        seen_pids: set[int] = set()
        for idx, raw in enumerate(placements_list):
            entry = _require_dict(raw, f"{ctx}.image_placements[{idx}]")
            try:
                pid = int(entry["pid"])
                placement = ParsedImagePlacement(
                    pid=pid,
                    x=_coerce_int(entry.get("x"), f"{ctx}.image_placements[{idx}].x"),
                    y=_coerce_int(entry.get("y"), f"{ctx}.image_placements[{idx}].y"),
                    w=_coerce_int(entry.get("w"), f"{ctx}.image_placements[{idx}].w"),
                    h=_coerce_int(entry.get("h"), f"{ctx}.image_placements[{idx}].h"),
                    mode=str(entry.get("mode", "stretch")),
                )
            except (KeyError, TypeError, ValueError):
                continue
            if placement.mode not in ("stretch", "repeat"):
                placement.mode = "stretch"
            if pid < 1 or pid in seen_pids:
                continue
            seen_pids.add(pid)
            layer.image_placements.append(placement)
            if layer.next_placement_id is None or pid >= layer.next_placement_id:
                layer.next_placement_id = pid + 1
    next_pid_raw = layer_obj.get("next_placement_id")
    if next_pid_raw is not None:
        try:
            stored = int(next_pid_raw)
        except (TypeError, ValueError):
            stored = 1
        current = layer.next_placement_id or 1
        layer.next_placement_id = max(current, max(1, stored))

    return layer


def _parse_rule(rule_obj: JsonDict, ctx: str) -> ParsedAutotileRule:
    neighbors_raw = _require_list(rule_obj.get("neighbors", []), f"{ctx}.neighbors")
    neighbors: List[Point] = []
    for idx, pair in enumerate(neighbors_raw):
        pair_list = _require_list(pair, f"{ctx}.neighbors[{idx}]")
        if len(pair_list) != 2:
            raise MapParseError(_ctx(f"{ctx}.neighbors[{idx}]", "expected [x, y]"))
        neighbors.append(
            (
                _coerce_int(pair_list[0], f"{ctx}.neighbors[{idx}][0]"),
                _coerce_int(pair_list[1], f"{ctx}.neighbors[{idx}][1]"),
            )
        )

    variants_raw = _require_list(rule_obj.get("variant_ids", []), f"{ctx}.variant_ids")
    variant_ids = [_coerce_int(v, f"{ctx}.variant_ids[{i}]") for i, v in enumerate(variants_raw)]
    tileset_path = _require_str(rule_obj.get("tileset_path", ""), f"{ctx}.tileset_path")
    tileset_index_raw = rule_obj.get("tileset_index")
    tileset_index = _coerce_int(tileset_index_raw, f"{ctx}.tileset_index") if tileset_index_raw is not None else None
    return ParsedAutotileRule(
        name=_require_str(rule_obj.get("name"), f"{ctx}.name"),
        neighbors=neighbors,
        tileset_path=tileset_path,
        tileset_index=tileset_index,
        variant_ids=variant_ids,
        group_id=rule_obj.get("group_id"),
        raw=dict(rule_obj),
    )


def _parse_group(group_obj: JsonDict, ctx: str) -> ParsedAutotileGroup:
    rules_raw = _require_list(group_obj.get("rules", []), f"{ctx}.rules")
    rules = [_parse_rule(_require_dict(r, f"{ctx}.rules[{i}]"), f"{ctx}.rules[{i}]") for i, r in enumerate(rules_raw)]
    return ParsedAutotileGroup(name=_require_str(group_obj.get("name"), f"{ctx}.name"), rules=rules)


def _parse_tilesets_list(tilesets_raw: List[Any], ctx: str) -> List[ParsedTileset]:
    out: List[ParsedTileset] = []
    for i, ts in enumerate(tilesets_raw):
        if isinstance(ts, str):
            out.append(ParsedTileset(path=ts, type="tile"))
            continue
        ts_obj = _require_dict(ts, f"{ctx}[{i}]")
        path = _require_str(ts_obj.get("path"), f"{ctx}[{i}].path")
        ts_type = _require_str(ts_obj.get("type", "tile"), f"{ctx}[{i}].type")
        props = _optional_dict(ts_obj.get("properties"), f"{ctx}[{i}].properties") or {}
        tile_props: Dict[str, JsonDict] = {}
        raw_tile_props = ts_obj.get("tile_properties")
        if raw_tile_props is not None:
            tp_obj = _require_dict(raw_tile_props, f"{ctx}[{i}].tile_properties")
            for k, v in tp_obj.items():
                tile_props[str(k)] = _require_dict(v, f"{ctx}[{i}].tile_properties[{k!r}]")
        animation = None
        animation_raw = ts_obj.get("animation")
        if animation_raw is not None:
            anim_obj = _require_dict(animation_raw, f"{ctx}[{i}].animation")
            frame_stride_raw = anim_obj.get("frame_stride")
            frame_stride = (
                _coerce_int(frame_stride_raw, f"{ctx}[{i}].animation.frame_stride")
                if frame_stride_raw is not None
                else 1
            )
            frame_w_raw = anim_obj.get("frame_w")
            frame_h_raw = anim_obj.get("frame_h")
            frame_count = _coerce_int(anim_obj.get("frame_count"), f"{ctx}[{i}].animation.frame_count")
            frame_duration_ms = _coerce_float(
                anim_obj.get("frame_duration_ms"), f"{ctx}[{i}].animation.frame_duration_ms"
            )
            if frame_count < 1:
                raise MapParseError(_ctx(f"{ctx}[{i}].animation.frame_count", "must be >= 1"))
            if not math.isfinite(frame_duration_ms) or frame_duration_ms <= 0:
                raise MapParseError(_ctx(f"{ctx}[{i}].animation.frame_duration_ms", "must be > 0 and finite"))
            animation = TilesetAnimation(
                frame_count=frame_count,
                frame_duration_ms=frame_duration_ms,
                frame_stride=frame_stride,
                loop=_coerce_bool(anim_obj.get("loop", True), f"{ctx}[{i}].animation.loop"),
                animation_mode=_require_str(
                    anim_obj.get("animation_mode", "default"), f"{ctx}[{i}].animation.animation_mode"
                ),
                frame_w=_coerce_int(frame_w_raw, f"{ctx}[{i}].animation.frame_w") if frame_w_raw is not None else None,
                frame_h=_coerce_int(frame_h_raw, f"{ctx}[{i}].animation.frame_h") if frame_h_raw is not None else None,
            )
        out.append(
            ParsedTileset(
                path=path,
                type=ts_type,
                properties=props,
                tile_properties=tile_props,
                animation=animation,
                tile_count=_coerce_int(ts_obj.get("tile_count", 0), f"{ctx}[{i}].tile_count"),
                firstgid=_coerce_int(ts_obj.get("firstgid", 0), f"{ctx}[{i}].firstgid"),
            )
        )
    return out


def _parse_resources(resources_raw: Any, ctx: str) -> List[ParsedTileset]:
    if isinstance(resources_raw, list):
        return _parse_tilesets_list(resources_raw, f"{ctx} (list form)")
    resources_obj = _require_dict(resources_raw, ctx)
    tilesets_raw = _require_list(resources_obj.get("tilesets", []), f"{ctx}.tilesets")
    return _parse_tilesets_list(tilesets_raw, f"{ctx}.tilesets")


def _expand_ongrid_to_layer(data_obj: JsonDict, ctx: str) -> List[ParsedLayer]:
    raw_ongrid = _require_dict(data_obj.get("ongrid", {}), f"{ctx}.ongrid")
    layer = ParsedLayer(
        id=0,
        name="Terrain",
        layer_type="tile",
        visible=True,
        locked=False,
        opacity=1.0,
        z_index=0,
        y_sort=False,
        y_sort_origin=0,
        properties={},
    )
    for loc_str, tile_data in raw_ongrid.items():
        tile_dict = _require_dict(tile_data, f"{ctx}.ongrid[{loc_str!r}]")
        if "pos" not in tile_dict:
            tile_dict = {**tile_dict, "pos": str(loc_str)}
        tile = _parse_tile(tile_dict, f"{ctx}.ongrid[{loc_str!r}]")
        layer.tiles[tile.pos] = tile
    return [layer]


def parse_map_dict(root: JsonDict) -> ParsedMap:
    root = _require_dict(root, "root")
    meta_obj = _require_dict(root.get("meta"), "meta")
    tile_size = _parse_point_field(meta_obj.get("tile_size"), "meta.tile_size")
    map_size = _parse_point_field(
        meta_obj.get("map_size"),
        "meta.map_size",
        default=f"{tile_size[0]};{tile_size[1]}",
    )
    init_raw = meta_obj.get("initial_map_size")
    initial_map_size = map_size if init_raw is None else _parse_point_field(init_raw, "meta.initial_map_size")

    meta = ParsedMeta(
        tile_size=tile_size,
        map_size=map_size,
        initial_map_size=initial_map_size,
        zoom_level=_coerce_float(meta_obj.get("zoom_level", 1.0), "meta.zoom_level"),
        scroll=_parse_point_field(meta_obj.get("scroll"), "meta.scroll", default="0;0"),
        version=_require_str(meta_obj.get("version", "1.1"), "meta.version"),
        render_scale=_coerce_float(meta_obj.get("render_scale", 1.0), "meta.render_scale"),
    )

    data_obj = _require_dict(root.get("data"), "data")
    layers_raw = data_obj.get("layers")
    if layers_raw is None:
        layers: List[ParsedLayer] = []
    else:
        layers = [
            _parse_layer(_require_dict(layer, f"data.layers[{i}]"), i, f"data.layers[{i}]")
            for i, layer in enumerate(_require_list(layers_raw, "data.layers"))
        ]
    if not layers:
        layers = _expand_ongrid_to_layer(data_obj, "data")

    project_obj = _require_dict(root.get("project_state", {}), "project_state")
    rules = [
        _parse_rule(
            _require_dict(rule, f"project_state.rules[{i}]"),
            f"project_state.rules[{i}]",
        )
        for i, rule in enumerate(_require_list(project_obj.get("rules", []), "project_state.rules"))
    ]
    groups = [
        _parse_group(
            _require_dict(group, f"project_state.groups[{i}]"),
            f"project_state.groups[{i}]",
        )
        for i, group in enumerate(_require_list(project_obj.get("groups", []), "project_state.groups"))
    ]
    project_state = ParsedProjectState(rules=rules, groups=groups, automap_rules=project_obj.get("automap_rules"))

    tilesets = _parse_resources(root.get("resources", {}), "resources")
    return ParsedMap(
        meta=meta,
        layers=layers,
        tilesets=tilesets,
        project_state=project_state,
        raw=root,
    )


def parse_map_json(text: str) -> ParsedMap:
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as e:
        raise MapParseError(f"Invalid JSON: {e}") from e
    return parse_map_dict(_require_dict(payload, "root"))


def parse_map_file(path: Union[str, Path]) -> ParsedMap:
    p = Path(path)
    if not p.is_file():
        raise MapParseError(f"Not a file: {p}")
    suffix = p.suffix.lower()
    if suffix == ".tmx":
        from .tmx_converter import parse_tmx_file

        return parse_tmx_file(p)
    if suffix != ".json":
        raise MapParseError(f"Expected .json or .tmx map file, got {suffix!r}")
    try:
        text = p.read_text(encoding="utf-8")
    except OSError as e:
        raise MapParseError(f"Cannot read {p}: {e}") from e
    return parse_map_json(text)
