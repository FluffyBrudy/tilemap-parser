import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "banner", label: "Audience & Scope Notice" },
  { id: "edges", label: "Half-Open Edge Conventions & Precision" },
  { id: "scale", label: "Render Scale & Coordinate Transformation" },
  { id: "hot-path", label: "Zero-Allocation Movement Hot Path" },
  { id: "oneway", label: "One-Way Platform Precision Mechanics" },
  { id: "gid-algorithm", label: "GID Range-Routing Algorithm" },
  { id: "cache-invalidation", label: "Texture & Collision Cache Invalidation" },
  { id: "approximations", label: "Circle & Capsule Normal Approximations" },
];

export default function Internals() {
  return (
    <div className="content">
      <h1>Internals &amp; Implementation Specifications</h1>
      <p>
        Architectural edge conventions, precision rules, mathematical formulas,
        and internal cache contracts governing <code>tilemap-parser</code>.
      </p>

      <PageMeta
        kind="Explanation"
        requires="6.1.0+"
        scope="Internal engine design and mathematical edge behavior. General game developers should refer to the relevant Guide pages instead."
      />

      <aside className="my-6 border-2 border-line-2 border-l-8 border-l-amber bg-panel p-4 shadow-hard-sm">
        <div className="font-pixel mb-2 text-[9px] text-amber">
          ADVANCED IMPLEMENTATION DETAILS
        </div>
        <div className="text-text">
          You do not need to understand this page to use tilemap-parser for games.
          This page documents internal algorithms, half-open edge rules, memory
          contracts, and performance boundaries. For day-to-day gameplay, see the{" "}
          <Link to="/physics">Physics &amp; Bodies</Link> and{" "}
          <Link to="/runner">CollisionRunner</Link> guides.
        </div>
      </aside>

      <Toc items={TOC} />

      <h2 id="edges">Half-Open Edge Conventions &amp; Precision</h2>
      <ul>
        <li>
          <strong>Polygon queries are half-open on right and bottom edges:</strong>{" "}
          A sprite resting exactly on a tile&apos;s right (<code>x == tile_right</code>)
          or bottom boundary (<code>y == tile_bottom</code>) does not count as
          colliding. The left and top edges are inclusive. This mathematical
          convention guarantees two solid tiles sitting flush side-by-side produce
          zero internal false-positive collisions.
        </li>
        <li>
          <strong>Object-manager AABB checks are inclusive:</strong> Touching
          bounding boxes in <code>ObjectCollisionManager</code> evaluate as
          overlapping, ensuring <code>hit.resolve()</code> separates them with
          exact zero penetration.
        </li>
      </ul>

      <h2 id="scale">Render Scale &amp; Coordinate Transformation</h2>
      <ul>
        <li>
          <code>TilemapData.render_scale</code> is inherited by{" "}
          <code>PhysicsWorld</code> and by <code>CollisionRunner</code> on attach.
          Simulation and rendering remain in the exact same pixel space.
        </li>
        <li>
          Effective tile size is <code>tile_size × render_scale</code>. Tile cell{" "}
          <code>(col, row)</code> occupies the world bounding box{" "}
          <code>(col × eff_w, row × eff_h, eff_w, eff_h)</code>.
        </li>
        <li>
          Polygon vertices authored in tile-local space are scaled by{" "}
          <code>render_scale</code> when transformed to world space during parsing.
        </li>
      </ul>

      <h2 id="hot-path">Zero-Allocation Movement Hot Path</h2>
      <p>
        The movement hot path in <code>runtime/movement/</code> is engineered for
        zero object allocations:
      </p>
      <ul>
        <li>
          <code>_collides_at</code> iterates tile shapes and bodies inline,
          returning immediately upon the first contact without allocating
          transient lists or hit records.
        </li>
        <li>
          The runner reuses a single internal <code>CollisionResult</code> instance
          across calls, resetting fields per query. Callers must consume results in
          the same frame rather than saving references across multiple{" "}
          <code>move_*</code> calls.
        </li>
      </ul>

      <h2 id="oneway">One-Way Platform Precision Mechanics</h2>
      <ul>
        <li>
          The <code>one_way</code> flag is stored on individual polygon shapes
          in the collision JSON, never in map files.
        </li>
        <li>
          A one-way polygon blocks only when the sprite is moving downward (
          <code>vy &gt; 0</code>) and its prior position was strictly above the
          platform top edge. Fast falls use swept continuous checks to prevent
          tunneling.
        </li>
        <li>
          The horizontal motion phase completely ignores one-way polygons so they
          can never act as walls.
        </li>
        <li>
          <code>move_grounded()</code> treats one-way platforms as solid by default
          (<code>one_way=&quot;solid&quot;</code>); pass{" "}
          <code>one_way=&quot;directional&quot;</code> to permit jumping through.
        </li>
      </ul>

      <h2 id="gid-algorithm">GID Range-Routing Algorithm</h2>
      <p>
        When <code>use_gids=True</code> is passed in 6.x,{" "}
        <code>PhysicsWorld.from_map()</code> captures every grid tileset resource&apos;s{" "}
        <code>[firstgid, firstgid + tile_count)</code> window:
      </p>
      <CodeBlock
        title="gid_routing_internals.txt"
        code={`Lookup GID:
1. Binary search or linear scan to find tileset window containing GID.
2. If window owner != collision_tileset stem:
     -> Return None (decoration tilesets produce no collision).
3. If window owner == collision_tileset stem:
     -> Lookup in collision table with local_id = GID - firstgid.`}
      />

      <h2 id="cache-invalidation">Texture &amp; Collision Cache Invalidation</h2>
      <ul>
        <li>
          <code>TileLayerRenderer</code> caches pre-rendered tile surfaces. If
          tileset textures are swapped at runtime, call{" "}
          <code>clear_texture_caches()</code> to discard stale surfaces.
        </li>
        <li>
          <code>CollisionCache</code> maintains parsed collision models keyed by
          file path and render scale. Call <code>clear_collision_cache()</code>{" "}
          to reload modified collision files from disk.
        </li>
      </ul>

      <h2 id="approximations">Circle &amp; Capsule Normal Approximations</h2>
      <p>
        Circle and capsule bodies use exact analytic SAT formulas for primitive
        pair tests. For computing slide normals against complex tile polygons in{" "}
        <code>move_and_slide</code>, the runner approximates curves with 16-edge
        regular n-gons to ensure smooth sliding along sharp vertices without
        tangent discontinuities.
      </p>

      <p className="mt-8">
        <strong>Return to:</strong>
      </p>
      <ul>
        <li>
          <Link to="/mental-model">Mental Model →</Link> High-level architecture.
        </li>
        <li>
          <Link to="/api">API Reference →</Link> Public symbols.
        </li>
      </ul>
    </div>
  );
}
