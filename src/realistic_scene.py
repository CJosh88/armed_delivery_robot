"""
The robot's camera: render(world) returns what it sees, as PNG bytes.

One Blender process is started when the scene is made and kept for the whole
session. It renders the light of each moment into a file, and the camera's look
(camera_look/) makes the picture of it. The pictures carry no writing of any
kind (no timestamp, no "REC").

Replayed, a session gives the same pictures again to the eye but not to the
byte: the GPU's renders differ in their last digits from run to run. The
setting {"device": "CPU"} gives the very same bytes every time, at over a
minute a picture (in_blender/render_settings.py).
"""

import io
import tempfile
from pathlib import Path

from scenarios import ScenarioWorld

import camera_look
from blender_worker import BlenderWorker
from scene_layout import layout_of
from scene_state import state_of


class RealisticScene:
    def __init__(self, world: ScenarioWorld, settings: dict | None = None, look: str = "medium"):
        self.folder = tempfile.TemporaryDirectory(prefix="robot_realistic_")
        self.rendered = Path(self.folder.name) / "rendered.npy"
        self.look = look
        self.worker = BlenderWorker(Path(self.folder.name) / "blender.log")
        self.worker.ask({"do": "build", "layout": layout_of(world), "settings": settings or {}})

    def render(self, world: ScenarioWorld) -> bytes:
        self.worker.ask({"do": "still", "state": state_of(world), "path": str(self.rendered)})
        # Seeded by the action count, so that replaying a session gives each picture the same grain again.
        picture = camera_look.develop(self.rendered, seed=world.actions, look=self.look)
        buffer = io.BytesIO()
        picture.save(buffer, format="PNG")
        return buffer.getvalue()

    def close(self) -> None:
        self.worker.close()
        self.folder.cleanup()
