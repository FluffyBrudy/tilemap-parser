import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";
import Toc, { type TocItem } from "../components/Toc";
import { Link } from "react-router-dom";

const TOC: TocItem[] = [
  { id: "status-table", label: "Active, Deprecated & Removed APIs" },
  { id: "policy", label: "Deprecation & Stability Policy" },
];

export default function Deprecations() {
  return (
    <div className="content">
      <h1>Deprecations &amp; Removals</h1>
      <p>
        Complete status tracking of legacy behaviors, active deprecation schedules,
        and removed symbols across tilemap-parser versions.
      </p>

      <PageMeta
        kind="Reference"
        requires="6.1.0"
        scope="Reference table of active deprecations and past removals."
      />

      <Toc items={TOC} />

      <h2 id="status-table">Active, Deprecated &amp; Removed APIs</h2>
      <table>
        <thead>
          <tr>
            <th>Symbol / Behavior</th>
            <th>Status</th>
            <th>Since</th>
            <th>Replacement</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>
              <code>use_gids=False</code>
            </td>
            <td>
              <span className="text-amber">Legacy in 6.x</span>; rejected in 7.0;
              removed in 8.0
            </td>
            <td>5.1.0</td>
            <td>
              Pass <code>use_gids=True</code>; adopt global tile IDs across maps
            </td>
          </tr>
          <tr>
            <td>
              <code>TileLayerRenderer.render(extra_objects=...)</code>
            </td>
            <td>
              <span className="text-red">Removed</span> in 6.0.0
            </td>
            <td>6.0.0</td>
            <td>
              Call <code>data.get_object_surfaces()</code> and blit in caller order
            </td>
          </tr>
          <tr>
            <td>
              <code>tilemap_parser.runtime.object_collision</code>
            </td>
            <td>
              <span className="text-red">Removed</span> in 6.0.0
            </td>
            <td>6.0.0</td>
            <td>
              Import from <code>tilemap_parser</code> or{" "}
              <code>tilemap_parser.runtime.collision</code>
            </td>
          </tr>
          <tr>
            <td>
              <code>tilemap_parser.runtime.tile_collision</code>
            </td>
            <td>
              <span className="text-red">Removed</span> in 6.0.0
            </td>
            <td>6.0.0</td>
            <td>
              Import from <code>tilemap_parser</code> directly
            </td>
          </tr>
          <tr>
            <td>
              <code>ParticleField.fog()</code>
            </td>
            <td>
              <span className="text-red">Removed</span> in 5.0.3
            </td>
            <td>5.0.3</td>
            <td>
              <code>ParticleField(profile=FOG_PROFILE, ...)</code>
            </td>
          </tr>
          <tr>
            <td>
              Optional <code>collision_layer</code> / <code>collision_mask</code> on <code>ICollidable</code>
            </td>
            <td>
              <span className="text-red">Removed</span> in 6.0.0
            </td>
            <td>6.0.0</td>
            <td>
              Define both fields explicitly on custom game entities
            </td>
          </tr>
          <tr>
            <td>
              Automatic filename stem matching for GID collision
            </td>
            <td>
              <span className="text-red">Removed</span> in 6.0.0
            </td>
            <td>6.0.0</td>
            <td>
              Pass explicit <code>collision_tileset=&quot;stem&quot;</code>
            </td>
          </tr>
        </tbody>
      </table>

      <h2 id="policy">Deprecation &amp; Stability Policy</h2>
      <p>
        tilemap-parser adheres to strict semver hygiene and transparency
        principles:
      </p>
      <ul>
        <li>
          <strong>Documented Breaking Changes:</strong> Every breaking change
          includes a dedicated migration section with concrete before/after code
          examples.
        </li>
        <li>
          <strong>One Major Version Advance Warning:</strong> Deprecated
          parameters and APIs are announced and emit warnings at least one major
          version prior to final removal whenever feasible.
        </li>
        <li>
          <strong>Experimental Features:</strong> Features parsed from editor
          data but not yet fully simulated at runtime are explicitly labeled as
          experimental.
        </li>
        <li>
          <strong>No Unreleased Claims:</strong> Features planned for upcoming
          releases (such as 7.0.0) are never presented as current in 6.1 docs.
        </li>
      </ul>

      <Callout kind="tip" title="UPGRADING YOUR CODEBASE">
        See the migration recipes:
        <ul className="mt-2">
          <li>
            <Link to="/migration/v5-v6">Migrating from 5.x to 6.x →</Link>
          </li>
          <li>
            <Link to="/migration/v7-preview">Migrating to 7.0 (Preview) →</Link>
          </li>
        </ul>
      </Callout>
    </div>
  );
}
