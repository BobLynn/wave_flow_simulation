import customtkinter as ctk

# 創建主視窗
root = ctk.CTk()
root.title("CTk Window")

# 設定視窗大小
window_width = 600
window_height = 400
root.geometry(f"{window_width}x{window_height}")

# 取得螢幕寬度和高度
screen_width = root.winfo_screenwidth()
screen_height = root.winfo_screenheight()

# 計算視窗的 x 和 y 座標
x = (screen_width // 2) - (window_width // 2)
y = (screen_height // 2) - (window_height // 2)

# 設定視窗位置
root.geometry(f"{window_width}x{window_height}+{x}+{y}")

# 設定暗色主題
ctk.set_appearance_mode("dark")  # 設定為暗色模式

# 添加一個標籤
label = ctk.CTkLabel(root, text="Hello, CustomTkinter!")
label.pack(pady=20)

# 添加一個按鈕，並設定command參數為root.destroy
button = ctk.CTkButton(root, text="Close the Window", command=root.destroy)
button.pack(pady=10)

def show_message():
    print("Button clicked!")

button = ctk.CTkButton(root, text="Show Message", command=show_message)
button.pack(pady=10)

# 啟動主迴圈
root.mainloop()
