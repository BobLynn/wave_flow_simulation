import pygame
from pygame.locals import *
from Box2D import b2World, b2Vec2, b2_dynamicBody, b2_staticBody, b2CircleShape, b2FixtureDef, b2BodyDef, b2DistanceJointDef, b2PolygonShape, b2Filter
import random
import math
from scipy.interpolate import splprep, splev
import numpy as np
import os
from pathlib import Path

from tkinter import *
import customtkinter
from tkinter import messagebox

APP_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DATA_DIR = APP_ROOT / "data" / "samples"
OUTPUT_DIR = APP_ROOT / "outputs" / "generated_frames"

# 檔案選擇視窗類別
class STLFileSelector:
    def __init__(self):
        self.selected_file = None
        self.root = None
        
    def show_file_selector(self):
        # 創建主視窗
        self.root = customtkinter.CTk()
        self.root.title("選擇STL檔案 - Streamline Wave Flow")
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        
        # 設置主題
        customtkinter.set_appearance_mode("dark")
        customtkinter.set_default_color_theme("blue")
        
        # 標題
        title_label = customtkinter.CTkLabel(
            self.root, 
            text="選擇要載入的STL檔案", 
            font=customtkinter.CTkFont(size=20, weight="bold")
        )
        title_label.pack(pady=20)
        
        # 搜尋範例資料夾下的 STL 檔案
        stl_files = sorted(SAMPLE_DATA_DIR.glob("*.stl"))
        
        if not stl_files:
            messagebox.showerror("錯誤", f"找不到 STL 檔案：{SAMPLE_DATA_DIR}")
            self.root.destroy()
            return None
            
        # 檔案列表框架
        list_frame = customtkinter.CTkFrame(self.root)
        list_frame.pack(pady=10, padx=20, fill="both", expand=True)
        
        # 檔案列表標籤
        list_label = customtkinter.CTkLabel(
            list_frame, 
            text="可用的STL檔案：", 
            font=customtkinter.CTkFont(size=14)
        )
        list_label.pack(pady=10)
        
        # 檔案選擇變數
        self.selected_var = StringVar(value=str(stl_files[0]))
        
        # 創建檔案選項
        for file_path in stl_files:
            # 獲取檔案大小
            file_size = file_path.stat().st_size / 1024  # KB
            display_text = f"{file_path.name} ({file_size:.1f} KB)"
            
            radio_button = customtkinter.CTkRadioButton(
                list_frame,
                text=display_text,
                variable=self.selected_var,
                value=str(file_path),
                font=customtkinter.CTkFont(size=12)
            )
            radio_button.pack(pady=5, padx=20, anchor="w")
        
        # 按鈕框架
        button_frame = customtkinter.CTkFrame(self.root)
        button_frame.pack(pady=20, padx=20, fill="x")
        
        # 確認按鈕
        confirm_button = customtkinter.CTkButton(
            button_frame,
            text="開始模擬",
            command=self.confirm_selection,
            font=customtkinter.CTkFont(size=14, weight="bold"),
            height=40
        )
        confirm_button.pack(side="left", padx=10, fill="x", expand=True)
        
        # 取消按鈕
        cancel_button = customtkinter.CTkButton(
            button_frame,
            text="取消",
            command=self.cancel_selection,
            font=customtkinter.CTkFont(size=14),
            height=40,
            fg_color="gray",
            hover_color="darkgray"
        )
        cancel_button.pack(side="right", padx=10, fill="x", expand=True)
        
        # 居中顯示視窗
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() // 2) - (500 // 2)
        y = (self.root.winfo_screenheight() // 2) - (400 // 2)
        self.root.geometry(f"500x400+{x}+{y}")
        
        # 運行視窗
        self.root.mainloop()
        
        return self.selected_file
    
    def confirm_selection(self):
        self.selected_file = self.selected_var.get()
        self.root.destroy()
    
    def cancel_selection(self):
        self.selected_file = None
        self.root.destroy()

# 載入STL檔案的函數
def load_stl_file(filename):
    every_line = []
    current_line = []
    file_path = Path(filename)
    
    try:
        with open(file_path, 'r') as f:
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
                    # 解析座標
                    x, y = map(float, line.split())
                    current_line.append((x, y))
                except ValueError:
                    # 跳過無法解析的行
                    continue
        
        # 添加最後一條線
        if current_line:
            every_line.append(current_line)
            
        return every_line
        
    except Exception as e:
        messagebox.showerror("錯誤", f"載入檔案時發生錯誤：{str(e)}")
        return None

# 主程式入口
def main():
    # 顯示檔案選擇視窗
    selector = STLFileSelector()
    selected_file = selector.show_file_selector()
    
    if not selected_file:
        print("未選擇檔案，程式結束")
        return
    
    print(f"選擇的檔案：{selected_file}")
    
    # 載入選擇的STL檔案
    every_line = load_stl_file(selected_file)
    
    if not every_line:
        print("載入檔案失敗，程式結束")
        return
    
    # 啟動Pygame模擬
    start_simulation(every_line, selected_file)

# 模擬主程式
def start_simulation(every_line, filename):
    # 初始化 Pygame
    pygame.init()
    
    # 設定視窗尺寸
    WINDOW_WIDTH = 1440
    WINDOW_HEIGHT = 900
    TOOLBAR_WIDTH = 300
    PREVIEW_WIDTH = WINDOW_WIDTH - TOOLBAR_WIDTH
    PREVIEW_HEIGHT = WINDOW_HEIGHT
    
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    display_filename = Path(filename).name
    pygame.display.set_caption(f'Streamline Wave Flow - {display_filename}')
    font = pygame.font.SysFont(None, 24)
    small_font = pygame.font.SysFont(None, 20)
    
    # 設置 Box2D 世界
    streamline_world = b2World(gravity=(0, 0), doSleep=True)
    
    # 平滑處理流線
    def smooth_line(line, num_points=50):
        if len(line) < 4:
            return line
        
        line_array = np.array(line)
        x = line_array[:, 0]
        y = line_array[:, 1]
        
        try:
            tck, u = splprep([x, y], s=0, per=False)
            u_new = np.linspace(0, 1, num_points)
            x_new, y_new = splev(u_new, tck)
            return list(zip(x_new, y_new))
        except:
            return line
    
    smoothed_lines = [smooth_line(line) for line in every_line]
    every_line = smoothed_lines
    
    # 計算自動縮放和居中
    if every_line:
        min_x = min(min(line, key=lambda v: v[0])[0] for line in every_line)
        max_x = max(max(line, key=lambda v: v[0])[0] for line in every_line)
        min_y = min(min(line, key=lambda v: v[1])[1] for line in every_line)
        max_y = max(max(line, key=lambda v: v[1])[1] for line in every_line)
        
        # 計算數據尺寸
        data_width = max_x - min_x
        data_height = max_y - min_y
        
        # 計算可用空間（留出邊距）
        margin = 50
        available_width = PREVIEW_WIDTH - 2 * margin
        available_height = PREVIEW_HEIGHT - 2 * margin
        
        # 計算縮放比例
        if data_width > 0 and data_height > 0:
            scale_x = available_width / data_width
            scale_y = available_height / data_height
            scale = min(scale_x, scale_y)
        else:
            scale = 1.0
        
        # 計算居中偏移
        center_data_x = (min_x + max_x) / 2
        center_data_y = (min_y + max_y) / 2
        center_preview_x = PREVIEW_WIDTH / 2
        center_preview_y = PREVIEW_HEIGHT / 2
        
        offset_x = 0
        offset_y = 0
        drag_offset_x = 0
        drag_offset_y = 0
        
        preview_offset_x = center_preview_x - center_data_x * scale
        preview_offset_y = center_preview_y - center_data_y * scale
    
    # 座標轉換函數
    def to_preview_coords(coords):
        x = coords[0] * scale + TOOLBAR_WIDTH + preview_offset_x + drag_offset_x
        y = coords[1] * scale + preview_offset_y + drag_offset_y
        return (int(x), int(y))
    
    # 其餘的類別和函數定義（與原始檔案相同）
    # ... existing code ...
    
    # UI元素和遊戲變數
    drawing = False
    start_pos = None
    end_pos = None
    user_wind_dir = b2Vec2(0, 0)
    max_wind_speed = 2.2
    wind_speed = 0
    allow_crossing = True
    show_coordinates = False
    show_axes = False
    is_outputting = False
    
    is_dragging_preview = False
    drag_start_pos = None
    
    # UI元素類別（與原始檔案相同）
    class UIElement:
        def __init__(self, x, y, width, height):
            self.x = x
            self.y = y
            self.width = width
            self.height = height
            self.hovered = False
        
        def is_mouse_over(self, mouse_pos):
            return (self.x <= mouse_pos[0] <= self.x + self.width and 
                   self.y <= mouse_pos[1] <= self.y + self.height)
        
        def update_hover(self, mouse_pos):
            self.hovered = self.is_mouse_over(mouse_pos)
    
    class Button(UIElement):
        def __init__(self, x, y, width, height, text, callback=None):
            super().__init__(x, y, width, height)
            self.text = text
            self.callback = callback
            self.color = (70, 70, 70)
            self.hover_color = (100, 100, 100)
            self.text_color = (255, 255, 255)
        
        def draw(self, surface):
            color = self.hover_color if self.hovered else self.color
            pygame.draw.rect(surface, color, (self.x, self.y, self.width, self.height))
            pygame.draw.rect(surface, (150, 150, 150), (self.x, self.y, self.width, self.height), 1)
            
            text_surface = font.render(self.text, True, self.text_color)
            text_rect = text_surface.get_rect(center=(self.x + self.width//2, self.y + self.height//2))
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
        
        def get_handle_x(self):
            ratio = (self.value - self.min_val) / (self.max_val - self.min_val)
            return self.x + ratio * self.width
        
        def set_value_from_x(self, x):
            ratio = max(0, min(1, (x - self.x) / self.width))
            self.value = self.min_val + ratio * (self.max_val - self.min_val)
        
        def draw(self, surface):
            pygame.draw.rect(surface, (50, 50, 50), (self.x, self.y, self.width, self.height))
            pygame.draw.rect(surface, (150, 150, 150), (self.x, self.y, self.width, self.height), 1)
            
            handle_x = self.get_handle_x()
            handle_color = (255, 255, 255) if self.hovered else (200, 200, 200)
            pygame.draw.circle(surface, handle_color, (int(handle_x), self.y + self.height//2), 8)
        
        def handle_mouse_down(self, mouse_pos):
            if self.is_mouse_over(mouse_pos):
                self.dragging = True
                self.set_value_from_x(mouse_pos[0])
                return True
            return False
        
        def handle_mouse_up(self):
            self.dragging = False
        
        def handle_mouse_motion(self, mouse_pos):
            if self.dragging:
                self.set_value_from_x(mouse_pos[0])
    
    # StreamLine類別（與原始檔案相同）
    class StreamLine:
        def __init__(self, index):
            self.index = index
            self.nodes = []
            self.joints = []
            self.original_positions = []
        
        def create_node(self, world, x, y, is_static=False):
            body_def = b2BodyDef()
            body_def.type = b2_staticBody if is_static else b2_dynamicBody
            body_def.position = (x, y)
            
            body = world.CreateBody(body_def)
            
            shape = b2CircleShape(radius=0.1)
            fixture_def = b2FixtureDef(
                shape=shape,
                density=1.0,
                friction=0.3,
                restitution=0.6
            )
            
            filter = b2Filter()
            filter.categoryBits = 0x0001
            if allow_crossing:
                filter.maskBits = 0x0000
            else:
                filter.maskBits = 0xFFFF
            fixture_def.filter = filter
            
            body.CreateFixture(fixture_def)
            return body
        
        def connect_nodes(self, world, bodyA, bodyB, frequency_hz):
            joint_def = b2DistanceJointDef()
            joint_def.bodyA = bodyA
            joint_def.bodyB = bodyB
            joint_def.localAnchorA = (0, 0)
            joint_def.localAnchorB = (0, 0)
            
            distance = ((bodyA.position.x - bodyB.position.x)**2 + 
                       (bodyA.position.y - bodyB.position.y)**2)**0.5
            joint_def.length = distance
            
            joint_def.frequencyHz = frequency_hz
            joint_def.dampingRatio = 0.7
            
            joint = world.CreateJoint(joint_def)
            return joint
        
        def create_stream_line(self, world, points):
            for i, (x, y) in enumerate(points):
                is_static = (i == 0)
                node = self.create_node(world, x, y, is_static)
                self.nodes.append(node)
                self.original_positions.append((x, y))
                
                if i > 0:
                    joint = self.connect_nodes(world, self.nodes[i-1], node, 2.0)
                    self.joints.append(joint)
        
        def apply_wind(self, wind_force):
            for node in self.nodes:
                if node.type == b2_dynamicBody:
                    node.ApplyForceToCenter(wind_force, True)
        
        def reset_position(self):
            for i, node in enumerate(self.nodes):
                if i < len(self.original_positions):
                    x, y = self.original_positions[i]
                    node.position = b2Vec2(x, y)
                    node.linearVelocity = b2Vec2(0, 0)
                    node.angularVelocity = 0
    
    # 創建流線
    stream_lines = []
    for idx, line in enumerate(every_line):
        stream_line = StreamLine(idx)
        stream_line.create_stream_line(streamline_world, line)
        stream_lines.append(stream_line)
    
    # 控制函數
    def toggle_axes():
        nonlocal show_axes
        show_axes = not show_axes
        axes_button.text = "Hide Axes" if show_axes else "Show Axes"
    
    def toggle_coordinates():
        nonlocal show_coordinates
        show_coordinates = not show_coordinates
        coord_button.text = "Hide Coordinates" if show_coordinates else "Show Coordinates"
    
    def toggle_output():
        nonlocal is_outputting
        is_outputting = not is_outputting
        output_button.text = "Stop Exporting" if is_outputting else "Start Exporting"
    
    def toggle_crossing():
        nonlocal allow_crossing
        allow_crossing = not allow_crossing
        crossing_button.text = "Disable Crossing" if allow_crossing else "Enable Crossing"
        
        for line in stream_lines:
            for node in line.nodes:
                for fixture in node.fixtures:
                    filter = fixture.filterData
                    if allow_crossing:
                        filter.maskBits = 0x0000
                    else:
                        filter.maskBits = 0xFFFF
                    fixture.filterData = filter
    
    def reset_simulation():
        for line in stream_lines:
            line.reset_position()
    
    def quit_application():
        nonlocal running
        running = False
    
    # 創建UI元素
    ui_elements = []
    
    # 風速滑桿
    wind_slider = Slider(20, 120, 260, 20, 0, max_wind_speed, 0)
    ui_elements.append(wind_slider)
    
    # 按鈕
    output_button = Button(20, 160, 260, 30, "Start Exporting", toggle_output)
    crossing_button = Button(20, 200, 260, 30, "Enable Crossing", toggle_crossing)
    reset_button = Button(20, 240, 260, 30, "Reset", reset_simulation)
    
    coord_button = Button(20, 320, 260, 30, "Show Coordinates", toggle_coordinates)
    axes_button = Button(20, 360, 260, 30, "Show Axes", toggle_axes)
    
    quit_button = Button(20, 440, 260, 30, "Quit", quit_application)
    quit_button.color = (120, 40, 40)
    quit_button.hover_color = (180, 60, 60)
    
    ui_elements.extend([output_button, crossing_button, reset_button, coord_button, axes_button, quit_button])
    
    # 主遊戲迴圈
    running = True
    clock = pygame.time.Clock()
    wind_timer = 0
    wind_period = 60
    
    output_directory = OUTPUT_DIR
    output_directory.mkdir(parents=True, exist_ok=True)
    frame_count = 0
    output_interval = 10
    
    while running:
        time_step = pygame.time.get_ticks() / 1000.0
        mouse_pos = pygame.mouse.get_pos()
        
        for element in ui_elements:
            element.update_hover(mouse_pos)
        
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == MOUSEBUTTONDOWN:
                mouse_x, mouse_y = event.pos
                
                if event.button == 2:  # 中鍵拖拽
                    if mouse_x >= TOOLBAR_WIDTH:
                        is_dragging_preview = True
                        drag_start_pos = (mouse_x, mouse_y)
                elif event.button == 1:  # 左鍵
                    if wind_slider.handle_mouse_down(mouse_pos):
                        pass
                    elif mouse_x < TOOLBAR_WIDTH:
                        for element in ui_elements:
                            if isinstance(element, Button) and element.is_mouse_over(mouse_pos):
                                element.handle_click()
                                break
                    else:
                        drawing = True
                        start_pos = mouse_pos
            
            elif event.type == MOUSEBUTTONUP:
                if event.button == 2:
                    if is_dragging_preview:
                        is_dragging_preview = False
                        preview_offset_x += drag_offset_x
                        preview_offset_y += drag_offset_y
                        drag_offset_x = 0
                        drag_offset_y = 0
                elif event.button == 1:
                    wind_slider.handle_mouse_up()
                    if drawing:
                        drawing = False
                        end_pos = mouse_pos
                        if start_pos and end_pos:
                            user_wind_dir = b2Vec2(end_pos[0] - start_pos[0], start_pos[1] - end_pos[1])
                            if user_wind_dir.length > 0:
                                user_wind_dir.Normalize()
            
            elif event.type == MOUSEMOTION:
                wind_slider.handle_mouse_motion(mouse_pos)
                wind_speed = wind_slider.value
                
                if is_dragging_preview and drag_start_pos:
                    drag_offset_x = mouse_pos[0] - drag_start_pos[0]
                    drag_offset_y = mouse_pos[1] - drag_start_pos[1]
            
            elif event.type == MOUSEWHEEL:
                if mouse_pos[0] >= TOOLBAR_WIDTH:
                    old_scale = scale
                    if event.y > 0:
                        scale *= 1.1
                    elif event.y < 0:
                        scale /= 1.1
                    
                    zoom_center_x = mouse_pos[0] - TOOLBAR_WIDTH
                    zoom_center_y = mouse_pos[1]
                    preview_offset_x = zoom_center_x - (zoom_center_x - preview_offset_x) * (scale / old_scale)
                    preview_offset_y = zoom_center_y - (zoom_center_y - preview_offset_y) * (scale / old_scale)
        
        # 清空螢幕
        screen.fill((0, 0, 0))
        
        # 繪製工具欄
        pygame.draw.rect(screen, (40, 40, 40), (0, 0, TOOLBAR_WIDTH, WINDOW_HEIGHT))
        pygame.draw.line(screen, (100, 100, 100), (TOOLBAR_WIDTH, 0), (TOOLBAR_WIDTH, WINDOW_HEIGHT), 2)
        
        # 標題
        title_text = font.render("Control Panel", True, (255, 255, 255))
        screen.blit(title_text, (20, 20))
        
        # 檔案名稱顯示
        file_text = small_font.render(f"File: {display_filename}", True, (200, 255, 200))
        screen.blit(file_text, (20, 45))
        
        # Physics Simulation Tools
        physics_title = font.render("Simulation Tools", True, (200, 200, 255))
        screen.blit(physics_title, (20, 80))
        pygame.draw.line(screen, (100, 100, 100), (20, 110), (280, 110), 1)
        
        wind_label = small_font.render(f"Wind Speed: {wind_speed:.2f}", True, (255, 255, 255))
        screen.blit(wind_label, (20, 100))
        
        # Develop Tools
        dev_title = font.render("Develop Tools", True, (255, 200, 100))
        screen.blit(dev_title, (20, 280))
        pygame.draw.line(screen, (100, 100, 100), (20, 310), (280, 310), 1)
        
        # 繪製UI元素
        for element in ui_elements:
            element.draw(screen)
        
        # 繪製預覽區域
        preview_rect = pygame.Rect(TOOLBAR_WIDTH, 0, PREVIEW_WIDTH, PREVIEW_HEIGHT)
        pygame.draw.rect(screen, (20, 20, 20), preview_rect)
        
        # 繪製座標軸
        if show_axes:
            center_x = TOOLBAR_WIDTH + PREVIEW_WIDTH // 2 + preview_offset_x + drag_offset_x
            center_y = PREVIEW_HEIGHT // 2 + preview_offset_y + drag_offset_y
            
            if 0 <= center_y <= PREVIEW_HEIGHT:
                pygame.draw.line(screen, (100, 100, 100), 
                               (TOOLBAR_WIDTH, center_y), 
                               (WINDOW_WIDTH, center_y), 1)
            
            if TOOLBAR_WIDTH <= center_x <= WINDOW_WIDTH:
                pygame.draw.line(screen, (100, 100, 100), 
                               (center_x, 0), 
                               (center_x, WINDOW_HEIGHT), 1)
            
            if (TOOLBAR_WIDTH <= center_x <= WINDOW_WIDTH and 
                0 <= center_y <= WINDOW_HEIGHT):
                pygame.draw.circle(screen, (255, 100, 100), (int(center_x), int(center_y)), 3)
        
        # 應用風力
        wind_magnitude = wind_speed * (1 + math.sin(2 * math.pi * wind_timer / wind_period)) / 2
        wind_force = wind_magnitude * user_wind_dir
        
        for line in stream_lines:
            line.apply_wind(wind_force)
        
        # 更新物理世界
        streamline_world.Step(1.0 / 60, 8, 3)
        
        # 繪製流線
        pygame.draw.rect(screen, (0, 0, 0), preview_rect)
        
        for line in stream_lines:
            prev_pos = None
            for node in line.nodes:
                position = to_preview_coords(node.position)
                
                if TOOLBAR_WIDTH <= position[0] <= WINDOW_WIDTH and 0 <= position[1] <= WINDOW_HEIGHT:
                    pygame.draw.circle(screen, (255, 255, 255), position, 2)
                    
                    if show_coordinates:
                        coord_text = f"({node.position.x:.1f}, {node.position.y:.1f})"
                        text_surface = small_font.render(coord_text, True, (255, 255, 0))
                        screen.blit(text_surface, (position[0] + 5, position[1] - 10))
                    
                    if prev_pos and TOOLBAR_WIDTH <= prev_pos[0] <= WINDOW_WIDTH and 0 <= prev_pos[1] <= WINDOW_HEIGHT:
                        pygame.draw.line(screen, (255, 255, 255), prev_pos, position)
                prev_pos = position
        
        # 繪製風力線
        if drawing and start_pos and start_pos[0] >= TOOLBAR_WIDTH:
            current_pos = pygame.mouse.get_pos()
            if current_pos[0] >= TOOLBAR_WIDTH:
                pygame.draw.line(screen, (255, 0, 0), start_pos, current_pos, 2)
        
        pygame.display.flip()
        clock.tick(60)
        wind_timer += 1
        
        # 輸出檔案
        if is_outputting and frame_count % output_interval == 0:
            output_filename = output_directory / f"frame_{frame_count:05d}.stl"
            with open(output_filename, 'w') as f:
                f.write(f"{len(stream_lines)}\n")
                f.write("0\n")
                f.write("0\n")
                
                for line in stream_lines:
                    for node in line.nodes:
                        f.write(f"{node.position.x} {node.position.y}\n")
                    f.write("\n")
        
        frame_count += 1
    
    pygame.quit()

# 執行主程式
if __name__ == "__main__":
    main()
