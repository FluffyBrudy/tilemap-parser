import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "concepts", label: "Core Concepts: Body vs Hitbox" },
  { id: "schema", label: "Authoring Schema (.hitbox.json)" },
  { id: "loading", label: "Loading and Attaching State" },
  { id: "frame-loop", label: "The Per-Frame Sync & Query Loop" },
  { id: "origin-anchoring", label: "Feet Anchoring & Origin Alignment" },
  { id: "flipping-scale", label: "Horizontal Flipping & Render Scale" },
  { id: "hit-once", label: "Hit-Once Semantics & Combat Damage" },
  { id: "debugging", label: "Debugging & Visualizing Hitboxes" },
  { id: "mistakes", label: "Common Mistakes Checklist" },
  { id: "api-summary", label: "API Reference Summary" },
];

const SCHEMA_JSON = `{
  "character_name": "hero",
  "clips": {
    "attack": {
      "hits": [
        {
          "id": "slash_1",
          "frames": [2, 4],
          "shapes": [
            {
              "type": "rectangle",
              "width": 24.0,
              "height": 12.0,
              "offset": [20.0, 4.0]
            }
          ],
          "collision_layer": 2,
          "collision_mask": 4,
          "properties": {"damage": 12}
        }
      ]
    }
  }
}`;

const LOADING_PY = `from tilemap_parser import (
    SpriteAnimationSet,
    get_cached_character_hitboxes,
    HitboxState,
    ObjectCollisionManager,
)

# 1. Load animations and hitboxes with matching render_scale
anim = SpriteAnimationSet.load("data/animations/hero.anim.json", render_scale=2.0)
hitboxes = get_cached_character_hitboxes(
    "data/character_collision/hero.hitbox.json",
    anim_library=anim.library,   # same library instance the game renders with
    render_scale=2.0,            # MUST match anim library's render_scale
)
assert hitboxes is not None

# 2. Attach HitboxState atomically to the owner entity
state = HitboxState(hitboxes, player)
manager = ObjectCollisionManager()
manager.add_object(player, hitbox_state=state)   # atomic add + attach`;

const LOOP_PY = `# 1. Advance the animation player (takes milliseconds)
dt_ms = clock.tick(60)
animation_player.update(dt_ms)

# 2. Resolve the active attack window for this frame
# Note: HitboxState.sync is the library method; there is no hitbox_sync() function
state.sync(
    current_clip,
    animation_player.frame_index,   # POSITIONAL index (0, 1, 2...), NOT variant_id
    flip_h=facing_left,
    origin=frame_origin_local,      # owner-local offset (see feet-anchoring below)
)

# 3. Query collisions with hit_once=True to avoid multi-hit spam
for hit in manager.check_all_collisions(hit_once=True):
    if not hit.involves(player):
        continue

    # HitboxState that made contact (None for plain body collisions)
    attack = hit.hitbox_a if hit.object_a is player else hit.hitbox_b
    if attack is None:
        continue

    target = hit.other(player)
    dmg = attack.properties.get("damage", 0)
    target.take_damage(dmg)`;

const ORIGIN_PY = `from tilemap_parser import get_shape_aabb

def sync_hitboxes(self) -> None:
    state = self.hitbox_state
    if state is None:
        return

    clip = self.current_state
    frame_index = self.animation_states[clip].frame_index

    # Per-clip crop bounds used when drawing (union bounds in that clip)
    bounds = self.anim_props["shape_bounds"].get(clip)
    if bounds is None:
        state.sync(clip, frame_index, flip_h=self.flipped)
        return

    frame_w = float(bounds.width)
    frame_h = float(bounds.height)

    # Get body bounding box in world coordinates
    left, _, right, bottom = get_shape_aabb(
        self.x, self.y, self.collision_shape
    )

    # World position of the drawn crop's top-left
    # Anchored bottom-center to the feet of the collision body
    frame_left = (left + right) / 2 - frame_w / 2 - float(bounds.x)
    frame_top = bottom - frame_h - float(bounds.y)

    # HitboxState.sync expects coordinates LOCAL to the owner (self.x, self.y)
    state.sync(
        clip,
        frame_index,
        flip_h=self.flipped,
        origin=(frame_left - self.x, frame_top - self.y),
    )`;

export default function Hitboxes() {
  return (
    <div className="content">
      <h1>Frame Hitboxes: Attack &amp; Hurt Detection</h1>
      <p>
        Author frame-accurate attack windows in JSON and synchronize them to
        animation playback for event-driven combat queries.
      </p>

      <PageMeta
        kind="Guide"
        requires="6.1.0+"
        scope="Frame-accurate attack and hurt detection. For sprite-vs-sprite physical bodies, see Object Collision. For animation playback clocks, see Sprite Animation."
      />

      <Toc items={TOC} />

      <h2 id="concepts">Core Concepts: Body vs Hitbox</h2>
      <p>
        In tilemap-parser, combat detection is fundamentally distinct from physical
        solidity:
      </p>
      <ul>
        <li>
          <strong>Body collision shape (<code>.collision.json</code>):</strong>{" "}
          Defines where the character <em>is</em>. Used for physical blocking
          and pushing against walls and other bodies.
        </li>
        <li>
          <strong>Hitbox window (<code>.hitbox.json</code>):</strong> Defines
          where an attack <em>is active</em> during specific frames of an
          animation clip.
        </li>
        <li>
          <strong>Hitbox state (<code>HitboxState</code>):</strong> The
          per-owner runtime instance that maps <code>(clip, frame)</code> to the
          active detection shapes.
        </li>
        <li>
          <strong>Syncing (<code>HitboxState.sync</code>):</strong> The
          game-side call invoked each frame. <em>Note:</em> The library method is{" "}
          <code>state.sync()</code>; there is no standalone{" "}
          <code>hitbox_sync()</code> function.
        </li>
        <li>
          <strong>Event-Only Hits:</strong> Hitbox hits are purely informational.
          Never call <code>CollisionHit.resolve()</code> on them; calling{" "}
          <code>resolve()</code> on a hitbox hit raises an exception.
        </li>
      </ul>

      <Callout kind="info" title="FRAME INDICES ARE POSITIONAL">
        Frames inside <code>.hitbox.json</code> are <strong>positional indices</strong>{" "}
        (0, 1, 2... up to <code>clip.frame_count() - 1</code>), identical to{" "}
        <code>AnimationPlayer.frame_index</code>. They are <strong>not</strong>{" "}
        tileset sheet <code>variant_id</code>s.
      </Callout>

      <h2 id="schema">Authoring Schema (.hitbox.json)</h2>
      <p>
        Hitbox files are authored in the editor&apos;s Detection mode and saved
        alongside animation files:
      </p>
      <CodeBlock title="hero.hitbox.json" language="json" code={SCHEMA_JSON} />

      <p>Schema validation contracts enforced at parse time:</p>
      <ul>
        <li><code>character_name</code> is required (string).</li>
        <li>
          <code>clips</code> is keyed by the <strong>animation clip name</strong>{" "}
          (e.g. <code>&quot;attack&quot;</code>, <code>&quot;heavy_slash&quot;</code>).
        </li>
        <li>
          Each entry in <code>hits</code> has an <code>id</code> (unique within
          the clip), inclusive <code>frames: [start, end]</code>, at least one
          shape, <code>collision_layer</code>, and <code>collision_mask</code>.
        </li>
        <li>
          Shapes use standard collision primitives: <code>rectangle</code>,{" "}
          <code>circle</code>, <code>capsule</code>, or <code>polygon</code>.
          Polygons must be convex. Multiple shapes per window are merged into one
          damage event.
        </li>
        <li>
          When <code>anim_library</code> is provided at load time, clip names and
          frame ranges are validated: <code>frame_end &lt; clip.frame_count()</code>.
        </li>
        <li>
          If two windows overlap on the same frame, the{" "}
          <strong>first window in the file</strong> wins. One character has at
          most one active hitbox window per frame.
        </li>
      </ul>

      <h2 id="loading">Loading and Attaching State</h2>
      <p>
        Parse the hitbox file with <code>get_cached_character_hitboxes()</code> and
        bind it to the game object with <code>HitboxState</code>:
      </p>
      <CodeBlock title="setup.py" code={LOADING_PY} />

      <Callout kind="danger" title="RENDER SCALE MUST MATCH EXACTLY">
        Pass the <strong>same animation library instance</strong> and the{" "}
        <strong>same <code>render_scale</code></strong> that you used for
        animations and body collision. A scale mismatch will raise{" "}
        <code>CollisionParseError</code> at load time. Never attempt to manually
        scale shapes at runtime.
      </Callout>

      <p>Attachment rules:</p>
      <ul>
        <li>
          Prefer <code>manager.add_object(player, hitbox_state=state)</code> to
          register the entity and attach combat shapes in one atomic step.
        </li>
        <li>
          <code>manager.attach_hitboxes(owner, state)</code> is available for
          late binding, but raises if <code>owner</code> is not already managed.
        </li>
        <li>
          <strong>Never</strong> register <code>HitboxState</code> as an
          independent collision object in <code>add_object()</code>. It must
          ride alongside its owner.
        </li>
        <li>
          Removing the owner from the manager automatically unregisters all
          attached hitbox states.
        </li>
      </ul>

      <h2 id="frame-loop">The Per-Frame Sync &amp; Query Loop</h2>
      <p>
        In your game loop, follow this strict three-step ordering each frame:
      </p>
      <CodeBlock title="combat_loop.py" code={LOOP_PY} />

      <p>Lifecycle details for <code>state.sync()</code>:</p>
      <ul>
        <li>
          Calling <code>state.sync(None, 0)</code> deactivates the hitbox state
          (clears active shapes, layer, mask, and <code>window_id</code>).
        </li>
        <li>
          Frames without a matching hit window automatically clear the state: an
          attached idle state produces zero collision pairs in the manager.
        </li>
        <li>
          <code>sync()</code> caches results internally by{" "}
          <code>(clip, frame, flip_h, origin)</code>. Owner coordinate changes
          do not invalidate the cache; call <code>sync()</code> once per frame.
        </li>
        <li>
          Pass <code>force=True</code> only if you have mutated shapes or
          overridden internal offsets.
        </li>
      </ul>

      <h2 id="origin-anchoring">Feet Anchoring &amp; Origin Alignment</h2>
      <p>
        By default, hitbox shapes are anchored to the owner&apos;s world position{" "}
        <code>(x, y)</code>. If your game draws the animation frame cropped to visible
        pixels (e.g. via <code>get_content_bounds()</code>) and anchored at the
        feet, the hitbox shapes will drift unless you pass the frame&apos;s{" "}
        <strong>owner-local top-left</strong> as <code>origin</code>.
      </p>
      <CodeBlock title="feet_anchor.py" code={ORIGIN_PY} />

      <Callout kind="tip" title="UNDERSTANDING THE MATH">
        <ul>
          <li>
            <code>get_content_bounds(clip)</code> returns the union of visible
            pixels across the clip in uncropped frame coordinates.
          </li>
          <li>
            <code>bounds.x</code> and <code>bounds.y</code> represent the crop
            inset inside the full frame. Subtract them because the drawn
            crop&apos;s top-left is offset from the full frame origin.
          </li>
          <li>
            Anchor the crop&apos;s bottom-center to the bottom of the body AABB
            (<code>bottom - frame_h</code>).
          </li>
          <li>
            <code>origin</code> is applied <strong>after</strong> horizontal
            mirroring, so it must represent coordinates local to the owner.
          </li>
          <li>
            Passing <code>origin=(0, 0)</code> is identical to omitting{" "}
            <code>origin</code>.
          </li>
        </ul>
      </Callout>

      <h2 id="flipping-scale">Horizontal Flipping &amp; Render Scale</h2>
      <p>
        When <code>state.sync(..., flip_h=True)</code> is called, shapes mirror
        horizontally around the frame&apos;s full width:
      </p>
      <ul>
        <li>
          Author hitbox shapes against the <strong>unscaled</strong> animation
          frames in pixels.
        </li>
        <li>
          During parsing with <code>render_scale</code>, shapes are scaled to
          match world units automatically.
        </li>
        <li>
          Mirroring utilizes the selected frame&apos;s full atlas region. For
          spanned multi-cell frames (e.g. <code>&quot;span&quot;: [4, 4]</code>),
          the full spanned dimensions are used for mirroring, not a single 1×1
          cell.
        </li>
        <li>
          When <code>anim_library</code> was passed to the parser,{" "}
          <code>frame_size</code> is already known. <code>sprite_size</code> is
          optional on <code>HitboxState</code>; if supplied, it must match the
          frame size or a <code>ValueError</code> is raised.
        </li>
      </ul>

      <h2 id="hit-once">Hit-Once Semantics &amp; Combat Damage</h2>
      <p>
        Without filtering, a 3-frame attack window would trigger damage on every
        frame of contact (3 hits on the same enemy). Pass{" "}
        <code>hit_once=True</code> to <code>check_all_collisions()</code> to
        deduplicate contacts per activation:
      </p>
      <table>
        <thead>
          <tr>
            <th>Rule</th>
            <th>Behavior</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Deduplication key</td>
            <td>
              <code>(attacker_owner, window_id, target)</code>
            </td>
          </tr>
          <tr>
            <td>When seen-set resets</td>
            <td>
              When the active window changes, clip changes, or state transitions
              from inactive to active
            </td>
          </tr>
          <tr>
            <td>Continuous contact</td>
            <td>
              Stays consumed during the same window; targets take damage exactly
              once per swing
            </td>
          </tr>
          <tr>
            <td>Body-vs-body pairs</td>
            <td>
              Plain body collisions are <strong>not</strong> deduplicated by{" "}
              <code>hit_once</code>
            </td>
          </tr>
        </tbody>
      </table>

      <h2 id="debugging">Debugging &amp; Visualizing Hitboxes</h2>
      <p>
        Inspect runtime state and render debug geometry with these built-in
        helpers:
      </p>
      <CodeBlock
        title="debug_draw.py"
        code={`import pygame

# 1. Inspect window definitions for a frame
windows = hitboxes.windows_at("attack", frame_index)
hull_box = hitboxes.hull_aabb("attack")  # Conservative AABB bounding box

# 2. Render active hitbox shapes transformed to world coordinates
if state.active:
    for shape in state.collision_shapes:
        # shape is world-scaled; draw relative to owner position
        left, top, right, bottom = shape.bounds()
        draw_rect = pygame.Rect(
            state.owner.x + left,
            state.owner.y + top,
            right - left,
            bottom - top,
        )
        pygame.draw.rect(screen, (255, 64, 64), draw_rect, width=1)`}
      />

      <h2 id="mistakes">Common Mistakes Checklist</h2>
      <Callout kind="warn" title="AUDIT YOUR INTEGRATION AGAINST THIS LIST">
        <ol className="my-2 space-y-2">
          <li>
            <strong>Using <code>variant_id</code> instead of <code>frame_index</code>:</strong>{" "}
            Pass <code>animation_player.frame_index</code> (positional 0, 1, 2...),
            not the spritesheet variant index.
          </li>
          <li>
            <strong>Syncing only during attacks:</strong> If you stop calling{" "}
            <code>sync()</code> when an attack ends, the last window remains
            active in the manager. Call <code>state.sync(None, 0)</code> when
            idle.
          </li>
          <li>
            <strong>Using seconds instead of milliseconds:</strong> Passing{" "}
            <code>dt</code> in seconds to <code>animation_player.update()</code>{" "}
            makes the frame index drift, desynchronizing hits.
          </li>
          <li>
            <strong>Calling <code>hit.resolve()</code> on hitbox hits:</strong>{" "}
            Hitbox hits are event-only; <code>resolve()</code> raises a{" "}
            <code>ValueError</code>.
          </li>
          <li>
            <strong>Registering HitboxState in <code>add_object</code>:</strong>{" "}
            Attach it via <code>add_object(player, hitbox_state=state)</code>,
            never as a standalone object.
          </li>
          <li>
            <strong>Omitting <code>hit_once=True</code>:</strong> Results in
            enemies taking damage on every frame the attack window touches them.
          </li>
          <li>
            <strong>Mismatched <code>render_scale</code>:</strong> Passing an
            animation library with scale 2.0 and parsing hitboxes with scale 1.0
            is rejected at load time.
          </li>
          <li>
            <strong>Omitting <code>origin</code> on content crops:</strong> If you
            draw frames anchored at the feet, hitboxes drawn at <code>(x, y)</code>{" "}
            will misalign unless you pass local <code>origin</code>.
          </li>
          <li>
            <strong>Using concave polygons:</strong> Break concave hitboxes into
            multiple convex polygons inside the same hit window.
          </li>
        </ol>
      </Callout>

      <h2 id="api-summary">API Reference Summary</h2>
      <table>
        <thead>
          <tr>
            <th>Symbol</th>
            <th>Type</th>
            <th>Description</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>get_cached_character_hitboxes(path, anim_library, render_scale)</code></td>
            <td>Function</td>
            <td>Cached parser returning <code>CharacterHitboxes</code></td>
          </tr>
          <tr>
            <td><code>HitboxState(hitboxes, owner, *, sprite_size=None)</code></td>
            <td>Class</td>
            <td>Runtime resolver tracking the active window for an owner</td>
          </tr>
          <tr>
            <td><code>state.sync(clip, frame, *, flip_h=False, origin=None, force=False)</code></td>
            <td>Method</td>
            <td>Resolves and mirrors active shapes for the current animation frame</td>
          </tr>
          <tr>
            <td><code>manager.add_object(obj, *, hitbox_state=None)</code></td>
            <td>Method</td>
            <td>Registers owner and optionally attaches a hitbox state atomically</td>
          </tr>
          <tr>
            <td><code>manager.check_all_collisions(*, hit_once=False)</code></td>
            <td>Method</td>
            <td>Returns list of <code>CollisionHit</code>; filters repeat hits when True</td>
          </tr>
          <tr>
            <td><code>hit.via_hitbox</code></td>
            <td>Property</td>
            <td>True when at least one side of the contact is a hitbox window</td>
          </tr>
          <tr>
            <td><code>hit.hitbox_a / hit.hitbox_b</code></td>
            <td>Property</td>
            <td>The <code>HitboxState</code> on that side, or None for plain bodies</td>
          </tr>
        </tbody>
      </table>

      <p className="mt-8">
        <strong>Next Steps:</strong>
      </p>
      <ul>
        <li>
          <Link to="/object-collision">Object Collision →</Link> Learn about
          spatial grid tuning and physical body-to-body contact.
        </li>
        <li>
          <Link to="/animations">Sprite Animation →</Link> Set up animation
          clips, frame spans, and state transitions.
        </li>
      </ul>
    </div>
  );
}
