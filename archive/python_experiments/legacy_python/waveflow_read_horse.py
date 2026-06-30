import os

# 文件路径
file_path = './Data/horse/hair2/horse_0000_clip_1.stl'      #'./Data/horse/hair1/horse_0000_clip_1.stl'      # './Data/rose/rose_0000_clip_7.stl'
output_path = './parsed_data_clip_1_1.txt'                    #'./parsed_data_clip_7.txt'

# 读取文件并解析内容
vertices = []
original_lines = []

with open(file_path, 'r') as file:
    # 跳过头三行数据
    for _ in range(3):
        next(file)
    for line in file:
        original_lines.append(line)  # 保留原始行
        stripped_line = line.strip()
        if stripped_line:  # 跳过空行
            # 尝试解析为两个浮点数的坐标
            try:
                x, y = map(float, stripped_line.split())
                vertices.append((x, y))
            except ValueError:
                continue  # 如果不能解析为两个浮点数，跳过该行

# 打开一个 txt 文件写入解析后的顶点数据，并保留原始换行符
with open(output_path, 'w') as f:
    vertex_index = 0
    for original_line in original_lines:
        stripped_line = original_line.strip()
        if stripped_line:  # 如果该行不是空行且解析成功，则写入顶点数据
            try:
                x, y = map(float, stripped_line.split())
                f.write(f'Vertex {vertex_index}: {x}, {y}\n')
                vertex_index += 1
            except ValueError:
                pass  # 跳过无法解析的行
        else:
            f.write(original_line)  # 保留空行

# 打印解析后的顶点数据
with open(output_path, 'r') as f:
    parsed_data = f.read()

print(parsed_data)
