import pygame
import Box2D
from svgpathtools import svg2paths2, Path, Line

# 初始化pygame
pygame.init()
screen_width, screen_height = 800, 600
screen = pygame.display.set_mode((screen_width, screen_height))
clock = pygame.time.Clock()
running = True

# 初始化Box2D
world = Box2D.b2World()

# 缩放系数，用于将SVG坐标转换为屏幕坐标
scale = 10.0

def convert_path_to_b2d(path):
    if isinstance(path, Path):
        for segment in path:
            if isinstance(segment, Line):
                start = (segment.start.real * scale, segment.start.imag * scale)
                end = (segment.end.real * scale, segment.end.imag * scale)
                create_b2d_edge(start, end)

def create_b2d_edge(start, end):
    body = world.CreateStaticBody(
        position=(0, 0),
        shapes=Box2D.b2EdgeShape(vertices=[start, end])
    )
    body.userData = {'start': start, 'end': end}

# 读取SVG文件
paths, attributes, svg_attributes = svg2paths2('./svg_img/circle_svg.svg')

# 转换路径为Box2D物体
for path in paths:
    convert_path_to_b2d(path)

while running:
    screen.fill((255, 255, 255))

    # 处理事件
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # 绘制Box2D物体
    for body in world.bodies:
        for fixture in body.fixtures:
            shape = fixture.shape
            vertices = [(body.transform * v) for v in shape.vertices]
            vertices = [(v[0], screen_height - v[1]) for v in vertices]
            pygame.draw.lines(screen, (0, 0, 0), False, vertices, 2)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()