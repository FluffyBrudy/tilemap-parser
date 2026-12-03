import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "separation", label: "Architectural Separation: World vs Manager" },
  { id: "api", label: "ObjectCollisionManager API" },
  { id: "game-loop", label: "Game Loop Integration & Resolution" },
  { id: "filtering", label: "Symmetric Layer & Mask Filtering" },
  { id: "tuning", label: "Spatial Grid Cell Tuning (cell_size)" },
  { id: "combat-hitboxes", label: "Combat Hitboxes Pointer" },
];

const LOOP = `from tilemap_parser import ObjectCollisionManager

# Uniform spatial grid (rebuilt per query pass)
manager = ObjectCollisionManager(cell_size=128.0)
manager.add_object(player)
manager.add_object(goblin)
manager.add_object(crate)

# 1. All-vs-all spatial check: each pair evaluated once
for hit in manager.check_all_collisions():
    # Push both physical bodies apart along the contact normal
    hit.resolve()

    # Or calculate slide velocity for character movement:
    # vx, vy = hit.slide_velocity(player.vx, player.vy)

# 2. One-vs-all query (check enemy against all other entities)
for hit in manager.check_object(goblin):
    if hit.involves(player):
        print("Goblin touched the player body!")`;

export default function ObjectCollision() {
  return (
    <div className="content">
      <h1>Object Collision: Sprite-to-Sprite Contact Detection</h1>
      <p>
        Resolve contact, physical separation, and overlap detection between
        moving game entities using <code>ObjectCollisionManager</code>.
      </p>

      <PageMeta
        kind="Guide"
        requires="6.1.0+"
        scope="Physical sprite-vs-sprite collision broadphase and resolution. For attack/damage windows tied to animation frames, see Frame Hitboxes."
      />

      <Toc items={TOC} />

      <h2 id="separation">Architectural Separation: World vs Manager</h2>
      <p>
        In tilemap-parser, tile collision and sprite collision operate on
        independent lanes:
      </p>
      <ul>
        <li>
          <strong>The World&apos;s Job:</strong> <code>PhysicsWorld</code> keeps
          sprites from walking through static tile walls, one-way platforms, and
          static boundaries.
        </li>
        <li>
          <strong>The Manager&apos;s Job:</strong> <code>ObjectCollisionManager</code>{" "}
          detects contact between moving entities (player vs enemy, player vs
          crate, projectile vs goblin).
        </li>
        <li>
          <strong>Query Frequency:</strong> World collision runs during each{" "}
          <code>runner.move_*</code> step. Manager collision runs once per frame
          in <code>check_all_collisions()</code>.
        </li>
      </ul>

      <h2 id="api">ObjectCollisionManager API</h2>
      <table>
        <thead>
          <tr>
            <th>Method</th>
            <th>Description</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>add_object(obj, *, hitbox_state=None)</code></td>
            <td>
              Registers an entity; duplicates warn and are skipped. Pass{" "}
              <code>hitbox_state=state</code> to attach combat hitboxes atomically.
            </td>
          </tr>
          <tr>
            <td><code>remove_object(obj)</code></td>
            <td>
              Unregisters entity; attached hitbox states are automatically removed.
            </td>
          </tr>
          <tr>
            <td><code>check_all_collisions(*, hit_once=False)</code></td>
            <td>
              All-vs-all detection via the spatial grid. Each pair is evaluated
              once.
            </td>
          </tr>
          <tr>
            <td><code>check_object(obj, *, hit_once=False)</code></td>
            <td>
              One-vs-all linear scan against all managed objects.
            </td>
          </tr>
          <tr>
            <td><code>check_object_first(obj, *, hit_once=False)</code></td>
            <td>
              Returns only the first contact in insertion order.
            </td>
          </tr>
          <tr>
            <td><code>clear()</code></td>
            <td>Removes all objects and attached hitbox states.</td>
          </tr>
        </tbody>
      </table>

      <h2 id="game-loop">Game Loop Integration &amp; Resolution</h2>
      <CodeBlock title="object_collision_loop.py" code={LOOP} />

      <p>Contact results arrive as <code>CollisionHit</code> instances:</p>
      <ul>
        <li>
          <code>hit.normal</code>: Unit vector indicating separation direction
          (pointing from <code>object_a</code> to <code>object_b</code>).
        </li>
        <li>
          <code>hit.depth</code>: Penetration distance in world pixels.
        </li>
        <li>
          <code>hit.resolve()</code>: Physically separates both bodies along the
          normal by half depth each.
        </li>
        <li>
          <code>hit.slide_velocity(vx, vy)</code>: Strips the inward velocity
          component, allowing smooth sliding along curved or angled obstacles.
        </li>
        <li>
          <code>hit.involves(obj)</code> and <code>hit.other(obj)</code>:
          Convenient entity identification helpers.
        </li>
      </ul>

      <h2 id="filtering">Symmetric Layer &amp; Mask Filtering</h2>
      <p>
        The manager filters potential collision pairs using bitwise layer and
        mask matching:
      </p>
      <Callout kind="warn" title="SYMMETRIC LAYER FILTERING RULE">
        Both entities must mutually agree to collide:
        <br />
        <code>(a.collision_mask &amp; b.collision_layer) != 0 and (b.collision_mask &amp; a.collision_layer) != 0</code>.
        <br />
        If either entity masks out the other, no collision will be tested or
        reported.
      </Callout>

      <h2 id="tuning">Spatial Grid Cell Tuning (cell_size)</h2>
      <p>
        <code>ObjectCollisionManager(cell_size=128.0)</code> organizes objects
        into a uniform grid to accelerate narrowphase SAT checks:
      </p>
      <ul>
        <li>
          <strong>Too Small (e.g. 16px):</strong> High grid re-indexing
          overhead and many empty cells.
        </li>
        <li>
          <strong>Too Large (e.g. 1024px):</strong> All objects fall into one
          bucket, degrading to an <code>O(N²)</code> broadphase.
        </li>
        <li>
          <strong>Recommended:</strong> <code>128.0</code> is ideal for typical
          16px and 32px pixel art games.
        </li>
      </ul>

      <h2 id="combat-hitboxes">Combat Hitboxes Pointer</h2>
      <aside className="my-6 border-2 border-line-2 border-l-8 border-l-teal bg-panel p-4 shadow-hard-sm">
        <div className="font-pixel mb-2 text-[9px] text-teal">
          LOOKING FOR ATTACK &amp; HURT DETECTION?
        </div>
        <div className="text-text">
          Body collision defines physical obstacles. Frame-accurate attack windows,
          damage triggers, and combat hurtboxes are managed through the dedicated{" "}
          <Link to="/hitboxes" className="font-bold underline text-teal">
            Frame Hitboxes Guide →
          </Link>
          .
        </div>
      </aside>

      <p className="mt-8">
        <strong>Next Steps:</strong>
      </p>
      <ul>
        <li>
          <Link to="/hitboxes">Frame Hitboxes →</Link> Author attack windows and
          sync combat events.
        </li>
        <li>
          <Link to="/physics">Physics &amp; Bodies →</Link> World simulation,
          kinematic crates, and tiles.
        </li>
      </ul>
    </div>
  );
}
