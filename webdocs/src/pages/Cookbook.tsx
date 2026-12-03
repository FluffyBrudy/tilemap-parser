import { Link } from "react-router-dom";
import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";
import cookbookSnippets from "../snippets/cookbook.json";

export default function Cookbook() {
  return (
    <div className="content">
      <h1>Cookbook: Common Access Patterns</h1>
      <p>
        Verified one-liner answers and recipes for frequent tilemap-parser
        questions. Every snippet below runs in CI against live fixtures, ensuring
        code examples remain accurate.
      </p>

      <PageMeta
        kind="Reference"
        requires="6.1.0"
        scope="Executable code snippets for common data lookups, world construction, and combat syncing."
      />

      <Callout kind="info" title="OBJECT IDS ARE DICT KEYS">
        Object layers store entities as a dictionary keyed by the integer object
        id authored in tilemap-editor. Access is direct: <code>layer.objects[oid]</code>.
      </Callout>

      {cookbookSnippets.map((snippet) => (
        <section key={snippet.id} className="my-8">
          <h2 id={snippet.id}>{snippet.title}</h2>
          <p>{snippet.introduction}</p>
          <CodeBlock title={snippet.id} code={snippet.code} />
        </section>
      ))}

      <Callout kind="tip" title="MORE PATTERNS">
        Looking for symbol definitions? The{" "}
        <Link to="/api">API Reference</Link> indexes every public class and
        function, and the <Link to="/json">JSON Formats</Link> page describes the
        underlying editor file schemas.
      </Callout>
    </div>
  );
}
