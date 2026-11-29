# tilemap-parser

Standalone parser/loader for tilemap-editor JSON maps, sprite animations, and collision detection runtime.

## Features

- **Map parsing**: Load and query tilemaps, layers, objects, and autotile data from JSON
- **Chunked tile rendering**: Efficient visibility culling and chunk-based rendering with `TileLayerRenderer`
- **Camera system**: Centered/deadzone follow, lerp smoothing, screen-shake, and bounds clamping with `Camera`
- **Animation**: Frame-based sprite animation with `AnimationPlayer`
- **Particle system**: Configurable particle emitters with shapes, color transitions, alpha fades, gravity, and batch rendering with `ParticleSystem` + `SpriteBatchRenderer`
- **Collision (tile-based)**: Polygon collision detection for tilemaps with slide, platformer, and RPG movement modes via `CollisionRunner`
- **Ground tile identity**: `CollisionResult.ground_tile` and `ground_tile_id` report the tile supporting a grounded sprite, with custom tile properties preserved on `TileCollisionData.properties`
- **Collision (object-to-object)**: Spatial-grid mixed-shape collision detection (rect, circle, capsule, polygon) with layer filtering via `ObjectCollisionManager`
- **Capsule support**: Full capsule collision against all shape types
- **Hit helpers**: `CollisionHit.resolve()`, `involves()`, `other()` for ergonomic separation

## Quick Start

```python
from tilemap_parser import load_map, TileLayerRenderer, Camera

# Load map and set up renderer
game_data = load_map("path/to/map.json")
renderer = TileLayerRenderer(game_data)

# Set up camera
camera = Camera(800, 600, mode="centered")
camera.follow(player)
```

```python
from tilemap_parser import (
    CollisionRunner, CollisionCache,
    ObjectCollisionManager, CircleShape, RectangleShape,
    ParticleSystem, ParticleSystemConfig
)

# Tile-based collision
cache = CollisionCache()
tileset = cache.get_tileset_collision("data/collision/tileset.collision.json")
runner = CollisionRunner.from_game_type("topdown", tile_size=(32, 32))

# Object-to-object collision
manager = ObjectCollisionManager()
manager.add_object(player)
for hit in manager.check_all_collisions():
    hit.resolve()  # separate both objects

# Particle system
particle_config = ParticleSystemConfig(
    particle_shape="circle",
    spawn_rate=10.0,
    max_particles=100,
    lifetime_min=0.5,
    lifetime_max=2.0,
    speed_min=50,
    speed_max=100,
    direction=270,
    spread=45,
    start_color_r=255, start_color_g=200, start_color_b=100, start_color_a=255,
    end_color_r=255, end_color_g=100, end_color_b=50, end_color_a=0,
    alpha_fade="fade_out",
    gravity_x=0,
    gravity_y=50,
)
particles = ParticleSystem(particle_config)
```

## Multi-cell animation frames

`tile_size` is the spritesheet grid-cell size. A frame may cover a rectangular
run of cells by adding `span`; its `variant_id` remains the top-left cell.
This keeps 16px effects and 64px characters in the same atlas:

```json
{"variant_id": 128, "span": [4, 4], "duration_ms": 150}
```

`SpriteAnimationSet.get_image(128, span_w=4, span_h=4)` returns the matching
64×64 crop. Files without `span` retain the previous 1×1 behavior. Span-aware
files require tilemap-parser 6.1 or later; older parsers ignore the key and
render the top-left cell.

Tile-layer `.tanim` clips still animate one cell per frame; span is not
supported there in 6.1.0.

## Physics bodies

A `PhysicsWorld` is a single space holding the tile layer plus solid `Body` objects (static walls, kinematic crates). Attach a `CollisionRunner` to the world once and every move method resolves tiles and bodies through it — no per-call tile arguments.

> Full contract — object↔world↔`move_*`↔tiles↔rendering: see [docs/physics-world.md](docs/physics-world.md) and `examples/physics-crate/main.py`.

```python
from tilemap_parser import (
    Body, PhysicsWorld, CollisionRunner, RectangleShape,
    TilemapData, TilesetCollision, CollisionCache,
)

cache = CollisionCache()
tileset = cache.get_tileset_collision("data/collision/tileset.collision.json")
world = PhysicsWorld.from_map(game_data, tileset)   # adopts tile_size / render_scale

crate = Body(RectangleShape(width=16, height=16), x=320, y=480, mode="kinematic")
world.add_body(crate)

runner = CollisionRunner.from_world(world)          # or runner.attach(world)
```

Pushable crates are just kinematic bodies moved with an explicit velocity (gravity is skipped when `velocity=` is given):

```python
# player pressed against the crate -> hand the player's vx over
crate.vx = player.vx
result = runner.move_grounded(crate, None, None, dt, velocity=(crate.vx, 0))
if result.hit_wall_x:
    crate.vx = 0  # crate stopped against a tile wall or another body
```

`Body` accepts primitive shapes only (`RectangleShape`, `CircleShape`, `CapsuleShape`); use `MapObject` for polygon solids. Collision pairs honor both sides' `collision_layer` / `collision_mask`, and bodies are landing surfaces for platformer step-up (small crates are climbed, tall ones block like walls).

## Frame-data hitboxes and flipped facing

Detection hitboxes (`<name>.hitbox.json`) are authored sprite-local against the **unscaled** animation frames; `parse_character_hitboxes` scales them by `render_scale` for gameplay.

**Render scale consistency (important when the game renders at a custom `render_scale`):** pass the *same* animation library instance your game renders with (e.g. the one a `SpriteAnimationSet` loaded with that `render_scale` - it carries a matching `render_scale` and a render-scaled `tile_size`). The parser rejects a library whose `render_scale` disagrees with the parse's `render_scale` at load time; a mismatched pairing would otherwise corrupt flipped-facing shapes during play.

On match, the parsed `CharacterHitboxes.frame_size` holds the render-scaled frame size, and `HitboxState` mirrors shapes around it - so for flipped characters you do not need to pass `sprite_size` at all; if you do, a mismatch with `frame_size` raises instead of drifting.

```python
# Game renders at 3x: load both sides at the same scale.
anim = SpriteAnimationSet.load("data/animations/bullet.anim.json", render_scale=3.0)
hitboxes = get_cached_character_hitboxes(
    "data/character_collision/bullet.hitbox.json",
    anim_library=anim.library,   # same instance you render with
    render_scale=3.0,
)
state = HitboxState(hitboxes, owner)          # frame_size drives the flip
manager.add_object(owner, hitbox_state=state) # add + attach atomically
state.sync("shoot", frame_index, flip_h=facing_left)

# One event per target per active window; body-vs-body hits stay raw.
for hit in manager.check_all_collisions(hit_once=True):
    # hits carry the state in CollisionHit.hitbox_a / hitbox_b
    ...
```

Attached states are fixture-style: the manager tests the owner's body and each attached state as separate collision candidates, removing the owner removes its states, and an idle window contributes nothing. Hits keep naming the owners in `CollisionHit.object_a` / `object_b`; `hitbox_a` / `hitbox_b` name the state that produced each side, and `hit.via_hitbox` flags them. `add_object(owner, hitbox_state=state)` is the atomic form; `attach_hitboxes(owner, state)` is for attaching later and raises if the owner is not managed.

`check_all_collisions(hit_once=True)` (and the same flag on `check_object` / `check_object_first`) suppresses repeat attached-state hits for the same window and target. A new window, a reactivated state, or a different clip resets the set; body-vs-body hits are not deduplicated.

When the game draws an animation frame somewhere other than the owner's `x`/`y` - for example, a content crop anchored at the character's feet - pass the frame's owner-local top-left as `origin`:

```python
# (owner.x + dx, owner.y + dy) is the animation frame's top-left.
state.sync(
    "attack",
    frame_index,
    flip_h=facing_left,
    origin=(frame_left - owner.x, frame_top - owner.y),
)
```

`origin` is applied after flip mirroring, is part of the sync cache key, and never mutates parsed shapes. Omit it when the frame top-left already coincides with the owner origin.

## Links

- **Docs**: [https://tilemap-parser.vercel.app/](https://tilemap-parser.vercel.app/)
- **Docs (deepwiki)**: [https://deepwiki.com/FluffyBrudy/tilemap-parser](https://deepwiki.com/FluffyBrudy/tilemap-parser)
- **Editor**: https://pypi.org/project/tilemap-editor/
- **Repository**: https://github.com/FluffyBrudy/tilemap-parser
