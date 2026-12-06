export type NavItem = { to: string; label: string };
export type NavGroup = { title: string; items: NavItem[] };

export const NAV: NavGroup[] = [
  {
    title: "START",
    items: [
      { to: "/", label: "Home" },
      { to: "/install", label: "Installation" },
      { to: "/quick-start", label: "Quick Start" },
      { to: "/mental-model", label: "Mental Model" },
    ],
  },
  {
    title: "GUIDES",
    items: [
      { to: "/map-parsing", label: "Maps & Rendering" },
      { to: "/physics", label: "Physics World & Bodies" },
      { to: "/runner", label: "CollisionRunner" },
      { to: "/object-collision", label: "Object Collision" },
      { to: "/hitboxes", label: "Frame Hitboxes" },
      { to: "/animations", label: "Sprite Animation" },
      { to: "/animations/objects", label: "Object Animations" },
      { to: "/animations/tile-clips", label: "Tile Clips" },
      { to: "/camera", label: "Camera" },
      { to: "/particles", label: "Particles" },
      { to: "/pathfinding", label: "Pathfinding" },
    ],
  },
  {
    title: "EXAMPLES",
    items: [
      { to: "/examples", label: "Examples" },
      { to: "/examples/full-physics-world", label: "Full Physics World" },
      { to: "/examples/full-collision", label: "Full Collision" },
      { to: "/examples/full-pathfinding", label: "Full Pathfinding" },
    ],
  },
  {
    title: "REFERENCE",
    items: [
      { to: "/api", label: "API Reference" },
      { to: "/json", label: "JSON Formats" },
      { to: "/cookbook", label: "Cookbook" },
      { to: "/internals", label: "Internals" },
    ],
  },
  {
    title: "RELEASES",
    items: [
      { to: "/changelog", label: "Changelog" },
      { to: "/migration/v4-v5", label: "Migrating from 4.x" },
      { to: "/migration/v5-v6", label: "Migrating from 5.x" },
      { to: "/migration/v7-preview", label: "Migrating to 7.x (preview)" },
      { to: "/deprecations", label: "Deprecations & Removals" },
    ],
  },
];

export const FLAT: NavItem[] = NAV.flatMap((g) => g.items);
export const VERSION = "6.1.1";
export const REPO = "https://github.com/FluffyBrudy/tilemap-parser";
