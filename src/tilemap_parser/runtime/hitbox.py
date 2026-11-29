from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from ..parser.collision import (
    CapsuleShape,
    CharacterHitboxes,
    CharacterShapeType,
    CircleShape,
    CollisionPolygon,
    HitWindow,
    RectangleShape,
    flip_character_shape,
)

if TYPE_CHECKING:
    from .protocols import ICollidableView


def _normalize_origin(
    origin: tuple[float, float] | None,
) -> tuple[float, float] | None:
    if origin is None:
        return None
    try:
        dx, dy = float(origin[0]), float(origin[1])
    except (TypeError, ValueError, IndexError) as exc:
        raise ValueError(
            f"origin must be a pair of finite numbers, got {origin!r}"
        ) from exc
    if not math.isfinite(dx) or not math.isfinite(dy):
        raise ValueError(f"origin must be a pair of finite numbers, got {origin!r}")
    if dx == 0.0 and dy == 0.0:
        return None
    return (dx, dy)


def _translate_shape(
    shape: CharacterShapeType, dx: float, dy: float
) -> CharacterShapeType:
    """Copy a resolved shape shifted by (dx, dy); parsed data is untouched."""
    if isinstance(shape, RectangleShape):
        return RectangleShape(
            width=shape.width,
            height=shape.height,
            offset=(shape.offset[0] + dx, shape.offset[1] + dy),
        )
    if isinstance(shape, CircleShape):
        return CircleShape(
            radius=shape.radius,
            offset=(shape.offset[0] + dx, shape.offset[1] + dy),
        )
    if isinstance(shape, CapsuleShape):
        return CapsuleShape(
            radius=shape.radius,
            height=shape.height,
            offset=(shape.offset[0] + dx, shape.offset[1] + dy),
        )
    if isinstance(shape, CollisionPolygon):
        return CollisionPolygon(
            vertices=[(x + dx, y + dy) for x, y in shape.vertices],
            one_way=shape.one_way,
        )
    raise TypeError(f"Unsupported shape type: {type(shape).__name__}")


class HitboxState:
    """Per-frame detection state driven by animation clip/frame.

    Register with ``ObjectCollisionManager.add_object(owner,
    hitbox_state=state)`` or ``attach_hitboxes(owner, state)``: the manager
    tests the state beside the owner's body (fixture-style; x/y and shapes
    are read live, removal follows the owner). A game class that must
    subclass another base can mix in HitboxState and attach that object to
    its owner; in that mode HitboxState supplies ``collision_shapes`` /
    ``collision_layer`` / ``collision_mask``, plus ``owner`` / ``window_id``
    / ``properties`` for hit attribution. Do not register a hitbox object
    as a second collision object: attachment keeps one lifecycle and one
    pair rule.

    Call :meth:`sync` once per frame with the current clip name and
    positional frame index. Resolved shapes stay sprite-local (flips and
    origin shifts are copies, never mutations of parsed data); the owner's
    x/y anchors them in world space. When the game draws an animation frame
    somewhere other than the owner's x/y (for example, a content crop
    anchored at the feet), pass the frame's owner-local top-left as
    ``origin``.

    Inactive frames leave ``collision_shapes`` empty. An attached state
    then contributes no grid cells and produces no pairs — an idle state
    costs one empty-AABB check per query and stays silent.

    Hits produced by an attached state stay event-only (the manager stamps
    them with ``hitbox_a`` / ``hitbox_b``): use ``hit.other(owner)`` and
    read ``window_id``/``properties`` on the state; never call
    ``CollisionHit.resolve()`` (it raises for these hits, since push-apart
    is meaningless for a detection shape).

    Layer/mask follow the manager's mutual-agreement rule: the target's
    ``collision_mask`` must include the window's ``collision_layer`` AND the
    window's ``collision_mask`` must include the target's ``collision_layer``.
    """

    def __init__(
        self,
        hitboxes: CharacterHitboxes,
        owner: ICollidableView,
        *,
        sprite_size: tuple[float, float] | None = None,
    ) -> None:
        self.hitboxes = hitboxes
        self.owner = owner
        self.sprite_size = sprite_size
        self.collision_shapes: list[CharacterShapeType] = []
        self.collision_layer = 0
        self.collision_mask = 0
        self.window_id: str | None = None
        self.properties: dict[str, Any] = {}
        self.active = False
        self.window: HitWindow | None = None
        self._activation = 0
        self._key: (
            tuple[str | None, int, bool, tuple[float, float] | None] | None
        ) = None

    def sync(
        self,
        clip: str | None,
        frame: int,
        *,
        flip_h: bool = False,
        origin: tuple[float, float] | None = None,
        force: bool = False,
    ) -> None:
        """Resolve the window for (clip, positional frame) and update state.

        Recomputes only when (clip, frame, flip_h, origin) changes; shapes
        are position-independent, so owner movement needs no re-sync.
        Multiple overlapping windows resolve first-in-file (single hitbox
        today; merging is future work). flip_h=True needs a frame size:
        either the selected frame dimensions from the animation library
        or ``sprite_size`` at construction. If both are available, they
        must agree.

        ``origin`` is the animation frame's top-left in owner-local
        coordinates, applied after mirroring. Use it when the game anchors
        a frame somewhere other than the owner's x/y (for example, a
        content crop anchored at the feet). ``None`` (or a zero offset)
        keeps the frame top-left at the owner origin.
        """
        normalized_origin = _normalize_origin(origin)
        key = (clip, frame, flip_h, normalized_origin)
        if key == self._key and not force:
            return

        if clip is None:
            self._set_inactive()
            self._key = key
            return
        windows = self.hitboxes.windows_at(clip, frame)
        if not windows:
            self._set_inactive()
            self._key = key
            return

        window = windows[0]
        shapes = list(window.shapes)
        if flip_h:
            size = self._resolve_sprite_size(clip, frame)
            shapes = [flip_character_shape(shape, size, flip_h=True) for shape in shapes]
        if normalized_origin is not None:
            dx, dy = normalized_origin
            shapes = [_translate_shape(shape, dx, dy) for shape in shapes]

        self.collision_shapes = shapes
        self.collision_layer = window.collision_layer
        self.collision_mask = window.collision_mask
        self.window_id = window.id
        self.properties = dict(window.properties)
        self.active = True
        self.window = window
        self._key = key

    def _resolve_sprite_size(self, clip: str, frame: int) -> tuple[float, float]:
        """Use the selected frame dimensions as the mirror pivot."""
        frame_size = self.hitboxes.frame_size_at(clip, frame)
        sprite_size = None
        if self.sprite_size is not None:
            try:
                w, h = map(float, self.sprite_size)
            except (TypeError, ValueError, OverflowError) as exc:
                raise ValueError("sprite_size must contain two finite positive dimensions") from exc
            if not (math.isfinite(w) and math.isfinite(h) and w > 0 and h > 0):
                raise ValueError(f"sprite_size must be finite and positive, got {self.sprite_size!r}")
            sprite_size = (w, h)

        if frame_size is not None:
            if sprite_size is not None and (
                abs(sprite_size[0] - frame_size[0]) > 0.5
                or abs(sprite_size[1] - frame_size[1]) > 0.5
            ):
                raise ValueError(
                    f"sprite_size {sprite_size!r} does not match "
                    f"the hitbox frame_size {frame_size!r}; pass the "
                    "rendered frame dimensions (or omit sprite_size)"
                )
            return frame_size
        if sprite_size is None:
            raise ValueError(
                "HitboxState.sync(flip_h=True) requires either hitboxes "
                "parsed with an animation library (frame_size) or "
                "sprite_size at construction (mirroring needs sprite "
                "dimensions)"
            )
        return sprite_size

    def _set_inactive(self) -> None:
        if self.active:
            self._activation += 1
        self.collision_shapes = []
        self.collision_layer = 0
        self.collision_mask = 0
        self.window_id = None
        self.properties = {}
        self.active = False
        self.window = None
