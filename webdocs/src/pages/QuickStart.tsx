import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "example", label: "Complete Working Script" },
  { id: "flow", label: "Runtime Execution Flow" },
  { id: "platformer", label: "Platformer Configuration & Gravity" },
  { id: "anchors", label: "Coordinate Anchoring & Shape Sizing" },
];

const CODE = `import pygame
from tilemap_parser import (
    Camera, CollisionCache, CollisionRunner, RectangleShape,
    TileLayerRenderer, load_map,
)

pygame.init()
screen = pygame.display.set_mode((800, 600))

# 1. Load the map and its tile collision data
game_data = load_map("data/map.json")
renderer  = TileLayerRenderer(game_data)
tileset   = CollisionCache().get_tileset_collision("data/collision/terrain.collision.json")

# build_tile_map(use_gids=True) is the recommended 6.1 forward path
tile_map  = game_data.build_tile_map(use_gids=True)

# 2. Player entity: requires x, y, collision_shape, collision_layer, collision_mask
class Player:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.collision_shape = RectangleShape(width=16, height=16)
        self.collision_layer = 1
        self.collision_mask = 0xFFFFFFFF

player = Player(96, 96)
camera = Camera(800, 600, mode="centered")
camera.follow(player)

# 3. Collision runner (top-down => slide mode, no gravity)
runner = CollisionRunner.from_game_type("topdown", tile_size=game_data.tile_size)

clock = pygame.time.Clock()
running = True
while running:
    dt = clock.tick(60) / 1000.0
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    keys = pygame.key.get_pressed()
    dx = (keys[pygame.K_RIGHT] - keys[pygame.K_LEFT]) * 160.0 * dt
    dy = (keys[pygame.K_DOWN] - keys[pygame.K_UP]) * 160.0 * dt

    runner.move(player, tileset, tile_map, delta_x=dx, delta_y=dy)
    camera.update(dt)

    screen.fill((35, 35, 45))
    renderer.render(screen, camera.offset)
    pygame.display.flip()

pygame.quit()`;

export default function QuickStart() {
  return (
    <div className="content">
      <h1>Quick Start Tutorial</h1>
      <p>
        A complete, standalone runnable example demonstrating map loading,
        top-down slide collision, camera tracking, and rendering in pygame-ce.
      </p>

      <PageMeta
        kind="Tutorial"
        requires="6.1.0+"
        prereqs="Python 3.10+, pygame-ce installed"
        scope="Step-by-step minimal working program."
      />

      <Toc items={TOC} />

      <h2 id="example">Complete Working Script</h2>
      <CodeBlock title="quickstart.py" code={CODE} />

      <h2 id="flow">Runtime Execution Flow</h2>
      <ul>
        <li>
          <code>load_map()</code> parses the tilemap-editor JSON into a{" "}
          <code>TilemapData</code> instance.
        </li>
        <li>
          <code>build_tile_map(use_gids=True)</code> compiles tile layers into a{" "}
          <code>{"{"}(col, row): ((id, flipbits), ...){"}"}</code> spatial map.
          In 6.x, overlapping layers stack entries into tuples rather than
          overwriting cells.
        </li>
        <li>
          <code>CollisionCache.get_tileset_collision()</code> parses polygon
          boundaries and tile properties. Tiles without collision definitions
          remain passable air.
        </li>
        <li>
          <code>CollisionRunner.from_game_type(&quot;topdown&quot;)</code> sets up
          slide mode. Each frame, displacement (<code>delta_x, delta_y</code>) is
          checked and wall-slid against solid tiles.
        </li>
        <li>
          <code>renderer.render(screen, camera.offset)</code> renders visible
          tile chunks with viewport culling.
        </li>
      </ul>

      <h2 id="platformer">Platformer Configuration &amp; Gravity</h2>
      <p>
        For platformers with gravity, jumping, and step-up ledges, add{" "}
        <code>vx</code>, <code>vy</code>, and <code>on_ground</code> to your
        player object. Create a <code>PhysicsWorld</code> and bind a platformer
        runner:
      </p>
      <CodeBlock
        title="platformer_setup.py"
        code={`from tilemap_parser import PhysicsWorld, CollisionRunner

world = PhysicsWorld.from_map(game_data, tileset, use_gids=True)
runner = CollisionRunner.from_world(world, game_type="platformer")

# In game loop:
result = runner.move_platformer(
    player, None, None, dt,
    input_x=float(axis_x),
    jump_pressed=keys[pygame.K_SPACE],
)`}
      />

      <h2 id="anchors">Coordinate Anchoring &amp; Shape Sizing</h2>
      <Callout kind="warn" title="COORDINATE ANCHORS">
        <ul>
          <li>
            <code>RectangleShape(width, height)</code> anchors at its{" "}
            <strong>top-left</strong>.
          </li>
          <li>
            <code>CircleShape(radius)</code> anchors at its{" "}
            <strong>center</strong>.
          </li>
          <li>
            <code>CapsuleShape(radius, height)</code> anchors at its{" "}
            <strong>top cap center</strong>.
          </li>
        </ul>
        Do not halve rectangle dimensions or misalign origin coordinates, as this
        will cause sprites to clip into surfaces.
      </Callout>

      <p className="mt-8">
        <strong>Next Steps:</strong>
      </p>
      <ul>
        <li>
          <Link to="/mental-model">Mental Model →</Link> Learn how maps, GIDs,
          and systems interact.
        </li>
        <li>
          <Link to="/physics">Physics &amp; Bodies →</Link> Add pushable crates
          and one-way platforms.
        </li>
      </ul>
    </div>
  );
}
