 # waveflow_box2d.py

import pygame
from pygame.locals import *
from scipy.interpolate import splprep, splev
from Box2D import (b2World, b2Vec2, b2_dynamicBody, b2_staticBody, b2CircleShape, b2FixtureDef, b2BodyDef, b2RopeJointDef, b2DistanceJointDef)
import random
import math
import numpy

# 初始化 Pygame
pygame.init()
screen = pygame.display.set_mode((1024, 768))
pygame.display.set_caption('Streamline Simulation with Wind')

# 設置 Box2D 世界
world = b2World(gravity=(0, 0), doSleep=True)

# 讀取流線數據
lines = []
current_line = []

with open('./parsed_data_clip_1.txt', 'r') as f:
    for line in f:
        line = line.strip()
        if line.startswith('Vertex'):
            parts = line.split(':')[1].strip().split(',')
            x, y = float(parts[0]), float(parts[1])
            current_line.append((x, y))
        elif not line and current_line:
            lines.append(current_line)
            current_line = []

if current_line:
    lines.append(current_line)

# --------python spline interpolation--------

# 插值以平滑流線數據
def smooth_line(line, num_points=100):
    x, y = zip(*line)
    tck, u = splprep([x, y], s=0)
    unew = numpy.linspace(0, 1.0, num_points)
    out = splev(unew, tck)
    smoothed_line = list(zip(out[0], out[1]))
    return smoothed_line

smoothed_lines = [smooth_line(line) for line in lines]

# 使用平滑的流線數據
lines = smoothed_lines

# -------------------------------------------

# 計算邊界框
min_x = min(min(line, key=lambda v: v[0])[0] for line in lines)
max_x = max(max(line, key=lambda v: v[0])[0] for line in lines)
min_y = min(min(line, key=lambda v: v[1])[1] for line in lines)
max_y = max(max(line, key=lambda v: v[1])[1] for line in lines)

# 計算縮放比例和偏移量
padding = 1
scale_x = (screen.get_width() - 2 * padding) / (max_x - min_x)
scale_y = (screen.get_height() - 2 * padding) / (max_y - min_y)
scale = min(scale_x, scale_y)
offset_x = padding - min_x * scale
offset_y = padding - min_y * scale

def to_pygame(coords, height, scale, offset_x, offset_y):
    return (coords[0], coords[1]) # * scale + offset_x, height - (coords[1] * scale + offset_y))

# StreamLine 類
class StreamLine:
    def __init__(self):
        self.nodes = []
        self.joints = []

    def create_node(self, world, x, y, is_static=False):
        body_def = b2BodyDef()
        body_def.type = b2_staticBody if is_static else b2_dynamicBody
        body_def.position = (x, y)
        body = world.CreateBody(body_def)

        circle_shape = b2CircleShape(radius=0.1)
        fixture_def = b2FixtureDef(shape=circle_shape, density=1.0, friction=0.3)
        body.CreateFixture(fixture_def)
        return body

    # b2DistanceJointDef() - 距離關節屬性
    def connect_nodes(self, world, bodyA, bodyB, length):
        joint_def = b2DistanceJointDef()
        joint_def.Initialize(bodyA, bodyB, bodyA.worldCenter, bodyB.worldCenter)
        joint_def.length = length
        joint_def.frequencyHz = 100
        joint_def.dampingRatio = 100000
        self.joints.append(world.CreateJoint(joint_def))

    # # b2RopeJointDef() - 繩索關節屬性
    # def connect_nodes(self, world, bodyA, bodyB, max_length):
    #     joint_def = b2RopeJointDef()
    #     joint_def.bodyA = bodyA
    #     joint_def.bodyB = bodyB
    #     joint_def.maxLength = max_length
    #     self.joints.append(world.CreateJoint(joint_def))


    def create_stream_line(self, world, points):
        prev_body = self.create_node(world, points[0][0], points[0][1], is_static=True)
        self.nodes.append(prev_body)
        for i in range(1, len(points)):
            body = self.create_node(world, points[i][0], points[i][1])
            self.nodes.append(body)
            self.connect_nodes(world, prev_body, body, 0.5)
            prev_body = body

    def apply_random_wind(self):
        wind_strength = random.uniform(-5, 5)
        self.wind_force = b2Vec2(random.uniform(-1, 1) * wind_strength, random.uniform(-1, 1) * wind_strength)
        for node in self.nodes[:1]:  # 排除第一個節點
            node.ApplyForceToCenter(self.wind_force, True)

# 創建流線
stream_lines = []
for line in lines:
    stream_line = StreamLine()
    stream_line.create_stream_line(world, line)
    stream_lines.append(stream_line)

# 主循環
running = True
clock = pygame.time.Clock()
wind_timer = 0
wind_period = 60
max_wind_speed = 2

while running:
    for event in pygame.event.get():
        if event.type == QUIT:
            running = False

    screen.fill((0, 0, 0))

    wind_magnitude = max_wind_speed * (1 + math.sin(2 * math.pi * wind_timer / wind_period)) / 2
    wind_force = b2Vec2(wind_magnitude, 0)

    for line in stream_lines:
        for node in line.nodes[1:]:  # 排除第一個節點
            node.ApplyForceToCenter(wind_force, True)

    world.Step(1.0 / 60, 8, 3)

    for line in stream_lines:
        prev_pos = None
        for node in line.nodes:
            position = to_pygame(node.position, screen.get_height(), scale, offset_x, offset_y)
            pygame.draw.circle(screen, (0, 255, 0), position, 1)
            if prev_pos:
                pygame.draw.line(screen, (255, 255, 255), prev_pos, position)
            prev_pos = position

    pygame.display.flip()
    clock.tick(60)
    wind_timer += 1

pygame.quit()
