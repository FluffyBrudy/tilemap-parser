import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "loading-maps", label: "Loading Maps & Tileset Data" },
  { id: "rendering", label: "Tile Layer Rendering & Viewport Culling" },
  { id: "drawing-objects", label: "Drawing Placed Map Objects" },
  { id: "overlays", label: "Rendering vs Collision Overlays" },
  { id: "gid-routing", label: "Multi-Tileset Maps & use_gids" },
  { id: "objects", label: "Extracting Objects & Placements" },
];

export default function MapParsing() {
  return (
    <div className="content">
      <h1>Map Parsing &amp; Rendering</h1>
      <p>
        Load tilemap-editor JSON into <code>TilemapData</code> and render tile
        layers efficiently with <code>TileLayerRenderer</code>.
      </p>

      <PageMeta
        kind="Guide"
        requires="6.1.0+"
        scope="Map file loading, layer introspection, tile rendering, and object extraction. For physical simulation, see Physics World & Bodies."
      />

      <Toc items={TOC} />

      <h2 id="loading-maps">Loading Maps &amp; Tileset Data</h2>
      <CodeBlock
        title="load_map.py"
        code={`from tilemap_parser import load_map

game_data = load_map("data/map.json")

print(f"Map size: {game_data.map_size}")     # (cols, rows)
print(f"Tile size: {game_data.tile_size}")   # (w, h), effective px
print(f"Render scale: {game_data.render_scale}")

# Tile layers in draw order:
for layer in game_data.get_layers(layer_type="tile"):
    print(layer.name, layer.z_index)`}
      />
      <p>
        For collision, build the spatial tile map with{" "}
        <code>game_data.build_tile_map(use_gids=True)</code>. In 6.x, multiple tile
        layers at the same coordinate stack into a tuple of{" "}
        <code>(gid, flipbits)</code> entries. Overlapping layers never overwrite
        each other—a decoration tile on an upper layer cannot remove solid
        ground underneath.
      </p>

      <h2 id="rendering">Tile Layer Rendering &amp; Viewport Culling</h2>
      <p>
        <code>TileLayerRenderer</code> draws only the visible 32×32-tile chunks,
        respects layer <code>z_index</code> and <code>y_sort</code>, and reports
        render statistics:
      </p>
      <CodeBlock
        title="render_loop.py"
        code={`from tilemap_parser import TileLayerRenderer

renderer = TileLayerRenderer(game_data)

# In your game loop:
# Signature: render(target, camera_xy=(0, 0), viewport_size=None, *, current_time_ms=None)
stats = renderer.render(screen, camera.offset)
# stats.drawn_tiles, stats.skipped_tiles, stats.visible_layers`}
      />
      <ul>
        <li>
          <code>camera_xy</code>: World pixel offset of the camera top-left.
        </li>
        <li>
          <code>current_time_ms</code>: Millisecond timestamp driving animated
          tiles (e.g. <code>pygame.time.get_ticks()</code>).
        </li>
        <li>
          <code>warm_cache()</code>: Pre-bakes all tile variants up front and frees
          raw source map JSON.
        </li>
        <li>
          <code>clear_texture_caches()</code>: Discards cached surfaces if textures
          are swapped at runtime.
        </li>
      </ul>

      <h2 id="drawing-objects">Drawing Placed Map Objects</h2>
      <Callout kind="info" title="RENDERER DRAWS TILES ONLY">
        In 6.0.0, <code>extra_objects</code> was removed from{" "}
        <code>TileLayerRenderer.render()</code>. The renderer now draws tiles
        exclusively. Draw game objects in your own loop with your own viewport
        culling using <code>game_data.get_object_surfaces()</code>:
      </Callout>
      <CodeBlock
        title="draw_objects.py"
        code={`# Draw placed map objects in caller order
for surface, world_x, world_y in game_data.get_object_surfaces():
    screen_x = world_x - camera.offset[0]
    screen_y = world_y - camera.offset[1]
    if -32 <= screen_x <= screen_width and -32 <= screen_y <= screen_height:
        screen.blit(surface, (screen_x, screen_y))`}
      />

      <h2 id="overlays">Rendering vs Collision Overlays</h2>
      <p>
        The renderer is <strong>collision-blind</strong>: it renders visual tile
        textures and has no awareness of collision shapes or solid ground.
        Collision facts live strictly in <code>PhysicsWorld</code>:
      </p>
      <CodeBlock
        title="inspect_solid_tiles.py"
        code={`from tilemap_parser import iter_cell_entries

# Ask the world about collision, NEVER the renderer
for entry in iter_cell_entries(world.tile_map.get((col, row))):
    tile_data = world.resolve_stack_entry(entry)  # GID-routed + flip-aware
    if tile_data is not None and any(s.one_way for s in tile_data.shapes):
        print(f"Cell ({col}, {row}) has a one-way platform top edge")`}
      />

      <h2 id="gid-routing">Multi-Tileset Maps &amp; use_gids</h2>
      <p>
        In 6.1.0, <code>build_tile_map()</code> defaults to{" "}
        <code>use_gids=False</code> (local sheet variants), while{" "}
        <code>use_gids=True</code> is the <strong>recommended forward path</strong>:
      </p>
      <ul>
        <li>
          <strong>Single-Tileset Maps:</strong> <code>use_gids=False</code> and{" "}
          <code>use_gids=True</code> behave identically because <code>firstgid=0</code>.
        </li>
        <li>
          <strong>Multi-Tileset Maps:</strong> Always pass{" "}
          <code>use_gids=True</code> and specify{" "}
          <code>collision_tileset=&quot;terrain&quot;</code> when building the world.
          Without GIDs, identical variant IDs across different sheets cannot be
          distinguished.
        </li>
      </ul>

      <h2 id="objects">Extracting Objects &amp; Placements</h2>
      <p>
        Object layers become <code>MapObject</code> instances: pre-scaled surfaces,
        positions, and collision shapes ready for <code>ObjectCollisionManager</code>:
      </p>
      <CodeBlock
        title="extract_objects.py"
        code={`from tilemap_parser import load_map_objects, ObjectCollisionManager

# Load objects with matching collision definitions
objects = load_map_objects(game_data, "data/object_collision")

manager = ObjectCollisionManager()
for obj in objects:
    if obj.has_collision:   # In 6.x, check has_collision before adding
        manager.add_object(obj)`}
      />

      <p className="mt-8">
        <strong>Next Steps:</strong>
      </p>
      <ul>
        <li>
          <Link to="/physics">Physics World &amp; Bodies →</Link> Simulate solid
          ground and kinematic crates.
        </li>
        <li>
          <Link to="/animations/objects">Object Animations →</Link> Animate placed
          map objects like coins and torches.
        </li>
      </ul>
    </div>
  );
}
