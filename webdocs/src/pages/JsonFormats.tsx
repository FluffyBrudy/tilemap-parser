import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import { Link } from "react-router-dom";
import Callout from "../components/Callout";

const MAP = `{
  "meta": {
    "tile_size": "32;32",
    "map_size": "30;20",
    "zoom_level": 1.0,
    "render_scale": 1.0,
    "version": "1.1"
  },
  "resources": { "tilesets": [{ "path": "assets/hero.png", "type": "object" }] },
  "project_state": { "rules": [], "groups": [], "automap_rules": [] },
  "data": {
    "layers": [
      {
        "name": "Background",
        "type": "image",
        "visible": true, "locked": false, "opacity": 1.0, "z_index": -1,
        "tiles": {},
        "image_path": "assets/sky.png",
        "image_rect": {"x": 0, "y": 0, "w": 960, "h": 640}
      },
      {
        "name": "Layer 1",
        "type": "tile",
        "visible": true, "locked": false, "opacity": 1.0, "z_index": 0,
        "tiles": {}, "properties": {}
      },
      {
        "name": "Objects",
        "type": "object",
        "visible": true, "locked": false, "opacity": 1.0, "z_index": 1,
        "tiles": {},
        "objects": {
          "1": {
            "area": {"x": 64, "y": 128, "w": 32, "h": 32},
            "ttype": 0, "tileset_type": "object", "variant": 0,
            "animation": {
              "frame_count": 4, "frame_duration_ms": 120,
              "speed": 1.0, "loop": true, "animation_mode": "default",
              "frames": [0, 1, 2, 3]
            }
          }
        }
      }
    ]
  }
}`;

const TILESET = `{
  "tileset_name": "Terrain (32x32)",
  "tile_size": [32, 32],
  "tiles": {
    "8": {
      "tile_id": 8,
      "shapes": [
        { "type": "polygon", "vertices": [[0.0, 16.0], [32.0, 16.0], [32.0, 32.0], [0.0, 32.0]], "one_way": true }
      ]
    },
    "26": {
      "tile_id": 26,
      "shapes": [
        { "type": "polygon", "vertices": [[0.0, 0.0], [32.0, 0.0], [32.0, 32.0], [0.0, 32.0]], "one_way": false }
      ]
    }
  }
}`;

const CHARACTER = `{
  "name": "hero",
  "shape": {
    "type": "rectangle",
    "width": 24.0,
    "height": 32.0,
    "offset": [4.0, 0.0]
  },
  "properties": {
    "collision_layer": 1,
    "collision_mask": 65535
  }
}`;

const HITBOX = `{
  "character_name": "bullet",
  "clips": {
    "shoot": {
      "hits": [
        {
          "id": "slash_1",
          "frames": [0, 0],
          "shapes": [
            {"type": "polygon",
             "vertices": [[2.0, 4.0], [14.0, 0.0], [14.0, 8.0]]}
          ],
          "collision_layer": 1,
          "collision_mask": 4,
          "properties": {"damage": 12}
        },
        {
          "id": "slash_2",
          "frames": [1, 3],
          "shapes": [
            {"type": "rectangle", "width": 14.0, "height": 6.0,
             "offset": [12.0, 5.0]}
          ],
          "collision_layer": 1,
          "collision_mask": 4
        }
      ]
    }
  }
}`;

const ANIM = `{
  "spritesheet_path": "../../assets/player_spritesheet.png",
  "tile_size": [128, 96],
  "grid_offset": [0, 0],
  "animations": {
    "idle": {
      "name": "idle",
      "frames": [
        { "variant_id": 0, "duration_ms": 100.0 },
        { "variant_id": 1, "duration_ms": 100.0 }
      ],
      "loop": true,
      "fps": 60.0
    },
    "jump": {
      "name": "jump",
      "frames": [ { "variant_id": 30, "duration_ms": 100.0 } ],
      "loop": false,
      "fps": 60.0
    }
  }
}`;

const NODE = `{
  "version": 2,
  "groups": [],
  "nodes": [
    {
      "node_id": "fc5eae05-0f8b-42f2-9b5e-9f1d0fa1752d",
      "name": "Emitter 1",
      "node_type": "particle_emitter",
      "area": { "x": 90, "y": 5, "w": 485, "h": 314 },
      "layer_name": "decoration",
      "properties": {
        "emission_shape": "rect",
        "particle_shape": "circle",
        "particle_size_min": 1,
        "particle_size_max": 3,
        "visual_scale": 4.0,
        "spawn_rate": 60,
        "max_particles": 180,
        "lifetime_min": 1.0,
        "lifetime_max": 3.0,
        "speed_min": 50,
        "speed_max": 120,
        "direction": 0,
        "spread": 15,
        "gravity_x": 80,
        "gravity_y": 5,
        "start_color_r": 200, "start_color_g": 180, "start_color_b": 140, "start_color_a": 180,
        "end_color_r": 160, "end_color_g": 140, "end_color_b": 100, "end_color_a": 20,
        "start_scale": 1.0,
        "end_scale": 0.5,
        "rotation_speed": 5,
        "alpha_fade": "fade_out",
        "_source": { "library": "custom", "id": "43553827", "name": "rain" }
      },
      "group": null
    }
  ]
}`;

const LIBRARY = `{
  "particle_systems": [
    {
      "id": "43553827",
      "name": "rain",
      "config": {
        "emission_shape": "rect",
        "particle_shape": "line",
        "visual_scale": 4.0,
        "spawn_rate": 60
      }
    }
  ]
}`;

export default function JsonFormats() {
  return (
    <div className="content">
      <h1>JSON Format Specifications</h1>
      <p>
        Reference schemas and example payloads matching the files authored by{" "}
        <a href="https://pypi.org/project/tilemap-editor/">tilemap-editor</a>.
        Each section details the JSON structure and corresponding parsed runtime attributes.
      </p>

      <PageMeta
        kind="Reference"
        requires="6.1.1"
        scope="Authored JSON file format schemas and corresponding parser objects."
      />

      <h2 id="map">Tilemap Map Schema (.json)</h2>
      <CodeBlock title="map.json" language="json" code={MAP} />
      <ul>
        <li>
          <code>meta</code>: <code>tile_size</code> (semicolon-delimited),{" "}
          <code>map_size</code>, <code>render_scale</code>, version. Exposed as{" "}
          <code>TilemapData.parsed.meta</code> and <code>tile_size</code>/
          <code>render_scale</code>.
        </li>
        <li>
          <code>resources.tilesets</code>: tileset references, incl. animation
          metadata for animated tiles.
        </li>
        <li>
          <code>data.layers</code>: tile layers with visibility,{" "}
          <code>z_index</code>, opacity, per-tile entries. Types:{" "}
          <code>"tile"</code>, <code>"object"</code>, <code>"image"</code>{" "}
          (aliases <code>"background"</code>, <code>"background_layer"</code>).
        </li>
        <li>
          Image layers: <code>image_path</code> + <code>image_rect</code> (pixel
          rect{" "}
          <code>
            {"{"}x,y,w,h{"}"}
          </code>
          ). Parses all image-layer metadata but eagerly loads only the first
          visible image layer into <code>TilemapData.background_layer</code> (
          <code>BackgroundLayer</code>
          ); load any image layer on demand with <code>
            get_image_layer_surface / get_image_layer_surfaces
          </code>{" "}
          (<code>include_hidden=True</code> to include hidden layers).
        </li>
        <li>
          Object animation: <code>objects[].animation</code> with required{" "}
          <code>frame_count</code> + <code>frame_duration_ms</code> and optional{" "}
          <code>speed</code>, <code>loop</code>, <code>animation_mode</code>,{" "}
          <code>random_phase</code>, <code>frames</code>, <code>frame_stride</code>,{" "}
          <code>frame_w/h</code>, <code>frame_regions</code>, and{" "}
          <code>frame_span</code>. Parsed as{" "}
          <code>ObjectAnimation</code>; access via <code>obj.animation</code>{" "}
          (raw dataclass) or <code>data.get_object_animation(obj)</code> which
          returns normalized <code>AnimData</code> dict with <code>frames</code>{" "}
          (list of surfaces), <code>frame_w/h</code>,{" "}
          <code>frame_duration_ms</code>, <code>loop</code>,{" "}
          <code>animation_mode</code>, and <code>properties</code>. When
          per-object <code>animation</code> is <code>None</code>, the effective
          animation falls back to the object's tileset{" "}
          <code>ParsedTileset.animation</code> (per-tileset strip shared by all
          instances — e.g., all coins) via{" "}
          <code>get_tileset_animation(obj.ttype)</code>;{" "}
          <code>get_object_animation</code> handles this fallback automatically.
          Playback (speed, loop, <code>random_start_times</code> hash{" "}
          <code>(x*73856093 ^ y*19349663 ^ ttype*83492791) % count</code>) is
          user-side.
        </li>
        <li>
          Parser entry: <code>load_map(path)</code> → <code>TilemapData</code>;{" "}
          <code>build_tile_map()</code> unions layers into stacked{" "}
          <code>(gid, flipbits)</code> entries per cell (Godot-style — overlaps
          never overwrite).
        </li>
      </ul>

      <h2 id="tileset">Tileset Collision Schema (.collision.json)</h2>
      <CodeBlock
        title="terrain.collision.json"
        language="json"
        code={TILESET}
      />
      <ul>
        <li>
          Top-level <code>tileset_name</code> + <code>tile_size</code>; per-id{" "}
          <code>tiles</code> with <code>shapes[]</code>.
        </li>
        <li>
          Each shape: <code>type: "polygon"</code>, <code>vertices</code>{" "}
          (tile-local, y-down), <code>one_way</code>.
        </li>
        <li>
          Tiles missing from <code>tiles</code> are walkable. Tile{" "}
          <code>8</code> above is a one-way platform (top 16px solid).
        </li>
        <li>
          Per-tile <code>properties.collision_layer</code> /{" "}
          <code>collision_mask</code> (defaults 1 / all) filter which sprites
          the tile blocks — both sides must agree, same rule as bodies.
          Movement checks follow it; flip flags (<code>flip_h</code> /{" "}
          <code>flip_v</code> / <code>flip_d</code> on the placed tile) mirror
          the shapes.
        </li>
        <li>
          Parser: <code>parse_tileset_collision</code> /{" "}
          <code>load_tileset_collision</code> /{" "}
          <code>CollisionCache.get_tileset_collision</code> →{" "}
          <code>TilesetCollision</code>.
        </li>
      </ul>

      <h2 id="character">Character Collision Schema (.char_collision.json)</h2>
      <CodeBlock title="hero.collision.json" language="json" code={CHARACTER} />
      <ul>
        <li>
          One <code>shape</code> per character: <code>rectangle</code> |{" "}
          <code>circle</code> | <code>capsule</code> | <code>polygon</code>,
          with <code>offset</code>.
        </li>
        <li>
          <code>properties.collision_layer</code> / <code>collision_mask</code>{" "}
          default to 1 / all.
        </li>
        <li>
          Parser: <code>parse_character_collision</code> /{" "}
          <code>load_character_collision</code> →{" "}
          <code>CharacterCollision</code>. Apply its <code>shape</code> to your
          sprite at spawn. Both accept <code>render_scale=</code> to scale the
          shape's dimensions and offsets. By design this scales collision data
          only — no image is touched — so the sprite paired with the shape must
          already be at the target resolution (e.g. frames from{" "}
          <code>SpriteAnimationSet.load(render_scale=...)</code>).
        </li>
      </ul>
      <Callout kind="tip" title="KEEPING SHAPE + SPRITE IN SYNC">
        Define the shape on the same spritesheet your animation uses, then pass
        the same <code>render_scale</code> to both{" "}
        <code>SpriteAnimationSet.load()</code> and the character collision load.
        Both are derived from the same source with the same scale factor, so the
        shape auto-syncs with the scaled frames — no hand-scaled image, no
        double work.
      </Callout>

      <h2 id="hitbox">Character Hitbox Schema (.hitbox.json)</h2>
      <CodeBlock title="bullet.hitbox.json" language="json" code={HITBOX} />
      <ul>
        <li>
          One file per character, <strong>separate</strong> from the body{" "}
          <code>.collision.json</code>: <code>character_name</code> +{" "}
          <code>clips</code> keyed by animation clip name.
        </li>
        <li>
          Each hit window: <code>id</code> (unique per clip - it keys
          hit-once attribution), inclusive positional{" "}
          <code>frames: [start, end]</code>, one or more <code>shapes</code>{" "}
          (same schema as the body shape; polygons must be{" "}
          <strong>convex</strong> - SAT narrowphase),{" "}
          <code>collision_layer</code> / <code>collision_mask</code>, and{" "}
          optional <code>properties</code> (e.g. damage).
        </li>
        <li>
          Multi-shape windows are allowed: a concave outline cannot be saved
          as one shape, but the editor splits it into convex pieces in the
          same window (an L becomes two rectangles). Every piece is tested,
          and the window still counts as a single hit.
        </li>
        <li>
          Parser: <code>parse_character_hitboxes</code> /{" "}
          <code>load_character_hitboxes</code> →{" "}
          <code>CharacterHitboxes</code> with{" "}
          <code>windows_at(clip, frame)</code>. The{" "}
          <code>render_scale</code> rules of the body shape apply; passing
          the animation library the game renders with additionally validates
          scale consistency (a mismatched pairing is rejected at load time)
          and provides <code>frame_size</code>, so flipped facing mirrors
          around the frame size actually rendered. Runtime helpers:{" "}
          <code>HitboxState</code> on the{" "}
          <Link to="/hitboxes">Frame Hitboxes guide</Link>.
        </li>
      </ul>

      <h2 id="object">Object Collision Schema (.object_collision.json)</h2>
      <p>
        Region-based polygon paint:{" "}
        <code>{`tileset_name, regions: { id: { name, region_rect, shapes[], properties } }`}</code>
        . Parsed by <code>parse_object_collision</code> →{" "}
        <code>ObjectCollisionData</code> with <code>get_region(region_id)</code>
        . Each region carries its own layer/mask.
      </p>

      <h2 id="animation">Animation Schema (.anim.json)</h2>
      <CodeBlock title="player.anim.json" language="json" code={ANIM} />
      <ul>
        <li>
          <code>spritesheet_path</code>, <code>tile_size</code>,{" "}
          <code>grid_offset</code>: how to cut the sheet.
        </li>
        <li>
          <code>animations</code>: named clips; each frame is a{" "}
          <code>variant_id</code> + <code>duration_ms</code>, with optional{" "}
          <code>span: [w, h]</code> in atlas cells; <code>loop</code>{" "}
          and <code>fps</code> metadata.
        </li>
        <li>
          Runtime: <code>SpriteAnimationSet.load(...)</code> +{" "}
          <code>AnimationPlayer.update(dt_ms)</code>; pass{" "}
          <code>render_scale=</code> to <code>load()</code> to scale the sheet
          and its atlas grid together.
        </li>
      </ul>

      <h2 id="particles">Particle Configuration Schema (.particles.json)</h2>
      <p>
        Particle libraries live in <code>data/particles/*.particles.json</code>.
        Each entry has a stable short <code>id</code>, a display{" "}
        <code>name</code>, and a <code>config</code>. Names only need to be
        unique within one file; ids keep systems from different libraries
        distinct. The same config fields construct{" "}
        <code>ParticleSystemConfig</code> in code.
      </p>
      <CodeBlock
        title="data/particles/custom.particles.json"
        language="json"
        code={LIBRARY}
      />
      <p>
        Emitters placed in the editor land in the node sidecar. Node{" "}
        <code>version: 2</code> areas are stored unscaled;{" "}
        <code>TilemapData.load()</code> applies the map's{" "}
        <code>render_scale</code> to both area and particle emitter rects. The
        node embeds the full config and keeps <code>_source</code> for identity,
        so the runtime does not need the library file. Missing or{" "}
        <code>version: 1</code> sidecars are legacy: every edge is treated as a
        v2 map coordinate, so re-save them in the editor before relying on
        positions at <code>render_scale &gt; 1</code>.
      </p>
      <CodeBlock
        title="map.nodes.json: a particle emitter node"
        language="json"
        code={NODE}
      />
      <Callout kind="tip" title="WHY THE EDITOR">
        Every format above round-trips through tilemap-editor. Using the editor
        for maps + collision means the JSON never drifts from what the parser
        expects.
      </Callout>
    </div>
  );
}
