import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";
import { Link } from "react-router-dom";
import { VERSION } from "../nav";

export default function Installation() {
  return (
    <div className="content">
      <h1>Installation</h1>
      <p>
        Install tilemap-parser and optional authoring tools in Python 3.10+.
      </p>

      <PageMeta
        kind="Tutorial"
        requires="6.1.0+"
        prereqs="Python 3.10+ (pygame-ce is installed automatically)"
        scope="Environment setup and package verification."
      />

      <CodeBlock title="terminal" code={`pip install tilemap-parser`} />

      <p>
        Current release is <strong>v{VERSION}</strong>. The package needs{" "}
        <strong>Python {">="} 3.10</strong> and pulls in{" "}
        <code>pygame-ce {">="} 2.5</code> automatically, the only dependency.
      </p>

      <h2 id="editor">Editor Companion (tilemap-editor)</h2>
      <p>
        Maps and collision files are authored in{" "}
        <a href="https://pypi.org/project/tilemap-editor/">tilemap-editor</a>;
        the parser reads its JSON directly.
      </p>
      <CodeBlock title="terminal" code={`pip install tilemap-editor`} />
      <p>
        The editor is not required to <em>use</em> the parser. You can
        hand-write a <code>map.json</code> and a <code>.collision.json</code>,
        but the editor is how the JSON formats stay consistent. See{" "}
        <Link to="/json">JSON Formats</Link>.
      </p>

      <h2 id="verify">Installation Verification</h2>
      <CodeBlock
        title="terminal"
        code={`python -c "import pygame; from tilemap_parser import load_map, PhysicsWorld, CollisionRunner; print('ok')"`}
      />

      <h2 id="venv">Virtual Environment Isolation</h2>
      <p>Dependencies can conflict. Keep them isolated:</p>
      <CodeBlock
        title="terminal"
        code={`python -m venv .venv
source .venv/bin/activate      # Windows: .venv\\Scripts\\activate
pip install tilemap-parser`}
      />

      <h2 id="examples">Running Example Projects</h2>
      <p>
        The examples live in the repository and import the source directly.
        Clone, install editable, run:
      </p>
      <CodeBlock
        title="terminal"
        code={`git clone https://github.com/FluffyBrudy/tilemap-parser
cd tilemap-parser
pip install -e .
cd examples/physics-crate
python main.py          # crates physics demo`}
      />

      <Callout kind="tip" title="Pygame Initialization Requirements">
        Runtime features that touch pygame surfaces (sprites, rendering,{" "}
        <code>SpriteAnimationSet.load</code>) need pygame initialized. Some
        entry points init it for you; when in doubt call{" "}
        <code>pygame.init()</code> first.
      </Callout>
    </div>
  );
}
