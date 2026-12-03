import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "overview", label: "Breaking Changes Summary" },
  { id: "stacked-entries", label: "Stacked Cell Entries in tile_map" },
  { id: "renderer-objects", label: "Renderer extra_objects Removal" },
  { id: "protocols", label: "ICollidable Layer & Mask Requirements" },
  { id: "module-paths", label: "Reorganized Module Imports" },
  { id: "gid-routing", label: "Explicit collision_tileset Owner" },
  { id: "new-features", label: "Key 6.x Additions" },
];

export default function MigrationV5V6() {
  return (
    <div className="content">
      <h1>Migrating from 5.x to 6.x</h1>
      <p>
        Step-by-step upgrade guide for migrating games from tilemap-parser 5.x
        to 6.x, including the stacked-entry spatial map, renderer decoupling,
        and protocol contract changes.
      </p>

      <PageMeta
        kind="Release"
        requires="6.1.0"
        scope="Covers breaking changes and new features between 5.x and 6.x."
      />

      <Toc items={TOC} />

      <h2 id="overview">Breaking Changes Summary</h2>
      <table>
        <thead>
          <tr>
            <th>Change</th>
            <th>5.x Behavior</th>
            <th>6.x Behavior</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>build_tile_map()</code> values</td>
            <td>Single <code>int</code> ID per cell</td>
            <td>
              Tuple of <code>(id, flipbits)</code> entries: stacked and
              flip-aware
            </td>
          </tr>
          <tr>
            <td><code>TileLayerRenderer.render()</code></td>
            <td>Accepted <code>extra_objects=</code> to blit sprites</td>
            <td>
              <span className="text-red">Removed</span>; draw objects yourself
              with <code>get_object_surfaces()</code>
            </td>
          </tr>
          <tr>
            <td><code>ICollidable</code> protocol</td>
            <td><code>collision_layer</code> / <code>collision_mask</code> optional</td>
            <td>
              <span className="text-red">Required</span>; missing fields raise
              TypeError
            </td>
          </tr>
          <tr>
            <td>Overlapping tile layers</td>
            <td>Later layers overwrote earlier tiles</td>
            <td>
              Every layer contributes a stack entry; no data loss
            </td>
          </tr>
          <tr>
            <td>Tile flips (<code>flip_h/v/d</code>)</td>
            <td>Parsed but ignored by physics and rendering</td>
            <td>
              Applied to collision polygons and rendered surfaces
            </td>
          </tr>
          <tr>
            <td><code>load_map_objects()</code></td>
            <td><code>require_collision=True</code> by default</td>
            <td>
              <code>require_collision=False</code>; check <code>has_collision</code>
            </td>
          </tr>
          <tr>
            <td>Internal module paths</td>
            <td><code>runtime.object_collision</code>, <code>runtime.tile_collision</code></td>
            <td>
              Removed; import from <code>tilemap_parser</code> directly
            </td>
          </tr>
          <tr>
            <td>Multi-tileset GID routing</td>
            <td>Heuristic filename stem matching</td>
            <td>
              Explicit <code>collision_tileset=&quot;stem&quot;</code> required
            </td>
          </tr>
        </tbody>
      </table>

      <h2 id="stacked-entries">Stacked Cell Entries in tile_map</h2>
      <p>
        In 5.x, <code>world.tile_map</code> was a dict of{" "}
        <code>(col, row): int</code>. In 6.x, multiple tile layers at the same
        coordinate stack together into a tuple of <code>(id, flipbits)</code>{" "}
        entries:
      </p>
      <CodeBlock
        title="cell_entries.py"
        code={`# 5.x legacy lookup (BROKEN in 6.x):
# tile_id = world.tile_map.get((col, row))

# 6.x correct lookup:
from tilemap_parser import iter_cell_entries

cell = world.tile_map.get((col, row))
for entry in iter_cell_entries(cell):
    tile_data = world.resolve_stack_entry(entry)
    if tile_data is not None:
        print(f"Shape: {tile_data.shapes}")

# If you only care about IDs without flips:
gids = world.tile_ids_at((col, row))  # tuple of int IDs`}
      />

      <h2 id="renderer-objects">Renderer extra_objects Removal</h2>
      <p>
        In 6.0.0, <code>extra_objects</code> was removed from{" "}
        <code>TileLayerRenderer.render()</code>. The renderer now draws tiles
        exclusively. Draw game objects in your own render loop in whatever order
        your game requires:
      </p>
      <CodeBlock
        title="render_migration.py"
        code={`# 5.x legacy code:
# renderer.render(screen, camera.offset, extra_objects=sprites)

# 6.x modern code:
# 1. Render tile layers
stats = renderer.render(screen, camera.offset)

# 2. Render game objects in caller order with viewport culling
for surface, world_x, world_y in game_data.get_object_surfaces():
    screen_x = world_x - camera.offset[0]
    screen_y = world_y - camera.offset[1]
    if -32 <= screen_x <= screen_w and -32 <= screen_y <= screen_h:
        screen.blit(surface, (screen_x, screen_y))`}
      />

      <h2 id="protocols">ICollidable Layer &amp; Mask Requirements</h2>
      <p>
        Custom game objects implementing <code>ICollidable</code> must now define{" "}
        <code>collision_layer</code> and <code>collision_mask</code> explicitly as
        integers:
      </p>
      <CodeBlock
        title="collidable_migration.py"
        code={`# In 6.x, all custom physics sprites must define both fields:
class Player:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.collision_shape = RectangleShape(16, 16)
        self.collision_layer = 1          # REQUIRED (int)
        self.collision_mask = 0xFFFFFFFF  # REQUIRED (int)`}
      />

      <h2 id="module-paths">Reorganized Module Imports</h2>
      <p>
        The legacy internal modules <code>tilemap_parser.runtime.object_collision</code>{" "}
        and <code>tilemap_parser.runtime.tile_collision</code> have been removed.
        Import public symbols directly from <code>tilemap_parser</code>:
      </p>
      <CodeBlock
        title="imports.py"
        code={`# 5.x old imports:
# from tilemap_parser.runtime.object_collision import ObjectCollisionManager
# from tilemap_parser.runtime.tile_collision import CollisionRunner

# 6.x clean imports:
from tilemap_parser import (
    CollisionRunner,
    ObjectCollisionManager,
    PhysicsWorld,
    load_map,
)`}
      />

      <h2 id="gid-routing">Explicit collision_tileset Owner</h2>
      <p>
        When loading maps with multiple grid tilesets in GID mode, pass{" "}
        <code>collision_tileset=&quot;stem&quot;</code> to name which map tileset
        resource owns collision:
      </p>
      <CodeBlock
        title="owner_stem.py"
        code={`# Maps with multiple tilesets must name the collision owner stem
world = PhysicsWorld.from_map(
    map_data,
    tileset_collision,
    use_gids=True,
    collision_tileset="terrain",  # Map tileset resource stem
)`}
      />

      <h2 id="new-features">Key 6.x Additions</h2>
      <ul>
        <li>
          <strong>GroundInfo on CollisionResult:</strong>{" "}
          <code>result.ground_tile</code> and <code>result.ground_tile_id</code>{" "}
          identify the tile underfoot, and <code>ground_angle</code> /{" "}
          <code>ground_normal</code> describe slope geometry.
        </li>
        <li>
          <strong>Frame-Data Hitboxes:</strong> Dedicated attack window detection
          via <code>HitboxState</code> and <code>.hitbox.json</code> (see{" "}
          <Link to="/hitboxes">Frame Hitboxes</Link>).
        </li>
        <li>
          <strong>Camera Bounding:</strong> <code>camera.set_bounds()</code> and{" "}
          <code>camera.set_bounds_from_map(map_data)</code> clamp tracking to
          level boundaries.
        </li>
        <li>
          <strong>Directional One-Way Platforms:</strong>{" "}
          <code>move_grounded(one_way=&quot;directional&quot;)</code> allows
          sprites to jump through one-way ledges while solid bodies still collide.
        </li>
      </ul>

      <p className="mt-8">
        <strong>Next:</strong>
      </p>
      <ul>
        <li>
          <Link to="/hitboxes">Frame Hitboxes Guide →</Link> Learn the new combat
          detection system added in 6.1.
        </li>
        <li>
          <Link to="/migration/v7-preview">7.0 Preview →</Link> Look ahead to
          upcoming changes.
        </li>
      </ul>
    </div>
  );
}
