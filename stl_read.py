import numpy as np
import matplotlib.pyplot as plt

def read_stl_coordinates(file_path):
    # 讀取文件
    with open(file_path, 'r') as f:
        lines = f.readlines()
    
    # # 獲取前三個數字（分別代表不同的線段數量）
    # num_lines = [int(lines[i]) for i in range(3)]
    
    # 初始化存儲座標的列表
    coordinates = []
    current_line = []
    
    # 從第4行開始讀取座標
    for line in lines[3:]:
        # 跳過空行
        if line.strip() == '':
            if current_line:
                coordinates.append(current_line)
                current_line = []
            continue
        
        # 解析座標
        try:
            x, y = map(float, line.strip().split())
            current_line.append((x, y))
        except ValueError:
            # 如果這行不是座標，就跳過
            if current_line:
                coordinates.append(current_line)
                current_line = []
    
    # 添加最後一條線（如果有的話）
    if current_line:
        coordinates.append(current_line)
    
    return coordinates

def plot_coordinates(coordinates):
    # 創建新的圖形
    plt.figure(figsize=(10, 10))
    
    # 繪製每條線
    for line in coordinates:
        # 將座標分解為x和y列表
        x, y = zip(*line)
        plt.plot(x, y, '-', linewidth=1)
        
        # # 在每個點上顯示座標值
        # for i, (x_coord, y_coord) in enumerate(zip(x, y)):
        #     # 格式化座標文字，只顯示小數點後1位
        #     coord_text = f'({x_coord:.1f}, {y_coord:.1f})'
        #     # 添加文字標籤，設置較小的字體大小和偏移量
        #     plt.annotate(coord_text, 
        #                 (x_coord, y_coord),
        #                 xytext=(5, 5),  # 文字偏移量
        #                 textcoords='offset points',
        #                 fontsize=8,  # 字體大小
        #                 alpha=0.7)  # 透明度
    
    # 設置圖形屬性
    plt.title('STL File Visualization')
    plt.xlabel('X Coordinate')
    plt.ylabel('Y Coordinate')
    plt.axis('equal')  # 保持比例一致
    plt.grid(True)
    
    # 顯示圖形
    plt.show()

def main():
    # 文件路徑
    file_path = 'output_frame_72810.stl'
    # owl_0000_clip_3horse_0000_clip_10.stl
    # seaweed_0000_clip_1.stl
    # seaweed_0000_clip_2.stl
    # horse_0000_clip_10.stl
    
    # 讀取座標
    coordinates = read_stl_coordinates(file_path)
    
    # 繪製圖形
    plot_coordinates(coordinates)

if __name__ == '__main__':
    main()