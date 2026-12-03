import { Link } from "react-router-dom";
import CodeBlock from "../components/CodeBlock";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";

type Card = {
  name: string;
  path: string;
  blurb: string;
  files: string[];
  run?: string;
};

const CARDS: Card[] = [
  {
    name: "physics-crate",
    path: "examples/physics-crate",
    blurb:
      "The canonical physics demo. Push kinematic crates across the floor; they block each other and the tile wall, and you can stand on them. This is the sliding box from the Physics guide.",
    files: ["main.py"],
    run: "python main.py",
  },
  {
    name: "platformer",
    path: "examples/platformer",
    blurb:
      "Full side-scroller: gravity, jump, player state machine, enemies, parallax-ready assets. Uses move_platformer with step-up and one-way platforms.",
    files: ["src/main.py", "src/entities/", "src/fsm/"],
  },
  {
    name: "platformer-with-slide",
    path: "examples/platformer-with-slide",
    blurb:
      "Slope-aware platformer built on move_platformer_with_slide: walks polygon floor surfaces, respects max_walk_angle, real tilemap-editor map + collision data.",
    files: ["src/game.py", "data/maps/map.json", "data/collision/"],
  },
  {
    name: "tiny-quest",
    path: "examples/tiny-quest",
    blurb:
      "A compact quest game: player entity, enemies, waterfalls, spikes, sounds. Shows character collision files wired to runtime sprites.",
    files: ["src/game.py", "src/entities/", "data/character_collision/"],
  },
  {
    name: "rpg-pathfinding",
    path: "examples/rpg-pathfinding",
    blurb:
      "RPG movement plus NavGrid / Pathfinder / PathFollower: an AI entity walks a computed path through the tile grid.",
    files: ["main.py"],
  },
  {
    name: "object-collision",
    path: "examples/object-collision",
    blurb:
      "The sprite-vs-sprite lane: character-vs-polygon and pair-comparison scripts over ObjectCollisionManager.",
    files: ["character-vs-polygon.py", "pair-comparison.py"],
  },
  {
    name: "particles",
    path: "examples/particles",
    blurb:
      "Particle system playground: emitters with shapes, color transitions, alpha fade, gravity, batch rendering. The full config lives in code.",
    files: ["src/main.py", "src/full.py", "data/map.json"],
  },
  {
    name: "game-example",
    path: "examples/game-example",
    blurb:
      "Minimal game shell with its own collision data, a clean base to fork.",
    files: ["data/collision/"],
  },
  {
    name: "comparison",
    path: "examples/comparison",
    blurb:
      "Benchmarks and measured trade-offs: broadphase naive-vs-spatial, AABB-vs-SAT, movement modes, culled-vs-chunked rendering, particle caching, spatial cell-size tuning.",
    files: [
      "collision-move-modes.py",
      "collision-aabb-vs-sat.py",
      "broadphase-naive-vs-spatial.py",
      "spatial-cell-size-tuning.py",
      "rendering-naive-vs-culled.py",
      "rendering-culled-vs-chunked.py",
      "particle-naive-vs-cached.py",
      "movement-naive-vs-parser.py",
    ],
  },
];

const TOC: TocItem[] = [
  { id: "status", label: "Example Status & Verification Table" },
  { id: "full", label: "Featured End-to-End Examples" },
  { id: "all", label: "All Repository Examples" },
];

export default function Examples() {
  return (
    <div className="content">
      <h1>Example Demonstrations</h1>
      <p>
        Standalone example projects demonstrating tilemap-parser features,
        movement modes, camera follow systems, and performance benchmarks.
      </p>

      <PageMeta
        kind="Reference"
        requires="6.1.0"
        scope="Repository example projects and verification status."
      />

      <Toc items={TOC} />

      <h2 id="status">Example Status &amp; Verification Table</h2>
      <p>
        Examples in the repository are pinned to specific release tags. The table
        below indicates verification status against the target release (<code>v6.1.0</code>):
      </p>
      <table>
        <thead>
          <tr>
            <th>Path</th>
            <th>Demonstrates</th>
            <th>Target Tag</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>examples/physics-crate</code></td>
            <td>Kinematic crate pushing &amp; stack collision</td>
            <td><code>v6.1.0</code></td>
            <td><span className="text-teal">runnable</span></td>
          </tr>
          <tr>
            <td><code>examples/platformer</code></td>
            <td>Platformer jump, gravity &amp; one-way ledges</td>
            <td><code>v6.1.0</code></td>
            <td><span className="text-teal">runnable</span></td>
          </tr>
          <tr>
            <td><code>examples/platformer-with-slide</code></td>
            <td>Polygon slopes &amp; angle limits</td>
            <td><code>v6.1.0</code></td>
            <td><span className="text-teal">runnable</span></td>
          </tr>
          <tr>
            <td><code>examples/tiny-quest</code></td>
            <td>Top-down quest, entities &amp; character collision</td>
            <td><code>v6.1.0</code></td>
            <td><span className="text-teal">runnable</span></td>
          </tr>
          <tr>
            <td><code>examples/rpg-pathfinding</code></td>
            <td>NavGrid A* pathfinding &amp; path follower</td>
            <td><code>v6.1.0</code></td>
            <td><span className="text-teal">runnable</span></td>
          </tr>
          <tr>
            <td><code>examples/object-collision</code></td>
            <td>Sprite-vs-sprite SAT broadphase and resolution</td>
            <td><code>v6.1.0</code></td>
            <td><span className="text-teal">runnable</span></td>
          </tr>
          <tr>
            <td><code>examples/particles</code></td>
            <td>Particle emitters, alpha fade &amp; batch rendering</td>
            <td><code>v6.1.0</code></td>
            <td><span className="text-teal">runnable</span></td>
          </tr>
          <tr>
            <td><code>examples/comparison</code></td>
            <td>Algorithmic benchmarks &amp; spatial tuning</td>
            <td><code>v6.1.0</code></td>
            <td><span className="text-amber">best-effort</span></td>
          </tr>
          <tr>
            <td><code>examples/game-example</code></td>
            <td>Minimal starter project template</td>
            <td><code>v6.0.0</code></td>
            <td><span className="text-mute">archived</span></td>
          </tr>
        </tbody>
      </table>

      <CodeBlock
        title="terminal"
        language="bash"
        code={`git clone https://github.com/FluffyBrudy/tilemap-parser
cd tilemap-parser
pip install -e .
cd examples/physics-crate
python main.py`}
      />

      <h2 id="full">Featured End-to-End Examples</h2>
      <p>
        Three annotated, complete programs with full source listings embedded in
        the documentation:
      </p>
      <div className="grid gap-4 md:grid-cols-2">
        <Link
          to="/examples/full-physics-world"
          className="panel flex flex-col p-4 hover:border-teal"
        >
          <h3 className="m-0">full-physics-world</h3>
          <p className="m-0 mt-2 flex-1 text-[14px]">
            The full engine assembled: animated player, pushable kinematic crates,
            one-way platforms, and bodies across layers.
          </p>
          <div className="mt-3 border-t-2 border-line pt-2">
            <div className="font-pixel mb-1 text-[8px] text-mute">FILES</div>
            <code className="block text-[12px] text-mute">
              main.py world.py player.py crate.py
            </code>
            <div className="mt-2 font-mono text-[12px] text-amber">
              {">"} python main.py
            </div>
          </div>
        </Link>
        <Link
          to="/examples/full-collision"
          className="panel flex flex-col p-4 hover:border-teal"
        >
          <h3 className="m-0">full-collision</h3>
          <p className="m-0 mt-2 flex-1 text-[14px]">
            A single-file copy-and-fill template: tiles, bodies, and a
            move_platformer player in one script.
          </p>
          <div className="mt-3 border-t-2 border-line pt-2">
            <div className="font-pixel mb-1 text-[8px] text-mute">FILES</div>
            <code className="block text-[12px] text-mute">main.py</code>
            <div className="mt-2 font-mono text-[12px] text-amber">
              {">"} python main.py
            </div>
          </div>
        </Link>
        <Link
          to="/examples/full-pathfinding"
          className="panel flex flex-col p-4 hover:border-teal"
        >
          <h3 className="m-0">full-pathfinding</h3>
          <p className="m-0 mt-2 flex-1 text-[14px]">
            Interactive click-to-move pathfinding: NavGrid, Pathfinder, and
            PathFollower.
          </p>
          <div className="mt-3 border-t-2 border-line pt-2">
            <div className="font-pixel mb-1 text-[8px] text-mute">FILES</div>
            <code className="block text-[12px] text-mute">main.py</code>
            <div className="mt-2 font-mono text-[12px] text-amber">
              {">"} python main.py
            </div>
          </div>
        </Link>
      </div>

      <h2 id="all">All Repository Examples</h2>
      <div className="grid gap-4 md:grid-cols-2 mt-4">
        {CARDS.map((card) => (
          <div key={card.name} className="panel flex flex-col p-4">
            <h3 className="m-0">{card.name}</h3>
            <p className="m-0 mt-2 flex-1 text-[14px] text-mute">{card.blurb}</p>
            <div className="mt-3 border-t-2 border-line pt-2">
              <div className="font-pixel mb-1 text-[8px] text-mute">PATH</div>
              <code className="block text-[12px] text-text">{card.path}</code>
              {card.run && (
                <div className="mt-2 font-mono text-[12px] text-amber">
                  {">"} {card.run}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
