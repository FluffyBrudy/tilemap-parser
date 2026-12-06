import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import { Link } from "react-router-dom";

function Group({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <section>
      <h3>{title}</h3>
      {children}
    </section>
  );
}
function Entry({
  name,
  children,
}: {
  name: string;
  children: React.ReactNode;
}) {
  return (
    <div className="mb-4">
      <h4>{name}</h4>
      <div className="border-l-2 border-line-2 pl-4">{children}</div>
    </div>
  );
}

export default function ApiReference() {
  return (
    <div className="content">
      <h1>API Reference</h1>
      <p>
        The practical index. Every entry says what it does and how to use it in
        one sentence, grouped by purpose rather than alphabetically. The deeper
        theory lives on the guide pages; an entry links to its guide when one
        exists.
      </p>

      <PageMeta
        kind="Reference"
        requires="6.1.1"
        scope="Public exported symbols of the 6.1.1 release."
      />

      <div className="my-6 border-2 border-line-2 bg-panel p-3">
        <div className="font-pixel mb-2 text-[9px] text-amber">QUICK SECTION INDEX</div>
        <div className="flex flex-wrap gap-2 font-mono text-[12px]">
          <a href="#map-data" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Map Data</a>
          <a href="#shapes" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Shapes &amp; Collision</a>
          <a href="#movement" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Movement</a>
          <a href="#world" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Physics World</a>
          <a href="#render" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Rendering &amp; Camera</a>
          <a href="#animation" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Animation</a>
          <a href="#particles" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Particles</a>
          <a href="#nav" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Navigation</a>
          <a href="#utils" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Utilities &amp; Hitboxes</a>
          <a href="#errors" className="border border-line-2 px-2 py-0.5 hover:border-teal hover:text-teal">Exceptions</a>
        </div>
      </div>

      <h2 id="map-data">Map Data &amp; Loading</h2>
      <Group title="Loading">
        <Entry name="load_map(path) → TilemapData">
          <p>
            Entry point for a tilemap-editor map JSON. Feeds{" "}
            <code>TileLayerRenderer</code> and{" "}
            <code>PhysicsWorld.from_map</code>. Exposes <code>tile_size</code>,{" "}
            <code>render_scale</code>, <code>parsed</code> and{" "}
            <code>build_tile_map()</code>. <code>tileset_surfaces=</code>{" "}
            swaps a tileset sheet by stem or index (sizes checked). Full
            example on the{" "}
            <a href="/map-parsing">Map Parsing &amp; Rendering</a> page.
          </p>
        </Entry>
        <Entry name="parse_map_dict / parse_map_file / parse_map_json">
          <p>
            Lower-level parsers behind <code>load_map</code>.{" "}
            <code>parse_map_json</code> handles a JSON string;
          </p>
          <p>
            <code>parse_map_file</code> a path.
          </p>
        </Entry>
        <Entry name="TilemapData.build_tile_map(exclude_layers=None, use_gids=False) → dict">
          <p>
            Collapses the map&apos;s tile layers into a stacked spatial dictionary{" "}
            <code>
              {"{"} (col, row): ((id, flipbits), ...) {"}"}
            </code>
            , the layer the runner iterates and <code>PhysicsWorld</code> holds.{" "}
            In 6.1.0, <code>use_gids=False</code> keys by local variant IDs; passing{" "}
            <code>use_gids=True</code> keys by global tile IDs and is the recommended forward path.
          </p>
        </Entry>
        <Entry name="TilemapData.iter_tile_placements / find_tile_placements / cell_world_rect">
          <p>
            Read-only placement queries over tile layers.{" "}
            <code>
              iter_tile_placements(*, layer_type="tile",
              include_hidden=True)
            </code>{" "}
            yields <code>(layer, (col, row), tile)</code> for every placed
            cell in <code>get_layers</code> order.{" "}
            <code>
              find_tile_placements(ttype, variants=None, *, layer_type="tile",
              include_hidden=True)
            </code>{" "}
            filters that scan by tileset index and local variant ids;{" "}
            <code>variants=None</code> means every variant of that tileset,
            and variant ids are not global gids. A tile id is a type, not an
            instance, so the same variant can appear in many cells: both
            methods are derived scans, O(placed cells), with no cache.{" "}
            <code>cell_world_rect(pos)</code> returns the top-left world-pixel{" "}
            <code>(x, y, w, h)</code> of a cell using the same effective tile
            size as the renderer and movement runner; apply the camera offset
            yourself when drawing.
          </p>
        </Entry>
        <Entry name="TilemapData.get_tile_surface(ttype, variant, copy_surface=True) → Surface | None">
          <p>
            Gets one tile texture from the tileset, scaled by{" "}
            <code>render_scale</code>. Useful when tile art is needed outside
            the renderer (icons, minimaps).
          </p>
        </Entry>
      </Group>
      <Group title="Parsed data classes">
        <Entry name="ParsedMap / ParsedMeta / ParsedLayer / ParsedObject / ParsedObjectArea / ParsedTile / ParsedTileset / ParsedAutotileGroup / ParsedAutotileRule / ParsedProjectState / TilesetAnimation / ObjectAnimation">
          <p>
            Read-only data classes for everything a map JSON contains. You
            usually touch <code>parsed.meta.tile_size</code> and{" "}
            <code>parsed.tilesets</code>; the rest is there when you need to
            query editor data. <code>ParsedLayer</code> now carries{" "}
            <code>image_path</code> / <code>image_rect</code> for{" "}
            <code>type == "image"</code> (aliases <code>"background"</code>,{" "}
            <code>"background_layer"</code>).{" "}
            <code>ParsedObject.animation</code> is{" "}
            <code>ObjectAnimation | None</code> — required{" "}
            <code>frame_count</code> + <code>frame_duration_ms</code>, optional{" "}
            <code>speed</code>, <code>loop</code>, <code>animation_mode</code>,{" "}
            <code>random_phase</code>, <code>frames</code>; bad values raise{" "}
            <code>MapParseError</code>.
          </p>
        </Entry>
        <Entry name="BackgroundLayer / TilemapData.background_layer">
          <p>
            Eagerly loaded image layer: <code>image_path</code>,{" "}
            <code>image_rect: (x,y,w,h) | None</code>,{" "}
            <code>surface: Surface | None</code>. Exposed as{" "}
            <code>TilemapData.background_layer</code> (first visible image
            layer). <code>get_layers(layer_type="image")</code> lists all.
          </p>
        </Entry>
        <Entry name="TilemapData.get_image_layer_surface / get_image_layer_surfaces">
          <p>
            Lazy <code>Surface</code> loading for any image layer (by{" "}
            <code>ParsedLayer</code>, id, or name), with{" "}
            <code>../../assets</code>-style paths resolved against the map
            directory and results cached. Hidden layers are skipped unless you
            pass <code>include_hidden=True</code>;{" "}
            <code>copy_surface=True</code> returns a copy instead of the cached
            view. Missing files warn and yield <code>None</code> (or raise when
            loaded with <code>skip_missing_images=False</code>).
          </p>
        </Entry>
        <Entry name="TilemapData.get_placed_image_layer_surface(layer, *, render_scale=None, include_hidden=False) → Surface | None">
          <p>
            Composites one surface from <code>image_rect</code> plus{" "}
            <code>image_placements</code> (editor duplicates, paint order),
            sized to their union and scaled by <code>render_scale</code>{" "}
            (uses the map’s <code>render_scale</code> if omitted). Fresh caller-owned surface — bake
            once, reuse. Hidden layers return <code>None</code> unless you
            pass <code>include_hidden=True</code>; unknown layers, layers
            without <code>image_path</code>, missing files, and layers with
            no rects also yield <code>None</code>.
          </p>
        </Entry>
        <Entry name="TilemapData.get_object_animation(obj, render_scale=None) → AnimData | None">
          <p>
            Returns the effective object animation as <code>AnimData</code> (a
            normalized dict with <code>frames</code> as surfaces,{" "}
            <code>frame_w/h</code>, <code>frame_duration_ms</code>,{" "}
            <code>loop</code>, <code>animation_mode</code>, and{" "}
            <code>properties</code>). When per-object <code>obj.animation</code>{" "}
            is <code>None</code>, falls back to the matching tileset animation;
            returns <code>None</code> only when neither the object nor its
            tileset defines an animation. The <code>render_scale</code>{" "}
            parameter scales both the frame surfaces and their dimensions in the
            returned dict. If omitted, it uses the map’s <code>render_scale</code>. Access frames via <code>anim_data["frames"]</code>.
            Playback (speed, loop, <code>random_start_times</code> hash) is
            user-side.
          </p>
        </Entry>
      </Group>
      <Group title="Nodes, TMX, objects">
        <Entry name="parse_nodes_dict / parse_nodes_file / ParsedNode / AreaNode / ParticleEmitterNode(parsed, render_scale=1.0)">
          <p>
            Parses editor node data (e.g. particle emitters placed in the map).
            Both wrappers expose <code>rect</code>, scaled by{" "}
            <code>render_scale</code>; <code>AreaNode</code> keeps the node's{" "}
            <code>properties</code>, while <code>ParticleEmitterNode</code>{" "}
            exposes <code>config</code> (parsed particle settings) plus{" "}
            <code>system_id</code> and <code>source</code>.{" "}
            <code>TilemapData.load()</code> passes the map scale automatically;
            direct construction defaults to <code>1.0</code>. See{" "}
            <a href="/json">JSON Formats</a> for a real example.
          </p>
        </Entry>
        <Entry name="parse_tmx_file / parse_tsx_file / TmxParseError">
          <p>
            Tiled TMX/TSX converter: bridge maps made in Tiled into the same
            parsed structures.
          </p>
        </Entry>
        <Entry name="load_map_objects / MapObject">
          <p>
            <code>MapObject</code> is the body used by polygon solids: it keeps
            its own shapes instead of relying on <code>Body</code>, which only
            accepts primitives. Use this one for polygon bodies.
          </p>
        </Entry>
      </Group>

      <h2 id="shapes">Shapes &amp; Collision Data</h2>
      <Group title="Primitive shapes">
        <Entry name="RectangleShape(width, height, offset=(0,0))">
          <p>
            Box. <code>(x, y)</code> anchor is top-left plus offset. Only
            primitive shapes are accepted on <code>Body</code>.{" "}
            <code>scaled()</code> multiplies size and offset;{" "}
            <code>inflated(amount)</code> grows size around the center.
          </p>
        </Entry>
        <Entry name="CircleShape(radius, offset=(0,0))">
          <p>
            Disc. <code>(x, y)</code> anchor is the center plus offset.{" "}
            <code>scaled()</code> multiplies radius and offset;{" "}
            <code>inflated(amount)</code> grows the radius.
          </p>
        </Entry>
        <Entry name="CapsuleShape(radius, height, offset=(0,0))">
          <p>
            Vertical capsule: two circles <code>height</code> apart. Full
            collision against every shape type. <code>scaled()</code>{" "}
            multiplies all fields; <code>inflated(amount)</code> grows the
            radius.
          </p>
        </Entry>
        <Entry name="CollisionPolygon(vertices, one_way=False)">
          <p>
            Tile/object polygon. <code>transform(tile_x, tile_y, scale)</code>{" "}
            moves it to world space; <code>is_valid()</code> requires ≥ 3
            vertices. <code>one_way=True</code> = platform pass-through from
            below (platformer movement passes through from below).{" "}
            <code>inflated(amount)</code> pushes vertices along averaged edge
            normals.
          </p>
        </Entry>
      </Group>
      <Group title="Collision containers">
        <Entry name="TilesetCollision(tileset_name, tile_size, tiles)">
          <p>
            Per-tile-id polygons. <code>has_collision(tile_id)</code>,{" "}
            <code>get_world_shapes(tile_id, x, y, scale)</code>, and{" "}
            <code>merge(collisions, firstgids)</code> for multi-tileset maps.
          </p>
        </Entry>
        <Entry name="TileCollisionData(tile_id, shapes)">
          <p>
            One tile's polygons; <code>has_collision()</code>.
          </p>
        </Entry>
        <Entry name="CharacterCollision(name, shape, properties, collision_layer, collision_mask)">
          <p>
            A sprite's single shape, authored in the editor. Feed it to your
            sprite at spawn.
          </p>
        </Entry>
        <Entry name="ObjectCollisionData / ObjectCollisionRegionData">
          <p>
            Region-based polygon paint. <code>get_region(id)</code>, per-region
            layer/mask.
          </p>
        </Entry>
        <Entry name="CharacterHitboxes(name, clips, frame_size)">
          <p>
            Parsed detection windows (<code>&lt;name&gt;.hitbox.json</code>):{" "}
            <code>windows_at(clip, frame)</code> and{" "}
            <code>hull_aabb(clip)</code>. <code>frame_size</code> is the
            render-scaled atlas cell size. <code>frame_size_at(clip, frame)</code>{" "}
            includes the selected frame’s cell span and provides the flip pivot. See{" "}
            <Link to="/hitboxes#flipping-scale">Frame Hitboxes guide</Link>.
          </p>
        </Entry>
        <Entry name="ClipHitboxes / HitWindow">
          <p>
            One clip's windows, and one window: inclusive positional{" "}
            <code>frames</code>, convex <code>shapes</code>, layer/mask,{" "}
            <code>properties</code>. Multi-shape windows are all tested; the
            window id keys hit-once attribution.
          </p>
        </Entry>
        <Entry name="CollisionCache">
          <p>
            Loads and caches collision JSON:{" "}
            <code>get_tileset_collision(path)</code>,{" "}
            <code>get_character_collision</code>,{" "}
            <code>get_object_collision</code>;{" "}
            <code>clear_collision_cache()</code> to drop it. Also the
            module-level <code>load_*</code> and <code>parse_*_collision</code>{" "}
            functions.
          </p>
        </Entry>
      </Group>

      <h2 id="movement">Movement: CollisionRunner</h2>
      <p>
        Full treatment on the <a href="/runner">CollisionRunner guide</a>.
        Here's the surface:
      </p>
      <Group title="Construction">
        <Entry name="from_game_type(game_type, tile_size=(32,32), strict=False, render_scale=1.0)">
          <p>
            'platformer' | 'topdown' | 'rpg' presets; see the guide's table.
            Unknown names raise <code>ValueError</code>.
          </p>
        </Entry>
        <Entry name="from_world(world, game_type='platformer', strict=False)">
          <p>
            Preset + attach in one call. The world's <code>tile_size</code>/
            <code>render_scale</code> are adopted.
          </p>
        </Entry>
        <Entry name="attach(world) / detach()">
          <p>
            Bind or unbind a <code>PhysicsWorld</code>. Attach once; pass{" "}
            <code>None, None</code> for tile args afterwards.
          </p>
        </Entry>
      </Group>
      <Group title="Movement">
        <Entry name="move_and_slide(sprite, tileset, tiles, delta_x, delta_y, slope_slide=False, world=None)">
          <p>
            Displacement + wall sliding. No gravity, never reads{" "}
            <code>vx/vy</code>. Fast path tries the full move first.
          </p>
        </Entry>
        <Entry name="move_rpg(sprite, tileset, tiles, delta_x, delta_y, world=None)">
          <p>
            Displacement + full blocking. No sliding: a diagonal into a corner
            stops both axes.
          </p>
        </Entry>
        <Entry name="move_grounded(sprite, tileset, tiles, dt, velocity=None, world=None, one_way='solid')">
          <p>
            Gravity + landing. <code>velocity=(vx, vy)</code> skips gravity.
            Ledge detection when the sprite was grounded.{" "}
            <code>one_way=&quot;directional&quot;</code> lets horizontal and
            upward movement pass through one-way platforms while falling
            still lands from above.
          </p>
        </Entry>
        <Entry name="move_platformer(sprite, tileset, tiles, dt, input_x=0.0, jump_pressed=False, velocity=None, world=None)">
          <p>Gravity, jump, step-up, one-way platforms, ground snapping.</p>
        </Entry>
        <Entry name="move_platformer_with_slide(...) → same shape">
          <p>
            Slope-aware: walks polygon floor surfaces within{" "}
            <code>max_walk_angle</code>.
          </p>
          <p>
            When the result is grounded, <code>ground_tile</code> holds the cell
            coords and <code>ground_tile_id</code> the id of the winning
            support tile (<code>None</code> when airborne, standing on a
            physics body, or after a landing that selected no walkable
            support — <code>on_ground</code> may read <code>True</code> while
            both stay <code>None</code>). Tileset-collision custom properties survive parse on{" "}
            <code>resolve_collision(gid).properties</code>, e.g. a per-tile{" "}
            <code>surface</code> marker for gear/conveyor drift.
          </p>
        </Entry>
        <Entry name="move(sprite, tileset, tiles, delta_x, delta_y, dt, **kwargs)">
          <p>
            Dispatches on <code>self.mode</code>{" "}
            (SLIDE/PLATFORMER/RPG/GROUNDED), convenient for one generic call.
          </p>
        </Entry>
      </Group>
      <Group title="Queries & config">
        <Entry name="get_tile_at(world_x, world_y) / get_tile_shapes / get_nearby_tile_shapes">
          <p>World-space queries without moving anything.</p>
        </Entry>
        <Entry name="validate_config(strict=None)">
          <p>
            Range and consistency checks; called by presets. See the guide's
            validation section.
          </p>
        </Entry>
        <Entry name="CollisionResult">
          <p>
            <code>
              collided, final_x, final_y, hit_wall_x, hit_wall_y, hit_ceiling,
              on_ground, slide_vector, ground_angle, ground_normal, ground_tile,
              ground_tile_id
            </code>
            . On <code>move_platformer_with_slide</code>,{" "}
            <code>ground_angle</code>/<code>ground_normal</code> report the
            supporting surface, and <code>ground_tile</code>/{" "}
            <code>ground_tile_id</code> name the winning support cell and
            stored id when a tile provides it; all four may be{" "}
            <code>None</code> even while <code>on_ground</code> is{" "}
            <code>True</code>.
          </p>
        </Entry>
        <Entry name="MovementMode">
          <p>
            Enum: <code>SLIDE</code>, <code>PLATFORMER</code>, <code>RPG</code>,{" "}
            <code>GROUNDED</code> (moves via <code>move_grounded</code>;
            reachable through the raw{" "}
            <code>CollisionRunner(tile_size, mode=...)</code> constructor, not
            through the <code>from_game_type</code> presets).
          </p>
        </Entry>
      </Group>

      <h2 id="world">Physics World &amp; Bodies</h2>
      <Group title="PhysicsWorld">
        <Entry name="PhysicsWorld(tile_map, tileset_collision, tile_size=(32,32), render_scale=1.0)">
          <p>
            The space. A <code>tile_map</code> without{" "}
            <code>tileset_collision</code> raises <code>ValueError</code>.
          </p>
        </Entry>
        <Entry name="from_map(tilemap_data, tileset_collision, *, exclude_layers=None, use_gids=False, collision_tileset=None)">
          <p>
            Build from a loaded map; adopts the map's grid geometry. With{" "}
            <code>use_gids=True</code>, the collision owner is the named{" "}
            <code>collision_tileset=</code> map stem, or the only tile
            tileset when there is exactly one; otherwise lookups fall back
            to literal ids (a total miss warns).
          </p>
        </Entry>
        <Entry name="add_body / remove_body / clear_bodies">
          <p>
            Body management. Duplicate <code>add_body</code> is a no-op;
            removing an absent body raises <code>ValueError</code>.
          </p>
        </Entry>
        <Entry name="collides_with_body(sprite) → Body | None">
          <p>
            First overlapping body in insertion order, self excluded, after
            layer/mask checks. Bodies are always solid both ways.
          </p>
        </Entry>
        <Entry name="__contains__ / __len__">
          <p>
            <code>body in world</code>, <code>len(world)</code>.
          </p>
        </Entry>
        <Entry name="tile_ids_at(cell) / tile_entries_at(cell) / resolve_collision(gid) / resolve_stack_entry(entry)">
          <p>
            Tile queries over the world's stacked tiles: stored gids for one
            cell, full (gid, flip) entries, and resolved collision data per
            gid or entry. Reverse lookup of a <code>CollisionResult
            .ground_tile_id</code>, returning <code>TileCollisionData</code>{" "}
            with its custom <code>properties</code>.
          </p>
        </Entry>
        <Entry name="iter_cell_ids(cell) / iter_cell_entries(cell) / flipped_data(base, flags, tile_size)">
          <p>
            Module-level helpers behind cell access and flip handling; shared
            by the runner and available for custom queries.
          </p>
        </Entry>
      </Group>
      <Group title="Body">
        <Entry name="Body(collision_shape, x=0, y=0, *, vx=0, vy=0, mode='static', collision_layer=1, collision_mask=0xFFFFFFFF, game_id='')">
          <p>
            A solid. Primitive shapes only (TypeError otherwise);{" "}
            <code>mode</code> in ('static', 'kinematic'): scripted velocity, no
            engine dynamics. <code>top_y_at(world_x)</code> and{" "}
            <code>as_polygon()</code> back the resolver's ground sampling and
            slide normals.
          </p>
        </Entry>
      </Group>
      <Group title="Protocols: what fields your sprite needs">
        <Entry name="ICollidable / ICollidableObject / ICollidableSprite / ICollidableView">
          <p>
            The field shapes the collision lanes accept.{" "}
            <code>ICollidable</code>: <code>x</code>, <code>y</code>,{" "}
            <code>collision_shape</code>, <code>collision_layer/mask</code>{" "}
            (<code>ICollidableObject</code> is an alias).{" "}
            <code>ICollidableSprite</code> adds <code>vx</code>,{" "}
            <code>vy</code>, <code>on_ground</code> for the physics modes.
            These are plain declarations, so a class may inherit them and
            assign the fields normally. <code>ICollidableView</code> is the
            read-only capability the detection manager and narrowphase
            consume: anything with these members satisfies it - plain
            attributes or read-only properties, and{" "}
            <code>collision_shape</code> may be <code>None</code>. A
            read-only delegate can satisfy the view without being registered
            as an object.
          </p>
        </Entry>
      </Group>

      <h2 id="render">Rendering &amp; Camera</h2>
      <Group title="TileLayerRenderer">
        <Entry name="TileLayerRenderer(data, *, include_hidden_layers=False)">
          <p>
            Draws the visible tile layers, chunk-culled (32×32 tiles per chunk).{" "}
            <code>
              render(target, camera_xy=(0,0), viewport_size=None, *,
              current_time_ms=None) → LayerRenderStats
            </code>
            . <code>warm_cache()</code> pre-bakes tile variants (then frees the
            source data). Respects layer <code>z_index</code>,{" "}
            <code>y_sort</code> and tileset animations.
          </p>
        </Entry>
        <Entry name="get_layer_dict() → dict">
          <p>
            Raw{" "}
            <code>
              {"{"}layer_id: TileLayer{"}"}
            </code>{" "}
            view of the layers the renderer draws — for debug readouts and
            custom layer iteration.
          </p>
        </Entry>
        <Entry name="LayerRenderStats">
          <p>
            <code>drawn_tiles, skipped_tiles, visible_layers</code>: your
            per-frame culling report.
          </p>
        </Entry>
      </Group>
      <Group title="Camera">
        <Entry name="Camera(viewport_width, viewport_height, mode='centered')">
          <p>
            <code>'centered'</code> keeps the target centered;{" "}
            <code>'deadzone'</code> only moves when the target exits a box.{" "}
            <code>follow(target)</code> (needs x, y, collision_shape),{" "}
            <code>update(dt)</code>, <code>offset</code>,{" "}
            <code>shake(duration, intensity)</code>, <code>lerp_speed</code>,{" "}
            <code>bounds</code>.
          </p>
        </Entry>
        <Entry name="Camera.set_bounds(min_x, min_y, max_x, max_y) / set_bounds_from_map(tilemap_data)">
          <p>
            Clamp the camera to a world rectangle; four world-space
            coordinates, or a map-sized rect derived from the tilemap data.
          </p>
        </Entry>
      </Group>

      <h2 id="animation">Animation System</h2>
      <Group title="AnimationPlayer">
        <Entry name="SpriteAnimationSet.load(json_path, *, spritesheet_path=None, extra_search_base=None, render_scale=1.0)">
          <p>
            Loads an animation JSON + spritesheet into one object.{" "}
            <code>render_scale</code> scales the spritesheet and its atlas grid
            (<code>tile_size</code>, <code>grid_offset</code>) so frames render
            at a different resolution; values must be finite and &gt; 0, and
            scales that produce zero-sized or non-fitting cells raise{" "}
            <code>ValueError</code>. <code>get_image(variant_id)</code>,{" "}
            <code>get_content_bounds(clip_name)</code>.
          </p>
        </Entry>
        <Entry name="AnimationPlayer(animation_set, animation_name)">
          <p>
            Frame clock: <code>update(dt_ms)</code>,{" "}
            <code>get_current_image()</code>, <code>reset()</code>,{" "}
            <code>finished</code>, <code>frame_index</code>. Uses per-frame
            durations and <code>loop</code>.
          </p>
        </Entry>
        <Entry name="AnimationClip / AnimationFrame / AnimationLibrary / AnimationMarker + parse_animation_dict / parse_animation_file / parse_animation_json">
          <p>
            Parsed animation data. <code>AnimationParseError</code> for bad
            files.
          </p>
        </Entry>
      </Group>

      <h2 id="particles">Particle System</h2>
      <Group title="Fields & systems">
        <Entry name="ParticleField(area, *, profile=None, shape='fog', color=(200,205,215), alpha=14, global_alpha=1.0, density=1.0, direction=0 | 'random', speed=(6,14), size=(70,120), spread=30, layers=1, quality='medium'|'low'|'high', ground_bias=True, render_scale=1.0, blend=0) / FOG_PROFILE">
          <p>
            High-level continuous field helper. Builds wrapped fields
            internally, so users tune density, strength (
            <code>global_alpha</code>), color, motion and quality instead of
            particle internals. Layer tuning comes from a{" "}
            <code>FieldProfile</code> — plain data, e.g. the shipped{" "}
            <code>FOG_PROFILE</code>, which can be copied and adjusted for a
            custom mood. Profiles are immutable;{" "}
            <code>FOG_PROFILE.with_alpha(factor, name=None)</code> returns a
            scaled copy without touching the source. <code>blend</code> passes a
            pygame blend flag (e.g. <code>pygame.BLEND_RGBA_ADD</code> for
            additive particles, <code>pygame.BLEND_PREMULTIPLIED</code> for
            premultiplied tints); for scene glow, alpha-blend the field into a
            black RGB buffer and blit that with{" "}
            <code>pygame.BLEND_RGB_ADD</code>. Every parameter, its valid values
            and its meaning:{" "}
            <a href="/particles#field-params">
              the Particles parameter reference
            </a>
            .
          </p>
        </Entry>
        <Entry name="ParticleSystemConfig(particle_shape, spawn_rate, max_particles, lifetime_min/max, speed_min/max, direction, spread, start_color_r/g/b/a, end_color_r/g/b/a, alpha_fade, gravity_x, gravity_y, visual_scale=1.0)">
          <p>
            Low-level particle config and advanced option. Editor JSON defaults{" "}
            <code>visual_scale</code> to <code>4.0</code>; programmatic configs
            keep the historical pixel unit (<code>1.0</code>).{" "}
            <code>apply_render_scale(k)</code> remains an optional multiplier,
            not a required sync step. Parsed library systems also expose metadata
            fields <code>id</code> and <code>source</code>. Full example on the{" "}
            <a href="/particles">Particles</a> page.
          </p>
        </Entry>
        <Entry name="ParticleSystem(config) + ParticleRenderer / SpriteBatchRenderer / ParticleEmitter / ParticleEmitterNode">
          <p>
            The runtime: emitters spawn, fade, and batch-draw. Node-based
            emitters come from the map's node data; their{" "}
            <code>rect</code> is already scaled by <code>render_scale</code> and
            they expose <code>system_id</code> plus <code>source</code> from
            embedded <code>_source</code> metadata.{" "}
            <code>clear_texture_caches()</code> frees loaded textures.
          </p>
        </Entry>
        <Entry name="TilemapData.find_particle_emitters(*, name=None, system_id=None, node_id=None) / get_particle_emitter(...)">
          <p>
            Look up every matching emitter (AND filters) or exactly one.
            Duplicate names across libraries are allowed;{" "}
            <code>system_id</code> targets the authored preset and{" "}
            <code>node_id</code> one placed node. The existing{" "}
            <code>particle_emitters</code> list and first-match{" "}
            <code>next(...)</code> usage remain unchanged.
          </p>
        </Entry>
        <Entry name="parse_particle_dict / parse_particle_file / parse_particle_libraries / PARTICLE_SHAPES / EMISSION_SHAPES / ALPHA_FADE_MODES">
          <p>
            Parse configs from JSON and the accepted value sets.{" "}
            <code>parse_particle_libraries(data_root)</code> scans only{" "}
            <code>&lt;data_root&gt;/particles/*.particles.json</code>; parsed
            systems carry <code>id</code> and <code>source</code>.
          </p>
        </Entry>
      </Group>

      <h2 id="nav">Navigation &amp; Pathfinding</h2>
      <Group title="Pathfinding">
        <Entry name="NavGrid / Pathfinder / PathFollower">
          <p>
            NavGrid builds the walkable grid from a tile layer; Pathfinder
            computes a path; PathFollower moves an entity along it. Full
            example on the <a href="/pathfinding">Pathfinding</a> page and in{" "}
            <code>examples/rpg-pathfinding/main.py</code>.
          </p>
        </Entry>
        <Entry name="NavGrid.is_one_way(tx, ty) → bool">
          <p>
            True if the tile at <code>(tx, ty)</code> carries a one-way polygon.
            The pathfinding answer to "can I stand on it" — one-way tiles are
            walkable, solid tiles are walls.
          </p>
        </Entry>
      </Group>

      <h2 id="utils">Utilities &amp; Geometric Queries</h2>
      <Group title="Detection">
        <Entry name="check_collision(a, b) → CollisionHit | None">
          <p>
            Layer filter → AABB broadphase → narrowphase (deepest pair wins).
            Handles multi-shape objects.
          </p>
        </Entry>
        <Entry name="should_collide(a, b)">
          <p>
            Both sides must allow the pair:{" "}
            <code>(a_mask &amp; b_layer) and (b_mask &amp; a_layer)</code>.
          </p>
        </Entry>
        <Entry name="aabb_overlap / get_shape_aabb / get_shape_bounds">
          <p>
            Box math. <code>get_shape_bounds</code> backs the runner's tile
            queries.
          </p>
        </Entry>
        <Entry name="circle_vs_circle / rect_vs_rect / rect_vs_circle / polygon_vs_polygon / polygon_vs_rect / polygon_vs_circle / rect_vs_tilemap">
          <p>
            Standalone narrowphase tests, when you want collision without the
            runner.
          </p>
        </Entry>
        <Entry name="flip_character_shape(shape, sprite_size, *, flip_h=True, flip_v=False)">
          <p>
            Mirror a rect, circle, capsule or polygon character shape
            sprite-locally; the input is never mutated. Re-anchor the owner
            after flipping to keep it planted. In game code prefer{" "}
            <code>HitboxState</code>, which pivots on the selected frame’s dimensions and validates any
            supplied size.
          </p>
        </Entry>
        <Entry name="parse_character_hitboxes / load_character_hitboxes / get_cached_character_hitboxes">
          <p>
            Parse <code>&lt;name&gt;.hitbox.json</code> into{" "}
            <code>CharacterHitboxes</code> (file variant: missing file →{" "}
            <code>None</code>, unparsable file → raise; the cached variant is
            reused only for the same path, <code>render_scale</code>, and{" "}
            <code>anim_library</code> instance - a different instance at the
            same path and scale is loaded and validated again). Passing{" "}
            <code>anim_library</code>{" "}
            validates clips and frame ranges, and verifies scale
            consistency: the library's <code>render_scale</code> must equal
            the parse's <code>render_scale</code>, otherwise{" "}
            <code>CollisionParseError</code> is raised at load time. A
            mismatched pairing would otherwise corrupt mirrored shapes
            during play.
          </p>
        </Entry>
        <Entry name="HitboxState">
          <p>
            Resolve the active window for <code>(clip, frame)</code> and
            mirror the shapes for facing; results are cached per key and
            parsed data is never mutated. Register the owner with{" "}
            <code>add_object(owner, hitbox_state=state)</code> (or call{" "}
            <code>attach_hitboxes(owner, state)</code> later; it raises if
            the owner is not managed). The manager tests the state beside
            the owner's body, removing the owner removes it, and hits report
            the state in <code>CollisionHit.hitbox_a</code> /{" "}
            <code>hitbox_b</code> (<code>via_hitbox</code> flags them;{" "}
            <code>resolve()</code> refuses them).{" "}
            <code>check_all_collisions(hit_once=True)</code> (and the same
            flag on the per-object queries) suppresses repeat attached-state
            hits for the same window and target. <code>sprite_size</code> is
            optional when frame dimensions are known; a value that disagrees
            with the selected frame’s dimensions raises an error. Pass{" "}
            <code>origin=(dx, dy)</code> to <code>sync</code> when the game
            anchors the animation frame somewhere other than the owner's
            <code>x</code>/<code>y</code>: it is applied after mirroring,
            cached with the resolved window, and keeps parsed shapes
            untouched.
          </p>
        </Entry>
        <Entry name="describe_tile_layer(tile_map, *, world=None, tileset=None, scale=None) → list[dict]">
          <p>
            Every placed tile shape of one stacked cell map, world-positioned
            with per-shape metadata. Each result is a dict whose{" "}
            <code>points</code> field is what you pass to{" "}
            <code>pygame.draw.polygon</code>. Needs{" "}
            <code>world=</code> or <code>tileset=</code> to resolve shapes.
          </p>
        </Entry>
        <Entry name="CollisionHit">
          <p>
            <code>resolve()</code>, <code>slide_velocity()</code>,{" "}
            <code>involves()</code>, <code>other()</code>: the object-collision
            lane's results. <code>hitbox_a</code> / <code>hitbox_b</code>{" "}
            carry the attached state that produced a side ({" "}
            <code>via_hitbox</code> is true for those hits, and{" "}
            <code>resolve()</code> raises because they are event-only).
          </p>
        </Entry>
      </Group>

      <h2 id="errors">Exceptions &amp; Error Handling</h2>
      <Group title="Raised by parsers and validators">
        <Entry name="MapParseError / CollisionParseError / AnimationParseError / TmxParseError">
          <p>
            All subclass <code>ValueError</code>. Parse failures give you the
            offending data plus the reason. The runner raises plain{" "}
            <code>ValueError</code> for config violations and invalid{" "}
            <code>game_type</code>.
          </p>
        </Entry>
      </Group>
    </div>
  );
}
