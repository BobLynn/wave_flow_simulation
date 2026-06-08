import numpy as np
import matplotlib.pyplot as plt
# from tqdm import tqdm
# import time

def read_stl_2d(file_content):
    all_segments = []
    current_segment = []
    
    # 解析每一行
    for line in file_content.split('\n'):
        # 遇到空行時，保存當前線段並重新開始
        if not line.strip():
            if current_segment:
                all_segments.append(np.array(current_segment))
                current_segment = []
            continue
            
        # 檢查是否為頂點行
        if line.startswith('Vertex'):
            try:
                # 解析格式如 "Vertex 0: 520.753484, 350.285407"
                parts = line.split(':')
                # print(parts)
                coords = parts[1].strip().split(',')
                x = float(coords[0])
                y = float(coords[1])
                current_segment.append([x, y])
            except:
                continue
    
    # 添加最後一個線段（如果有的話）
    if current_segment:
        all_segments.append(np.array(current_segment))
    
    return all_segments

def plot_2d_lines(segments):
    # 創建新的圖形
    plt.figure(figsize=(8, 8))
    
    # 分別繪製每個線段
    for segment in segments:
        plt.plot(segment[:, 0], segment[:, 1], 'b-', linewidth=0.5)
    
    # 設置軸的比例相等
    plt.axis('equal')
    
    # 添加標題和軸標籤
    plt.title('2D STL Visualization')
    plt.xlabel('X')
    plt.ylabel('Y')
    
    # 顯示網格
    plt.grid(True, linestyle='--', alpha=0.3)
    
    # 顯示圖形
    plt.show()

# 主程序
def main():
    # 讀取文件內容
    with open('parsed_data_owl_clip_2.txt', 'r', encoding='utf-8') as f:
        # parsed_data_horse_clip_1_2.txt
        # parsed_data_horse_clip_1.txt
        # parsed_data_horse_clip_7.txt
        # parsed_data_owl_clip_1.txt
        # parsed_data_owl_clip_2.txt
        file_content = f.read()
    
    # 解析頂點
    segments = read_stl_2d(file_content)
    
    # 繪製圖形
    plot_2d_lines(segments)

if __name__ == "__main__":
    main()