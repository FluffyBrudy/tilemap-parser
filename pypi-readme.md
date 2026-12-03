# tilemap-parser

Standalone parser/loader for [tilemap-editor](https://pypi.org/project/tilemap-editor/) JSON maps, sprite animations, and a collision detection runtime.

## Install

```bash
pip install tilemap-parser
```

## Quick start

```python
from tilemap_parser import (
    Camera,
    CollisionCache,
    CollisionRunner,
    PhysicsWorld,
    RectangleShape,
    TileLayerRenderer,
    load_map,
)

# Load the map, its collision data, and the tile renderer.
game_data = load_map("path/to/map.json")
collision = CollisionCache().get_tileset_collision("path/to/collision.json")
renderer = TileLayerRenderer(game_data)

# Build the collision world and attach a movement runner.
world = PhysicsWorld.from_map(game_data, collision, use_gids=True)
runner = CollisionRunner.from_world(world, game_type="topdown")


# Any object with these members can be moved by the runner.
class Player:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        self.collision_shape = RectangleShape(width=16, height=16)
        self.collision_layer = 1
        self.collision_mask = 0xFFFFFFFF


player = Player(96.0, 96.0)
camera = Camera(800, 600, mode="centered")
camera.follow(player)

# In the game loop, pass the displacement for the current frame.
result = runner.move(player, None, None, delta_x=3.0, delta_y=0.0)
```

The runner resolves movement against the world's tile layer and bodies. Pass
`None` for the tile arguments because the world is already attached.

## Features

- **Map parsing** — tilemaps, layers, objects, and autotile data from JSON
- **Collision** — tile-based (`CollisionRunner`) and object-to-object (`ObjectCollisionManager`) with rect, circle, capsule, and polygon shapes
- **Ground tile identity** — `CollisionResult.ground_tile` / `ground_tile_id` report which tile supports a grounded sprite; custom tile properties are preserved on `TileCollisionData.properties`
- **Physics** — `PhysicsWorld` with static/kinematic `Body` solids and one-way platforms
- **Particles** — wrapped continuous fields (`ParticleField`, `FOG_PROFILE`), burst emitters, alpha fades, and batch rendering (`SpriteBatchRenderer`)
- **Pathfinding** — A* `Pathfinder` over eroded `NavGrid`s
- **Animation** — frame-based `AnimationPlayer`, plus a `Camera` with centered/deadzone follow
- **Rendering** — chunked `TileLayerRenderer` and `LayerRenderStats`

## Requirements

- Python 3.10+
- `pygame-ce>=2.5` (installed automatically)

## Links

- **Documentation**: https://tilemap-parser.vercel.app/
- **Repository**: https://github.com/FluffyBrudy/tilemap-parser