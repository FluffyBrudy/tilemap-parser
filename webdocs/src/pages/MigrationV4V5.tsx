import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "overview", label: "5.0 Architecture Shift" },
  { id: "physics-world", label: "PhysicsWorld & Body Simulation" },
  { id: "world-runner", label: "Attaching CollisionRunner to Worlds" },
  { id: "pathfinding", label: "Grid Pathfinding (NavGrid & Pathfinder)" },
  { id: "tiled-support", label: "TMX/TSX Tiled Converter" },
  { id: "gid-system", label: "Global Tile IDs (GIDs)" },
];

export default function MigrationV4V5() {
  return (
    <div className="content">
      <h1>Migrating from 4.x to 5.x</h1>
      <p>
        Upgrade guide for projects moving from tilemap-parser 4.x to 5.x,
        introducing PhysicsWorld, dynamic kinematic bodies, and tile-grid
        pathfinding.
      </p>

      <PageMeta
        kind="Release"
        requires="5.x (Historical Reference)"
        scope="Historical upgrade guide from 4.x to 5.x. For current releases, target 6.1.0."
      />

      <Callout kind="info" title="HISTORICAL RELEASE REFERENCE">
        This document details the transition between 4.x and 5.x. If you are
        starting a new game or upgrading an existing project, target{" "}
        <strong>6.1.0</strong> directly and review{" "}
        <Link to="/migration/v5-v6">Migrating from 5.x to 6.x</Link>.
      </Callout>

      <Toc items={TOC} />

      <h2 id="overview">5.0 Architecture Shift</h2>
      <p>
        tilemap-parser 4.x focused strictly on tile layer rendering, simple
        camera follow modes, and low-level polygon collision queries. The 5.0
        release transformed the library into an integrated 2D game runtime by
        introducing:
      </p>
      <ul>
        <li>
          <strong>PhysicsWorld:</strong> A unified container that resolves both
          tile solids and dynamic/static bodies (crates, doors, moving
          platforms).
        </li>
        <li>
          <strong>CollisionRunner integration:</strong> <code>from_world()</code>{" "}
          and <code>attach()</code> methods that bind the movement runner to a
          simulated world.
        </li>
        <li>
          <strong>Navigation &amp; Pathfinding:</strong> <code>NavGrid</code>,{" "}
          <code>Pathfinder</code> (A*), and <code>PathFollower</code>.
        </li>
        <li>
          <strong>Tiled Editor Converter:</strong> Direct import of <code>.tmx</code>{" "}
          maps and <code>.tsx</code> tilesets.
        </li>
      </ul>

      <h2 id="physics-world">PhysicsWorld &amp; Body Simulation</h2>
      <p>
        In 4.x, pushing objects like crates required manual collision checks
        against both tiles and sprite lists. 5.0 introduced <code>Body</code> and{" "}
        <code>PhysicsWorld</code>:
      </p>
      <CodeBlock
        title="v5_world.py"
        code={`from tilemap_parser import PhysicsWorld, Body, RectangleShape, load_map, CollisionCache

map_data = load_map("data/map.json")
collision = CollisionCache().get_tileset_collision("data/collision/tiles.collision.json")

# 1. Create a world holding solid tiles and bodies
world = PhysicsWorld.from_map(map_data, collision)

# 2. Add kinematic and static bodies
crate = Body(
    x=120.0,
    y=80.0,
    shape=RectangleShape(16, 16),
    mode="kinematic",
    collision_layer=1,
    collision_mask=0xFFFFFFFF,
)
world.add_body(crate)`}
      />

      <h2 id="world-runner">Attaching CollisionRunner to Worlds</h2>
      <p>
        In 4.x, <code>CollisionRunner</code> required passing <code>tileset</code>{" "}
        and <code>tile_map</code> to every <code>move_*</code> call. In 5.x,
        attach the runner to a world:
      </p>
      <CodeBlock
        title="runner_attach.py"
        code={`# 5.0 recommended constructor:
runner = CollisionRunner.from_world(world, game_type="platformer")

# Per-frame movement resolves against both tiles AND bodies in the world:
result = runner.move_platformer(player, None, None, dt, input_x=axis)`}
      />

      <h2 id="pathfinding">Grid Pathfinding (NavGrid &amp; Pathfinder)</h2>
      <p>
        5.0 added grid-based A* pathfinding directly integrated with the
        collision tileset:
      </p>
      <CodeBlock
        title="pathfinding.py"
        code={`from tilemap_parser.runtime.navigation import NavGrid, Pathfinder, PathFollower

nav = NavGrid.from_map_data(map_data, collision)
finder = Pathfinder(nav)

path = finder.find_path((start_col, start_row), (goal_col, goal_row))
follower = PathFollower(path, speed=100.0)`}
      />

      <h2 id="tiled-support">TMX/TSX Tiled Converter</h2>
      <p>
        Maps and tilesets created in Tiled can be converted to tilemap-editor
        JSON format:
      </p>
      <CodeBlock
        title="terminal"
        language="bash"
        code={`# Convert TMX map to tilemap-parser JSON
python -m tilemap_parser.tools.tmx_converter input_map.tmx output_map.json`}
      />

      <h2 id="gid-system">Global Tile IDs (GIDs)</h2>
      <p>
        5.0 introduced opt-in support for GIDs aligned with the Tiled
        specification, enabling maps that reference multiple tilesets to assign
        unique IDs per tile variant.
      </p>

      <p className="mt-8">
        <strong>Next:</strong>
      </p>
      <ul>
        <li>
          <Link to="/migration/v5-v6">Migrating from 5.x to 6.x →</Link> Continue
          to the current 6.x release.
        </li>
      </ul>
    </div>
  );
}
