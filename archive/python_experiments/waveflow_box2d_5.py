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

# 設定視窗尺寸
WINDOW_WIDTH = 1440
WINDOW_HEIGHT = 900
TOOLBAR_WIDTH = 300
PREVIEW_WIDTH = WINDOW_WIDTH - TOOLBAR_WIDTH
PREVIEW_HEIGHT = WINDOW_HEIGHT

screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption('Streamline Wave Flow with Wind - Enhanced UI')
font = pygame.font.SysFont(None, 24)
small_font = pygame.font.SysFont(None, 20)

# 設置 Box2D 世界（所有對象之創建、刪去、碰撞模擬等相關接口）
streamline_world = b2World(gravity=(0, 0), doSleep=True)    # 無重力，所以(0,0)

# 讀取流線數據
every_line = []
current_line = []

# 修改讀取檔案的部分
with open('seaweed_0000_clip_2.stl', 'r') as f:
    # 讀取前三個數字（分別代表不同的線段數量）
    num_lines = [int(f.readline().strip()) for _ in range(3)]
    
    # 讀取座標
    for line in f:
        line = line.strip()
        if not line:  # 如果是空行，表示一條線結束
            if current_line:
                every_line.append(current_line)
                current_line = []
            continue
        
        try:
            # 解析座標，不再加入偏移量
            x, y = map(float, line.split())
            current_line.append((x, y))
        except ValueError:
            # 如果這行不是座標，就跳過
            continue

# 確保最後一條線也被加入
if current_line:
    every_line.append(current_line)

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

smoothed_lines = [smooth_line(line) for line in every_line]

# 使用平滑的流線數據
every_line = smoothed_lines

# 計算邊界框
# 計算邊界框
min_x = min(min(line, key=lambda v: v[0])[0] for line in every_line)
max_x = max(max(line, key=lambda v: v[0])[0] for line in every_line)
min_y = min(min(line, key=lambda v: v[1])[1] for line in every_line)
max_y = max(max(line, key=lambda v: v[1])[1] for line in every_line)

# 計算流線的實際尺寸
data_width = max_x - min_x
data_height = max_y - min_y

# 計算適合預覽窗格的縮放比例（留一些邊距）
margin = 50  # 邊距像素
available_width = PREVIEW_WIDTH - 2 * margin
available_height = PREVIEW_HEIGHT - 2 * margin

# 計算縮放比例，確保流線完全適合預覽窗格
if data_width > 0 and data_height > 0:
    scale_x = available_width / data_width
    scale_y = available_height / data_height
    scale = min(scale_x, scale_y)  # 使用較小的縮放比例保持比例
else:
    scale = 1.0

# 計算居中偏移量
center_data_x = (min_x + max_x) / 2
center_data_y = (min_y + max_y) / 2
center_preview_x = PREVIEW_WIDTH / 2
center_preview_y = PREVIEW_HEIGHT / 2

# 初始化座標轉換相關的變數
offset_x = 0
offset_y = 0
drag_offset_x = 0
drag_offset_y = 0
# 設定初始偏移量讓流線居中顯示
preview_offset_x = center_preview_x - center_data_x * scale
preview_offset_y = center_preview_y - center_data_y * scale

# 將Box2D座標轉換為預覽窗格座標
def to_preview_coords(coords):
    """Convert from Box2D coordinates to preview pane coordinates."""
    return (
        int(coords[0] * scale + TOOLBAR_WIDTH + preview_offset_x + drag_offset_x),
        int(coords[1] * scale + preview_offset_y + drag_offset_y)
    )

# 在初始化变量部分添加
drawing = False
start_pos = None
end_pos = None
user_wind_dir = b2Vec2(0, 0)
max_wind_speed = 2.2
wind_speed = 0
allow_crossing = True
show_coordinates = False
show_axes = False  # 新增：控制坐標軸顯示
is_outputting = False

# 預覽窗格拖拽相關變數
is_dragging_preview = False
drag_start_pos = None

# UI 元素類別
class UIElement:
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.hover = False
    
    def is_mouse_over(self, mouse_pos):
        return self.rect.collidepoint(mouse_pos)
    
    def update_hover(self, mouse_pos):
        self.hover = self.is_mouse_over(mouse_pos)

class Button(UIElement):
    def __init__(self, x, y, width, height, text, callback=None):
        super().__init__(x, y, width, height)
        self.text = text
        self.callback = callback
        self.color = (70, 70, 70)
        self.hover_color = (100, 100, 100)
        self.text_color = (255, 255, 255)
    
    def draw(self, surface):
        color = self.hover_color if self.hover else self.color
        pygame.draw.rect(surface, color, self.rect)
        pygame.draw.rect(surface, (150, 150, 150), self.rect, 2)
        
        text_surface = small_font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        surface.blit(text_surface, text_rect)
    
    def handle_click(self):
        if self.callback:
            self.callback()

class Slider(UIElement):
    def __init__(self, x, y, width, height, min_val=0, max_val=1, initial_val=0):
        super().__init__(x, y, width, height)
        self.min_val = min_val
        self.max_val = max_val
        self.value = initial_val
        self.dragging = False
        self.handle_radius = 8
    
    def get_handle_x(self):
        ratio = (self.value - self.min_val) / (self.max_val - self.min_val)
        return self.rect.x + ratio * self.rect.width
    
    def set_value_from_x(self, x):
        ratio = max(0, min(1, (x - self.rect.x) / self.rect.width))
        self.value = self.min_val + ratio * (self.max_val - self.min_val)
    
    def draw(self, surface):
        # 繪製滑桿軌道
        track_rect = pygame.Rect(self.rect.x, self.rect.centery - 2, self.rect.width, 4)
        pygame.draw.rect(surface, (100, 100, 100), track_rect)
        
        # 繪製滑桿把手
        handle_x = self.get_handle_x()
        pygame.draw.circle(surface, (200, 200, 200), (int(handle_x), self.rect.centery), self.handle_radius)
        pygame.draw.circle(surface, (150, 150, 150), (int(handle_x), self.rect.centery), self.handle_radius, 2)
    
    def handle_mouse_down(self, mouse_pos):
        handle_x = self.get_handle_x()
        if abs(mouse_pos[0] - handle_x) <= self.handle_radius and abs(mouse_pos[1] - self.rect.centery) <= self.handle_radius:
            self.dragging = True
            return True
        return False
    
    def handle_mouse_up(self):
        self.dragging = False
    
    def handle_mouse_motion(self, mouse_pos):
        if self.dragging:
            self.set_value_from_x(mouse_pos[0])

# StreamLine 類的定義保持不變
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
for idx, line in enumerate(every_line):
    stream_line = StreamLine(idx)
    stream_line.create_stream_line(streamline_world, line)
    stream_lines.append(stream_line)

# 按鈕回調函數
# 在函數定義部分添加
def toggle_axes():
    global show_axes
    show_axes = not show_axes
    axes_button.text = "Hide Axes" if show_axes else "Show Axes"

def toggle_coordinates():
    global show_coordinates
    show_coordinates = not show_coordinates
    coord_button.text = "Hide Coordinates" if show_coordinates else "Show Coordinates"

def toggle_output():
    global is_outputting
    is_outputting = not is_outputting
    output_button.text = "Stop Exporting" if is_outputting else "Start Exporting"

def toggle_crossing():
    global allow_crossing
    allow_crossing = not allow_crossing
    crossing_button.text = "Disable Crossing" if allow_crossing else "Enable Crossing"
    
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

def reset_simulation():
    global wind_speed, user_wind_dir
    # 重置所有流线
    for line in stream_lines:
        line.reset_position()
    # 重置其他相关变量
    wind_speed = 0
    wind_slider.value = 0
    user_wind_dir = b2Vec2(0, 0)

def quit_application():
    global running
    running = False

# 創建UI元素
ui_elements = []

# 物理模擬工具區域
# 風速滑桿
wind_slider = Slider(20, 120, 260, 20, 0, max_wind_speed, 0)
ui_elements.append(wind_slider)

# 物理模擬工具按鈕
output_button = Button(20, 160, 260, 30, "Start Exporting", toggle_output)
crossing_button = Button(20, 200, 260, 30, "Enable Crossing", toggle_crossing)
reset_button = Button(20, 240, 260, 30, "Reset", reset_simulation)

# 開發工具區域按鈕
coord_button = Button(20, 320, 260, 30, "Show Coordinates", toggle_coordinates)
axes_button = Button(20, 360, 260, 30, "Show Axes", toggle_axes)

# 系統按鈕
quit_button = Button(20, 440, 260, 30, "Quit", quit_application)
# 設定Quit按鈕為紅色
quit_button.color = (120, 40, 40)  # 深紅色
quit_button.hover_color = (180, 60, 60)  # 懸停時的亮紅色

ui_elements.extend([output_button, crossing_button, reset_button, coord_button, axes_button, quit_button])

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
    # 直接返回原始y座標，不做任何轉換
    return y

# 主循環
while running:
    time_step = pygame.time.get_ticks() / 1000.0  # 獲取當前時間
    mouse_pos = pygame.mouse.get_pos()
    
    # 更新UI元素的懸停狀態
    for element in ui_elements:
        element.update_hover(mouse_pos)
    
    for event in pygame.event.get():
        if event.type == QUIT:
            running = False
        elif event.type == MOUSEBUTTONDOWN:
            mouse_x, mouse_y = event.pos
            
            if event.button == 2:  # 鼠标中键 - 預覽窗格拖拽
                if mouse_x >= TOOLBAR_WIDTH:  # 只在預覽區域內啟用拖拽
                    is_dragging_preview = True
                    drag_start_pos = (mouse_x, mouse_y)
            elif event.button == 1:  # 鼠标左键
                # 檢查是否點擊了滑桿
                if wind_slider.handle_mouse_down(mouse_pos):
                    pass  # 滑桿處理
                # 檢查是否點擊了按鈕
                elif mouse_x < TOOLBAR_WIDTH:  # 在工具欄區域
                    for element in ui_elements:
                        if isinstance(element, Button) and element.is_mouse_over(mouse_pos):
                            element.handle_click()
                            break
                else:  # 在預覽區域 - 開始繪製風力線
                    drawing = True
                    start_pos = mouse_pos
        
        elif event.type == MOUSEBUTTONUP:
            if event.button == 2:  # 鼠标中键
                if is_dragging_preview:
                    is_dragging_preview = False
                    # 將拖拽偏移加入到永久偏移中
                    preview_offset_x += drag_offset_x
                    preview_offset_y += drag_offset_y
                    drag_offset_x = 0
                    drag_offset_y = 0
            elif event.button == 1:  # 鼠标左键
                wind_slider.handle_mouse_up()
                if drawing:
                    drawing = False
                    end_pos = mouse_pos
                    if start_pos and end_pos:
                        user_wind_dir = b2Vec2(end_pos[0] - start_pos[0], start_pos[1] - end_pos[1])
                        if user_wind_dir.length > 0:
                            user_wind_dir.Normalize()
        
        elif event.type == MOUSEMOTION:
            # 處理滑桿拖拽
            wind_slider.handle_mouse_motion(mouse_pos)
            wind_speed = wind_slider.value
            
            # 處理預覽窗格拖拽
            if is_dragging_preview and drag_start_pos:
                drag_offset_x = mouse_pos[0] - drag_start_pos[0]
                drag_offset_y = mouse_pos[1] - drag_start_pos[1]
        
        elif event.type == MOUSEWHEEL:
            # 只在預覽區域內啟用縮放
            if mouse_pos[0] >= TOOLBAR_WIDTH:
                old_scale = scale
                if event.y > 0:  # 滾輪向上
                    scale *= 1.1
                elif event.y < 0:  # 滾輪向下
                    scale /= 1.1
                
                # 調整偏移量以保持縮放中心不變
                zoom_center_x = mouse_pos[0] - TOOLBAR_WIDTH
                zoom_center_y = mouse_pos[1]
                preview_offset_x = zoom_center_x - (zoom_center_x - preview_offset_x) * (scale / old_scale)
                preview_offset_y = zoom_center_y - (zoom_center_y - preview_offset_y) * (scale / old_scale)

    # 清空螢幕
    screen.fill((0, 0, 0))
    
    # 繪製工具欄背景
    pygame.draw.rect(screen, (40, 40, 40), (0, 0, TOOLBAR_WIDTH, WINDOW_HEIGHT))
    pygame.draw.line(screen, (100, 100, 100), (TOOLBAR_WIDTH, 0), (TOOLBAR_WIDTH, WINDOW_HEIGHT), 2)
    
    # 繪製工具欄標題
    title_text = font.render("Control Panel", True, (255, 255, 255))
    screen.blit(title_text, (20, 20))
    
    # 繪製物理模擬工具區域標題
    physics_title = font.render("Simulation Tools", True, (200, 200, 255))
    screen.blit(physics_title, (20, 60))
    
    # 在物理模擬工具區域下方繪製分隔線
    pygame.draw.line(screen, (100, 100, 100), (20, 90), (280, 90), 1)
    
    # 繪製風速滑桿標籤和數值
    wind_label = small_font.render(f"Wind Speed: {wind_speed:.2f}", True, (255, 255, 255))
    screen.blit(wind_label, (20, 100))
    
    # 繪製開發工具區域標題
    dev_title = font.render("Develop Tools", True, (255, 200, 100))
    screen.blit(dev_title, (20, 280))
    
    # 在開發工具區域下方繪製分隔線
    pygame.draw.line(screen, (100, 100, 100), (20, 310), (280, 310), 1)
    
    # 繪製UI元素
    for element in ui_elements:
        element.draw(screen)
    
    # 繪製預覽區域背景
    preview_rect = pygame.Rect(TOOLBAR_WIDTH, 0, PREVIEW_WIDTH, PREVIEW_HEIGHT)
    pygame.draw.rect(screen, (20, 20, 20), preview_rect)
    
    # 繪製坐標軸（如果啟用）
    if show_axes:
        # 計算坐標軸位置
        center_x = TOOLBAR_WIDTH + PREVIEW_WIDTH // 2 + preview_offset_x + drag_offset_x
        center_y = PREVIEW_HEIGHT // 2 + preview_offset_y + drag_offset_y
        
        # 繪製X軸
        if 0 <= center_y <= PREVIEW_HEIGHT:
            pygame.draw.line(screen, (100, 100, 100), 
                           (TOOLBAR_WIDTH, center_y), 
                           (WINDOW_WIDTH, center_y), 1)
        
        # 繪製Y軸
        if TOOLBAR_WIDTH <= center_x <= WINDOW_WIDTH:
            pygame.draw.line(screen, (100, 100, 100), 
                           (center_x, 0), 
                           (center_x, WINDOW_HEIGHT), 1)
        
        # 繪製原點標記
        if (TOOLBAR_WIDTH <= center_x <= WINDOW_WIDTH and 
            0 <= center_y <= WINDOW_HEIGHT):
            pygame.draw.circle(screen, (255, 100, 100), (int(center_x), int(center_y)), 3)
    
    # 計算正弦波風速
    wind_magnitude = wind_speed * (1 + math.sin(2 * math.pi * wind_timer / wind_period)) / 2
    wind_force = wind_magnitude * user_wind_dir
    
    # 應用用戶風力
    for line in stream_lines:
        line.apply_wind(wind_force)
    
    # 更新世界
    streamline_world.Step(1.0 / 60, 8, 3)
    
    # 繪製流線（限制在預覽區域內）
    pygame.draw.rect(screen, (0, 0, 0), preview_rect)  # 清空預覽區域
    
    for line in stream_lines:
        prev_pos = None
        for node in line.nodes:
            position = to_preview_coords(node.position)
            
            # 只在預覽區域內繪製
            if TOOLBAR_WIDTH <= position[0] <= WINDOW_WIDTH and 0 <= position[1] <= WINDOW_HEIGHT:
                pygame.draw.circle(screen, (255, 255, 255), position, 2)
                
                # 显示坐标值
                if show_coordinates:
                    coord_text = f"({node.position.x:.1f}, {node.position.y:.1f})"
                    text_surface = small_font.render(coord_text, True, (255, 255, 0))
                    screen.blit(text_surface, (position[0] + 5, position[1] - 10))
                
                if prev_pos and TOOLBAR_WIDTH <= prev_pos[0] <= WINDOW_WIDTH and 0 <= prev_pos[1] <= WINDOW_HEIGHT:
                    pygame.draw.line(screen, (255, 255, 255), prev_pos, position)
            prev_pos = position
    
    # 繪製用戶風力線（在預覽區域內）
    if drawing and start_pos and start_pos[0] >= TOOLBAR_WIDTH:
        current_pos = pygame.mouse.get_pos()
        if current_pos[0] >= TOOLBAR_WIDTH:
            pygame.draw.line(screen, (255, 0, 0), start_pos, current_pos, 2)
    
    pygame.display.flip()
    clock.tick(60)
    wind_timer += 1
    
    # 輸出streamline節點座標（如果啟用）
    if is_outputting and frame_count % output_interval == 0:
        output_filename = os.path.join(output_directory, f"frame_{frame_count:05d}.stl")
        with open(output_filename, 'w') as f:
            # 寫入線段數量
            f.write(f"{len(stream_lines)}\n")
            f.write("0\n")
            f.write("0\n")
            
            # 寫入每條流線的座標
            for line in stream_lines:
                for node in line.nodes:
                    # 直接輸出原始座標，不做任何轉換
                    f.write(f"{node.position.x} {node.position.y}\n")
                f.write("\n")  # 空行分隔不同的流線
    
    frame_count += 1

pygame.quit()