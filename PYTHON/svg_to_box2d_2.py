import xml.etree.ElementTree as ET
import Box2D
import pygame
from pygame.locals import *

# 初始化Pygame
pygame.init()
screen = pygame.display.set_mode((800, 600))
pygame.display.set_caption('SVG Circle to Box2D')

# 設定Box2D世界
world = Box2D.b2World(gravity=(0, 0), doSleep=True)

# 解析SVG文件
def parse_svg(file_path):
    tree = ET.parse(file_path)
    root = tree.getroot()
    circles = []
    
    for elem in root.iter('{http://www.w3.org/2000/svg}circle'):
        cx = float(elem.attrib['cx'])
        cy = float(elem.attrib['cy'])
        r = float(elem.attrib['r'])
        circles.append((cx, cy, r))
        
    return circles

# 創建Box2D圓形
def create_circle(world, position, radius):
    body_def = Box2D.b2BodyDef()
    body_def.type = Box2D.b2_dynamicBody
    body_def.position = position
    body = world.CreateBody(body_def)
    
    circle_shape = Box2D.b2CircleShape()
    circle_shape.radius = radius
    
    fixture_def = Box2D.b2FixtureDef()
    fixture_def.shape = circle_shape
    fixture_def.density = 1.0
    fixture_def.friction = 0.3
    fixture_def.restitution = 0.5
    
    body.CreateFixture(fixture_def)
    return body

# 將SVG圓形轉換為Box2D圓形
svg_file = './svg_img/circle_svg.svg'
circles = parse_svg(svg_file)

# 調試輸出檢查圓形數據
print("Circles found in SVG:", circles)

bodies = []
for circle in circles:
    cx, cy, r = circle
    body = create_circle(world, (cx / 10, (600 - cy) / 10), r / 10)  # 將座標縮小以適應Box2D的世界
    bodies.append(body)

# Pygame主循環
running = True
clock = pygame.time.Clock()

while running:
    for event in pygame.event.get():
        if event.type == QUIT:
            running = False
    
    screen.fill((255, 255, 255))
    
    # 更新Box2D世界
    world.Step(1.0 / 60.0, 6, 2)
    
    for body in bodies:
        position = body.position
        angle = body.angle
        pygame.draw.circle(screen, (0, 0, 255), (int(position.x * 10), int(600 - position.y * 10)), int(body.fixtures[0].shape.radius * 10))
    
    pygame.display.flip()
    clock.tick(60)

pygame.quit()
