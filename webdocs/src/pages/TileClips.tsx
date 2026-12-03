import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "overview", label: "Renderer-Owned Playback Contract" },
  { id: "sidecar-format", label: ".tanim.json Sidecar Format" },
  { id: "loading", label: "Loading & Registering Sidecars" },
  { id: "precedence", label: "Precedence Rules & Fallback Guarantees" },
  { id: "timing", label: "clip_frame_at & Timing Math" },
];

const TANIM_JSON = `{
  "version": 1,
  "tileset": "tiles/water.png",
  "clips": {
    "waves": {
      "loop": true,
      "mode": "default",
      "frames": [
        {"sheet": "tiles/water.png", "variant": 5, "duration_ms": 120.0},
        {"sheet": "tiles/water.png", "variant": 6, "duration_ms": 120.0},
        {"sheet": "tiles/water.png", "variant": 7, "duration_ms": 120.0}
      ]
    }
  }
}`;

const LOADING_PY = `from tilemap_parser import TileLayerRenderer, load_tile_anim_file, find_tileanims

# 1. Discover all sidecar files in a directory
anim_files = find_tileanims("data/tileanims")

# 2. Pass them to TileLayerRenderer at initialization
renderer = TileLayerRenderer(game_data, tile_clips=anim_files)

# In your render loop: you pass current_time_ms; renderer animates automatically!
stats = renderer.render(
    screen,
    camera.offset,
    current_time_ms=pygame.time.get_ticks(),
)`;

export default function TileClips() {
  return (
    <div className="content">
      <h1>Tile Clips: Sidecar Animations for Cells</h1>
      <p>
        Animate individual tile cells using <code>*.tanim.json</code> sidecar files
        and automatic <code>TileLayerRenderer</code> playback.
      </p>

      <PageMeta
        kind="Guide"
        requires="6.1.0+"
        scope="Sidecar tile animation files (*.tanim.json) and renderer playback. For sprite sheets, see Sprite Animation. For map objects, see Object Animations."
      />

      <Callout kind="info" title="RENDERER-OWNED PLAYBACK">
        Tile clips are <strong>renderer-owned</strong>. You do not create an{" "}
        <code>AnimationPlayer</code> and you do not advance individual tile clocks.
        The renderer calculates frame offsets from <code>current_time_ms</code>{" "}
        and draws animated tiles automatically.
      </Callout>

      <Toc items={TOC} />

      <h2 id="overview">Renderer-Owned Playback Contract</h2>
      <p>
        Stride animation shifts entire tileset rows across a sheet. In contrast,{" "}
        <strong>Tile Clips</strong> animate specific cells:
      </p>
      <ul>
        <li>
          Sidecar files (<code>*.tanim.json</code>) author named, ordered
          sequences of tile variants across loaded sheets.
        </li>
        <li>
          Tile variants in map layers are assigned to clips via the{" "}
          <code>anim_clip</code> tile property.
        </li>
        <li>
          <code>TileLayerRenderer</code> handles caching and frame selection.
        </li>
        <li>
          <em>Note:</em> Multi-cell tile clips are not supported in 6.1.0; each
          frame animates a single 1×1 tile cell.
        </li>
      </ul>

      <h2 id="sidecar-format">.tanim.json Sidecar Format</h2>
      <CodeBlock title="water.tanim.json" language="json" code={TANIM_JSON} />

      <ul>
        <li>
          <code>frames</code>: Ordered list of frame objects with{" "}
          <code>sheet</code> path, <code>variant</code> index, and{" "}
          <code>duration_ms</code>.
        </li>
        <li>
          <code>sheet</code> paths resolve against loaded tilesets (exact match
          first, unique basename fallback).
        </li>
        <li>
          Assigning a clip to a tile variant in the map JSON:{" "}
          <code>tile_properties[variant][&quot;anim_clip&quot;] = &quot;waves&quot;</code>.
        </li>
      </ul>

      <h2 id="loading">Loading &amp; Registering Sidecars</h2>
      <CodeBlock title="load_tanim.py" code={LOADING_PY} />

      <p>Configuration options on <code>TileLayerRenderer</code>:</p>
      <ul>
        <li>
          <code>tile_clips=</code> accepts a file path, list of paths, or
          pre-parsed dict.
        </li>
        <li>
          <code>clip_property=</code> (default <code>&quot;anim_clip&quot;</code>)
          names the tile property key used for assignment.
        </li>
        <li>
          Duplicate clip names: first loaded wins; duplicates emit a warning on{" "}
          <code>renderer.warnings</code>.
        </li>
      </ul>

      <h2 id="precedence">Precedence Rules &amp; Fallback Guarantees</h2>
      <p>When determining what surface to draw at a cell, the renderer applies:</p>
      <div className="panel-flat p-4 font-mono text-[13px] my-4 border-l-4 border-l-teal">
        <strong>clip &gt; flagged stride &gt; tileset stride &gt; static base variant</strong>
      </div>

      <p>If an animation clip encounters missing assets or invalid frames, the
        renderer strictly enforces fallback guarantees:</p>
      <table>
        <thead>
          <tr>
            <th>Scenario</th>
            <th>Fallback Behavior</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Unknown clip name or empty clip</td>
            <td>Renders the static base tile variant</td>
          </tr>
          <tr>
            <td>Unresolvable spritesheet path</td>
            <td>Renders the static base tile variant</td>
          </tr>
          <tr>
            <td>Frame index out of bounds</td>
            <td>Renders the static base tile variant (never a blank hole)</td>
          </tr>
          <tr>
            <td>Non-looping clip past its end</td>
            <td>Holds and continues rendering the final frame</td>
          </tr>
        </tbody>
      </table>

      <h2 id="timing">clip_frame_at &amp; Timing Math</h2>
      <p>
        To query which frame a clip is showing without using the renderer (e.g. for
        custom particle triggers or sound events), call the pure function{" "}
        <code>clip_frame_at</code>:
      </p>
      <CodeBlock
        title="query_timing.py"
        code={`from tilemap_parser import clip_frame_at

# Pure timing function - works in headless tests without pygame display
active_frame = clip_frame_at(clip, current_time_ms=pygame.time.get_ticks())
print(f"Variant to show: {active_frame.variant}")`}
      />

      <p className="mt-8">
        <strong>Related:</strong>
      </p>
      <ul>
        <li>
          <Link to="/animations">Sprite Animation →</Link> Character animation
          playback.
        </li>
        <li>
          <Link to="/map-parsing">Maps &amp; Rendering →</Link> Viewport culling
          and layer drawing.
        </li>
      </ul>
    </div>
  );
}
