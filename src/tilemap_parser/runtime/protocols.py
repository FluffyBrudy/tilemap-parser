from __future__ import annotations

from typing import Protocol, runtime_checkable

from ..parser.collision import (
    CapsuleShape,
    CharacterShapeType,
    CircleShape,
    CollisionPolygon,
    RectangleShape,
)


@runtime_checkable
class ICollidable(Protocol):
    """All members required; missing layer/mask raises TypeError at first use.

    Declares storage: every member is a plain data annotation, so classes
    may inherit this protocol explicitly and assign the attributes in
    ``__init__`` (protocol data members create no runtime descriptors).
    Delegates that derive their values instead of storing them implement
    :class:`ICollidableView`; the collision queries accept that view."""

    x: float
    y: float
    collision_shape: RectangleShape | CircleShape | CapsuleShape | CollisionPolygon
    collision_layer: int
    collision_mask: int


@runtime_checkable
class ICollidableView(Protocol):
    """Read-only capability consumed by the detection lane.

    The manager and narrowphase only read positions, shapes and layer/mask,
    so this is what they accept. Owners with plain attributes satisfy it
    structurally, as do delegates that expose read-only properties (hitbox
    proxies, internal fixtures). ``collision_shape`` may be None: shapeless
    sources are legal inputs and contribute nothing to queries.

    Do not inherit this nominally: its property members would mask subclass
    attributes. It is a structural view, not an object base."""

    @property
    def x(self) -> float: ...

    @property
    def y(self) -> float: ...

    @property
    def collision_shape(self) -> CharacterShapeType | None: ...

    @property
    def collision_layer(self) -> int: ...

    @property
    def collision_mask(self) -> int: ...


@runtime_checkable
class ICollidableSprite(ICollidable, Protocol):
    """ICollidable plus motion state; passes anywhere ICollidable does."""

    vx: float
    vy: float
    on_ground: bool


ICollidableObject = ICollidable
