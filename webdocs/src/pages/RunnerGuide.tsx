import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";
import FlowDiagram, {
  type FlowEdge,
  type FlowNode,
} from "../components/FlowDiagram";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const SETUP_NODES: FlowNode[] = [
  {
    id: "runner",
    x: 260,
    y: 0,
    w: 256,
    h: 80,
    title: "CollisionRunner",
    lines: ["from_game_type / from_world", "presets + tunables"],
    accent: "blue",
  },
  {
    id: "slide",
    x: 0,
    y: 208,
    w: 256,
    h: 80,
    title: "move_and_slide",
    lines: ["topdown · slide", "delta_x + delta_y"],
    accent: "teal",
  },
  {
    id: "platformer",
    x: 260,
    y: 208,
    w: 256,
    h: 80,
    title: "move_platformer",
    lines: ["platformer", "input_x + jump_pressed"],
    accent: "amber",
  },
  {
    id: "grounded",
    x: 520,
    y: 208,
    w: 256,
    h: 80,
    title: "move_grounded",
    lines: ["explicit velocity", "knockback, crates"],
    accent: "purple",
  },
];

const SETUP_EDGES: FlowEdge[] = [
  { from: "runner", to: "slide", fromOffset: 0.15 },
  { from: "runner", to: "platformer", fromOffset: 0.5 },
  { from: "runner", to: "grounded", fromOffset: 0.85 },
];

const TOC: TocItem[] = [
  { id: "presets", label: "Game Type Presets" },
  { id: "tunables", label: "Configuration Tunables" },
  { id: "attach", label: "World Attachment & Detachment" },
  { id: "gid-routing", label: "GID Routing (Multi-Tileset Maps)" },
  { id: "result", label: "CollisionResult Flags" },
  { id: "ground-tile", label: "Ground Tile Identity & Slope Info" },
];

export default function RunnerGuide() {
  return (
    <div className="content">
      <h1>CollisionRunner Guide</h1>
      <p>
        The runner is the single public surface for 2D movement, composing
        platformer physics, top-down sliding, and slope handling behind one
        configurable object.
      </p>

      <PageMeta
        kind="Guide"
        requires="6.1.0+"
        scope="CollisionRunner movement modes, tunables, and world binding. For entity contact, see Object Collision."
      />

      <div className="my-6">
        <FlowDiagram
          nodes={SETUP_NODES}
          edges={SETUP_EDGES}
        />
      </div>

      <Toc items={TOC} />

      <h2 id="presets">Game Type Presets</h2>
      <p>
        <code>
          CollisionRunner.from_game_type(name, tile_size=(32, 32), strict=False,
          render_scale=1.0)
        </code>{" "}
        provides ready-made movement configurations:
      </p>
      <table>
        <thead>
          <tr>
            <th>Preset</th>
            <th>Mode</th>
            <th>Gravity</th>
            <th>Jump</th>
            <th>Sprite Attributes Required</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>platformer</code></td>
            <td><code>PLATFORMER</code></td>
            <td>800 px/s²</td>
            <td>-400 px/s</td>
            <td><code>x, y, collision_shape, vx, vy, on_ground</code></td>
          </tr>
          <tr>
            <td><code>topdown</code></td>
            <td><code>SLIDE</code></td>
            <td>0</td>
            <td>0</td>
            <td><code>x, y, collision_shape</code></td>
          </tr>
          <tr>
            <td><code>rpg</code></td>
            <td><code>RPG</code></td>
            <td>0</td>
            <td>0</td>
            <td><code>x, y, collision_shape</code></td>
          </tr>
        </tbody>
      </table>

      <h2 id="tunables">Configuration Tunables</h2>
      <table>
        <thead>
          <tr>
            <th>Attribute</th>
            <th>Default</th>
            <th>Effect</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>gravity</code></td>
            <td><code>800.0</code></td>
            <td>Downwards acceleration in px/s²</td>
          </tr>
          <tr>
            <td><code>max_fall_speed</code></td>
            <td><code>600.0</code></td>
            <td>Terminal velocity cap on falling speed</td>
          </tr>
          <tr>
            <td><code>jump_strength</code></td>
            <td><code>-400.0</code></td>
            <td>Instant vertical impulse on jump (negative is up)</td>
          </tr>
          <tr>
            <td><code>horizontal_speed</code></td>
            <td><code>200.0</code></td>
            <td>Base walking speed applied to <code>input_x</code></td>
          </tr>
          <tr>
            <td><code>step_height</code></td>
            <td><code>4.0</code></td>
            <td>Maximum obstacle height a grounded sprite steps up over</td>
          </tr>
          <tr>
            <td><code>ground_snap_tolerance</code></td>
            <td><code>2.0</code></td>
            <td>Downwards distance to snap sprites to ground surfaces</td>
          </tr>
          <tr>
            <td><code>max_walk_angle</code></td>
            <td><code>60.0</code></td>
            <td>Degrees from horizontal; steeper slopes act as walls</td>
          </tr>
        </tbody>
      </table>

      <h2 id="attach">World Attachment &amp; Detachment</h2>
      <p>
        When attached to a <code>PhysicsWorld</code>, the runner automatically
        resolves against all solid tiles and simulated bodies:
      </p>
      <CodeBlock
        title="world_runner.py"
        code={`# Preset + world attachment in one call:
runner = CollisionRunner.from_world(world, game_type="platformer")

# When attached, pass None, None for tileset and tile_map:
result = runner.move_platformer(player, None, None, dt, input_x=axis)`}
      />

      <h2 id="gid-routing">GID Routing (Multi-Tileset Maps)</h2>
      <p>
        In 6.1.0, <code>PhysicsWorld.from_map(..., use_gids=True)</code> maps
        global IDs through tileset windows. On maps referencing multiple
        tilesets, declare the collision owner explicitly:
      </p>
      <CodeBlock
        title="gid_routing.py"
        code={`# Safe multi-tileset routing
world = PhysicsWorld.from_map(
    map_data,
    collision,
    use_gids=True,
    collision_tileset="terrain",  # Map tileset resource stem
)`}
      />
      <Callout kind="info" title="FORWARD COMPATIBILITY">
        Passing <code>use_gids=True</code> and <code>collision_tileset=</code> is
        the recommended forward path for 6.1 and will become mandatory in 7.0.
      </Callout>

      <h2 id="result">CollisionResult Flags</h2>
      <p>
        Each movement call resets and returns a single reusable{" "}
        <code>CollisionResult</code>:
      </p>
      <ul>
        <li><code>result.collided</code>: True if any solid contact occurred.</li>
        <li><code>result.hit_wall_x / hit_wall_y</code>: Contact with a vertical or horizontal surface.</li>
        <li><code>result.on_ground</code>: True when standing on a walkable tile or body.</li>
        <li><code>result.slide_vector</code>: Remaining motion tangent during slide movements.</li>
      </ul>

      <h2 id="ground-tile">Ground Tile Identity &amp; Slope Info</h2>
      <p>
        When standing on a tile, <code>CollisionResult</code> reports:
      </p>
      <ul>
        <li><code>ground_tile</code>: Coordinate tuple <code>(col, row)</code> of the supporting cell.</li>
        <li><code>ground_tile_id</code>: Tile GID stored at that cell.</li>
        <li><code>ground_angle</code>: Slope incline in radians (0.0 is flat).</li>
        <li><code>ground_normal</code>: Normal vector of the supporting slope edge.</li>
      </ul>

      <p className="mt-8">
        <strong>Next Steps:</strong>
      </p>
      <ul>
        <li>
          <Link to="/physics">Physics World &amp; Bodies →</Link> Bodies, kinematic
          crates, and layers.
        </li>
        <li>
          <Link to="/hitboxes">Frame Hitboxes →</Link> Combat attack detection.
        </li>
      </ul>
    </div>
  );
}
