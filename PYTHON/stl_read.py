import numpy as np
import matplotlib.pyplot as plt

def read_stl_2d(file_path):
    points = []
    current_line = []
    
    with open(file_path, 'r') as f:
        for line in f:
            # 跳過空行
            if not line.strip():
                if current_line:
                    points.append(current_line)
                    current_line = []
                continue
                
            # 解析座標
            try:
                x, y = map(float, line.strip().split(','))
                current_line.append([x, y])
            except:
                print(f"无法解析行: {line.strip()}")  # 添加错误信息
                continue
    
    # 添加最後一條線
    if current_line:
        points.append(current_line)
    
    # 添加数据检查
    print(f"读取到的线条数量: {len(points)}")
    if points:
        print(f"第一条线的点数: {len(points[0])}")
        print(f"数据样例: {points[0][:2]}")  # 显示第一条线的前两个点
    
    return points

def plot_2d_lines(points):
    if not points:
        print("警告：没有数据可以绘制！")
        return
        
    # 創建新的圖形
    plt.figure(figsize=(8, 8))
    
    # 获取数据范围
    all_points = np.concatenate([np.array(line) for line in points])
    x_min, x_max = np.min(all_points[:, 0]), np.max(all_points[:, 0])
    y_min, y_max = np.min(all_points[:, 1]), np.max(all_points[:, 1])
    print(f"数据范围: X[{x_min:.2f}, {x_max:.2f}], Y[{y_min:.2f}, {y_max:.2f}]")
    
    # 繪製每條線
    for line in points:
        line = np.array(line)
        plt.plot(line[:, 0], line[:, 1], 'b-', linewidth=0.5)
    
    # 設置軸的比例相等
    plt.axis('equal')
    
    # 添加標題和軸標籤
    plt.title('2D STL Visualization')
    plt.xlabel('X')
    plt.ylabel('Y')
    
    # 顯示圖形
    plt.show()

# 主程序
def main():
    # 讀取文件
    # file_path = 'output_frames/output_frame_0.stl'  # 請確保路徑正確
    file_path = './parsed_data_owl_clip_1.txt'  # 請確保路徑正確
    points = read_stl_2d(file_path)
    
    # 繪製圖形
    plot_2d_lines(points)

if __name__ == "__main__":
    main()