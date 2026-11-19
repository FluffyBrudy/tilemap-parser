"""v6 contract: protocols chain, SpriteShape export, aliases."""

import sys
from pathlib import Path
from typing import cast, get_type_hints

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from tilemap_parser import (
    CapsuleShape,
    CircleShape,
    CollisionPolygon,
    ICollidable,
    ICollidableObject,
    ICollidableSprite,
    ICollidableView,
    RectangleShape,
    SpriteShape,
)
from tilemap_parser.parser.collision import CharacterShapeType


class TestSpriteShape:
    def test_exported_from_top_level(self):
        import tilemap_parser

        assert tilemap_parser.SpriteShape is SpriteShape

    def test_omits_polygon(self):
        args = SpriteShape.__args__
        assert RectangleShape in args
        assert CircleShape in args
        assert CapsuleShape in args
        assert CollisionPolygon not in args

    def test_cast_once_at_load(self):
        shape = CircleShape(radius=8)
        assert cast(SpriteShape, shape) is shape

    def test_character_shape_type_still_all_four(self):
        assert CollisionPolygon in CharacterShapeType.__args__


class TestProtocolChain:
    def test_object_is_alias_of_base(self):
        assert ICollidableObject is ICollidable

    def test_sprite_extends_base(self):
        assert ICollidable in ICollidableSprite.__mro__

    def test_sprite_with_explicit_mask_satisfies_base(self):
        class Enemy:
            x = 0.0
            y = 0.0
            vx = 0.0
            vy = 0.0
            on_ground = False
            collision_shape = RectangleShape(width=8, height=8)
            collision_layer = 2
            collision_mask = 1

        assert isinstance(Enemy(), ICollidableSprite)
        assert isinstance(Enemy(), ICollidable)

    def test_base_requires_layer_and_mask(self):
        hints = get_type_hints(ICollidable)
        assert "collision_layer" in hints
        assert "collision_mask" in hints
        assert "collision_shape" in hints

    def test_sprite_adds_motion_only(self):
        extra = set(get_type_hints(ICollidableSprite)) - set(
            get_type_hints(ICollidable)
        )
        assert extra == {"vx", "vy", "on_ground"}

    def test_concrete_subclass_assigns_protocol_members(self):
        """Inheriting the protocol must stay safe: data members are
        declarations only, so subclasses own their storage."""
        class Entity(ICollidableSprite):
            def __init__(self) -> None:
                self.x = 1.0
                self.y = 2.0
                self.vx = 0.0
                self.vy = 0.0
                self.on_ground = False
                self.collision_shape = RectangleShape(width=8, height=8)
                self.collision_layer = 2
                self.collision_mask = 1

        entity = Entity()
        assert isinstance(entity, ICollidableSprite)
        assert entity.collision_layer == 2 and entity.collision_mask == 1
        assert not any(
            isinstance(ICollidableSprite.__dict__.get(name), property)
            or isinstance(ICollidable.__dict__.get(name), property)
            for name in ("x", "y", "collision_shape", "collision_layer", "collision_mask")
        )
        # assignment stays plain storage, not a descriptor
        entity.collision_layer = 4
        entity.collision_shape = CircleShape(radius=3)
        entity.x = 10.0
        assert entity.collision_layer == 4 and entity.x == 10.0

    def test_view_accepts_owners_and_delegates(self):
        class Owner:
            x = 1.0
            y = 2.0
            collision_shape = RectangleShape(width=8, height=8)
            collision_layer = 2
            collision_mask = 1

        class Delegate:
            @property
            def x(self) -> float:
                return 1.0

            @property
            def y(self) -> float:
                return 2.0

            @property
            def collision_shape(self) -> None:
                return None

            @property
            def collision_layer(self) -> int:
                return 2

            @property
            def collision_mask(self) -> int:
                return 1

        assert isinstance(Owner(), ICollidableView)
        assert isinstance(Delegate(), ICollidableView)
        # An owner is an ICollidable but not vice versa: the view is the
        # capability the detection lane accepts.
        assert isinstance(Owner(), ICollidable)
