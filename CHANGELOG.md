# Changelog

## 6.1.1 — 2026-12-06

### Added

- Particle libraries carry a stable short `id`; parsed systems expose `id` and `source` (library file stem), and emitter nodes expose `system_id` from the node's `_source` metadata.
- `parse_particle_libraries(data_root)` scans only `<data_root>/particles/*.particles.json`, so duplicate names across libraries stay distinguishable.
- `TilemapData.find_particle_emitters(name=..., system_id=..., node_id=...)` returns every matching placement (AND filters); `get_particle_emitter(...)` raises `LookupError` unless exactly one matches. Existing `next(...)` over `particle_emitters` keeps first-match behavior.

### Changed

- Node sidecars are v2 only. Legacy `version: 1` files are read with v2 semantics (all four edges are map units), so old sidecars at `render_scale > 1` should be re-saved in the editor. Bundled example sidecars were upgraded, and the `tiny-quest` demo was removed because it depended on the pre-render-scale v1 layout.

### Fixed

- Particle emitter node rects apply the map `render_scale` like area nodes, so `load_map(..., render_scale_override=...)` places and sizes emitters in world pixels automatically; scaling the rect again in game code double-transforms it.
- Wrapped particles use the displayed sprite size (`visual_scale`) for wrap bounds, so scaled sprites wrap only after their full extent leaves the area.
- `ParticleField` keeps each layer's effective coverage and quality on its config, so replacement fills match the initial fill instead of reverting to coverage `1.0`.
- Wrapped burst configs with `spawn_rate=0` are no longer repaired into a stream; the legacy field auto-set repair now requires the full `rect` + `alpha_fade="none"` signature.
- Particle `fog` and `smoke` textures use a soft radial falloff instead of a square/faceted silhouette, and scaled particles are resampled smoothly, matching the editor preview.
- Emission shapes accept `ring`, an annulus spawn that keeps a clear center; `fill_area` counts the ring band.
- Wrapped particles now expire and recycle instead of freezing at `max_particles`; field emitters top up to their coverage target each update, matching the editor preview.
- Field behavior is driven by `mode="field"` rather than the `wrap` + zero-spawn values, and legacy configs with that signature but another mode are repaired on load.
- `alpha_fade="none"` softens spawn/death edges, so fog and smoke fade in and out instead of popping.
- Particle sprites keep their true on-screen size instead of snapping to 8-pixel buckets, so small particles no longer collapse to 1×1 specks or jump straight to 8×8; the runtime now matches the editor preview's smooth scaling.
- Particle configs carry a `visual_scale` (JSON default `4.0`), so editor-authored effects render at the particle editor's 100% size without calling `apply_render_scale`. Programmatic configs keep the pixel unit (`1.0`); `apply_render_scale` remains an optional user multiplier.

## 6.1.0 — 2026-12-02

### Added

- Sprite-animation frames accept an optional cell span (`"span": [w, h]`), so one atlas can contain mixed-size frames without changing its grid cell size.
- Object animations accept `frame_regions` and `frame_span` for explicit multi-cell atlas crops.
- Frame-data hitboxes attach to owners through `CharacterHitboxes` / `HitboxState`, with per-object queries, atomic add-and-attach, hit-once tracking, and cache entries bound to the animation library.

### Fixed

- Hitboxes mirror across multi-cell animation frames using the selected frame's full atlas region; invalid hitbox geometry is rejected and hit-once state refreshes on reactivation.

### Compatibility

- Existing animation files remain 1×1 by default. Older parsers ignore the new JSON keys and render the frame's top-left cell.
- Tile-layer `.tanim` clips still animate one cell per frame; multi-cell tile clips are deferred.

## 6.0.1 — 2026-11-12

### Docs

- Webdocs: technical prose restated in a consistent formal style (contractions, colloquialisms and slang removed); headings, UI labels and code behavior are unchanged.
- Webdocs: full-text site search. The prerender script writes `dist/search-index.json` per section; a `SearchModal` (Ctrl+K or `/`, plus a header button) loads the index lazily and jumps to the matched section. The dev server serves the same endpoint, building the index in the background on first use, so search also works during development.
- Webdocs: the animations material is split — "Animation Basics" (sprites), new "Object Animations" sub-page, and the existing Tile Clips page.
- Webdocs: new Cookbook page with verified one-liner recipes (object properties by id, placed tile properties, layer lookup, object surfaces, collision tile properties, world tile lookups). Each recipe lives in `webdocs/src/snippets/cookbook.json` and is executed in `tests/test_docs_snippets.py` against a generated fixture, so stale examples fail tests.
- API Reference: added the tile-identity fields on `CollisionResult`, `PhysicsWorld` tile queries (`tile_ids_at`, `resolve_collision`, ...), `Camera.set_bounds*`, `flip_character_shape`, and `describe_tile_layer`.

### Added

- `GroundInfo` records the tile that provides the winning support: `tile_x` / `tile_y` (cell coordinates) and `tile_id` (gid as stored in the cell). `move_platformer_with_slide()` mirrors these on `CollisionResult` as `ground_tile` / `ground_tile_id`; both remain `None` while the sprite is airborne or supported by a physics body, which keeps the conservative flat reading. Determining which tile the player stands on no longer requires manual cell lookups across layers.
- `TileCollisionData.properties` preserves custom tile properties from the tileset collision file verbatim (retained through `TilesetCollision.merge()` and flipped copies), so per-tile behavior markers such as a `surface` value for gear or conveyor drift are readable directly at `resolve_collision(gid).properties`; map-side properties remain on `ParsedTileset.tile_properties`.

## 6.0.0 — 2026-10-09 (BREAKING)

### Added

- `flip_character_shape(shape, sprite_size, flip_h=True, flip_v=False)` mirrors rect, circle, capsule and polygon character shapes. Input is never mutated. Re-anchor the owner after flipping to keep it planted.
- `PhysicsWorld.tile_ids_at()`, `tile_entries_at()`, `resolve_stack_entry()`, `iter_cell_data()` and `cell_has_collision()`, plus top level `StackEntry`, `TileCell`, `TileMap`, `FLIP_H/V/D`, `flip_flags`, `flip_vertices`, `flipped_data`, `iter_cell_entries` and `iter_cell_ids`.
- `ParsedLayer.collision_enabled` (default True) excludes whole layers from physics. `exclude_layers` still works.
- `TilemapData.get_image_layer_surface()` and `get_image_layer_surfaces()`, both defaulting to `include_hidden=False`.
- `TilemapData.get_placed_image_layer_surface(layer, render_scale=1.0)` composes the base image plus placements into one caller owned surface.
- Add collision debug data helpers.
- `describe_tile_layer()` returns every placed tile shape world-positioned with per-shape metadata, ready to feed `pygame.draw.polygon`.
- `RectangleShape` / `CircleShape` / `CapsuleShape` / `CollisionPolygon` grow with `inflated(amount)` (uniform, center-fixed, returns a copy; negative amounts shrink floored at zero).
- `move_grounded()` accepts `one_way="solid"` (default) or `"directional"`: directional lets horizontal and upward movement pass through one-way platforms while falling still lands when approaching from above.
- `Camera.set_bounds()` / `Camera.set_bounds_from_map()` clamp the camera to a world rect (map-sized, offset-aware); small worlds center instead of pinning to an edge.
- `PhysicsWorld.from_map()` accepts `collision_tileset="stem"` to name a renamed skin's map tileset as the GID collision owner explicitly (typo warns); a miss that resolves nothing now warns instead of silently falling through floors.
- `load_map()` / `TilemapData.load()` accept `tileset_surfaces={stem|index: Surface}` to reskin a tileset sheet without renaming files; replacement size is checked exactly (raw pixels, no scaling involved) and used variants must fit its grid.
- Rapid `trigger_burst()` calls queue in trigger order instead of discarding pending pops; flipped-tile collision now uses the collision tileset size on every path.
- `load_map()` / `TilemapData.load()` accept `offset_tiles=(ox, oy)` (tile units, default `(0, 0)`) with `offset_x=` / `offset_y=` overrides. Shifts tiles, objects, image rects/placements, nodes, `map_size`, `scroll` together; world-px origin is exposed as `TilemapData.origin_offset` / `TilemapData.tile_offset`.

### Breaking

- GID routing no longer stem-matches filenames: `from_map(..., use_gids=True)` routes by explicit `collision_tileset=` on multi-tileset maps (single tile tileset resolves automatically), falling back to literal ids otherwise. Multi-tileset callers relying on filename matching must pass the owner stem.
- Overlapping layers no longer overwrite each other. Every layer contributes its entry at a cell.
- Tile flips (`flip_h/v/d`) now apply to collision polygons and rendered surfaces. They were parsed but ignored before.
- `TileCollisionData` accepts `collision_layer` (default 1) and `collision_mask` (default all) from tile entry properties. `NavGrid` accepts `collision_mask`. `rect_vs_tilemap` accepts `collision_mask=None` for unfiltered queries.
- `ICollidable` requires `x`, `y`, `collision_shape`, `collision_layer` and `collision_mask`. Missing members raise `TypeError` at first use. `ICollidableSprite` extends it with motion state. `ICollidableObject` stays as an alias. New `SpriteShape` alias covers rect, circle and capsule shapes.
- `TileLayerRenderer.render()` draws tiles only. The `extra_objects` path is removed. Draw object surfaces from `get_object_surfaces()` in caller order with your own viewport culling.
- `load_map_objects()` defaults to `require_collision=False`, so visual only objects are included. Check `has_collision` before adding objects to the physics manager. The manager refuses shapeless objects with a warning, and `check_collision` returns None for shapeless pairs.
- `get_object_surface()` returns the single rect the editor paints, sized by area. Rects outside the sheet return None with a warning.
- Eager `background_layer` now skips hidden image layers.
- Removed `tilemap_parser.runtime.object_collision` and `tilemap_parser.runtime.tile_collision`. Import from `tilemap_parser.runtime.collision`, `tilemap_parser.runtime.movement` and `tilemap_parser.runtime.polygon_query`.
- `ParsedLayer` accepts `image_placements` (paint order) plus `next_placement_id`. Layers without the keys parse exactly as before.

### Migration

- Cells read by hand must handle entries. Use `iter_cell_entries(cell)` with `resolve_stack_entry(entry)`. Use `tile_ids_at(pos)` when flips do not matter. Hand built cells must nest entries, for example `((23, 1),)`.
- Multi-tileset `from_map(..., use_gids=True)` callers: pass the owning map tileset stem as `collision_tileset=`; single tile tileset maps need no change.
- Custom renderers should mirror tile surfaces per entry flags, transpose first, then h/v.
- User sprites and objects must set `collision_layer` and `collision_mask`. Library classes keep constructor defaults, so loader built objects are unaffected.
- Gate object physics on `has_collision`. Pass `include_hidden=True` to read hidden image layers.

### Fixed

- `move_grounded()` clears `on_ground` on uncollided upward motion (rising is airborne, not just falling), so externally-driven jumps no longer stick grounded with gravity suppressed.
- Animated tiles keep cell flip flags, including prewarmed cache variants.
- Non object tile properties (`null` or arrays) raise `CollisionParseError` instead of `AttributeError`.
- Origin normalization measures object and node areas in unscaled tile size, so objects, nodes and tiles shift together.

## 5.2.1 — 2026-09-11

### Added

- **Supporting ground geometry on `CollisionResult`** — `move_platformer_with_slide()` now reports `ground_angle: float | None` and `ground_normal: tuple | None`: the actual supporting polygon edge's orientation (`0.0` = flat, positive = rises toward `+X`, negative = falls toward `+X`; `None` = no walkable support such as airborne, jumping, steep, or ledge walk-off). Derived from the existing walkable-edge selection (`edge -> normal -> angle`, normal authoritative), so it stays correct for nearly-rectangular polygons with tilted edges. No movement semantics changed: `horizontal_speed`/`vx` remain world-X velocity. New `GroundInfo` type (`y`, `normal`, `angle`) backs the internal `_find_walkable_ground_info()` query, with `_find_walkable_ground_y()` delegating to it.

### Performance

- **Walkable ground query hoist** — `_find_walkable_ground_y()` now precomputes the polygon-constant centroid and world-space vertices once per polygon instead of per edge × foot-sample (identical expressions, verified bitwise-identical over 70k recorded input→output cases). ~21% faster on the query microbench; no API or behavior change.

## 5.2.0 — 2026-09-04

### Added

- **Background layer support** — `TilemapData.background_layer` automatically loads the first image layer from your map with `image_path`, `image_rect`, and `surface`. Additional image layers stay in `data.parsed.layers` for manual loading.
- **Object animation API** — `TilemapData.get_object_animation(obj, render_scale=1.0)` returns normalized animation data (`AnimData` dict) with frames as surfaces, metadata (`frame_duration_ms`, `loop`, `animation_mode`), and dimensions (`frame_w`, `frame_h`). When objects don't have per-object animation, it automatically falls back to the tileset's shared animation strip (e.g., all coins share one strip). Playback (elapsed time, frame selection, `random_start_times` desyncing) is user-side.

### Fixed

- **Tileset animation validation** — enforces `frame_count >= 1` and finite positive `frame_duration_ms` (matching object animation validation).
- **Background layer loading** — respects `skip_missing_images=False` and raises `MapParseError` after warning (consistent with tileset loading behavior).

### Documentation

- Clarified image layer eager-loading behavior: parser loads the first image layer into `background_layer`; additional layers remain in `data.parsed.layers`.
- Documented object animation: raw `obj.animation` dataclass vs normalized `get_object_animation()` dict, per-tileset fallback, and user-side playback requirements.

## 5.1.0 — 2026-08-25

### Updates
- GID range routing for single-grid collision files: `PhysicsWorld.from_map(..., use_gids=True)` captures each grid tileset's `firstgid`/`tile_count`/`stem` and `PhysicsWorld.resolve_collision()` / `has_collision_gid()` route global ids against that table, translating `tile_id - firstgid` only when the GID window belongs to the collision owner — decoration tilesets never alias into local keys (fixes false-solid `1813 - 90 = 1723` and silent miss for `firstgid != 0` where only a fraction of collidable tiles resolved)
- `CollisionRunner` (`get_tile_shapes`, `get_nearby_tile_shapes`), `move_platformer` and all `queries._resolve_tile_data` paths now resolve via the world when attached (literal fallback otherwise)
- `NavGrid` now accepts `gid_resolver` (pass `world.resolve_collision` for GID-routed maps) so walkability / one-way checks don't alias through decoration ids; `get_eroded_grid_for_size()` accepts `gid_resolver` and docs updated in `RunnerGuide` / `TechnicalNotes`

### Bug fixes
- `NavGrid` `clone()`/`erode()` now preserves `_gid_resolver` in `__slots__` (was dropped, breaking derived grids and raising `AttributeError` on `is_one_way`)
- `NavGrid.get_eroded_grid_for_size(cache=)` now keys by `(margin, resolver_is_literal)` to avoid literal/GID cache cross-contamination

## 5.0.4 — 2026-08-20

### Updates
- `render_scale` support: `SpriteAnimationSet.load()` scales the spritesheet grid, and `parse_character_collision()` / `load_character_collision()` scale character shapes via `render_scale`

### Bug fixes
- Fixed atlas cell addressing with fractional `render_scale` and nonzero `grid_offset` in `SpriteAnimationSet`: the grid column/row counts are now pinned from the original sheet, and scales that produce zero-sized or non-fitting cells are rejected at load
- `parse_character_collision` now rejects non-finite (`nan`, `inf`) and invalid (`0`, negatives, non-numeric) `render_scale` values with `CollisionParseError`
- `CollisionCache._character_cache` is now typed for `(path, render_scale)` tuple keys

## 5.0.3 — 2026-08-06

### Updates
- New `wrap` particle mode for continuous media (mist, snow, rain, dust): particles never die; exiting the emission area toroidally re-enters on the opposite side with exact offset, velocity, alpha, and size preserved. Combine with `emit_field()` + `spawn_rate=0` for a persistent, birth/death-free field
- New field ergonomics: `ParticleSystem.emit_field(coverage, x, y, w, h)` fills an area once with density expressed as dimensionless coverage, backed by `ParticleSystemConfig.count_for_coverage()` and shape-aware `fill_area()` (circle emitters use their inscribed disc). Contract errors name the exact fields to set (`wrap`, `spawn_rate`)
- New `ParticleField` high-level helper: continuous-effect dials (`density`, `global_alpha` strength scale 0-1, `direction`/`speed`, `color`, `quality` budget, `ground_bias`) over wrapped fields, with `set_area`/`set_density`/`set_motion` refills; `set_color` and `global_alpha` restyle existing layers in place without rebuilding. Layer tuning ships as plain data — `FieldProfile`/`FieldLayerSpec` with the validated `FOG_PROFILE` constant (copy and tweak for your own moods; `fog()` factory removed)
- `ParticleField` gains a `blend` knob passing pygame blend flags to every particle draw: `pygame.BLEND_RGBA_ADD` gives additive (glowing) particles, `pygame.BLEND_PREMULTIPLIED` premultiplies the tinted sprites for cleaner overlap compositing. Default stays plain alpha blending. For scene glow, draw the field into a black RGB buffer and blit it with `pygame.BLEND_RGB_ADD` — fog adds light to the scene instead of occluding it
- String enums are now typed: `ParticleSystemConfig` fields use `Literal` types (`particle_shape`/`emission_shape`/`alpha_fade`) and `ParticleField` uses `quality: Literal['low','medium','high']` and `shape: Literal[...]`. The aliases `EmissionShape`, `ParticleShape`, `AlphaFadeMode`, `FieldQuality` are exported from `tilemap_parser` for type checkers; valid values still live in `EMISSION_SHAPES`, `PARTICLE_SHAPES`, `ALPHA_FADE_MODES`
- `ParticleField` accepts `direction="random"` for omnidirectional drift (every sheet picks a random angle), hiding the low-level `direction < 0` sentinel behind a readable value. `set_motion(direction="random")` works too; unknown strings raise
- `FieldProfile.with_alpha(factor, name=None)` derives a new immutable profile with every layer alpha scaled (clamped 0-255) — author named variants like `FOG_PROFILE.with_alpha(0.5, name="mist")` without ever mutating the source profile. `global_alpha` remains the live strength control
- New `fog` particle shape: flat soft-edged square that tiles into continuous haze (no bright core, unlike `smoke`)
- New optional `fade_peak_alpha` config field: `fade_both` can now follow a smooth `0 -> peak -> 0` bell curve (e.g. fog), instead of peaking at the max of start/end alpha
- `fade_both` no longer forces alpha to 255 at mid-life; it peaks at `max(start_a, end_a)` (or `fade_peak_alpha` when set)

## 5.0.1 — 2026-08-05

### Major Features Added
- **Physics world and bodies**: `PhysicsWorld` (tile layer + bodies + one-way platforms), `Body` (static/kinematic modes, shape + collision layer/mask), world-bound movement via `CollisionRunner.attach()` / `from_world()`, `collides_with_body()`, `move_grounded()` and `MovementMode.GROUNDED`
- **Pathfinding**: `NavGrid`, `Pathfinder` (A*), `PathFollower`, and grid erosion for inflated walls
- **TMX/TSX tileset support** with a Tiled-format converter
- **Global id (gid) system** with flip flags aligned to the Tiled spec
- **Y-sort rendering**: depth-based draw order with `extra_objects`
- **Linear-scan one-vs-all collision queries** in `ObjectCollisionManager`

### Updates
- Object collision bridge: `load_map_objects()` with per-region layer/mask, object scaling, and non-collidable objects
- Collision protocols unified under `ICollidable`
- Track referenced tilesets per object layer
- Webdocs revamp: new site UI plus physics, pathfinding, and particle guides

### Bug fixes
- Tile rendering bound check in edge chunks
- Strict gid validation, multiline properties, Tiled flip-flag alignment
- Capsule polygon duplicate vertices, polygon-shaped sprite collision (`get_shape_bounds`), crate friction in examples, dead code removal

### Examples
- `full-physics-world`, `physics-crate`, `full-collision`, `full-pathfinding`

## 4.0.0 — 2026-07-11

### Major Features Added
- **Camera system**: New `Camera` class with centered or deadzone follow modes, lerp smoothing, screen-shake effects, and bounds clamping
- **Particle system**: Full particle system with configurable emitters, 8 particle shapes, color transitions, alpha fading, gravity, rotation, and batch rendering with `ParticleSystem`, `ParticleEmitter`, `ParticleRenderer`, and `SpriteBatchRenderer`
- **Chunked tile rendering**: `TileLayerRenderer` now uses chunk-based culling for efficient rendering of large maps
- **Render stats**: `LayerRenderStats` provides drawn/skipped tile counts and visible layer info for debugging

### New Utilities
- `clear_texture_caches()` to clear internal particle texture caches
- `parse_particle_file()` and `parse_particle_dict()` to load particle configs

### Updates
- Updated docs link from deepwiki to vercel

## 3.0.0 — 2026-05-18

### Major restructuring
- Reorganized flat package into subpackages: `parser/`, `runtime/`, `utils/`
- Broke up mixed modules: `animation.py` → parser + runtime, `collision.py` → parser + runtime
- Renamed `collision_runner.py` → `tile_collision.py`
- Moved collision loader functions into `parser/collision_loader.py` (cleaner I/O separation)

### New features
- **Capsule collision**: Full support across all shape pairs (capsule-vs-circle, capsule-vs-capsule, capsule-vs-rect, capsule-vs-polygon)
- **CollisionHit helpers**: `resolve()`, `involves(obj)`, `other(obj)` for ergonomic separation and queries
- **`should_collide()`** made public (aliased as `_should_collide` for backward compat)

### Bug fix
- Fixed `CollisionRunner._get_collision_normal_from_motion()` polygon centroid calculation: tile offset (`ox`/`oy`) was incorrectly divided by vertex count, causing all slide normals to be wrong and `slope_slide=True` to fully block instead of sliding

### API changes
- `ICollidableObject` protocol: `collision_layer` and `collision_mask` are now optional (accessed via `getattr` with defaults)
- `ObjectCollisionManager.check_object()`: more robust identity checks
- `check_collision()` now warns on unhandled shape pairs

### Internal
- Decoupled `CollisionRunner` from `CollisionCache` (cache removal was dead code)
- Geometry utilities now include AABB for `CapsuleShape`
- All geometry functions re-exported through `utils/__init__`

### Testing
- 15 new capsule collision tests
- 4 new CollisionHit helper tests
- All existing tests preserved (177 → 190 passing)

## 2.0.4 — earlier

### Fixes & improvements
- Added missing geometry functions to package `__all__` exports
- Improved documentation and webdocs
