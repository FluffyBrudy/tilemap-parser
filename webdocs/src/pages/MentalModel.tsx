import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "asset-hierarchy", label: "Asset Hierarchy: Map to GID" },
  { id: "id-spaces", label: "The Two ID Spaces: Local Variant vs GID" },
  { id: "runtime-trio", label: "Runtime Trio: World, Runner & Manager" },
  { id: "responsibility-matrix", label: "Responsibility Matrix" },
  { id: "common-pitfalls", label: "Common Architectural Pitfalls" },
];

export default function MentalModel() {
  return (
    <div className="content">
      <h1>Mental Model: How tilemap-parser Thinks</h1>
      <p>
        Understand the core abstractions of tilemap-parser—from map files down
        to cell GIDs—and how PhysicsWorld, CollisionRunner, and
        ObjectCollisionManager divide responsibilities.
      </p>

      <PageMeta
        kind="Explanation"
        requires="6.1.0+"
        scope="Covers architectural dataflow and ownership boundaries. For step-by-step game code, see Quick Start or Maps & Rendering."
      />

      <Toc items={TOC} />

      <h2 id="asset-hierarchy">Asset Hierarchy: Map to GID</h2>
      <p>
        tilemap-parser processes levels authored in tilemap-editor (or Tiled via
        the converter). Assets flow through five nesting levels:
      </p>
      <ul>
        <li>
          <strong>Map (<code>TilemapData</code>):</strong> The top-level
          container holding dimensions, cell size (<code>tile_size</code>),
          render scale, layer stack, and tileset resource references.
        </li>
        <li>
          <strong>Tileset (<code>ParsedTileset</code>):</strong> An image sheet
          with fixed grid cells. Maps can declare multiple tilesets (e.g.
          ground tiles, water tiles, decoration tiles).
        </li>
        <li>
          <strong>Layer (<code>ParsedLayer</code>):</strong> Ordered drawing and
          collision passes. Layers can be <code>tile</code> layers,{" "}
          <code>object</code> layers, or <code>image</code> layers. Each has its
          own <code>z_index</code> and optional <code>collision_enabled</code>{" "}
          flag.
        </li>
        <li>
          <strong>Cell (<code>TileCell</code>):</strong> A grid coordinate{" "}
          <code>(col, row)</code>. In 6.x, overlapping layers do not overwrite:
          a cell holds a stacked tuple of <code>(id, flipbits)</code> entries.
        </li>
        <li>
          <strong>GID (Global Tile ID):</strong> A unique integer across the
          entire map representing a specific tile variant from a specific
          tileset.
        </li>
      </ul>

      <CodeBlock
        title="hierarchy.py"
        code={`# Dataflow from map file to runtime simulation
load_map("map.json")
  │
  ├── data.get_layers(layer_type="tile")  ──> TileLayerRenderer (renders visuals)
  │
  ├── data.build_tile_map(use_gids=True)  ──> PhysicsWorld (stores solid shapes)
  │                                                │
  └── data.get_layer("Objects")           ──> ObjectCollisionManager (sprites & hitboxes)`}
      />

      <h2 id="id-spaces">The Two ID Spaces: Local Variant vs GID</h2>
      <p>
        The most frequent source of &quot;why did my floor stop being solid?&quot;
        bugs is confusing local tile variants with global IDs:
      </p>
      <table>
        <thead>
          <tr>
            <th>ID Space</th>
            <th>Definition</th>
            <th>Where Used</th>
            <th>Multi-Tileset Safety</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>
              <strong>Local Variant ID</strong>
            </td>
            <td>0-indexed cell index inside a single tileset sheet</td>
            <td>
              Inside <code>.collision.json</code> files and single-tileset maps
            </td>
            <td>
              <span className="text-amber">Ambiguous</span> — two sheets both
              have variant 3
            </td>
          </tr>
          <tr>
            <td>
              <strong>Global ID (GID)</strong>
            </td>
            <td>
              <code>firstgid + variant</code> offset across all tile tilesets
            </td>
            <td>
              <code>PhysicsWorld</code> with <code>use_gids=True</code> and
              editor exports
            </td>
            <td>
              <span className="text-teal">Unambiguous</span> — each tile has a
              globally unique ID
            </td>
          </tr>
        </tbody>
      </table>

      <Callout kind="warn" title="WHY LOCAL-VARIANT WORLDS ARE DISCOURAGED">
        On maps with multiple tilesets, two different sheets can both define
        tile variant <code>3</code>. In a local-variant world (<code>use_gids=False</code>),
        the engine cannot determine which tileset collision file owns that
        tile. Pass <code>use_gids=True</code> and specify{" "}
        <code>collision_tileset=&quot;terrain&quot;</code> to route lookups
        unambiguously.
      </Callout>

      <h2 id="runtime-trio">Runtime Trio: World, Runner &amp; Manager</h2>
      <p>
        tilemap-parser deliberately separates physics into three distinct
        subsystems with zero circular dependencies:
      </p>

      <div className="my-6 grid gap-4 md:grid-cols-3">
        <div className="panel-flat border-2 border-blue p-4">
          <div className="font-pixel mb-2 text-[10px] text-blue">1. PHYSICS WORLD</div>
          <p className="m-0 text-[13px] text-mute">
            <strong>Static environment container.</strong> Stores the tile grid
            and solid body shapes. Resolves whether coordinates intersect
            solids. Has no concept of velocity, friction, or gravity.
          </p>
        </div>
        <div className="panel-flat border-2 border-teal p-4">
          <div className="font-pixel mb-2 text-[10px] text-teal">2. COLLISION RUNNER</div>
          <p className="m-0 text-[13px] text-mute">
            <strong>Movement math engine.</strong> Dispatches per-frame motion
            algorithms (platformer gravity, step-up ledges, top-down slide,
            slopes). Advances sprites against the world.
          </p>
        </div>
        <div className="panel-flat border-2 border-purple p-4">
          <div className="font-pixel mb-2 text-[10px] text-purple">3. OBJECT MANAGER</div>
          <p className="m-0 text-[13px] text-mute">
            <strong>Entity contact broadphase.</strong> Rebuilt spatial grid for
            sprite-vs-sprite overlap, combat hitboxes, and hurtboxes. Never
            resolves tile obstacles.
          </p>
        </div>
      </div>

      <h2 id="responsibility-matrix">Responsibility Matrix</h2>
      <table>
        <thead>
          <tr>
            <th>Question</th>
            <th>Handled By</th>
            <th>Primary Method</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Is this cell coordinate solid ground?</td>
            <td><code>PhysicsWorld</code></td>
            <td><code>world.cell_has_collision(cell)</code></td>
          </tr>
          <tr>
            <td>Move the player with platformer gravity &amp; slopes</td>
            <td><code>CollisionRunner</code></td>
            <td><code>runner.move_platformer(player, ...)</code></td>
          </tr>
          <tr>
            <td>Did the sword slash touch the goblin?</td>
            <td><code>ObjectCollisionManager</code></td>
            <td><code>manager.check_all_collisions(hit_once=True)</code></td>
          </tr>
          <tr>
            <td>Draw the visible tiles to the screen</td>
            <td><code>TileLayerRenderer</code></td>
            <td><code>renderer.render(screen, camera.offset)</code></td>
          </tr>
        </tbody>
      </table>

      <h2 id="common-pitfalls">Common Architectural Pitfalls</h2>
      <Callout kind="danger" title="Do Not Ask the Renderer About Collision">
        <code>TileLayerRenderer</code> is completely collision-blind. It reads
        visual textures and ignores physics shapes. To check ground or one-way
        platforms, query <code>world.tile_map</code> or{" "}
        <code>runner.get_tile_at()</code>, never the renderer.
      </Callout>

      <p className="mt-8">
        <strong>Next Steps:</strong>
      </p>
      <ul>
        <li>
          <Link to="/quick-start">Quick Start →</Link> Run your first working
          script.
        </li>
        <li>
          <Link to="/map-parsing">Maps &amp; Rendering →</Link> Dive into map
          loading, caching, and viewport culling.
        </li>
        <li>
          <Link to="/physics">Physics World &amp; Bodies →</Link> Configure
          kinematic crates, static solids, and collision layers.
        </li>
      </ul>
    </div>
  );
}
