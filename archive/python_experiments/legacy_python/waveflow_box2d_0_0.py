import pygame
from pygame.locals import *
from Box2D import (b2World, b2Vec2, b2_dynamicBody, b2_staticBody, b2CircleShape, b2FixtureDef, b2BodyDef, b2DistanceJointDef)
import math
import random

# 初始化 pygame
pygame.init()
WIDTH, HEIGHT = 1280, 720  # 增加窗口尺寸以容纳更多流线
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Streamline Simulation with Intermittent Wind and Multiple Lines")

# 转换 Box2D 位置到 Pygame 位置
def my_transform(x, y, scale=20.0):
    return int(x * scale + WIDTH // 2), int(HEIGHT - (y * scale + 100))

class StreamLine:
    def __init__(self):
        self.nodes = []
        self.joints = []

    def create_node(self, world, x, y, is_static=False):
        body_def = b2BodyDef()
        body_def.type = b2_staticBody if is_static else b2_dynamicBody
        body_def.position = (x, y)
        body = world.CreateBody(body_def)

        circle_shape = b2CircleShape(radius=0.23)  # 使用较小的半径以在屏幕上更好地展示

        fixture_def = b2FixtureDef(shape=circle_shape, density=1.0, friction=0.3)
        body.CreateFixture(fixture_def)
        return body

    def connect_nodes(self, world, bodyA, bodyB, length):
        joint_def = b2DistanceJointDef()
        joint_def.Initialize(bodyA, bodyB, bodyA.worldCenter, bodyB.worldCenter)
        joint_def.length = 1.5        #length
        joint_def.frequencyHz = 2     #2.0      #越低表示弹簧的弹性越小，即弹簧更硬，不易变形。
        joint_def.dampingRatio = 20    #0.5      #越高表示阻尼效果越强，振动和摆动将更快衰减。
        self.joints.append(world.CreateJoint(joint_def))

    def create_stream_line(self, world, count, start_x, start_y, step_x, step_y):
        prev_body = self.create_node(world, start_x, start_y, is_static=True)
        self.nodes.append(prev_body)
        for i in range(1, count):
            body = self.create_node(world, start_x + i * step_x, start_y + i * step_y)
            self.nodes.append(body)
            self.connect_nodes(world, prev_body, body, step_x)
            prev_body = body
    
    
    #定義：隨機大小、方向的風
    def apply_random_wind(self):
        # Apply a random wind force each frame
        wind_strength = random.uniform(-5, 5)
        self.wind_force = b2Vec2(random.uniform(-1, 1) * wind_strength, random.uniform(-1, 1) * wind_strength)

def main():
    world = b2World(gravity=(0, 0))  # No gravity

    lines = []
    num_lines = 7
    initial_y = 10      # 调整初始y位置以在屏幕上更好地展示所有流线
    y_spacing = 1.5     # y轴间距
    for i in range(num_lines):
        stream_line = StreamLine()
        stream_line.create_stream_line(world, 10, 0, initial_y + i * y_spacing, 0, 1)
        # (method) def create_stream_line(
        #     self: Self@StreamLine,
        #     world: Any,
        #     count: Any,
        #     start_x: Any,
        #     start_y: Any,
        #     step_x: Any,
        #     step_y: Any
        # ) -> None
        lines.append(stream_line)

    wind_force = b2Vec2(0, 0)
    wind_timer = 0
    wind_period = 60  # Frames
    max_wind_speed = 2  # Maximum wind speed along the y-axis

    running = True
    clock = pygame.time.Clock()
    while running:
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False

        screen.fill((0, 0, 0))




        # Update intermittent wind
        wind_magnitude = max_wind_speed * (1 + math.sin(2 * math.pi * wind_timer / wind_period)) / 2 
        wind_force = b2Vec2(wind_magnitude, 0)

        for line in lines:
            #line.apply_random_wind()

            for node in line.nodes:
                node.ApplyForceToCenter(wind_force, True)
        
        world.Step(1.0 / 60, 8, 3)

        # Drawing nodes and connections
        for line in lines:
            prev_pos = None
            for node in line.nodes:
                position = my_transform(node.position.x, node.position.y)
                pygame.draw.circle(screen, (0, 255, 0), position, 3)
                if prev_pos:
                    pygame.draw.line(screen, (255, 255, 255), prev_pos, position)
                prev_pos = position

        pygame.display.flip()
        clock.tick(60)
        wind_timer += 1

    pygame.quit()

if __name__ == '__main__':
    main()
