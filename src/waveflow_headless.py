"""Headless Wave Flow simulation API.

This module is intended for Gradio or other non-Pygame callers. It keeps the
core pipeline from ``waveflow_app.py`` but removes customtkinter and pygame:

1. Load STL-like streamline text.
2. Smooth the line samples.
3. Simulate the streamlines with Box2D.
4. Export generated frame files.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math
import re
from typing import Sequence

import numpy as np
from scipy.interpolate import splev, splprep

try:
    from Box2D import (
        b2BodyDef,
        b2CircleShape,
        b2DistanceJointDef,
        b2Filter,
        b2FixtureDef,
        b2Vec2,
        b2World,
        b2_dynamicBody,
        b2_staticBody,
    )
except ModuleNotFoundError as exc:
    b2BodyDef = None
    b2CircleShape = None
    b2DistanceJointDef = None
    b2Filter = None
    b2FixtureDef = None
    b2Vec2 = None
    b2World = None
    b2_dynamicBody = None
    b2_staticBody = None
    BOX2D_IMPORT_ERROR = exc
else:
    BOX2D_IMPORT_ERROR = None


Point = tuple[float, float]
Polyline = list[Point]
Streamlines = list[Polyline]

APP_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = APP_ROOT / "outputs" / "generated_frames"


@dataclass(frozen=True)
class WaveFlowConfig:
    """Parameters for the non-interactive wave flow simulation."""

    frame_count: int = 120
    export_interval: int = 1
    time_step: float = 1.0 / 60.0
    velocity_iterations: int = 8
    position_iterations: int = 3
    wind_direction: Point = (1.0, 0.0)
    wind_speed: float = 1.2
    wind_period: int = 60
    smooth_points: int = 50
    spring_frequency_hz: float = 2.0
    damping_ratio: float = 0.7
    node_radius: float = 0.1
    node_density: float = 1.0
    node_friction: float = 0.3
    node_restitution: float = 0.6
    allow_crossing: bool = True


class StreamlineBody:
    """Box2D bodies and joints for one streamline."""

    def __init__(self, index: int, config: WaveFlowConfig):
        self.index = index
        self.config = config
        self.nodes = []
        self.joints = []
        self.original_positions: Polyline = []

    def create_node(self, world: b2World, x: float, y: float, is_static: bool):
        body_def = b2BodyDef()
        body_def.type = b2_staticBody if is_static else b2_dynamicBody
        body_def.position = (x, y)

        body = world.CreateBody(body_def)
        shape = b2CircleShape(radius=self.config.node_radius)
        fixture_def = b2FixtureDef(
            shape=shape,
            density=self.config.node_density,
            friction=self.config.node_friction,
            restitution=self.config.node_restitution,
        )

        fixture_filter = b2Filter()
        fixture_filter.categoryBits = 0x0001
        fixture_filter.maskBits = 0x0000 if self.config.allow_crossing else 0xFFFF
        fixture_def.filter = fixture_filter

        body.CreateFixture(fixture_def)
        return body

    def connect_nodes(self, world: b2World, body_a, body_b):
        joint_def = b2DistanceJointDef()
        joint_def.bodyA = body_a
        joint_def.bodyB = body_b
        joint_def.localAnchorA = (0, 0)
        joint_def.localAnchorB = (0, 0)
        joint_def.length = (body_a.position - body_b.position).length
        joint_def.frequencyHz = self.config.spring_frequency_hz
        joint_def.dampingRatio = self.config.damping_ratio
        return world.CreateJoint(joint_def)

    def build(self, world: b2World, points: Sequence[Point]) -> None:
        for point_index, (x, y) in enumerate(points):
            node = self.create_node(
                world=world,
                x=x,
                y=y,
                is_static=(point_index == 0),
            )
            self.nodes.append(node)
            self.original_positions.append((x, y))

            if point_index > 0:
                self.joints.append(
                    self.connect_nodes(world, self.nodes[point_index - 1], node)
                )

    def apply_wind(self, wind_force: b2Vec2) -> None:
        for node in self.nodes:
            if node.type == b2_dynamicBody:
                node.ApplyForceToCenter(wind_force, True)

    def current_polyline(self) -> Polyline:
        return [(node.position.x, node.position.y) for node in self.nodes]


class WaveFlowSimulator:
    """Non-interactive Box2D simulator for streamline wave motion."""

    def __init__(self, streamlines: Sequence[Sequence[Point]], config: WaveFlowConfig):
        ensure_box2d_available()
        self.config = config
        self.world = b2World(gravity=(0, 0), doSleep=True)
        self.streamline_bodies: list[StreamlineBody] = []

        for index, line in enumerate(streamlines):
            body = StreamlineBody(index=index, config=config)
            body.build(self.world, line)
            self.streamline_bodies.append(body)

    def step(self, frame_index: int) -> Streamlines:
        wind_force = self._wind_force(frame_index)
        for streamline in self.streamline_bodies:
            streamline.apply_wind(wind_force)

        self.world.Step(
            self.config.time_step,
            self.config.velocity_iterations,
            self.config.position_iterations,
        )
        return self.current_streamlines()

    def current_streamlines(self) -> Streamlines:
        return [streamline.current_polyline() for streamline in self.streamline_bodies]

    def _wind_force(self, frame_index: int) -> b2Vec2:
        wind_direction = normalize_vector(self.config.wind_direction)
        wind_magnitude = self.config.wind_speed

        if self.config.wind_period > 0:
            phase = 2 * math.pi * frame_index / self.config.wind_period
            wind_magnitude *= (1 + math.sin(phase)) / 2

        return b2Vec2(wind_direction[0], wind_direction[1]) * wind_magnitude


def load_streamline_file(path: str | Path) -> Streamlines:
    """Load the project's STL-like streamline text format.

    The first three lines are treated as metadata. Remaining lines are points.
    Empty lines separate streamlines. Both ``x y`` and ``x, y`` are accepted.
    """

    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"Streamline file does not exist: {file_path}")

    streamlines: Streamlines = []
    current_line: Polyline = []

    with file_path.open("r", encoding="utf-8") as stream:
        for _ in range(3):
            next(stream, None)

        for raw_line in stream:
            stripped = raw_line.strip()
            if not stripped:
                if current_line:
                    streamlines.append(current_line)
                    current_line = []
                continue

            point = parse_point_line(stripped)
            if point is not None:
                current_line.append(point)

    if current_line:
        streamlines.append(current_line)

    if not streamlines:
        raise ValueError(f"No valid streamlines found in: {file_path}")

    return streamlines


def parse_point_line(line: str) -> Point | None:
    """Parse one coordinate line from whitespace or comma separated text."""

    parts = [part for part in re.split(r"[\s,]+", line.strip()) if part]
    if len(parts) < 2:
        return None

    try:
        return float(parts[0]), float(parts[1])
    except ValueError:
        return None


def smooth_streamlines(
    streamlines: Sequence[Sequence[Point]],
    smooth_points: int = 50,
) -> Streamlines:
    return [smooth_polyline(line, smooth_points=smooth_points) for line in streamlines]


def smooth_polyline(
    points: Sequence[Point],
    smooth_points: int = 50,
) -> Polyline:
    if len(points) < 4 or smooth_points <= 0:
        return [(float(x), float(y)) for x, y in points]

    line_array = np.array(points, dtype=float)
    x_values = line_array[:, 0]
    y_values = line_array[:, 1]

    try:
        tck, _ = splprep([x_values, y_values], s=0, per=False)
        u_new = np.linspace(0, 1, smooth_points)
        smooth_x, smooth_y = splev(u_new, tck)
        return list(zip(map(float, smooth_x), map(float, smooth_y)))
    except Exception:
        return [(float(x), float(y)) for x, y in points]


def write_streamline_file(path: str | Path, streamlines: Sequence[Sequence[Point]]) -> Path:
    """Write one frame in the existing STL-like text format."""

    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(f"{len(streamlines)}\n")
        stream.write("0\n")
        stream.write("0\n")

        for line in streamlines:
            for x, y in line:
                stream.write(f"{x:.6f} {y:.6f}\n")
            stream.write("\n")

    return output_path


def generate_wave_animation(
    input_path: str | Path,
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    config: WaveFlowConfig | None = None,
    output_prefix: str = "frame",
) -> list[Path]:
    """Generate streamline animation frames without any GUI dependency.

    This is the primary function to call from Gradio.
    """

    active_config = config or WaveFlowConfig()
    validate_config(active_config)

    streamlines = load_streamline_file(input_path)
    streamlines = smooth_streamlines(
        streamlines,
        smooth_points=active_config.smooth_points,
    )

    simulator = WaveFlowSimulator(streamlines, config=active_config)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    generated_files: list[Path] = []
    for frame_index in range(active_config.frame_count):
        frame_streamlines = simulator.step(frame_index)
        if frame_index % active_config.export_interval == 0:
            frame_path = output_path / f"{output_prefix}_{frame_index:05d}.stl"
            generated_files.append(write_streamline_file(frame_path, frame_streamlines))

    return generated_files


def normalize_vector(vector: Point) -> Point:
    x, y = float(vector[0]), float(vector[1])
    length = math.hypot(x, y)
    if length == 0:
        return 0.0, 0.0
    return x / length, y / length


def validate_config(config: WaveFlowConfig) -> None:
    if config.frame_count <= 0:
        raise ValueError("frame_count must be greater than 0")
    if config.export_interval <= 0:
        raise ValueError("export_interval must be greater than 0")
    if config.time_step <= 0:
        raise ValueError("time_step must be greater than 0")
    if config.wind_speed < 0:
        raise ValueError("wind_speed cannot be negative")
    if config.spring_frequency_hz <= 0:
        raise ValueError("spring_frequency_hz must be greater than 0")
    if config.node_radius <= 0:
        raise ValueError("node_radius must be greater than 0")


def ensure_box2d_available() -> None:
    if BOX2D_IMPORT_ERROR is not None:
        raise ImportError(
            "Box2D is required to run wave simulation. Install project "
            "dependencies with `pip install -r requirements.txt`."
        ) from BOX2D_IMPORT_ERROR


def generate_from_points(
    streamlines: Sequence[Sequence[Point]],
    output_dir: str | Path = DEFAULT_OUTPUT_DIR,
    config: WaveFlowConfig | None = None,
    output_prefix: str = "frame",
) -> list[Path]:
    """Generate frames from in-memory points instead of a file path."""

    active_config = config or WaveFlowConfig()
    validate_config(active_config)

    smoothed = smooth_streamlines(streamlines, smooth_points=active_config.smooth_points)
    simulator = WaveFlowSimulator(smoothed, config=active_config)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    generated_files: list[Path] = []
    for frame_index in range(active_config.frame_count):
        frame_streamlines = simulator.step(frame_index)
        if frame_index % active_config.export_interval == 0:
            frame_path = output_path / f"{output_prefix}_{frame_index:05d}.stl"
            generated_files.append(write_streamline_file(frame_path, frame_streamlines))

    return generated_files


if __name__ == "__main__":
    sample_file = APP_ROOT / "data" / "samples" / "owl_0000_clip_3.stl"
    files = generate_wave_animation(
        sample_file,
        output_dir=DEFAULT_OUTPUT_DIR,
        config=WaveFlowConfig(frame_count=30, export_interval=5),
        output_prefix="headless_test",
    )
    print(f"Generated {len(files)} files in {DEFAULT_OUTPUT_DIR}")
