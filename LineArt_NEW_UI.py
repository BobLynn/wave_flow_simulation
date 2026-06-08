import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
                             QPushButton, QRadioButton, QCheckBox, QLineEdit, QSpinBox,
                             QGroupBox, QLabel, QScrollArea, QTabWidget)

class PropertiesWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Properties")
        self.setGeometry(100, 100, 400, 600)  # 設置視窗大小

        # 主部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # 創建 QTabWidget 來實現標籤頁
        tab_widget = QTabWidget()
        main_layout.addWidget(tab_widget)

        # 第一個標籤頁：Basic Config
        basic_config_tab = QWidget()
        basic_config_layout = QVBoxLayout(basic_config_tab)

        # 創建一個 QScrollArea 給第一個標籤頁
        basic_scroll_area = QScrollArea()
        basic_scroll_area.setWidgetResizable(True)
        basic_config_layout.addWidget(basic_scroll_area)

        # 創建容器部件，用於存放第一個標籤頁的控件
        basic_container_widget = QWidget()
        basic_container_layout = QVBoxLayout(basic_container_widget)

        # Super-Path 區域
        super_path_group = QGroupBox("Super-Path")
        super_path_layout = QVBoxLayout()
        self.super_path_input = QLineEdit("D:\\MY_CODING_PROJECTS\\Stream_Animation\\03_Line_Art_Animation\\LineA")
        super_path_layout.addWidget(self.super_path_input)
        super_path_group.setLayout(super_path_layout)
        basic_container_layout.addWidget(super_path_group)

        # Mesh 區域
        mesh_group = QGroupBox("Mesh")
        mesh_layout = QVBoxLayout()
        self.mesh_input = QLineEdit("D:\\MY_CODING_PROJECTS\\Stream_Animation\\03_Line_Art_Animation\\LineA")
        mesh_layout.addWidget(self.mesh_input)
        mesh_group.setLayout(mesh_layout)
        basic_container_layout.addWidget(mesh_group)

        # Front Image 區域
        front_image_group = QGroupBox("Front Image")
        front_image_layout = QVBoxLayout()
        self.front_image_input = QLineEdit("D:\\MY_CODING_PROJECTS\\Stream_Animation\\03_Line_Art_Animation\\LineA")
        front_image_layout.addWidget(self.front_image_input)
        front_image_group.setLayout(front_image_layout)
        basic_container_layout.addWidget(front_image_group)

        # Back Image 區域
        back_image_group = QGroupBox("Back Image")
        back_image_layout = QVBoxLayout()
        self.back_image_input = QLineEdit("coca-cola-back.svg")
        back_image_layout.addWidget(self.back_image_input)
        back_image_group.setLayout(back_image_layout)
        basic_container_layout.addWidget(back_image_group)

        # 按鈕區域
        button_group = QGroupBox("Actions")
        button_layout = QVBoxLayout()

        # 第一組按鈕
        self.set_mesh_btn = QPushButton("Set Mesh and ALL_D")
        self.read_mesh_btn = QPushButton("Read Mesh")
        self.save_mesh_btn = QPushButton("Save Mesh")
        button_layout.addWidget(self.set_mesh_btn)
        button_layout.addWidget(self.read_mesh_btn)
        button_layout.addWidget(self.save_mesh_btn)

        # 第二組按鈕
        self.set_front_image_btn = QPushButton("Set Front Image")
        self.read_front_image_btn = QPushButton("Read Front Image")
        self.read_back_image_btn = QPushButton("Read Back Image")
        button_layout.addWidget(self.set_front_image_btn)
        button_layout.addWidget(self.read_front_image_btn)
        button_layout.addWidget(self.read_back_image_btn)

        # 第三組按鈕
        self.layer_up_btn = QPushButton("Layer Up")
        self.layer_down_btn = QPushButton("Layer Down")
        button_layout.addWidget(self.layer_up_btn)
        button_layout.addWidget(self.layer_down_btn)

        button_group.setLayout(button_layout)
        basic_container_layout.addWidget(button_group)

        # 單選框區域
        side_group = QGroupBox("Side")
        side_layout = QHBoxLayout()
        self.front_side_radio = QRadioButton("Front Side")
        self.back_side_radio = QRadioButton("Back Side")
        self.front_side_radio.setChecked(True)
        side_layout.addWidget(self.front_side_radio)
        side_layout.addWidget(self.back_side_radio)
        side_group.setLayout(side_layout)
        basic_container_layout.addWidget(side_group)

        # 複選框和輸入框區域
        options_group = QGroupBox("Options")
        options_layout = QVBoxLayout()

        self.smoothing_check = QCheckBox("Smoothing")
        self.snap_check = QCheckBox("Snap")
        self.flip_vertical_check = QCheckBox("Flip Vertical")
        self.flip_horizontal_check = QCheckBox("Flip Horizontal")
        self.stencil_check = QCheckBox("Stencil")

        options_layout.addWidget(self.smoothing_check)
        options_layout.addWidget(self.snap_check)

        # Segments 輸入框
        segments_layout = QHBoxLayout()
        segments_label = QLabel("Segments:")
        self.segments_input = QSpinBox()
        self.segments_input.setValue(20)
        segments_layout.addWidget(segments_label)
        segments_layout.addWidget(self.segments_input)
        options_layout.addLayout(segments_layout)

        # Maximum Triangle Area 輸入框
        max_triangle_layout = QHBoxLayout()
        max_triangle_label = QLabel("Maximum Triangle Area:")
        self.max_triangle_input = QLineEdit("0.0001")
        max_triangle_layout.addWidget(max_triangle_label)
        max_triangle_layout.addWidget(self.max_triangle_input)
        options_layout.addLayout(max_triangle_layout)

        options_layout.addWidget(self.flip_vertical_check)
        options_layout.addWidget(self.flip_horizontal_check)
        options_layout.addWidget(self.stencil_check)

        options_group.setLayout(options_layout)
        basic_container_layout.addWidget(options_group)

        # 將容器部件設置為第一個標籤頁的 QScrollArea 內容
        basic_scroll_area.setWidget(basic_container_widget)
        tab_widget.addTab(basic_config_tab, "Basic Config")

        # 第二個標籤頁：Streamline Frame
        streamline_tab = QWidget()
        streamline_layout = QVBoxLayout(streamline_tab)

        # 創建一個 QScrollArea 給第二個標籤頁
        streamline_scroll_area = QScrollArea()
        streamline_scroll_area.setWidgetResizable(True)
        streamline_layout.addWidget(streamline_scroll_area)

        # 創建容器部件，用於存放第二個標籤頁的控件
        streamline_container_widget = QWidget()
        streamline_container_layout = QVBoxLayout(streamline_container_widget)

        # 最後一組按鈕
        final_button_group = QGroupBox("Final Actions")
        final_button_layout = QVBoxLayout()

        self.allocate_cage_btn = QPushButton("Allocate Cage")
        self.release_cage_btn = QPushButton("Release Cage")
        self.vertical_reverse_btn = QPushButton("Vertical Reverse")
        self.dump_all_layer_btn = QPushButton("Dump All Layer")

        final_button_layout.addWidget(self.allocate_cage_btn)
        final_button_layout.addWidget(self.release_cage_btn)
        final_button_layout.addWidget(self.vertical_reverse_btn)
        final_button_layout.addWidget(self.dump_all_layer_btn)

        final_button_group.setLayout(final_button_layout)
        streamline_container_layout.addWidget(final_button_group)

        # Spine 單選框
        spine_group = QGroupBox("Spine")
        spine_layout = QHBoxLayout()
        self.spine_radio = QRadioButton("Spine")
        spine_layout.addWidget(self.spine_radio)
        spine_group.setLayout(spine_layout)
        streamline_container_layout.addWidget(spine_group)

        # 最後的按鈕（Frame, Animation, Parameterization, Show, Tools）
        extra_button_group = QGroupBox("Extra Actions")
        extra_button_layout = QVBoxLayout()

        self.frame_btn = QPushButton("Frame")
        self.animation_btn = QPushButton("Animation")
        self.parameterization_btn = QPushButton("Parameterization")
        self.show_btn = QPushButton("Show")
        self.tools_btn = QPushButton("Tools")

        extra_button_layout.addWidget(self.frame_btn)
        extra_button_layout.addWidget(self.animation_btn)
        extra_button_layout.addWidget(self.parameterization_btn)
        extra_button_layout.addWidget(self.show_btn)
        extra_button_layout.addWidget(self.tools_btn)

        extra_button_group.setLayout(extra_button_layout)
        streamline_container_layout.addWidget(extra_button_group)

        # 將容器部件設置為第二個標籤頁的 QScrollArea 內容
        streamline_scroll_area.setWidget(streamline_container_widget)
        tab_widget.addTab(streamline_tab, "Streamline Frame")

    def set_mesh_clicked(self):
        print("Set Mesh and ALL_D clicked")

    def read_mesh_clicked(self):
        print("Read Mesh clicked")

    def save_mesh_clicked(self):
        print("Save Mesh clicked")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = PropertiesWindow()
    window.show()
    sys.exit(app.exec_())