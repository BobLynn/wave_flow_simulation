import pygame
from pygame.locals import *
from Box2D import b2World, b2Vec2, b2_dynamicBody, b2_staticBody, b2CircleShape, b2FixtureDef, b2BodyDef, b2DistanceJointDef, b2PolygonShape, b2Filter
import random
import math
from scipy.interpolate import splprep, splev
import numpy as np
import os

from tkinter import *
import customtkinter

# 初始化 Pygame
pygame.init()
screen = pygame.display.set_mode((1440, 900))
pygame.display.set_caption('Streamline Simulation with Wind')
font = pygame.font.SysFont(None, 40)

# 設置 Box2D 世界
world = b2World(gravity=(0, 0), doSleep=True)

# 讀取流線數據
lines = []
current_line = []

# 讀流線座標TXT檔
with open('parsed_data_owl_clip_1.txt', 'r') as f:
    # parsed_data_horse_clip_1_2.txt
    # parsed_data_horse_clip_1.txt
    # parsed_data_horse_clip_7.txt
    # parsed_data_owl_clip_1.txt
    # parsed_data_owl_clip_2.txt
    for line in f:
        line = line.strip()
        if line.startswith('Vertex'):
            parts_0 = line.split(':')[1].strip().split(',')
            parts_1 = line.split('Vertex')[1].split(':')[0]
            x, y = float(parts_0[0])+200, float(parts_0[1])+417
            z = float(parts_1)
            current_line.append((x, y))
            
            
        elif not line and current_line:
            lines.append(current_line)

            # 除錯檢查
            print("Vertex_orig", parts_1, parts_0)
            print("Vertex_after", parts_1, x, y)
            # print("Vertex_lines", parts_1, lines)
            current_line = []
            


if current_line:
    lines.append(current_line)

# print(current_line)

# 插值以平滑流線數據
def smooth_line(line, num_points=50):
    if len(line) < 4:  # 如果點數不足，返回原始數據
        return line
    x, y = zip(*line)
    tck, u = splprep([x, y], s=0)
    unew = np.linspace(0, 1.0, num_points)
    out = splev(unew, tck)
    smoothed_line = list(zip(out[0], out[1]))
    return smoothed_line

smoothed_lines = [smooth_line(line) for line in lines]

# 使用平滑的流線數據
lines = smoothed_lines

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

#將Box2D座標轉換為Pygame座標
def to_pygame(coords, height):       
    """Convert from Box2D coordinates to Pygame coordinates."""
    return (
        (coords[0] * scale + offset_x + drag_offset_x),
        height - (coords[1] * scale + offset_y + drag_offset_y)
    )

# 在初始化变量部分（在 StreamLine 类定义之前）添加
drawing = False
start_pos = None
end_pos = None
user_wind_dir = b2Vec2(0, 0)
max_wind_speed = 2.2
wind_speed = 0
scale = 1.0
allow_crossing = True  # 添加这行，确保在 StreamLine 类定义之前

# StreamLine 类的定义保持不变
class StreamLine:
    def __init__(self, index):
        self.nodes = []
        self.joints = []
        self.wind_force = b2Vec2(0, 0)
        self.amplitude = 0
        self.frequency = 0
        self.phase = random.uniform(0, 2 * math.pi)
        self.initial_positions = []  # 添加这行来存储初始位置

    def create_node(self, world, x, y, is_static=False):
        body_def = b2BodyDef()
        body_def.position = (x, y)
        if is_static:
            body_def.type = b2_staticBody
        else:
            body_def.type = b2_dynamicBody
        body = world.CreateBody(body_def)
        circle = b2CircleShape(radius=0.1)
        
        # 创建过滤器
        filter = b2Filter()
        if allow_crossing:
            filter.maskBits = 0x0000  # 禁用碰撞
        else:
            filter.maskBits = 0xFFFF  # 启用碰撞
        
        fixture = body.CreateFixture(
            shape=circle,
            density=2.0,
            friction=2.0,
            filter=filter
        )
        return body

    def connect_nodes(self, world, bodyA, bodyB, frequency_hz):    # 連接節點
        # 创建一个距离关节定义
        joint_def = b2DistanceJointDef()
        
        # 初始化关节，连接bodyA和bodyB，并设置它们的连接点
        joint_def.Initialize(bodyA, bodyB, bodyA.position, bodyB.position)
        
        # 设置关节不允许连接的物体相互碰撞
        joint_def.collideConnected = False
        
        # 设置关节的振动频率（Hz）
        joint_def.frequencyHz = 0
        
        # 设置阻尼比，控制振动的衰减速度。较大的值会使振动更快停止
        joint_def.dampingRatio = 0
        
        # 设置bodyA的角度阻尼，减少其旋转
        bodyA.angularDamping = 0
        
        # 设置bodyB的角度阻尼，减少其旋转
        bodyB.angularDamping = 0
        
        # 创建关节并将其添加到关节列表中
        self.joints.append(world.CreateJoint(joint_def))

    def create_stream_line(self, world, points):    #創建流線
        prev_body = self.create_node(world, points[0][0], points[0][1], is_static=True)     #固定第一個節點
        self.nodes.append(prev_body)
        self.initial_positions.append((points[0][0], points[0][1]))  # 保存初始位置
        for i in range(1, len(points)-1):
            body = self.create_node(world, points[i][0], points[i][1])
            self.nodes.append(body)
            self.initial_positions.append((points[i][0], points[i][1]))  # 保存初始位置
            self.connect_nodes(world, prev_body, body, 0.5)
            prev_body = body
        body = self.create_node(world, points[-1][0], points[-1][1], is_static=True)     #固定最後一個節點
        self.nodes.append(body)
        self.initial_positions.append((points[-1][0], points[-1][1]))  # 保存初始位置
        self.connect_nodes(world, prev_body, body, 0.5)

    def apply_wind(self, wind_force):    #應用風力
        for i, node in enumerate(self.nodes[1:], start=1):  # 排除第一個節點
            # 計算上下擺動的額外位移
            displacement = self.amplitude * math.sin(self.frequency * time_step + self.phase)
            original_position = node.position
            target_position = b2Vec2(original_position.x, original_position.y + displacement)
            direction = target_position - original_position
            node.ApplyForceToCenter(wind_force + direction, True)

    def reset_position(self):
        # 重置所有节点到初始位置
        for node, initial_pos in zip(self.nodes, self.initial_positions):
            node.position = b2Vec2(initial_pos[0], initial_pos[1])
            node.linearVelocity = b2Vec2(0, 0)  # 重置速度
            node.angularVelocity = 0  # 重置角速度

# 創建流線
stream_lines = []
for idx, line in enumerate(lines):
    stream_line = StreamLine(idx)
    stream_line.create_stream_line(world, line)
    stream_lines.append(stream_line)

# 滑鼠拖拽初始化
is_dragging = False  # 是否正在拖拽
drag_start_pos = None  # 拖拽开始位置
offset_x = 0  # x轴偏移量
offset_y = 0  # y轴偏移量
drag_offset_x = 0  # 拖拽中的临时x轴偏移量
drag_offset_y = 0  # 拖拽中的临时y轴偏移量

# 定義滑塊的參數
slider_x = 50
slider_y = 850
slider_width = 300
slider_height = 10
slider_handle_radius = 15
slider_handle_x = slider_x

# 在全局变量部分添加
is_dragging_slider = False
zoom_center = None

# 在初始化变量部分添加
show_coordinates = False  # 控制是否显示座标的开关
is_outputting = False  # 控制是否输出文件的开关

# 在 pygame 初始化后添加按钮的参数
button_x = 50
button_y = 750
button_width = 200
button_height = 40
button_color = (100, 100, 100)
button_hover_color = (150, 150, 150)
button_text = "Show Coordinates"

# 添加新按钮的参数（在现有按钮参数后面添加）
output_button_x = 300  # 将新按钮放在第一个按钮右边
output_button_y = 750
output_button_width = 200
output_button_height = 40
output_button_color = (100, 100, 100)
output_button_hover_color = (150, 150, 150)
output_button_text = "Start Exporting"

# 添加新按钮的参数
crossing_button_x = 550  # 将新按钮放在第二个按钮右边
crossing_button_y = 750
crossing_button_width = 200
crossing_button_height = 40
crossing_button_color = (100, 100, 100)
crossing_button_hover_color = (150, 150, 150)
crossing_button_text = "Enable Crossing"

# 在初始化变量部分添加新按钮的参数
reset_button_x = 800  # 将新按钮放在交叉控制按钮右边
reset_button_y = 750
reset_button_width = 200
reset_button_height = 40
reset_button_color = (100, 100, 100)
reset_button_hover_color = (150, 150, 150)
reset_button_text = "Reset"

# 在初始化变量部分添加新按钮的参数
quit_button_x = 1200  # 将新按钮放在重置按钮右边
quit_button_y = 80
quit_button_width = 200
quit_button_height = 40
quit_button_color = (200, 50, 50)  # 使用红色来表示退出按钮
quit_button_hover_color = (250, 70, 70)  # 悬停时的颜色更亮
quit_button_text = "Quit"

# 主循環
running = True
clock = pygame.time.Clock()
wind_timer = 0
wind_period = 60

# 在主循環之前添加以下變量
output_directory = "output_frames"
if not os.path.exists(output_directory):
    os.makedirs(output_directory)
frame_count = 0
output_interval = 10  # 每10幀輸出一次,可以根據需要調整

# 修改flip_y_coordinate函數
def flip_y_coordinate(y, max_y):
    return max_y - y + max_y

# 在主循環中修改輸出部分
while running:
    time_step = pygame.time.get_ticks() / 1000.0  # 獲取當前時間
    for event in pygame.event.get():
        if event.type == QUIT:
            running = False
        elif event.type == MOUSEBUTTONDOWN:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            if event.button == 2:  # 鼠标中键
                is_dragging = True
                drag_start_pos = (mouse_x, mouse_y)
            elif event.button == 1:  # 鼠标左键
                if slider_x <= mouse_x <= slider_x + slider_width and slider_y - slider_handle_radius <= mouse_y <= slider_y + slider_handle_radius:
                    is_dragging_slider = True
                else:
                    drawing = True
                    start_pos = pygame.mouse.get_pos()
            
            # 检查是否点击了按钮
            if (button_x <= mouse_x <= button_x + button_width and 
                button_y <= mouse_y <= button_y + button_height):
                show_coordinates = not show_coordinates  # 切换显示状态
            
            # 检查是否点击了输出按钮
            if (output_button_x <= mouse_x <= output_button_x + output_button_width and 
                output_button_y <= mouse_y <= output_button_y + output_button_height):
                is_outputting = not is_outputting
                output_button_text = "Stop Exporting" if is_outputting else "Start Exporting"
            
            # 检查是否点击了交叉控制按钮
            if (crossing_button_x <= mouse_x <= crossing_button_x + crossing_button_width and 
                crossing_button_y <= mouse_y <= crossing_button_y + crossing_button_height):
                allow_crossing = not allow_crossing
                crossing_button_text = "Enable Crossing" if allow_crossing else "Disable Crossing"
                
                # 更新所有节点的碰撞设置
                for line in stream_lines:
                    for node in line.nodes:
                        for fixture in node.fixtures:
                            filter = fixture.filterData
                            if allow_crossing:
                                filter.maskBits = 0x0000  # 禁用碰撞
                            else:
                                filter.maskBits = 0xFFFF  # 启用碰撞
                            fixture.filterData = filter
            
            # 检查是否点击了重置按钮
            if (reset_button_x <= mouse_x <= reset_button_x + reset_button_width and 
                reset_button_y <= mouse_y <= reset_button_y + reset_button_height):
                # 重置所有流线
                for line in stream_lines:
                    line.reset_position()
                # 重置其他相关变量
                wind_speed = 0
                slider_handle_x = slider_x
                user_wind_dir = b2Vec2(0, 0)
            
            # 检查是否点击了退出按钮
            if (quit_button_x <= mouse_x <= quit_button_x + quit_button_width and 
                quit_button_y <= mouse_y <= quit_button_y + quit_button_height):
                running = False  # 结束主循环
        elif event.type == MOUSEBUTTONUP:
            if event.button == 2:  # 鼠标中键
                is_dragging = False
                offset_x += drag_offset_x
                offset_y += drag_offset_y
                drag_offset_x = 0
                drag_offset_y = 0
            elif event.button == 1:  # 鼠标左键
                is_dragging_slider = False
                drawing = False
                end_pos = pygame.mouse.get_pos()
                if start_pos and end_pos:
                    user_wind_dir = b2Vec2(end_pos[0] - start_pos[0], start_pos[1] - end_pos[1])
                    user_wind_dir.Normalize()
        elif event.type == MOUSEMOTION:
            mouse_x, mouse_y = event.pos
            if is_dragging:
                drag_offset_x = mouse_x - drag_start_pos[0]
                drag_offset_y = drag_start_pos[1] - mouse_y
            if is_dragging_slider:
                slider_handle_x = max(slider_x, min(mouse_x, slider_x + slider_width))
                wind_speed = max_wind_speed * (slider_handle_x - slider_x) / slider_width
        elif event.type == MOUSEWHEEL:
            old_scale = scale
            if event.y > 0:  # 滾輪向上
                scale *= 1.1
            elif event.y < 0:  # 滾輪向下
                scale /= 1.1
            
            # 獲取當前滑鼠位置作為縮放中心
            zoom_center = pygame.mouse.get_pos()
            
            # 調整偏移量以保持縮放中心不變
            offset_x = zoom_center[0] - (zoom_center[0] - offset_x) * (scale / old_scale)
            offset_y = zoom_center[1] - (zoom_center[1] - offset_y) * (scale / old_scale)

    screen.fill((0, 0, 0))

    # 計算正弦波風速
    wind_magnitude = wind_speed * (1 + math.sin(2 * math.pi * wind_timer / wind_period)) / 2
    wind_force = wind_magnitude * user_wind_dir
    # print(wind_force)

    # 應用用戶風力
    for line in stream_lines:
        line.apply_wind(wind_force)

    # 更新世界
    world.Step(1.0 / 60, 8, 3)

    # 繪製流線
    for line in stream_lines:
        prev_pos = None
        for node in line.nodes:
            position = to_pygame(node.position, screen.get_height())
            pygame.draw.circle(screen, (255, 255, 255), position, 2)
            
            # 显示坐标值
            if show_coordinates:
                coord_text = f"({node.position.x-200:.1f}, {node.position.y-800:.1f})"
                text_surface = font.render(coord_text, True, (255, 255, 0))
                screen.blit(text_surface, (position[0] + 5, position[1] - 10))
            
            if prev_pos:
                pygame.draw.line(screen, (255, 255, 255), prev_pos, position)
            prev_pos = position

    # 繪製用戶風力線
    if drawing and start_pos:
        current_pos = pygame.mouse.get_pos()
        pygame.draw.line(screen, (255, 0, 0), start_pos, current_pos, 2)

    # 繪製滑塊
    pygame.draw.rect(screen, (200, 200, 200), (slider_x, slider_y - slider_height // 2, slider_width, slider_height))
    pygame.draw.circle(screen, (0, 255, 0), (int(slider_handle_x), slider_y), slider_handle_radius)
    wind_speed_text = font.render(f"Wind Speed: {wind_speed:.2f}", True, (255, 255, 255))
    screen.blit(wind_speed_text, (slider_x + slider_width + 20, slider_y - slider_handle_radius))

    # 检查鼠标是否悬停在按钮上
    mouse_pos = pygame.mouse.get_pos()
    button_hover = (button_x <= mouse_pos[0] <= button_x + button_width and 
                    button_y <= mouse_pos[1] <= button_y + button_height)

    # 绘制按钮
    button_current_color = button_hover_color if button_hover else button_color
    pygame.draw.rect(screen, button_current_color, (button_x, button_y, button_width, button_height))

    # 绘制按钮文本
    button_text_surface = font.render(button_text, True, (255, 255, 255))
    text_rect = button_text_surface.get_rect(center=(button_x + button_width/2, button_y + button_height/2))
    screen.blit(button_text_surface, text_rect)

    # 检查鼠标是否悬停在输出按钮上
    output_button_hover = (output_button_x <= mouse_pos[0] <= output_button_x + output_button_width and 
                          output_button_y <= mouse_pos[1] <= output_button_y + output_button_height)

    # 绘制输出按钮
    output_button_current_color = output_button_hover_color if output_button_hover else output_button_color
    pygame.draw.rect(screen, output_button_current_color, 
                    (output_button_x, output_button_y, output_button_width, output_button_height))

    # 绘制输出按钮文本
    output_button_text_surface = font.render(output_button_text, True, (255, 255, 255))
    output_text_rect = output_button_text_surface.get_rect(
        center=(output_button_x + output_button_width/2, output_button_y + output_button_height/2))
    screen.blit(output_button_text_surface, output_text_rect)

    # 检查鼠标是否悬停在交叉控制按钮上
    crossing_button_hover = (crossing_button_x <= mouse_pos[0] <= crossing_button_x + crossing_button_width and 
                            crossing_button_y <= mouse_pos[1] <= crossing_button_y + crossing_button_height)

    # 绘制交叉控制按钮
    crossing_button_current_color = crossing_button_hover_color if crossing_button_hover else crossing_button_color
    pygame.draw.rect(screen, crossing_button_current_color, 
                    (crossing_button_x, crossing_button_y, crossing_button_width, crossing_button_height))

    # 绘制交叉控制按钮文本
    crossing_button_text_surface = font.render(crossing_button_text, True, (255, 255, 255))
    crossing_text_rect = crossing_button_text_surface.get_rect(
        center=(crossing_button_x + crossing_button_width/2, crossing_button_y + crossing_button_height/2))
    screen.blit(crossing_button_text_surface, crossing_text_rect)

    # 检查鼠标是否悬停在重置按钮上
    reset_button_hover = (reset_button_x <= mouse_pos[0] <= reset_button_x + reset_button_width and 
                         reset_button_y <= mouse_pos[1] <= reset_button_y + reset_button_height)

    # 绘制重置按钮
    reset_button_current_color = reset_button_hover_color if reset_button_hover else reset_button_color
    pygame.draw.rect(screen, reset_button_current_color, 
                    (reset_button_x, reset_button_y, reset_button_width, reset_button_height))

    # 绘制重置按钮文本
    reset_button_text_surface = font.render(reset_button_text, True, (255, 255, 255))
    reset_text_rect = reset_button_text_surface.get_rect(
        center=(reset_button_x + reset_button_width/2, reset_button_y + reset_button_height/2))
    screen.blit(reset_button_text_surface, reset_text_rect)

    # 检查鼠标是否悬停在退出按钮上
    quit_button_hover = (quit_button_x <= mouse_pos[0] <= quit_button_x + quit_button_width and 
                        quit_button_y <= mouse_pos[1] <= quit_button_y + quit_button_height)

    # 绘制退出按钮
    quit_button_current_color = quit_button_hover_color if quit_button_hover else quit_button_color
    pygame.draw.rect(screen, quit_button_current_color, 
                    (quit_button_x, quit_button_y, quit_button_width, quit_button_height))

    # 绘制退出按钮文本
    quit_button_text_surface = font.render(quit_button_text, True, (255, 255, 255))
    quit_text_rect = quit_button_text_surface.get_rect(
        center=(quit_button_x + quit_button_width/2, quit_button_y + quit_button_height/2))
    screen.blit(quit_button_text_surface, quit_text_rect)

    pygame.display.flip()
    clock.tick(60)
    wind_timer += 1

    # 輸出streamline節點座標
    if is_outputting and frame_count % output_interval == 0:  # 添加 is_outputting 条件
        stl_output_file = os.path.join(output_directory, f"output_frame_{frame_count}.stl")
        with open(stl_output_file, 'w') as f:
            # 首先找到最大的y值
            max_y = max(max(node.position.y for node in line.nodes) for line in stream_lines)
            
            for line in stream_lines:
                for node in line.nodes:
                    i = 0
                    position = node.position
                    flipped_y = flip_y_coordinate(position.y, max_y)

                    adjusted_x = position.x-200
                    adjusted_y = flipped_y-700
                    f.write(f"{adjusted_x:.6f}, {adjusted_y:.6f}\n")
                f.write("\n")  # 在每個流線之間添加一個空行
        print(f"Frame {frame_count} saved to {stl_output_file}")

    frame_count += 1

pygame.quit()
