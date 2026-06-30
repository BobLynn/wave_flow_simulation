import pygame
from Box2D import b2World, b2EdgeShape, b2_staticBody

# 初始化 Pygame
pygame.init()
screen = pygame.display.set_mode((1024, 768))
pygame.display.set_caption('Streamline Simulation')

# 设置 Box2D 世界
world = b2World(gravity=(0, 0), doSleep=True)

# 读取并区分线段数据
lines = []
current_line = []

with open('./parsed_data_clip_1.txt', 'r') as f:
    for line in f:
        line = line.strip()
        if line.startswith('Vertex'):
            parts = line.split(':')[1].strip().split(',')
            x, y = float(parts[0]), float(parts[1])
            current_line.append((x, y))
            #print(x, y)
        elif not line and current_line:
            lines.append(current_line)
            current_line = []

if current_line:
    lines.append(current_line)

# 获取流线数据的边界值
min_x = min(min(line, key=lambda v: v[0])[0] for line in lines)
max_x = max(max(line, key=lambda v: v[0])[0] for line in lines)
min_y = min(min(line, key=lambda v: v[1])[1] for line in lines)
max_y = max(max(line, key=lambda v: v[1])[1] for line in lines)

# 计算缩放比例和偏移量，以适应屏幕尺寸
padding = 100  # 给定的填充空间
scale_x = (screen.get_width() - 2 * padding) / (max_x - min_x)
scale_y = (screen.get_height() - 2 * padding) / (max_y - min_y)
scale = min(scale_x, scale_y)
offset_x = padding - min_x * scale
offset_y = padding - min_y * scale

# 缩放和偏移坐标，将 Box2D 坐标转换为 Pygame 坐标
def to_pygame(coords, height, scale, offset_x, offset_y):
    return (coords[0], coords[1]) # * scale + offset_x, height - (coords[1] * scale + offset_y))

# 创建 Box2D 线段
for line in lines:
    for i in range(len(line) - 1):
        body = world.CreateStaticBody(
            position=(0, 0),
            shapes=b2EdgeShape(vertex1=line[i], vertex2=line[i+1])
        )

# 主循环
running = True
clock = pygame.time.Clock()
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    # 清屏
    screen.fill((0, 0, 0))

    # 画线段
    for body in world.bodies:
        for fixture in body.fixtures:
            shape = fixture.shape
            vertex1 = to_pygame(body.transform * shape.vertex1, screen.get_height(), scale, offset_x, offset_y)
            vertex2 = to_pygame(body.transform * shape.vertex2, screen.get_height(), scale, offset_x, offset_y)
            pygame.draw.line(screen, (0, 255, 255), vertex1, vertex2, 1)

    # 更新显示
    pygame.display.flip()

    # 控制帧率
    clock.tick(60)

pygame.quit()
