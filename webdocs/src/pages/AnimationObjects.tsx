import Callout from "../components/Callout";
import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "fields", label: "ObjectAnimation Fields & Schema" },
  { id: "when-to-use", label: "Per-Object vs Shared Strip Guidelines" },
  { id: "playback", label: "User-Side Playback via AnimData" },
  { id: "regions", label: "Multi-Cell Props: frame_regions & frame_span" },
  { id: "desync", label: "Phase Desynchronization (random_start_times)" },
];

const OBJECT_ANIM_JSON = `{
  "area": {"x": 32, "y": 64, "w": 64, "h": 64},
  "ttype": 0,
  "tileset_type": "object",
  "variant": 0,
  "animation": {
    "frame_count": 4,
    "frame_duration_ms": 120,
    "speed": 1.0,
    "loop": true,
    "animation_mode": "default",
    "random_phase": false,
    "frame_regions": [[0, 0], [4, 0], [8, 0], [12, 0]],
    "frame_span": [4, 4]
  }
}`;

const PLAYBACK_PY = `from tilemap_parser import load_map

game_data = load_map("data/map.json")
layer = game_data.get_layer("Objects")
obj = layer.objects[5]

# get_object_animation returns normalized AnimData dict with surfaces
anim_data = game_data.get_object_animation(obj)
if anim_data is not None:
    frames = anim_data["frames"]                  # list[pygame.Surface]
    duration_ms = anim_data["frame_duration_ms"]  # e.g. 120
    loop = anim_data["loop"]                      # bool

    # Playback is user-side: calculate frame index from elapsed time
    frame_idx = int(elapsed_ms / duration_ms) % len(frames) if loop else min(
        int(elapsed_ms / duration_ms), len(frames) - 1
    )
    screen.blit(frames[frame_idx], (obj.area.x, obj.area.y))`;

export default function AnimationObjects() {
  return (
    <div className="content">
      <h1>Object Animations: Map-Placed Dynamic Objects</h1>
      <p>
        Animate placed map objects like torches, coins, and chests using either
        per-object animation blocks or shared tileset strips.
      </p>

      <PageMeta
        kind="Guide"
        requires="6.1.0+"
        scope="Dynamic map objects cut from tilesets. For character sprite sheets and timing players, see Sprite Animation. For tile sidecars, see Tile Clips."
      />

      <Toc items={TOC} />

      <h2 id="fields">ObjectAnimation Fields &amp; Schema</h2>
      <p>
        Objects placed on an object layer in tilemap-editor can declare an embedded{" "}
        <code>animation</code> block. Missing required fields raise a{" "}
        <code>MapParseError</code> at load time:
      </p>
      <table>
        <thead>
          <tr>
            <th>Field</th>
            <th>Type</th>
            <th>Default / Required</th>
            <th>Effect</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>frame_count</code></td>
            <td>int</td>
            <td><strong>Required</strong> (&gt; 0)</td>
            <td>Total number of frames in the sequence</td>
          </tr>
          <tr>
            <td><code>frame_duration_ms</code></td>
            <td>float / int</td>
            <td><strong>Required</strong> (&gt; 0)</td>
            <td>Duration per frame in milliseconds</td>
          </tr>
          <tr>
            <td><code>speed</code></td>
            <td>float</td>
            <td><code>1.0</code></td>
            <td>Playback rate multiplier</td>
          </tr>
          <tr>
            <td><code>loop</code></td>
            <td>bool</td>
            <td><code>True</code></td>
            <td>Whether sequence wraps or halts at last frame</td>
          </tr>
          <tr>
            <td><code>animation_mode</code></td>
            <td>str</td>
            <td><code>&quot;default&quot;</code></td>
            <td><code>&quot;default&quot;</code> or <code>&quot;random_start_times&quot;</code></td>
          </tr>
          <tr>
            <td><code>random_phase</code></td>
            <td>bool</td>
            <td><code>False</code></td>
            <td>Legacy phase randomization flag</td>
          </tr>
          <tr>
            <td><code>frame_regions</code></td>
            <td>list[[col, row]]</td>
            <td><code>None</code></td>
            <td>Atlas cell coordinates for multi-cell frames</td>
          </tr>
          <tr>
            <td><code>frame_span</code></td>
            <td>[w, h]</td>
            <td><code>None</code></td>
            <td>Cell dimensions for each frame region</td>
          </tr>
        </tbody>
      </table>

      <CodeBlock title="map_object.json" language="json" code={OBJECT_ANIM_JSON} />

      <h2 id="when-to-use">Per-Object vs Shared Strip Guidelines</h2>
      <p>
        tilemap-parser supports two ways of providing animation frames to map
        objects:
      </p>
      <ul>
        <li>
          <strong>Shared Tileset Strip (Recommended for high volume):</strong>{" "}
          Configure the animation on the tileset resource in the editor. All
          instances (e.g. 50 spinning coins) share one animation definition,
          leaving <code>obj.animation</code> as <code>None</code> to save memory.
        </li>
        <li>
          <strong>Per-Object Animation (Recommended for unique props):</strong>{" "}
          Define an explicit <code>animation</code> block on the specific object
          when it requires custom durations, multi-cell spans (<code>frame_regions</code>),
          or non-looping behavior.
        </li>
      </ul>

      <Callout kind="info" title="AUTOMATIC STRIP FALLBACK">
        <code>TilemapData.get_object_animation(obj)</code> automatically resolves
        this: if <code>obj.animation</code> is present, it parses it; otherwise,
        it automatically falls back to the tileset&apos;s shared animation strip.
      </Callout>

      <h2 id="playback">User-Side Playback via AnimData</h2>
      <p>
        Unlike character sprite animations, object animations do not provide an
        internal clock player. The parser cuts surfaces and returns metadata; you
        drive time progression:
      </p>
      <CodeBlock title="playback.py" code={PLAYBACK_PY} />

      <Callout kind="tip" title="PROPERTIES TRAVEL ON ANIMDATA">
        <code>anim_data[&quot;properties&quot;]</code> preserves the object&apos;s{" "}
        <code>obj.properties</code> dictionary, allowing game logic (e.g. coin
        values or chest loot keys) to be read directly from the animation data.
      </Callout>

      <h2 id="regions">Multi-Cell Props: frame_regions &amp; frame_span</h2>
      <p>
        In 6.1.0, multi-cell objects can address arbitrary atlas coordinates using{" "}
        <code>frame_regions</code>:
      </p>
      <ul>
        <li>
          <code>frame_regions: [[col, row], ...]</code> addresses frame crops as
          grid cell coordinates on the object&apos;s tileset sheet.
        </li>
        <li>
          <code>frame_span: [w, h]</code> specifies the size of each frame in grid
          cells.
        </li>
        <li>
          <code>frame_regions</code> takes precedence over the legacy{" "}
          <code>frames</code> list.
        </li>
      </ul>

      <h2 id="desync">Phase Desynchronization (random_start_times)</h2>
      <p>
        When <code>animation_mode == &quot;random_start_times&quot;</code>, compute
        a deterministic phase offset using the entity&apos;s coordinate hash so
        identical placed items do not animate in robotic synchrony:
      </p>
      <CodeBlock
        title="desync_hash.py"
        code={`# Deterministic spatial hash
offset = (
    obj.area.x * 73856093 ^ obj.area.y * 19349663 ^ obj.ttype * 83492791
) % len(frames)

current_frame = (base_frame_idx + offset) % len(frames)`}
      />

      <p className="mt-8">
        <strong>Next Steps:</strong>
      </p>
      <ul>
        <li>
          <Link to="/animations">Sprite Animation →</Link> Character animation
          with <code>AnimationPlayer</code>.
        </li>
        <li>
          <Link to="/animations/tile-clips">Tile Clips →</Link> Animated cell
          sidecars.
        </li>
      </ul>
    </div>
  );
}
