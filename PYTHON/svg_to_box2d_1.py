import svgpathtools
import Box2D
import pygame

# 初始化 Pygame
pygame.init()
screen = pygame.display.set_mode((1000, 1000))
clock = pygame.time.Clock()

# 解析 SVG 文件
paths, attributes, svg_attr = svgpathtools.svg2paths2('./svg_img/square_svg.svg')
#square_svg.svg finetune_final_2.svg circle_svg.svg

# 創建 Box2D 世界
world = Box2D.b2World(gravity=(0, -10))

# 設置 padding 和縮放比例
padding = 0
scale = 1  # 调整比例以适应屏幕大小

# 將曲線段離散化為線段的函數
def discretize_path(path, num_points=20):
    points = []
    for segment in path:
        if isinstance(segment, svgpathtools.Line):
            points.append(segment.start)
            points.append(segment.end)
        elif isinstance(segment, svgpathtools.CubicBezier) or isinstance(segment, svgpathtools.QuadraticBezier):
            for t in range(num_points + 1):
                t /= num_points
                point = segment.point(t)
                points.append(point)
    return points

# 創建一個函數將 SVG 路徑轉換為 Box2D 剛體
def create_body_from_svg_path(path, world):
    points = discretize_path(path)
    vertices = [(p.real * scale + padding, p.imag * scale + padding) for p in points]
    
    # 移除重複頂點
    vertices = [vertices[i] for i in range(len(vertices)) if i == 0 or vertices[i] != vertices[i-1]]
    
    # 確保頂點數量適合 Box2D
    if len(vertices) > 8:
        vertices = vertices[:8]

    # 創建 Box2D 剛體和形狀
    body = world.CreateStaticBody(position=(0, 0))
    if vertices:
        body.CreatePolygonFixture(vertices=vertices, density=1, friction=0.3)
    return body

# 迭代所有路徑並創建對應的 Box2D 剛體
bodies = []
for path in paths:
    body = create_body_from_svg_path(path, world)
    bodies.append(body)

# 主循環
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # 模擬 Box2D 世界
    timeStep = 1.0 / 60
    vel_iters, pos_iters = 6, 2
    world.Step(timeStep, vel_iters, pos_iters)
    world.ClearForces()

    # 清除屏幕
    screen.fill((255, 255, 255))

    # 畫出 Box2D 剛體
    for body in bodies:
        for fixture in body.fixtures:
            shape = fixture.shape
            vertices = [(body.transform * v) for v in shape.vertices]
            vertices = [(v[0] + padding, 600 - (v[1] + padding)) for v in vertices]
            pygame.draw.polygon(screen, (0, 0, 0), vertices, 5)

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
