from __future__ import annotations

import math
import warnings
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

JsonDict = dict[str, Any]
Point = tuple[float, float]
IntPoint = tuple[int, int]

if TYPE_CHECKING:
    from .animation import AnimationLibrary


class CollisionParseError(ValueError):
    pass


@dataclass
class CollisionPolygon:
    vertices: list[Point]
    one_way: bool = False

    def transform(self, tile_x: float, tile_y: float, scale: float = 1.0) -> "CollisionPolygon":
        world_vertices = [(tile_x + vx * scale, tile_y + vy * scale) for vx, vy in self.vertices]
        return CollisionPolygon(vertices=world_vertices, one_way=self.one_way)

    def scaled(self, scale: float) -> "CollisionPolygon":
        return CollisionPolygon(
            vertices=[(vx * scale, vy * scale) for vx, vy in self.vertices],
            one_way=self.one_way,
        )

    def inflated(self, amount: float) -> CollisionPolygon:
        verts = list(self.vertices)
        if len(verts) < 3 or amount == 0:
            return CollisionPolygon(vertices=verts, one_way=self.one_way)
        n = len(verts)
        cx = sum(v[0] for v in verts) / n
        cy = sum(v[1] for v in verts) / n
        edge_normals: list[Point] = []
        for i in range(n):
            x1, y1 = verts[i]
            x2, y2 = verts[(i + 1) % n]
            dx, dy = x2 - x1, y2 - y1
            length = math.hypot(dx, dy)
            edge_normals.append((dy / length, -dx / length) if length > 0 else (0.0, 0.0))
        out: list[Point] = []
        for i in range(n):
            nx = edge_normals[i - 1][0] + edge_normals[i][0]
            ny = edge_normals[i - 1][1] + edge_normals[i][1]
            length = math.hypot(nx, ny)
            if length > 0:
                nx, ny = nx / length, ny / length
            vx, vy = verts[i]
            if (vx - cx) * nx + (vy - cy) * ny < 0:
                nx, ny = -nx, -ny
            out.append((vx + nx * amount, vy + ny * amount))
        return CollisionPolygon(vertices=out, one_way=self.one_way)

    def is_valid(self) -> bool:
        return len(self.vertices) >= 3


@dataclass
class TileCollisionData:
    tile_id: int
    shapes: list[CollisionPolygon] = field(default_factory=list)
    collision_layer: int = 1
    collision_mask: int = 0xFFFFFFFF
    properties: dict[str, Any] = field(default_factory=dict)

    def has_collision(self) -> bool:
        return any(shape.is_valid() for shape in self.shapes)


@dataclass
class TilesetCollision:
    tileset_name: str
    tile_size: IntPoint
    tiles: dict[int, TileCollisionData] = field(default_factory=dict)

    def get_tile_collision(self, tile_id: int) -> TileCollisionData | None:
        return self.tiles.get(tile_id)

    def has_collision(self, tile_id: int) -> bool:
        tile_data = self.get_tile_collision(tile_id)
        return tile_data is not None and tile_data.has_collision()

    def get_world_shapes(
        self, tile_id: int, tile_x: float, tile_y: float, scale: float = 1.0
    ) -> list[CollisionPolygon]:
        tile_data = self.get_tile_collision(tile_id)
        if not tile_data:
            return []
        return [shape.transform(tile_x, tile_y, scale) for shape in tile_data.shapes]

    @classmethod
    def merge(
        cls,
        collisions: list["TilesetCollision"],
        firstgids: list[int],
    ) -> "TilesetCollision":
        """Re-keys as firstgid + local_id for global lookup."""
        if not collisions:
            return cls(tileset_name="merged", tile_size=(0, 0))
        tile_size = collisions[0].tile_size
        merged_tiles: dict[int, TileCollisionData] = {}
        for coll, offset in zip(collisions, firstgids, strict=True):
            for local_id, data in coll.tiles.items():
                gid = offset + local_id
                merged_tiles[gid] = TileCollisionData(
                    tile_id=gid,
                    shapes=data.shapes[:],
                    collision_layer=data.collision_layer,
                    collision_mask=data.collision_mask,
                    properties=dict(data.properties),
                )
        return cls(
            tileset_name="merged",
            tile_size=tile_size,
            tiles=merged_tiles,
        )


@dataclass
class RectangleShape:
    width: float
    height: float
    offset: Point = (0.0, 0.0)

    def get_bounds(self, x: float, y: float) -> tuple[float, float, float, float]:
        left = x + self.offset[0]
        top = y + self.offset[1]
        return (left, top, left + self.width, top + self.height)

    def scaled(self, scale: float) -> "RectangleShape":
        return RectangleShape(
            width=self.width * scale,
            height=self.height * scale,
            offset=(self.offset[0] * scale, self.offset[1] * scale),
        )

    def inflated(self, amount: float) -> RectangleShape:
        amount = max(amount, -min(self.width, self.height) / 2)
        return RectangleShape(
            width=self.width + 2 * amount,
            height=self.height + 2 * amount,
            offset=(self.offset[0] - amount, self.offset[1] - amount),
        )


@dataclass
class CircleShape:
    radius: float
    offset: Point = (0.0, 0.0)

    def get_center(self, x: float, y: float) -> Point:
        return (x + self.offset[0], y + self.offset[1])

    def scaled(self, scale: float) -> "CircleShape":
        return CircleShape(
            radius=self.radius * scale,
            offset=(self.offset[0] * scale, self.offset[1] * scale),
        )

    def inflated(self, amount: float) -> CircleShape:
        return CircleShape(
            radius=max(0.0, self.radius + amount),
            offset=self.offset,
        )


@dataclass
class CapsuleShape:
    radius: float
    height: float
    offset: Point = (0.0, 0.0)

    def get_top_center(self, x: float, y: float) -> Point:
        return (x + self.offset[0], y + self.offset[1])

    def get_bottom_center(self, x: float, y: float) -> Point:
        return (x + self.offset[0], y + self.offset[1] + self.height)

    def scaled(self, scale: float) -> "CapsuleShape":
        return CapsuleShape(
            radius=self.radius * scale,
            height=self.height * scale,
            offset=(self.offset[0] * scale, self.offset[1] * scale),
        )

    def inflated(self, amount: float) -> CapsuleShape:
        return CapsuleShape(
            radius=max(0.0, self.radius + amount),
            height=self.height,
            offset=self.offset,
        )


CharacterShapeType = RectangleShape | CircleShape | CapsuleShape | CollisionPolygon

SpriteShape = RectangleShape | CircleShape | CapsuleShape
# Cast once at load; protocols stay wide for manager assignment.


def flip_character_shape(
    shape: CharacterShapeType,
    sprite_size: tuple[float, float],
    *,
    flip_h: bool = True,
    flip_v: bool = False,
) -> CharacterShapeType:
    """Sprite-local mirror; never mutates; twice is identity. Re-anchor
    the owner after flipping to keep it planted."""
    w, h = float(sprite_size[0]), float(sprite_size[1])
    if not math.isfinite(w) or not math.isfinite(h) or w <= 0 or h <= 0:
        raise ValueError(f"sprite_size must be finite and positive, got {sprite_size!r}")
    if isinstance(shape, RectangleShape):
        ox, oy = shape.offset
        return RectangleShape(
            width=shape.width,
            height=shape.height,
            offset=(
                (w - (ox + shape.width)) if flip_h else ox,
                (h - (oy + shape.height)) if flip_v else oy,
            ),
        )
    if isinstance(shape, CircleShape):
        ox, oy = shape.offset
        return CircleShape(
            radius=shape.radius,
            offset=((w - ox) if flip_h else ox, (h - oy) if flip_v else oy),
        )
    if isinstance(shape, CapsuleShape):
        ox, oy = shape.offset
        return CapsuleShape(
            radius=shape.radius,
            height=shape.height,
            offset=(
                (w - ox) if flip_h else ox,
                (h - (oy + shape.height)) if flip_v else oy,
            ),
        )
    if isinstance(shape, CollisionPolygon):
        verts = [(w - x, y) if flip_h else (x, y) for x, y in shape.vertices]
        verts = [(x, h - y) if flip_v else (x, y) for x, y in verts]
        return CollisionPolygon(vertices=verts, one_way=shape.one_way)
    raise TypeError(f"Cannot flip unknown shape type: {type(shape).__name__}")


@dataclass
class CharacterCollision:
    name: str
    shape: CharacterShapeType
    properties: dict[str, Any] = field(default_factory=dict)
    collision_layer: int = 1
    collision_mask: int = 0xFFFFFFFF

    def scaled(self, scale: float) -> "CharacterCollision":
        return CharacterCollision(
            name=self.name,
            shape=self.shape.scaled(scale),
            properties=dict(self.properties),
            collision_layer=self.collision_layer,
            collision_mask=self.collision_mask,
        )


@dataclass
class ObjectCollisionRegionData:
    region_id: str
    name: str
    region_rect: tuple[int, int, int, int]
    shapes: list[CollisionPolygon] = field(default_factory=list)
    collision_layer: int = 1
    collision_mask: int = 0xFFFFFFFF
    properties: dict[str, Any] = field(default_factory=dict)

    def has_collision(self) -> bool:
        return any(shape.is_valid() for shape in self.shapes)

    def get_world_shapes(self, world_x: float, world_y: float) -> list[CollisionPolygon]:
        ox = world_x + self.region_rect[0]
        oy = world_y + self.region_rect[1]
        return [shape.transform(ox, oy) for shape in self.shapes]


@dataclass
class ObjectCollisionData:
    tileset_name: str
    regions: dict[str, ObjectCollisionRegionData] = field(default_factory=dict)

    def get_region(self, region_id: str) -> ObjectCollisionRegionData | None:
        return self.regions.get(region_id)

    def has_collision(self, region_id: str) -> bool:
        region = self.get_region(region_id)
        return region is not None and region.has_collision()


def parse_tileset_collision(data: JsonDict) -> TilesetCollision:
    """Parse tileset collision JSON data into a TilesetCollision model."""
    try:
        tileset_name = data["tileset_name"]
        tile_size_raw = data["tile_size"]
        tile_size = (int(tile_size_raw[0]), int(tile_size_raw[1]))

        tiles: dict[int, TileCollisionData] = {}
        tiles_data = data.get("tiles", {})

        for tile_id_str, tile_data in tiles_data.items():
            tile_id = int(tile_id_str)
            shapes: list[CollisionPolygon] = []

            for shape_data in tile_data.get("shapes", []):
                vertices = [tuple(v) for v in shape_data["vertices"]]
                one_way = shape_data.get("one_way", False)
                shapes.append(CollisionPolygon(vertices=vertices, one_way=one_way))

            props = tile_data.get("properties", {})
            if not isinstance(props, dict):
                raise TypeError(f"tile {tile_id} properties must be an object")
            tiles[tile_id] = TileCollisionData(
                tile_id=tile_id,
                shapes=shapes,
                collision_layer=int(props.get("collision_layer", 1)),
                collision_mask=int(props.get("collision_mask", 0xFFFFFFFF)),
                properties=dict(props),
            )

        return TilesetCollision(
            tileset_name=tileset_name,
            tile_size=tile_size,
            tiles=tiles,
        )
    except (KeyError, ValueError, TypeError) as e:
        raise CollisionParseError(f"Invalid tileset collision data: {e}") from e


def _finite_float(value: Any, *, field: str) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise CollisionParseError(f"{field} must be a finite number, got {value!r}")
    return float(value)


def _positive_float(value: Any, *, field: str) -> float:
    number = _finite_float(value, field=field)
    if number <= 0:
        raise CollisionParseError(f"{field} must be positive, got {value!r}")
    return number


def _non_negative_float(value: Any, *, field: str) -> float:
    number = _finite_float(value, field=field)
    if number < 0:
        raise CollisionParseError(f"{field} must be non-negative, got {value!r}")
    return number


def _parse_shape_data(shape_data: JsonDict) -> CharacterShapeType:
    """Shared shape schema for character collision and hitbox files
    (rectangle / circle / capsule / polygon, sprite-local)."""
    shape_type = shape_data["type"]
    if shape_type in ("rectangle", "circle", "capsule"):
        raw_offset = shape_data.get("offset", (0.0, 0.0))
        if not isinstance(raw_offset, (list, tuple)) or len(raw_offset) != 2:
            raise CollisionParseError(f"offset must be [x, y], got {raw_offset!r}")
        offset = (
            _finite_float(raw_offset[0], field="offset x"),
            _finite_float(raw_offset[1], field="offset y"),
        )

    if shape_type == "rectangle":
        return RectangleShape(
            width=_positive_float(shape_data["width"], field="Rectangle width"),
            height=_positive_float(shape_data["height"], field="Rectangle height"),
            offset=offset,
        )
    if shape_type == "circle":
        return CircleShape(
            radius=_positive_float(shape_data["radius"], field="Circle radius"),
            offset=offset,
        )
    if shape_type == "capsule":
        return CapsuleShape(
            radius=_positive_float(shape_data["radius"], field="Capsule radius"),
            height=_non_negative_float(shape_data["height"], field="Capsule height"),
            offset=offset,
        )
    if shape_type == "polygon":
        vertices_raw = shape_data.get("vertices")
        if vertices_raw is None:
            raise CollisionParseError("Polygon shape missing 'vertices' field")
        if not isinstance(vertices_raw, (list, tuple)):
            raise CollisionParseError(
                f"Polygon 'vertices' must be a list, got {type(vertices_raw).__name__}"
            )
        vertices: list[tuple[float, float]] = []
        for index, vertex in enumerate(vertices_raw):
            if not isinstance(vertex, (list, tuple)) or len(vertex) != 2:
                raise CollisionParseError(
                    f"Polygon vertex {index} must be [x, y], got {vertex!r}"
                )
            vertices.append(
                (
                    _finite_float(vertex[0], field=f"Polygon vertex {index} x"),
                    _finite_float(vertex[1], field=f"Polygon vertex {index} y"),
                )
            )
        if len(vertices) < 3:
            raise CollisionParseError(f"Polygon must have at least 3 vertices, got {len(vertices)}")
        one_way = shape_data.get("one_way", False)
        return CollisionPolygon(vertices=vertices, one_way=one_way)
    raise CollisionParseError(f"Unknown shape type: {shape_type}")


def parse_character_collision(data: JsonDict, render_scale: float = 1.0) -> CharacterCollision:
    """Non-finite/non-positive scale raises; shape scaled unless 1.0."""
    if not isinstance(render_scale, (int, float)) or not math.isfinite(render_scale) or render_scale <= 0:
        raise CollisionParseError(f"render_scale must be finite and > 0, got {render_scale!r}")
    try:
        name = data["name"]
        shape = _parse_shape_data(data["shape"])

        properties = data.get("properties", {})
        collision_layer = int(properties.get("collision_layer", 1))
        collision_mask = int(properties.get("collision_mask", 0xFFFFFFFF))

        return CharacterCollision(
            name=name,
            shape=shape,
            properties=properties,
            collision_layer=collision_layer,
            collision_mask=collision_mask,
        ).scaled(render_scale)
    except (KeyError, ValueError, TypeError, OverflowError) as e:
        raise CollisionParseError(f"Invalid character collision data: {e}") from e


def parse_object_collision(data: JsonDict) -> ObjectCollisionData:
    """File: <tileset_name>.object_collision.json under <data_root>/collision/."""
    try:
        tileset_name = data["tileset_name"]
        regions: dict[str, ObjectCollisionRegionData] = {}
        regions_data = data.get("regions", {})

        for region_id, region_data in regions_data.items():
            region_rect_raw = region_data["region_rect"]
            region_rect = (
                int(region_rect_raw[0]),
                int(region_rect_raw[1]),
                int(region_rect_raw[2]),
                int(region_rect_raw[3]),
            )

            shapes: list[CollisionPolygon] = []
            for shape_data in region_data.get("shapes", []):
                vertices = [tuple(v) for v in shape_data["vertices"]]
                one_way = shape_data.get("one_way", False)
                shapes.append(CollisionPolygon(vertices=vertices, one_way=one_way))

            props = region_data.get("properties", {})
            collision_layer = int(props.get("collision_layer", 1))
            collision_mask = int(props.get("collision_mask", 0xFFFFFFFF))

            regions[region_id] = ObjectCollisionRegionData(
                region_id=region_id,
                name=region_data.get("name", ""),
                region_rect=region_rect,
                shapes=shapes,
                collision_layer=collision_layer,
                collision_mask=collision_mask,
                properties=props,
            )

        return ObjectCollisionData(tileset_name=tileset_name, regions=regions)
    except (KeyError, ValueError, TypeError) as e:
        raise CollisionParseError(f"Invalid object collision data: {e}") from e


@dataclass
class HitWindow:
    """One detection-shape active window over an animation clip.

    `frame_start`/`frame_end` are inclusive and positional (0-based index
    within the clip's frames list, the AnimationMarker convention — not
    variant_id). Shapes are sprite-local, reusing the character shape schema.
    `id` is the stable game-side key for hit-once tracking
    ((owner, window_id, target) seen-sets)."""

    id: str
    frame_start: int
    frame_end: int
    shapes: list[CharacterShapeType] = field(default_factory=list)
    collision_layer: int = 1
    collision_mask: int = 0xFFFFFFFF
    properties: dict[str, Any] = field(default_factory=dict)

    def contains_frame(self, frame: int) -> bool:
        return self.frame_start <= frame <= self.frame_end

    def scaled(self, scale: float) -> "HitWindow":
        return HitWindow(
            id=self.id,
            frame_start=self.frame_start,
            frame_end=self.frame_end,
            shapes=[shape.scaled(scale) for shape in self.shapes],
            collision_layer=self.collision_layer,
            collision_mask=self.collision_mask,
            properties=dict(self.properties),
        )


@dataclass
class ClipHitboxes:
    """All detection windows for one animation clip.

    `hull` is the sprite-local union AABB of every window's shapes, baked at
    parse time: a superset of each frame's hitbox, usable as a conservative
    broad-phase/preview box. None when the clip declares no windows."""

    clip: str
    windows: list[HitWindow] = field(default_factory=list)
    hull: tuple[float, float, float, float] | None = None

    def scaled(self, scale: float) -> "ClipHitboxes":
        if self.hull is None:
            hull: tuple[float, float, float, float] | None = None
        else:
            hull = (
                self.hull[0] * scale,
                self.hull[1] * scale,
                self.hull[2] * scale,
                self.hull[3] * scale,
            )
        return ClipHitboxes(
            clip=self.clip,
            windows=[window.scaled(scale) for window in self.windows],
            hull=hull,
        )


@dataclass
class CharacterHitboxes:
    """Per-character detection windows keyed by animation clip name.

    ``frame_size`` (when known) is the animation library's atlas cell size
    in the same world units as the shapes. Use ``frame_size_at`` for the
    full dimensions of a positional frame.
    """

    name: str
    clips: dict[str, ClipHitboxes] = field(default_factory=dict)
    frame_size: tuple[float, float] | None = None
    _spanned_frame_sizes: dict[tuple[str, int], Point] = field(
        default_factory=dict, init=False, repr=False
    )

    def frame_size_at(self, clip: str, frame: int) -> Point | None:
        """Dimensions of the frame's atlas region, including its cell span."""
        return self._spanned_frame_sizes.get((clip, frame), self.frame_size)

    def windows_at(self, clip: str, frame: int) -> list[HitWindow]:
        """Windows active on the positional frame; unknown clip gives []."""
        entry = self.clips.get(clip)
        if entry is None:
            return []
        return [w for w in entry.windows if w.contains_frame(frame)]

    def hull_aabb(self, clip: str) -> tuple[float, float, float, float] | None:
        entry = self.clips.get(clip)
        return None if entry is None else entry.hull

    def scaled(self, scale: float) -> "CharacterHitboxes":
        frame_size: tuple[float, float] | None = None
        if self.frame_size is not None:
            # frame_size is in the same world units as the shapes, so it
            # must scale with them; a stale size would silently misalign
            # flipped shapes (HitboxState mirrors around it).
            frame_size = (
                float(self.frame_size[0]) * scale,
                float(self.frame_size[1]) * scale,
            )
        result = CharacterHitboxes(
            name=self.name,
            clips={name: entry.scaled(scale) for name, entry in self.clips.items()},
            frame_size=frame_size,
        )
        result._spanned_frame_sizes = {
            key: (width * scale, height * scale)
            for key, (width, height) in self._spanned_frame_sizes.items()
        }
        return result


def _is_convex(vertices: list[Point]) -> bool:
    """Signed cross-product winding check; collinear points are skipped."""
    n = len(vertices)
    if n < 4:
        return True
    sign = 0
    for i in range(n):
        x1, y1 = vertices[i]
        x2, y2 = vertices[(i + 1) % n]
        x3, y3 = vertices[(i + 2) % n]
        cross = (x2 - x1) * (y3 - y2) - (y2 - y1) * (x3 - x2)
        if cross == 0:
            continue
        if sign == 0:
            sign = 1 if cross > 0 else -1
        elif (cross > 0) != (sign > 0):
            return False
    return True


def _shape_bounds(shape: CharacterShapeType) -> tuple[float, float, float, float]:
    """Mirrors utils.geometry.get_shape_aabb at the sprite-local origin;
    the parser cannot import utils.geometry without an import cycle."""
    if isinstance(shape, RectangleShape):
        left, top = shape.offset
        return (left, top, left + shape.width, top + shape.height)
    if isinstance(shape, CircleShape):
        cx, cy = shape.offset
        r = shape.radius
        return (cx - r, cy - r, cx + r, cy + r)
    if isinstance(shape, CapsuleShape):
        ox, oy = shape.offset
        r = shape.radius
        return (ox - r, oy - r, ox + r, oy + shape.height + r)
    verts = shape.vertices
    if not verts:
        return (0.0, 0.0, 0.0, 0.0)
    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    return (min(xs), min(ys), max(xs), max(ys))


def _clip_hull(windows: list[HitWindow]) -> tuple[float, float, float, float] | None:
    bounds: tuple[float, float, float, float] | None = None
    for window in windows:
        for shape in window.shapes:
            b = _shape_bounds(shape)
            if bounds is None:
                bounds = b
                continue
            bounds = (
                min(bounds[0], b[0]),
                min(bounds[1], b[1]),
                max(bounds[2], b[2]),
                max(bounds[3], b[3]),
            )
    return bounds


def _frame_index(value: Any, *, window_id: str) -> int:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or float(value) != int(value)
    ):
        raise CollisionParseError(
            f"Hit window {window_id!r}: frame positions must be integers, "
            f"got {value!r}"
        )
    return int(value)


def _hitbox_flag(value: Any, *, field: str) -> int:
    flag = int(value)
    if not isinstance(value, str) and value != flag:
        raise CollisionParseError(f"{field} must be an integer, got {value!r}")
    return flag


def _parse_hit_window(
    hit_raw: JsonDict,
    clip_name: str,
    anim_library: Any | None,
) -> HitWindow:
    window_id = hit_raw["id"]
    if not isinstance(window_id, str):
        raise CollisionParseError(
            f"Hit window id must be a string, got {window_id!r}"
        )
    frames_raw = hit_raw["frames"]
    if not isinstance(frames_raw, (list, tuple)) or len(frames_raw) != 2:
        raise CollisionParseError(
            f"Hit window {window_id!r}: 'frames' must be [start, end], "
            f"got {frames_raw!r}"
        )
    frame_start = _frame_index(frames_raw[0], window_id=window_id)
    frame_end = _frame_index(frames_raw[1], window_id=window_id)
    if frame_start < 0 or frame_end < frame_start:
        raise CollisionParseError(
            f"Hit window {window_id!r}: invalid frame range "
            f"[{frame_start}, {frame_end}] (must be 0 <= start <= end)"
        )

    if anim_library is not None:
        clip = anim_library.get(clip_name)
        if clip is None:
            raise CollisionParseError(
                f"Hit window {window_id!r}: clip {clip_name!r} not found in animation library"
            )
        if frame_end >= clip.frame_count():
            raise CollisionParseError(
                f"Hit window {window_id!r}: frame_end {frame_end} >= "
                f"clip {clip_name!r} frame count {clip.frame_count()}"
            )

    shapes: list[CharacterShapeType] = []
    for shape_data in hit_raw.get("shapes", []):
        shape = _parse_shape_data(shape_data)
        if isinstance(shape, CollisionPolygon) and not _is_convex(shape.vertices):
            warnings.warn(
                f"Hit window {window_id!r}: polygon is concave; SAT tests are "
                f"convex-only (expect false positives or decompose it)",
                UserWarning,
                stacklevel=3,
            )
        shapes.append(shape)
    if not shapes:
        raise CollisionParseError(f"Hit window {window_id!r}: must define at least one shape")

    properties = hit_raw.get("properties", {})
    if not isinstance(properties, dict):
        raise CollisionParseError(
            f"Hit window {window_id!r}: 'properties' must be an object, "
            f"got {type(properties).__name__}"
        )
    collision_layer = _hitbox_flag(
        hit_raw.get("collision_layer", properties.get("collision_layer", 1)),
        field="collision_layer",
    )
    collision_mask = _hitbox_flag(
        hit_raw.get("collision_mask", properties.get("collision_mask", 0xFFFFFFFF)),
        field="collision_mask",
    )

    return HitWindow(
        id=window_id,
        frame_start=frame_start,
        frame_end=frame_end,
        shapes=shapes,
        collision_layer=collision_layer,
        collision_mask=collision_mask,
        properties=dict(properties),
    )


def _validate_scaled_shape(shape: CharacterShapeType) -> None:
    values: Iterable[float]
    if isinstance(shape, CollisionPolygon):
        values = (coordinate for vertex in shape.vertices for coordinate in vertex)
    elif isinstance(shape, RectangleShape):
        values = (*shape.offset, shape.width, shape.height)
    elif isinstance(shape, CircleShape):
        values = (*shape.offset, shape.radius)
    else:
        values = (*shape.offset, shape.radius, shape.height)
    if not all(map(math.isfinite, values)) or not all(map(math.isfinite, _shape_bounds(shape))):
        raise CollisionParseError("Scaled hitbox shape geometry must be finite")


def parse_character_hitboxes(
    data: JsonDict,
    anim_library: "AnimationLibrary | None" = None,
    render_scale: float = 1.0,
) -> CharacterHitboxes:
    """Parse <name>.hitbox.json detection data into a CharacterHitboxes.

    `anim_library` (AnimationLibrary) optionally validates that every
    referenced clip exists and every frame range fits the clip; without it,
    only the range ordering itself is checked. Non-finite/non-positive
    render_scale raises; shapes and hulls scaled unless 1.0.

    Scale consistency: when `anim_library` is given, its `render_scale`
    (1.0 unless the library was produced by a scaled runtime load) must
    equal `render_scale` - the library's shapes must be rendered at the
    same scale the hitbox shapes are scaled to. On match, the result's
    `frame_size_at` combines the render-scaled atlas cell size and selected
    frame span for mirroring. Callers that render
    at a custom scale must therefore pass BOTH the same `render_scale`
    here and the same library instance they render with.
    """
    try:
        if not isinstance(render_scale, (int, float)) or not math.isfinite(render_scale) or render_scale <= 0:
            raise CollisionParseError(f"render_scale must be finite and > 0, got {render_scale!r}")
        render_scale = float(render_scale)
        if anim_library is not None:
            lib_scale = float(getattr(anim_library, "render_scale", 1.0))
            if not math.isfinite(lib_scale) or abs(lib_scale - render_scale) > 1e-9:
                raise CollisionParseError(
                    f"render_scale {render_scale!r} does not match the animation "
                    f"library's render_scale {lib_scale!r}; pass the same-scale "
                    "library instance the game renders with, so flipped-shape "
                    "math stays in world units"
                )
            tw, th = anim_library.tile_size
            if (
                not isinstance(tw, (int, float))
                or not isinstance(th, (int, float))
                or not math.isfinite(tw)
                or not math.isfinite(th)
                or tw <= 0
                or th <= 0
            ):
                raise CollisionParseError(
                    f"animation library tile_size must be finite and positive, "
                    f"got {(tw, th)!r}"
                )
        name = data["character_name"]
        clips_raw = data.get("clips", {})
        if not isinstance(clips_raw, dict):
            raise TypeError("clips must be an object")

        clips: dict[str, ClipHitboxes] = {}
        for clip_name, clip_raw in clips_raw.items():
            if not isinstance(clip_raw, dict):
                raise TypeError(f"clips[{clip_name!r}] must be an object")
            if anim_library is not None and anim_library.get(str(clip_name)) is None:
                raise CollisionParseError(
                    f"Clip {clip_name!r} not found in animation library"
                )
            hits_raw = clip_raw.get("hits", [])
            if not isinstance(hits_raw, list):
                raise CollisionParseError(
                    f"Clip {clip_name!r}: 'hits' must be a list, "
                    f"got {type(hits_raw).__name__}"
                )
            windows: list[HitWindow] = []
            seen_ids: set[str] = set()
            for hit_raw in hits_raw:
                window = _parse_hit_window(hit_raw, str(clip_name), anim_library)
                if window.id in seen_ids:
                    warnings.warn(
                        f"Clip {clip_name!r}: duplicate hit window id {window.id!r}; "
                        f"hit-once keys will collide",
                        UserWarning,
                        stacklevel=3,
                    )
                seen_ids.add(window.id)
                windows.append(window)
            clips[str(clip_name)] = ClipHitboxes(
                clip=str(clip_name),
                windows=windows,
                hull=_clip_hull(windows),
            )

        result = CharacterHitboxes(name=name, clips=clips).scaled(render_scale)
        for entry in result.clips.values():
            if entry.hull is not None and not all(map(math.isfinite, entry.hull)):
                raise CollisionParseError(f"Clip {entry.clip!r}: scaled hull must be finite")
            for window in entry.windows:
                for shape in window.shapes:
                    _validate_scaled_shape(shape)

        if anim_library is not None:
            result.frame_size = (float(tw), float(th))
            for clip_name in result.clips:
                clip = anim_library.get(clip_name)
                assert clip is not None  # validated above
                for index, frame in enumerate(clip.frames):
                    if (frame.span_w, frame.span_h) != (1, 1):
                        result._spanned_frame_sizes[clip_name, index] = (
                            _finite_float(tw * frame.span_w, field="frame width"),
                            _finite_float(th * frame.span_h, field="frame height"),
                        )
        return result
    except CollisionParseError:
        raise
    except (KeyError, ValueError, TypeError, OverflowError) as e:
        raise CollisionParseError(f"Invalid character hitbox data: {e}") from e
