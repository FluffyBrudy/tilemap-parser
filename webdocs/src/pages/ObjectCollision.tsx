import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";

const LOOP = `manager = ObjectCollisionManager(cell_size=128.0)   # uniform spatial grid
manager.add_object(player)
manager.add_object(enemy1)
manager.add_object(enemy2)

# per frame: all-vs-all
for hit in manager.check_all_collisions():
    hit.resolve()          # separate both objects along the normal
    # or: vx, vy = hit.slide_velocity(player.vx, player.vy)  # strip approach

# or one-vs-all (enemy against everything, linear scan)
for hit in manager.check_object(enemy1):
    if hit.involves(player):
        print("enemy touched the player")
        other = hit.other(enemy1)      # -> player`;

const HITBOX = `# data/character_collision/bullet.hitbox.json
{
  "character_name": "bullet",
  "clips": {
    "shoot": {
      "hits": [
        {"id": "slash_1", "frames": [0, 0],
         "shapes": [{"type": "polygon", "vertices": [[2, 4], [14, 0], [14, 8]]}],
         "collision_layer": 1, "collision_mask": 4}
      ]
    }
  }
}`;

const HITBOX_RUNTIME = `# game-side: parse once (cache it), attach a state per spawned attacker
from tilemap_parser import (
    get_cached_character_hitboxes, HitboxState, ObjectCollisionManager,
)

hitboxes = get_cached_character_hitboxes(
    "data/character_collision/bullet.hitbox.json",
    anim_library=anim.library,   # the SAME library instance you render with
    render_scale=render_scale,
)
state = HitboxState(hitboxes, bullet)
manager.add_object(bullet, hitbox_state=state)  # add + attach atomically

# each frame, from the animation player's positional frame index:
state.sync("shoot", frame_index, flip_h=facing_left)

# hits are event-only: never call resolve() on a hitbox hit
for hit in manager.check_all_collisions(hit_once=True):
    if not hit.involves(bullet):
        continue
    window = hit.hitbox_a if hit.object_a is bullet else hit.hitbox_b
    if window is not None:
        other = hit.other(bullet)
        other.take_damage(window.properties.get("damage", 0))`;

export default function ObjectCollision() {
  return (
    <div className="content">
      <h1>Object Collision: Sprite-to-Sprite Contact Detection</h1>
      <p>
        The physics world resolves sprites against tiles and bodies. It does{" "}
        <strong>not</strong> resolve sprite against sprite; that is a separate
        lane, by design. The contact of two characters is{" "}
        <code>ObjectCollisionManager</code>'s responsibility.
      </p>

      <h2 id="why">Architectural Separation</h2>
      <ul>
        <li>
          The world's job is keeping sprites out of solids.
        </li>
        <li>
          The manager's job is detecting contact between moving objects
          (which touched which, and by how much).
        </li>
        <li>
          Different queries, different cadence: the world runs every{" "}
          <code>move_*</code>; the manager runs one{" "}
          <code>check_all_collisions()</code> pass per frame.
        </li>
      </ul>
      <p>
        The manager is a uniform spatial grid (<code>cell_size=128.0</code> by
        default, rebuilt per query): objects only narrowphase against objects
        in their own or adjacent cells. Mixed shapes all work: rect, circle,
        capsule, polygon, and multi-shape objects (via a{" "}
        <code>collision_shapes</code> attribute).
      </p>

      <h2 id="api">ObjectCollisionManager API</h2>
      <table>
        <thead>
          <tr>
            <th>Method</th>
            <th>Does</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>
              <code>add_object(obj, *, hitbox_state=None)</code>
            </td>
            <td>
              register; duplicates warn and are skipped.{" "}
              <code>hitbox_state</code> attaches a hitbox state in the same
              call
            </td>
          </tr>
          <tr>
            <td>
              <code>remove_object(obj)</code>
            </td>
            <td>
              unregister; missing objects warn. Attached hitbox states are
              removed with their owner
            </td>
          </tr>
          <tr>
            <td>
              <code>attach_hitboxes(obj, state)</code>
            </td>
            <td>
              attach a hitbox state to an already managed object; raises if
              the owner is absent. The state rides beside the body, never as
              a second object
            </td>
          </tr>
          <tr>
            <td>
              <code>detach_hitboxes(obj, state=None)</code>
            </td>
            <td>drop one state, or every state attached to the object</td>
          </tr>
          <tr>
            <td>
              <code>attached_states(obj)</code>
            </td>
            <td>the states currently attached to the object</td>
          </tr>
          <tr>
            <td>
              <code>clear()</code>
            </td>
            <td>remove everything, attached states included</td>
          </tr>
          <tr>
            <td>
              <code>check_all_collisions(*, hit_once=False)</code>
            </td>
            <td>
              all-vs-all via the grid; each pair reported once.{" "}
              <code>hit_once</code> reports an attached state's target at
              most once per active window
            </td>
          </tr>
          <tr>
            <td>
              <code>check_object(obj, *, hit_once=False)</code>
            </td>
            <td>
              one object vs all others (linear scan; need not be managed);
              same <code>hit_once</code> rule
            </td>
          </tr>
          <tr>
            <td>
              <code>check_object_first(obj, *, hit_once=False)</code>
            </td>
            <td>first hit only, in insertion order</td>
          </tr>
        </tbody>
      </table>
      <p>
        Each hit is a{" "}
        <code>CollisionHit(object_a, object_b, normal, depth)</code>.
        <code>object_a</code> / <code>object_b</code> always name the game
        objects; an attached hitbox adds the state that produced that side:
      </p>
      <table>
        <thead>
          <tr>
            <th>Member</th>
            <th>Does</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>
              <code>normal</code>
            </td>
            <td>direction to separate (from A to B)</td>
          </tr>
          <tr>
            <td>
              <code>depth</code>
            </td>
            <td>penetration depth</td>
          </tr>
          <tr>
            <td>
              <code>resolve()</code>
            </td>
            <td>
              separates both objects by half the depth along the normal;
              raises for hitbox hits, which are event-only
            </td>
          </tr>
          <tr>
            <td>
              <code>slide_velocity(vx, vy)</code>
            </td>
            <td>
              projects a velocity onto the surface; approach component stripped
            </td>
          </tr>
          <tr>
            <td>
              <code>involves(obj)</code> / <code>other(obj)</code>
            </td>
            <td>who's in this hit</td>
          </tr>
          <tr>
            <td>
              <code>via_hitbox</code>
            </td>
            <td>true when a hitbox state produced at least one side</td>
          </tr>
          <tr>
            <td>
              <code>hitbox_a</code> / <code>hitbox_b</code>
            </td>
            <td>
              the attached state on that side, or <code>None</code> for a
              plain body; read <code>window_id</code> and{" "}
              <code>properties</code> from it
            </td>
          </tr>
        </tbody>
      </table>

      <h2 id="setup">Game Loop Integration</h2>
      <CodeBlock title="the sprite-vs-sprite lane" code={LOOP} />
      <Callout
        kind="warn"
        title="Symmetric Layer Filtering Rule"
      >
        <code>should_collide</code> requires both sides to agree:{" "}
        <code>(a_mask &amp; b_layer) != 0 and (b_mask &amp; a_layer) != 0</code>
        . Filter on both objects or not at all.
      </Callout>

      <h2 id="tuning">Spatial Grid Cell Tuning</h2>
      <p>
        <code>cell_size</code> is a cost trade-off. Too small: many empty cells,
        grid rebuild overhead. Too big: every object ends up in the same cell
        and the broadphase stops filtering. For 32px tiles, 128 is a
        reasonable default; the{" "}
        <a href="/examples">comparison example</a>{" "}
        <code>spatial-cell-size-tuning.py</code> benchmarks this empirically.{" "}
        <code>cell_size</code> must be finite and positive; anything else
        raises <code>ValueError</code>.
      </p>

      <h2 id="hitboxes">Detection Hitboxes (Frame Data)</h2>
      <p>
        Sprite-to-sprite contact answers who is touching whom. Attack
        detection answers a different question: whether the attack is active
        on the current frame. This is kept in a separate file,{" "}
        <code>&lt;name&gt;.hitbox.json</code> (authored in the editor's
        Detection mode): per animation clip, a list of <strong>active
        windows</strong>, each with an id, an inclusive frame range, one or
        more convex shapes, and layer/mask values. Outside its window a
        hitbox does not exist; inside it, the manager tests it like any
        other shape and reports contact. Hitbox hits are{" "}
        <strong>event-only</strong>: <code>resolve()</code> refuses them,
        because the hit shape describes the attack, not the attacker's body.
      </p>
      <CodeBlock title="bullet.hitbox.json" code={HITBOX} />
      <p>
        Frames are <strong>positional</strong> - an index into the clip's
        frame list, not a sprite-sheet variant id - and the range is
        inclusive at both ends. <code>HitboxState</code> resolves the active
        window for <code>(clip, frame)</code> and mirrors the shapes when the
        character faces the other way; add the owner with{" "}
        <code>add_object(owner, hitbox_state=state)</code>. The manager then
        tests the owner's body and each attached state as separate collision
        candidates, while hits keep naming the owners: the state that
        produced a side arrives in <code>hit.hitbox_a</code> /{" "}
        <code>hit.hitbox_b</code>. An owner is never paired with its own
        state, so an attack cannot hit the attacker, and removing the owner
        removes its states with it. A game class that must derive from
        another base can mix in <code>HitboxState</code> and attach that
        object to its owner; do not register a hitbox object as a second
        collision object. <code>attach_hitboxes(owner, state)</code> remains
        for attaching later and raises if the owner is not managed.
      </p>
      <p>
        Pass <code>hit_once=True</code> to <code>check_all_collisions</code>{" "}
        (or <code>check_object</code> / <code>check_object_first</code>) to
        report a given target at most once per active window. Window
        changes, clip changes, and reactivation reset the set; body-vs-body
        hits are not deduplicated.
      </p>
      <CodeBlock title="runtime usage" code={HITBOX_RUNTIME} />
      <p>Rules the parser and runtime apply to windows:</p>
      <ul>
        <li>
          Window ids must be unique within a clip. They key the hit-once
          attribution (<code>owner, window_id, target</code>), so one
          activation damages a given target at most once.
        </li>
        <li>
          A window may hold several shapes; every shape is tested and the
          window still counts as a single hit. Concave outlines cannot be
          authored directly: the editor's Split button breaks them into
          convex pieces in the same window - for example, an L-shaped swing
          becomes two rectangles.
        </li>
        <li>
          Polygons must be convex; a concave outline is handled by the split
          above rather than saved as one shape.
        </li>
        <li>
          Overlapping windows resolve first-in-file; a character carries one
          active hitbox window per frame.
        </li>
      </ul>

      <h2 id="origin">Frame Origin Alignment</h2>
      <p>
        Shapes are authored against the full animation frame. If the game
        draws that frame somewhere other than the owner's <code>x</code>/
        <code>y</code> - a common case is cropping to{" "}
        <code>get_content_bounds()</code> and anchoring the crop at the
        feet - pass the frame's owner-local top-left to <code>sync</code>:
      </p>
      <CodeBlock
        title="origin.py"
        code={`frame_left = ...  # world position of the frame's top-left
frame_top = ...
state.sync(
    "attack",
    frame_index,
    flip_h=facing_left,
    origin=(frame_left - owner.x, frame_top - owner.y),
)`}
      />
      <p>
        The origin is applied after mirroring, is part of the sync cache
        key, and does not mutate parsed shapes. When it is omitted, the
        frame top-left is assumed to sit at the owner origin, which is
        correct for sprite-sized frames such as a bullet.
      </p>

      <h2 id="flip-scale">Flipped Facing and Render Scale</h2>
      <p>
        Hitbox shapes are authored sprite-local against the unscaled
        animation frames, and scaled by <code>render_scale</code> at parse
        time. When the character faces the other way, the shapes are
        mirrored around the frame width. Mirroring around an incorrect
        frame width displaces the shapes well outside the sprite, and
        unflipped movement works normally, so such an error is easy to miss
        in testing. To prevent it, the parser verifies scale consistency at
        load time:
      </p>
      <ul>
        <li>
          Every <code>AnimationLibrary</code> records the{" "}
          <code>render_scale</code> it was produced at (1.0 for a freshly
          parsed library; a <code>SpriteAnimationSet</code> loaded with{" "}
          <code>render_scale=3.0</code> records 3.0 and carries a
          render-scaled <code>tile_size</code>).
        </li>
        <li>
          <code>parse_character_hitboxes</code> rejects at load time any
          library whose <code>render_scale</code> differs from the{" "}
          <code>render_scale</code> passed to it. Pass the same library
          instance the game renders with.
        </li>
        <li>
          When the scales match, the parsed{" "}
          <code>CharacterHitboxes.frame_size</code> holds the render-scaled
          atlas cell size. Mirroring uses the selected frame’s full atlas
          region, including its cell span.
        </li>
      </ul>
      <Callout kind="danger" title="sprite_size is optional and validated">
        When <code>frame_size</code> is known, <code>HitboxState</code> does
        not require a <code>sprite_size</code>. If one is supplied anyway,
        it is validated against the selected frame’s dimensions: a mismatch raises{" "}
        <code>ValueError</code> naming both values, rather than mirroring
        with incorrect dimensions. Hitboxes parsed without an animation
        library carry no <code>frame_size</code> and fall back to the{" "}
        <code>sprite_size</code> behavior.
      </Callout>
    </div>
  );
}
