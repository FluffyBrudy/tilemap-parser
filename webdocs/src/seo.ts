export const SITE_URL = "https://tilemap-parser-webdocs.netlify.app";

export const SITE_DESCRIPTION =
  "tilemap-parser documentation: 2D map parser and pygame-ce collision runtime for game developers.";

export type Seo = { title: string; description: string };

export const SEO: Record<string, Seo> = {
  "/": {
    title: "tilemap-parser — docs",
    description:
      "tilemap-parser loads, renders and simulates tilemap-editor maps in pygame: tile layers, collision, a movement runner and pathfinding.",
  },
  "/install": {
    title: "Installation — tilemap-parser docs",
    description:
      "pip install tilemap-parser. Python 3.10+, pygame-ce is the only dependency. Tilemap editor companion for authoring maps and collision files.",
  },
  "/quick-start": {
    title: "Quick Start — tilemap-parser docs",
    description:
      "The smallest working example: load a map, move a sprite against tiles and draw it, with CollisionRunner presets for platformer or top-down.",
  },
  "/mental-model": {
    title: "Mental Model — tilemap-parser docs",
    description:
      "Understand the core abstractions of tilemap-parser: maps, tilesets, layers, cells, GIDs, and how the world, runner, and manager divide responsibilities.",
  },
  "/map-parsing": {
    title: "Map Parsing & Rendering — tilemap-parser docs",
    description:
      "Load tilemap-editor JSON into TilemapData, render with TileLayerRenderer, and how layers, tilesets and scrapers work.",
  },
  "/physics": {
    title: "Physics World & Bodies — tilemap-parser docs",
    description:
      "How tilemap-parser splits collision into tiles, bodies and the movement runner: primitives, PhysicsWorld, layer/mask rules.",
  },
  "/runner": {
    title: "CollisionRunner — tilemap-parser docs",
    description:
      "Move modes and presets: move_and_slide, move_platformer, move_rpg, move_grounded — plus tunables and config validation.",
  },
  "/object-collision": {
    title: "Object Collision — tilemap-parser docs",
    description:
      "Sprite-vs-sprite contact detection separate from tile collision: ObjectCollisionManager, spatial grid tuning, layers and masks.",
  },
  "/hitboxes": {
    title: "Frame Hitboxes — tilemap-parser docs",
    description:
      "Author frame-accurate attack windows in JSON and sync them to animation playback using HitboxState for event-driven combat queries.",
  },
  "/animations": {
    title: "Sprite Animation — tilemap-parser docs",
    description:
      "Frame-based sprites: SpriteAnimationSet loads JSON + spritesheet, AnimationPlayer is the per-frame clock.",
  },
  "/animations/objects": {
    title: "Object Animations — tilemap-parser docs",
    description:
      "Animated map objects: ObjectAnimation data, get_object_animation playback, tileset fallback and start-time desync.",
  },
  "/animations/tile-clips": {
    title: "Tile Clips — tilemap-parser docs",
    description:
      "Sidecar tile animations: tanim clips, anim_clip assignment, renderer loading, precedence and fallbacks.",
  },
  "/camera": {
    title: "Camera — tilemap-parser docs",
    description:
      "Viewport offsets in pygame: centered or deadzone follow modes, lerp smoothing, bounds clamping and screen shake.",
  },
  "/particles": {
    title: "Particles — tilemap-parser docs",
    description:
      "Particle effects in pygame: one config per effect, one ParticleSystem per emitter; bursts, screen-wide snow, fog fields.",
  },
  "/pathfinding": {
    title: "Pathfinding — tilemap-parser docs",
    description:
      "Tile-grid A* over your collision layer: NavGrid, PathFinder and PathFollower for NPC movement.",
  },
  "/examples": {
    title: "Examples — tilemap-parser docs",
    description:
      "Standalone runnable examples: tiny quest, platformers, physics-world, collision, pathfinding, particles and comparisons.",
  },
  "/examples/full-physics-world": {
    title: "Full Physics World example — tilemap-parser docs",
    description:
      "Complete annotated physics world: bodies, kinematic crates, movement and drawing in one running example.",
  },
  "/examples/full-collision": {
    title: "Full Collision example — tilemap-parser docs",
    description:
      "Complete annotated collision demo: runner phases, movement modes and layers in one running example.",
  },
  "/examples/full-pathfinding": {
    title: "Full Pathfinding example — tilemap-parser docs",
    description:
      "Click-to-play maze: NavGrid, PathFinder and PathFollower wired into a running example.",
  },
  "/api": {
    title: "API Reference — tilemap-parser docs",
    description:
      "The practical index of tilemap-parser APIs, grouped by purpose: loading, tiles, collision, runner, world, rendering, particles.",
  },
  "/json": {
    title: "JSON Formats — tilemap-parser docs",
    description:
      "Real map, tileset, collision, node and particle JSON from the editor, and what the parser exposes from each.",
  },
  "/cookbook": {
    title: "Cookbook: Common Access Patterns — tilemap-parser docs",
    description:
      "Verified one-liner answers for frequent tilemap-parser questions: object properties by id, placed tile properties, gid lookups, layer access, ground tile identity.",
  },
  "/internals": {
    title: "Internals — tilemap-parser docs",
    description:
      "Edge conventions, scale rules, memory contracts, and performance facts of tilemap-parser, stated precisely.",
  },
  "/notes": {
    title: "Internals — tilemap-parser docs",
    description:
      "Edge conventions, scale rules, memory contracts, and performance facts of tilemap-parser, stated precisely.",
  },
  "/changelog": {
    title: "Changelog — tilemap-parser docs",
    description:
      "Complete version history and release notes for tilemap-parser.",
  },
  "/migration/v4-v5": {
    title: "Migrating from 4.x to 5.x — tilemap-parser docs",
    description:
      "Upgrade guide for projects moving from tilemap-parser 4.x to 5.x, introducing PhysicsWorld, bodies, and pathfinding.",
  },
  "/migration/v5-v6": {
    title: "Migrating from 5.x to 6.x — tilemap-parser docs",
    description:
      "Step-by-step upgrade guide for migrating games from 5.x to 6.x, including stacked cell entries and renderer extra_objects removal.",
  },
  "/migration/v7-preview": {
    title: "Migrating to 7.0 (Preview) — tilemap-parser docs",
    description:
      "Preview breaking changes in upcoming 7.0: mandatory GID-only worlds, elimination of local-variant tile maps, and new spatial query APIs.",
  },
  "/deprecations": {
    title: "Deprecations & Removals — tilemap-parser docs",
    description:
      "Complete status tracking of legacy behaviors, active deprecation schedules, and removed symbols across versions.",
  },
  "/pipeline": {
    title: "The Pipeline — tilemap-parser docs",
    description:
      "The whole flow in one script: load map, build PhysicsWorld, attach CollisionRunner, move a player, push a crate, draw.",
  },
};

export type SitemapRoute = { path: string; priority: string };

export const SITEMAP_ROUTES: SitemapRoute[] = [
  { path: "/", priority: "1.0" },
  { path: "/install", priority: "0.7" },
  { path: "/quick-start", priority: "0.9" },
  { path: "/mental-model", priority: "0.8" },
  { path: "/map-parsing", priority: "0.8" },
  { path: "/physics", priority: "0.8" },
  { path: "/runner", priority: "0.8" },
  { path: "/object-collision", priority: "0.8" },
  { path: "/hitboxes", priority: "0.9" },
  { path: "/animations", priority: "0.8" },
  { path: "/animations/objects", priority: "0.7" },
  { path: "/animations/tile-clips", priority: "0.7" },
  { path: "/camera", priority: "0.7" },
  { path: "/particles", priority: "0.7" },
  { path: "/pathfinding", priority: "0.8" },
  { path: "/examples", priority: "0.7" },
  { path: "/examples/full-physics-world", priority: "0.5" },
  { path: "/examples/full-collision", priority: "0.5" },
  { path: "/examples/full-pathfinding", priority: "0.5" },
  { path: "/api", priority: "0.9" },
  { path: "/json", priority: "0.8" },
  { path: "/cookbook", priority: "0.8" },
  { path: "/internals", priority: "0.6" },
  { path: "/changelog", priority: "0.6" },
  { path: "/migration/v4-v5", priority: "0.6" },
  { path: "/migration/v5-v6", priority: "0.7" },
  { path: "/migration/v7-preview", priority: "0.7" },
  { path: "/deprecations", priority: "0.6" },
  { path: "/pipeline", priority: "0.5" },
];
