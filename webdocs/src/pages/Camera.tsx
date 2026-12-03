import CodeBlock from "../components/CodeBlock";
import Callout from "../components/Callout";
import PageMeta from "../components/PageMeta";

export default function CameraGuide() {
  return (
    <div className="content">
      <h1>Camera: Viewport Following &amp; Screen Effects</h1>
      <p>
        The <code>Camera</code> class handles viewport offsetting. It tracks a target
        with options for deadzones, smoothing (lerp), bounding boxes, and screen shake.
      </p>

      <PageMeta
        kind="Guide"
        requires="6.1.0+"
        scope="Camera follow modes, lerp smoothing, viewport shake, and map boundary clamping."
      />

      <h2 id="setup">Camera Initialization &amp; Modes</h2>
      <p>
        Create a camera by passing the screen dimensions. You can choose between
        different tracking modes like <code>"centered"</code> or <code>"deadzone"</code>.
      </p>

      <CodeBlock
        title="camera_setup.py"
        code={`import pygame
from tilemap_parser import Camera

# 800x600 viewport
camera = Camera(800, 600, mode="deadzone")

# Set the deadzone rectangle (x, y, w, h)
camera.deadzone = pygame.Rect(300, 200, 200, 200)

# Optional: clamp the camera so it never views outside the map boundaries
# camera.set_bounds(0, 0, map_width_px, map_height_px)`}
      />

      <h2 id="update">Viewport Updates &amp; World Clamping</h2>
      <p>
        Tell the camera who to follow, update it every frame with <code>dt</code>,
        and then use its <code>offset</code> property when drawing.
      </p>

      <CodeBlock
        title="camera_update.py"
        code={`# 1. Target needs x, y and collision_shape attributes
camera.follow(player)

# 2. Update camera physics (smoothing, shake)
camera.update(dt)

# 3. Use camera.offset to draw (a (x, y) tuple)
# TileLayerRenderer accepts the offset directly:
renderer.render(screen, camera.offset)

# For sprites, subtract the offset:
ox, oy = camera.offset
draw_x = player.x - ox
draw_y = player.y - oy
screen.blit(player_img, (draw_x, draw_y))`}
      />

      <h2 id="shake">Screen Shake &amp; Transient FX</h2>
      <p>
        The camera includes a built-in screen shake effect, useful for impacts and explosions.
      </p>

      <CodeBlock
        title="shake.py"
        code={`# Start a shake with intensity (pixels) and duration (seconds)
camera.shake(intensity=10.0, duration=0.5)`}
      />

      <Callout kind="tip" title="SMOOTHING">
        Set <code>camera.lerp_speed = 5.0</code> (or similar) to make the camera lag slightly behind the player for smoother motion. A value of 0.0 disables smoothing.
      </Callout>
    </div>
  );
}
