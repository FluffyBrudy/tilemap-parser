import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "four-systems", label: "Which Animation System Do You Need?" },
  { id: "loading", label: "Loading Animations & Spritesheets" },
  { id: "spans", label: "Multi-Cell Frames (span)" },
  { id: "playback", label: "Frame Playback & Delta Time Updates" },
  { id: "switching", label: "Animation State Transitions" },
  { id: "anchoring", label: "Sprite Anchoring & Origin Alignment" },
  { id: "markers", label: "Frame Event Markers & Timing Triggers" },
  { id: "common-mistakes", label: "Common Animation Mistakes" },
];

export default function Animations() {
  return (
    <div className="content">
      <h1>Sprite Animation: Clips &amp; Spritesheets</h1>
      <p>
        Load spritesheets with <code>SpriteAnimationSet</code> and drive frame
        playback in milliseconds with <code>AnimationPlayer</code>.
      </p>

      <PageMeta
        kind="Guide"
        requires="6.1.0+"
        scope="Frame-based sprite animation sets and playback clocks. For map-placed dynamic objects, see Object Animations. For cell sidecars, see Tile Clips. For combat hitboxes, see Frame Hitboxes."
      />

      <Toc items={TOC} />

      <h2 id="four-systems">Which Animation System Do You Need?</h2>
      <p>
        tilemap-parser provides four distinct animation and timing systems. Choose
        the system that matches your asset&apos;s ownership and runtime role:
      </p>
      <table>
        <thead>
          <tr>
            <th>System</th>
            <th>Authored As</th>
            <th>Runtime API</th>
            <th>Playback Driver</th>
            <th>Best For</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Sprite animation</strong></td>
            <td><code>.anim.json</code> + sheet</td>
            <td><code>SpriteAnimationSet</code>, <code>AnimationPlayer</code></td>
            <td>You call <code>update(dt_ms)</code>; you blit</td>
            <td>Characters, spells, items, monsters</td>
          </tr>
          <tr>
            <td><strong>Object animation</strong></td>
            <td>Map object <code>animation</code> block</td>
            <td><code>data.get_object_animation()</code> → <code>AnimData</code></td>
            <td>You advance elapsed time; index frames</td>
            <td>Chests, torches, coins, map props</td>
          </tr>
          <tr>
            <td><strong>Tile clips</strong></td>
            <td><code>.tanim.json</code> sidecars</td>
            <td><code>TileLayerRenderer</code>, <code>load_tile_anim_file</code></td>
            <td>Renderer plays automatically</td>
            <td>Waterfalls, flags, animated ground tiles</td>
          </tr>
          <tr>
            <td><strong>Frame hitboxes</strong></td>
            <td><code>.hitbox.json</code></td>
            <td><code>load_character_hitboxes</code>, <code>HitboxState</code></td>
            <td>You call <code>state.sync()</code> per frame</td>
            <td>Attack windows, hurtboxes, damage events</td>
          </tr>
        </tbody>
      </table>

      <Callout kind="info" title="KEY DISTINCTIONS">
        <ul>
          <li><strong>Sprite animation drives a clock.</strong> Object animation provides surfaces; you advance time manually.</li>
          <li><strong>Tile clips are renderer-owned.</strong> There is no <code>AnimationPlayer</code> for <code>.tanim</code> sidecars.</li>
          <li><strong>Hitboxes are detection data, not visuals.</strong> They sync to positional frame indices (0, 1, 2...), not sheet variant IDs.</li>
        </ul>
      </Callout>

      <h2 id="loading">Loading Animations &amp; Spritesheets</h2>
      <p>
        <code>SpriteAnimationSet.load()</code> parses the JSON and loads the
        underlying spritesheet image in one step:
      </p>
      <CodeBlock
        title="load_animation.py"
        code={`from tilemap_parser import SpriteAnimationSet, AnimationPlayer

# 1. Load the animation set (loads image sheet relative to JSON)
anim_set = SpriteAnimationSet.load("data/animations/hero.anim.json", render_scale=2.0)

# 2. Instantiate a player clock with an initial clip
player = AnimationPlayer(anim_set, "idle")   # animation_name is REQUIRED`}
      />
      <p>
        Pass <code>render_scale=</code> to scale the sheet and its atlas grid
        consistently with your game resolution. Fractional scales with a nonzero{" "}
        <code>grid_offset</code> maintain accurate cell boundaries.
      </p>

      <h2 id="spans">Multi-Cell Frames (span)</h2>
      <p>
        In 6.1.0, individual animation frames can declare an optional{" "}
        <code>span: [w, h]</code> in cells. The <code>variant_id</code> indicates
        the top-left cell on the atlas grid:
      </p>
      <CodeBlock
        title="spanned_frame.anim.json"
        language="json"
        code={`{"variant_id": 128, "span": [4, 4], "duration_ms": 150}`}
      />
      <p>
        Omitted spans default to <code>[1, 1]</code>. <code>AnimationPlayer</code>{" "}
        and <code>get_content_bounds()</code> automatically crop the full
        spanned region.
      </p>

      <h2 id="playback">Frame Playback &amp; Delta Time Updates</h2>
      <p>
        <code>AnimationPlayer</code> is a pure timing clock. It has no position
        in the world; you query the current frame surface and blit it where
        desired:
      </p>
      <CodeBlock
        title="playback_loop.py"
        code={`dt_ms = clock.tick(60)       # pygame returns MILLISECONDS
player.update(dt_ms)         # update expects milliseconds

frame_surface = player.get_current_image()  # Surface | None
if frame_surface is not None:
    screen.blit(frame_surface, (hero_x, hero_y))`}
      />

      <Callout kind="danger" title="DT IS MILLISECONDS">
        <code>AnimationPlayer.update()</code> requires <strong>milliseconds</strong>{" "}
        (e.g. <code>16.6</code> at 60 FPS), because frame durations are stored
        as <code>duration_ms</code>. Passing seconds (e.g. <code>0.016</code>) is
        the most frequent animation bug in this library.
      </Callout>

      <h2 id="switching">Animation State Transitions</h2>
      <p>
        There is no <code>play()</code> method. The player&apos;s{" "}
        <code>animation_name</code> attribute switches clips. Call{" "}
        <code>player.reset()</code> to restart the new clip at frame 0:
      </p>
      <CodeBlock
        title="state_transitions.py"
        code={`target_clip = "run" if moving else "idle"
if player.animation_name != target_clip:
    player.animation_name = target_clip
    player.reset()   # Rewind to frame 0 for the new state`}
      />

      <h2 id="anchoring">Sprite Anchoring &amp; Origin Alignment</h2>
      <p>
        If your art uses transparent padding, query{" "}
        <code>get_content_bounds(clip_name)</code> to retrieve the union of
        visible pixels across the clip, anchoring your blit to the feet:
      </p>
      <CodeBlock
        title="feet_anchoring.py"
        code={`bounds = anim_set.get_content_bounds(player.animation_name)
if bounds is not None:
    image = player.get_current_image()
    if image is not None:
        # Keep feet planted regardless of transparent padding changes
        screen.blit(image, (x - bounds.x, y - bounds.y))`}
      />

      <h2 id="markers">Frame Event Markers &amp; Timing Triggers</h2>
      <p>
        Clips can carry named markers (e.g. <code>&quot;footstep&quot;</code>,{" "}
        <code>&quot;swing&quot;</code>) at specific frame indices. Detect them via
        frame crossing:
      </p>
      <CodeBlock
        title="event_markers.py"
        code={`prev_frame = 0

clip = player.clip
if clip is not None:
    f = player.frame_index
    if f >= prev_frame:
        crossed = set(range(prev_frame + 1, f + 1))
    else:
        crossed = set(range(prev_frame + 1, clip.frame_count())) | set(range(0, f + 1))

    for m in clip.markers:
        if m.name == "footstep" and m.frame_index in crossed:
            play_sound("footstep.wav")
    prev_frame = f`}
      />

      <h2 id="common-mistakes">Common Animation Mistakes</h2>
      <Callout kind="warn" title="CHECKLIST">
        <ul>
          <li>
            <strong>Seconds instead of milliseconds:</strong> Always feed{" "}
            <code>clock.tick(60)</code> directly to <code>player.update(dt_ms)</code>.
          </li>
          <li>
            <strong>Forgetting <code>player.reset()</code>:</strong> When setting{" "}
            <code>player.animation_name = &quot;attack&quot;</code>, always call{" "}
            <code>reset()</code> to start from frame 0.
          </li>
          <li>
            <strong>Confusing <code>frame_index</code> with <code>variant_id</code>:</strong>{" "}
            <code>frame_index</code> is a sequential 0-based counter (0, 1, 2...);{" "}
            <code>variant_id</code> is the atlas grid position.
          </li>
          <li>
            <strong>Assuming <code>get_current_image()</code> is non-None:</strong>{" "}
            Always guard with <code>if image is not None:</code> before blitting.
          </li>
        </ul>
      </Callout>

      <p className="mt-8">
        <strong>Next Steps:</strong>
      </p>
      <ul>
        <li>
          <Link to="/animations/objects">Object Animations →</Link> Animate
          placed map items like torches and coins.
        </li>
        <li>
          <Link to="/animations/tile-clips">Tile Clips →</Link> Animate background
          tiles with sidecar files.
        </li>
        <li>
          <Link to="/hitboxes">Frame Hitboxes →</Link> Sync combat hitboxes to
          animation frames.
        </li>
      </ul>
    </div>
  );
}
