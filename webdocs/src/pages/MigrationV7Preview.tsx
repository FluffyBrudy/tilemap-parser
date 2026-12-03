import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "overview", label: "7.0 Overview & Status" },
  { id: "breaking-gid", label: "Mandatory GID-Only Worlds" },
  { id: "breaking-multitileset", label: "Strict Multi-Tileset Ownership" },
  { id: "spatial-lookup", label: "Position-First Lookup API Preview" },
  { id: "prep-checklist", label: "Preparation Checklist for 6.1 Codebases" },
];

export default function MigrationV7Preview() {
  return (
    <div className="content">
      <h1>Migrating to 7.0 (Preview)</h1>
      <p>
        Preview the upcoming breaking changes in 7.0.0: mandatory GID-only
        worlds, removal of ambiguous local-variant lookups, and the new
        position-first spatial query API.
      </p>

      <PageMeta
        kind="Release"
        requires="7.0.0-preview (UNRELEASED)"
        scope="Covers unreleased 7.0 breaking changes and migration steps from published 6.1.0."
      />

      <Callout kind="danger" title="UNRELEASED VERSION PREVIEW">
        <code>7.0.0</code> is currently <strong>unreleased</strong>. The current
        published release of tilemap-parser is <code>6.1.0</code>. None of the
        APIs marked as 7.0-only on this page are present in 6.1.0 releases. This
        preview is provided so 6.1 code can upgrade smoothly.
      </Callout>

      <Toc items={TOC} />

      <h2 id="overview">7.0 Overview &amp; Status</h2>
      <p>
        The central theme of 7.0.0 is <strong>unambiguous coordinate and ID
        semantics</strong>. Historically, tilemap-parser supported both local
        variant IDs (cell indices within a single sheet) and global IDs (GIDs).
        On multi-tileset maps, local variant IDs lead to silent collisions and
        aliased tiles. In 7.0, all worlds are strictly GID-keyed.
      </p>

      <table>
        <thead>
          <tr>
            <th>Feature</th>
            <th>6.1.0 (Current Published)</th>
            <th>7.0.0 (Preview / Unreleased)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>build_tile_map()</code> default</td>
            <td><code>use_gids=False</code></td>
            <td><code>use_gids=True</code></td>
          </tr>
          <tr>
            <td><code>use_gids=False</code></td>
            <td>Supported (local variants)</td>
            <td>
              <span className="text-red">Raises ValueError</span> (removed in 8.0)
            </td>
          </tr>
          <tr>
            <td><code>PhysicsWorld.from_map()</code> default</td>
            <td><code>use_gids=False</code></td>
            <td><code>use_gids=True</code></td>
          </tr>
          <tr>
            <td>Multi-tileset collision owner</td>
            <td>Optional owner; literal fallback / warning</td>
            <td>
              <span className="text-red">Explicit owner required</span>; raises on ambiguity
            </td>
          </tr>
          <tr>
            <td><code>ground_tile_id</code></td>
            <td>GID if GID mode, else local variant</td>
            <td>Always GID for from_map() worlds</td>
          </tr>
          <tr>
            <td>Position-first lookups</td>
            <td>Not present</td>
            <td><code>TileRef</code>, <code>ObjectRef</code>, <code>cell_at_world</code></td>
          </tr>
        </tbody>
      </table>

      <h2 id="breaking-gid">Mandatory GID-Only Worlds</h2>
      <p>
        In 7.0, <code>build_tile_map()</code> and <code>PhysicsWorld.from_map()</code>{" "}
        store global IDs unconditionally:
      </p>
      <CodeBlock
        title="v7_migration.py"
        code={`# In 6.1 (Legacy local-variant mode - DISCOURAGED)
world = PhysicsWorld.from_map(map_data, collision)  # use_gids=False by default

# In 6.1 (Forward-compatible form - WRITE THIS TODAY)
world = PhysicsWorld.from_map(
    map_data,
    collision,
    use_gids=True,
    collision_tileset="terrain",  # stem of the map tileset
)

# In 7.0 (use_gids=True is default; use_gids=False raises ValueError)
world = PhysicsWorld.from_map(
    map_data,
    collision,
    collision_tileset="terrain",
)`}
      />

      <h2 id="breaking-multitileset">Strict Multi-Tileset Ownership</h2>
      <p>
        In 6.1, if a map contains multiple tilesets and no{" "}
        <code>collision_tileset</code> is specified, the parser issues a warning
        and falls back to literal ID lookups.
      </p>
      <p>
        In 7.0, ambiguity raises an immediate exception. If your map references
        more than one grid tileset, you must explicitly declare which tileset
        defines solid collision:
      </p>
      <CodeBlock
        title="owner_routing.py"
        code={`# 7.0 strictly requires naming the owning tileset stem
world = PhysicsWorld.from_map(
    map_data,
    tileset_collision,
    collision_tileset="dungeon_tiles",  # Matches the map tileset resource stem
)`}
      />

      <h2 id="spatial-lookup">Position-First Lookup API Preview</h2>
      <p>
        7.0 introduces convenience queries for game logic that looks up placed
        entities from world pixel coordinates or cell positions:
      </p>
      <CodeBlock
        title="preview_only_api.py"
        code={`# PREVIEW ONLY - Not present in 6.1.0 releases
# 1. World pixel coordinate translation
col, row = world.cell_at_world(player.x, player.y)

# 2. Position-first tile introspection
tile_ref = world.get_tile_at_cell(col, row)
if tile_ref is not None:
    print(tile_ref.gid, tile_ref.properties)

# 3. Object iteration with spatial filters
for obj_ref in world.iter_objects(layer="Spawners"):
    print(obj_ref.name, obj_ref.x, obj_ref.y)`}
      />

      <h2 id="prep-checklist">Preparation Checklist for 6.1 Codebases</h2>
      <p>
        You can make your 6.1 codebase completely forward-compatible with 7.0
        today without waiting for the release:
      </p>
      <ul>
        <li>
          ✓ Always pass <code>use_gids=True</code> when calling{" "}
          <code>game_data.build_tile_map(use_gids=True)</code> and{" "}
          <code>PhysicsWorld.from_map(..., use_gids=True)</code>.
        </li>
        <li>
          ✓ Always pass <code>collision_tileset=&quot;stem&quot;</code> on maps
          with multiple tilesets.
        </li>
        <li>
          ✓ Query cell contents using <code>iter_cell_entries()</code> and{" "}
          <code>world.resolve_stack_entry()</code> rather than inspecting raw
          local integer values.
        </li>
        <li>
          ✓ Avoid relying on <code>extra_objects</code> (removed in 6.0) or
          legacy module paths (<code>runtime.object_collision</code>).
        </li>
      </ul>

      <p className="mt-8">
        <strong>Related:</strong>
      </p>
      <ul>
        <li>
          <Link to="/deprecations">Deprecations &amp; Removals →</Link> Full list
          of deprecated APIs and active schedules.
        </li>
        <li>
          <Link to="/migration/v5-v6">Migrating from 5.x to 6.x →</Link> Guide for
          upgrading to the current 6.x series.
        </li>
      </ul>
    </div>
  );
}
