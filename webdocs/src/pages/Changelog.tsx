import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "v6-1-1", label: "6.1.1 — Particle IDs & Emitter Scale" },
  { id: "v6-1-0", label: "6.1.0 — Frame Hitboxes & Spans" },
  { id: "v6-0-1", label: "6.0.1 — GroundInfo & Search" },
  { id: "v6-0-0", label: "6.0.0 — Stacked Cells & Renderer (BREAKING)" },
  { id: "v5-2-0", label: "5.2.0 — Object Animations & Slopes" },
  { id: "v5-1-0", label: "5.1.0 — GID Routing" },
  { id: "v5-0-0", label: "5.0.0 — PhysicsWorld & Navigation" },
  { id: "v4-0-0", label: "4.0.0 — Particles & Camera" },
];

export default function Changelog() {
  return (
    <div className="content">
      <h1>Changelog</h1>
      <p>
        Full release history and notes for tilemap-parser. Published current release
        is <strong>6.1.1</strong>.
      </p>

      <PageMeta
        kind="Release"
        requires="6.1.1"
        scope="Complete version history."
      />

      <Toc items={TOC} />

      <h2 id="v6-1-1">6.1.1 — 2026-12-06 (Current Published Release)</h2>
      <div className="panel-flat p-4 my-4">
        <h3 className="text-teal font-pixel text-[12px] m-0 mb-2">Added</h3>
        <ul>
          <li>
            <strong>Particle IDs and lookup:</strong> library systems expose{" "}
            <code>id</code> and <code>source</code>; emitter nodes expose{" "}
            <code>system_id</code>.{" "}
            <code>TilemapData.find_particle_emitters(...)</code> returns every
            match, while <code>get_particle_emitter(...)</code> requires exactly
            one.
          </li>
          <li>
            <strong>Guaranteed particle libraries:</strong>{" "}
            <code>parse_particle_libraries(data_root)</code> scans only{" "}
            <code>data/particles/*.particles.json</code>, so same-named systems
            in different files stay distinguishable.
          </li>
        </ul>
        <h3 className="text-amber font-pixel text-[12px] m-0 mb-2 mt-4">Fixed</h3>
        <ul>
          <li>
            <strong>Emitter placement:</strong> particle emitter node rects now
            apply the map <code>render_scale</code> like area nodes.{" "}
            <code>load_map(..., render_scale_override=...)</code> places and
            sizes emitters in world pixels automatically.
          </li>
          <li>
            <strong>Field consistency:</strong> wrapped particles use their
            displayed sprite size for wrap bounds, and{" "}
            <code>ParticleField</code> replacement fills keep the effective
            coverage. Wrapped burst configs with <code>spawn_rate=0</code> are
            no longer repaired into a stream.
          </li>
        </ul>
        <h3 className="text-amber font-pixel text-[12px] m-0 mb-2 mt-4">Changed</h3>
        <ul>
          <li>
            <strong>Node sidecars are v2 only:</strong> legacy{" "}
            <code>version: 1</code> files are read with v2 semantics, so all four
            edges are map units. Bundled example sidecars were upgraded, and the{" "}
            <code>tiny-quest</code> demo was removed because it depended on the
            pre-render-scale v1 layout.
          </li>
        </ul>
      </div>

      <h2 id="v6-1-0">6.1.0 — 2026-12-02</h2>
      <div className="panel-flat p-4 my-4">
        <h3 className="text-teal font-pixel text-[12px] m-0 mb-2">Added</h3>
        <ul>
          <li>
            <strong>Frame-data hitboxes:</strong> Dedicated combat attack windows
            via <code>CharacterHitboxes</code> and <code>HitboxState</code>, with
            atomic manager registration, <code>hit_once</code> filtering, and
            content-crop feet anchoring (see <Link to="/hitboxes">Frame Hitboxes</Link>).
          </li>
          <li>
            <strong>Multi-cell sprite spans:</strong> Frames accept an optional{" "}
            <code>&quot;span&quot;: [w, h]</code> in <code>.anim.json</code> so
            single sheets can mix frame sizes without changing the grid.
          </li>
          <li>
            <strong>Multi-cell object animations:</strong> Map objects accept{" "}
            <code>frame_regions</code> and <code>frame_span</code>.
          </li>
        </ul>
        <h3 className="text-amber font-pixel text-[12px] m-0 mb-2 mt-4">Compatibility</h3>
        <ul>
          <li>Existing 1×1 animation files behave identically.</li>
          <li>Tile-layer <code>.tanim</code> clips remain 1×1 in 6.1.0.</li>
        </ul>
      </div>

      <h2 id="v6-0-1">6.0.1 — 2026-11-12</h2>
      <div className="panel-flat p-4 my-4">
        <h3 className="text-teal font-pixel text-[12px] m-0 mb-2">Added</h3>
        <ul>
          <li>
            <code>GroundInfo</code> records the tile providing winning support:{" "}
            <code>ground_tile</code> and <code>ground_tile_id</code> on{" "}
            <code>CollisionResult</code>.
          </li>
          <li>
            <code>TileCollisionData.properties</code> preserves custom tile
            properties from collision JSON files verbatim.
          </li>
          <li>
            Cookbook recipes and full-text client search in documentation.
          </li>
        </ul>
      </div>

      <h2 id="v6-0-0">6.0.0 — 2026-10-09 (BREAKING)</h2>
      <div className="panel-flat p-4 my-4">
        <h3 className="text-red font-pixel text-[12px] m-0 mb-2">Breaking Changes</h3>
        <ul>
          <li>
            <strong>Stacked cell entries:</strong> Overlapping tile layers no
            longer overwrite each other. Every layer contributes a{" "}
            <code>(id, flipbits)</code> entry (see{" "}
            <Link to="/migration/v5-v6">Migrating from 5.x to 6.x</Link>).
          </li>
          <li>
            <strong>Renderer draws tiles only:</strong> <code>extra_objects</code>{" "}
            was removed from <code>TileLayerRenderer.render()</code>. Draw game
            objects directly with <code>get_object_surfaces()</code>.
          </li>
          <li>
            <strong>Strict ICollidable protocol:</strong> <code>collision_layer</code>{" "}
            and <code>collision_mask</code> are now required integer attributes.
          </li>
          <li>
            <strong>Tile flips applied:</strong> <code>flip_h/v/d</code> now
            transform collision polygons and rendered surfaces.
          </li>
          <li>
            <strong>Explicit GID collision owner:</strong> Multi-tileset GID maps
            require <code>collision_tileset=&quot;stem&quot;</code>.
          </li>
          <li>
            <strong>Module removals:</strong> Removed legacy{" "}
            <code>runtime.object_collision</code> and{" "}
            <code>runtime.tile_collision</code> modules.
          </li>
        </ul>
      </div>

      <h2 id="v5-2-0">5.2.0 — 2026-09-04</h2>
      <div className="panel-flat p-4 my-4">
        <h3 className="text-teal font-pixel text-[12px] m-0 mb-2">Added</h3>
        <ul>
          <li>
            <code>TilemapData.get_object_animation()</code> returns normalized{" "}
            <code>AnimData</code> with shared tileset strip fallback.
          </li>
          <li>
            <code>GroundInfo</code> slope geometry reporting (<code>ground_angle</code>{" "}
            and <code>ground_normal</code>).
          </li>
          <li>Background image layer support via <code>background_layer</code>.</li>
        </ul>
      </div>

      <h2 id="v5-1-0">5.1.0 — 2026-08-25</h2>
      <div className="panel-flat p-4 my-4">
        <h3 className="text-teal font-pixel text-[12px] m-0 mb-2">Added</h3>
        <ul>
          <li>
            GID range routing table for <code>PhysicsWorld.from_map(..., use_gids=True)</code>,
            preventing decoration tiles from aliasing into solid collision.
          </li>
          <li>
            <code>NavGrid</code> supports GID resolvers for walkability queries.
          </li>
        </ul>
      </div>

      <h2 id="v5-0-0">5.0.0 — 2026-08-05 (Major Release)</h2>
      <div className="panel-flat p-4 my-4">
        <h3 className="text-teal font-pixel text-[12px] m-0 mb-2">Major Features</h3>
        <ul>
          <li>
            Introduced <code>PhysicsWorld</code> and <code>Body</code> (kinematic and
            static modes).
          </li>
          <li>
            Introduced <code>NavGrid</code>, <code>Pathfinder</code> (A*), and{" "}
            <code>PathFollower</code>.
          </li>
          <li>Tiled TMX/TSX converter utility.</li>
          <li>Initial Global ID (GID) system support.</li>
        </ul>
      </div>

      <h2 id="v4-0-0">4.0.0 — 2026-07-11</h2>
      <div className="panel-flat p-4 my-4">
        <h3 className="text-teal font-pixel text-[12px] m-0 mb-2">Major Features</h3>
        <ul>
          <li>
            <code>Camera</code> system with centered and deadzone follow modes.
          </li>
          <li>
            <code>ParticleSystem</code> with batch sprite rendering.
          </li>
          <li>Chunked tile culling in <code>TileLayerRenderer</code>.</li>
        </ul>
      </div>
    </div>
  );
}
