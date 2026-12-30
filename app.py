# app.py
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk  # <-- 1. 导入Pillow库
from campus_graph import LOCATIONS, EDGES
from dijkstra import dijkstra, reconstruct_path

# 常量定义 
# 颜色
COLOR_BG = "#F0F0F0"
COLOR_FRAME = "#FFFFFF"
COLOR_BUTTON = "#4A90E2"
COLOR_BUTTON_ACTIVE = "#357ABD"
COLOR_TEXT = "#333333"
COLOR_PATH_DEFAULT = "#CCCCCC"
COLOR_PATH_HIGHLIGHT = "#FF4136"
COLOR_NODE_DEFAULT = "#0074D9"
COLOR_NODE_START = "#2ECC40"
COLOR_NODE_END = "#FF851B"

# 尺寸
NODE_RADIUS = 8
PATH_WIDTH_DEFAULT = 2
PATH_WIDTH_HIGHLIGHT = 4

# 出行方式参数 (速度单位: 米/秒)
WALKING_SPEED = 1.4  # 约 5 km/h
CYCLING_SPEED = 4.2  # 约 15 km/h
RECOMMEND_CYCLING_THRESHOLD = 500 # 超过500米推荐骑行

class CampusNavigationApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("校园导航系统 (地图版)")
        
        # --- MODIFICATION START: 加载背景图片 ---
        self.bg_image = None
        self.bg_image_tk = None
        try:
            # 2. 加载地图图片
            self.bg_image = Image.open("campus_map.png") 
            self.bg_image_tk = ImageTk.PhotoImage(self.bg_image)
            # 3. 根据图片尺寸设置窗口大小
            map_width, map_height = self.bg_image.size
            # 窗口宽度 = 地图宽度 + 控制面板宽度
            self.geometry(f"{map_width + 300}x{map_height}") 
        except FileNotFoundError:
            messagebox.showerror("错误", "地图文件 'campus_map.png' 未找到！\n程序将使用空白背景。")
            self.geometry("1200x800") # 如果图片加载失败，使用默认尺寸
        # --- MODIFICATION END ---

        self.configure(bg=COLOR_BG)

        self.locations = LOCATIONS
        self.edges = EDGES
        self.location_name_to_id = {v['name']: k for k, v in self.locations.items()}

        self._create_widgets()
        self._draw_initial_map()
        self._bind_events()

        self.animation_id = None

    def _create_widgets(self):
        # ... (此函数无任何变化)
        # --- 左侧控制面板 ---
        control_frame = tk.Frame(self, width=300, bg=COLOR_FRAME, padx=15, pady=20)
        control_frame.pack(side=tk.LEFT, fill=tk.Y)
        control_frame.pack_propagate(False)

        # 标题
        tk.Label(control_frame, text="校园导航", font=("微软雅黑", 20, "bold"), bg=COLOR_FRAME, fg=COLOR_TEXT).pack(pady=(0, 20))

        # 起点选择
        tk.Label(control_frame, text="选择起点:", font=("微软雅黑", 12), bg=COLOR_FRAME, fg=COLOR_TEXT).pack(anchor='w')
        self.start_combo = ttk.Combobox(control_frame, values=list(self.location_name_to_id.keys()), font=("微软雅黑", 10), state="readonly")
        self.start_combo.pack(fill=tk.X, pady=5)

        # 终点选择
        tk.Label(control_frame, text="选择终点:", font=("微软雅黑", 12), bg=COLOR_FRAME, fg=COLOR_TEXT).pack(anchor='w', pady=(10, 0))
        self.end_combo = ttk.Combobox(control_frame, values=list(self.location_name_to_id.keys()), font=("微软雅黑", 10), state="readonly")
        self.end_combo.pack(fill=tk.X, pady=5)

        # 按钮
        btn_frame = tk.Frame(control_frame, bg=COLOR_FRAME)
        btn_frame.pack(fill=tk.X, pady=20)
        
        self.nav_button = tk.Button(btn_frame, text="开始导航", font=("微软雅黑", 12, "bold"), bg=COLOR_BUTTON, fg="white", relief=tk.FLAT, activebackground=COLOR_BUTTON_ACTIVE, command=self.start_navigation)
        self.nav_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(0, 5))
        
        self.reset_button = tk.Button(btn_frame, text="重置", font=("微软雅黑", 12, "bold"), bg="#E74C3C", fg="white", relief=tk.FLAT, activebackground="#C0392B", command=self.reset_all)
        self.reset_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=(5, 0))

        # 结果显示
        tk.Label(control_frame, text="导航信息:", font=("微软雅黑", 12), bg=COLOR_FRAME, fg=COLOR_TEXT).pack(anchor='w', pady=(10, 0))
        self.result_text = tk.Text(control_frame, height=15, wrap=tk.WORD, font=("微软雅黑", 10), relief=tk.SOLID, borderwidth=1, state='disabled')
        self.result_text.pack(fill=tk.BOTH, expand=True)

        # --- 右侧地图画布 ---
        self.canvas = tk.Canvas(self, bg="white", highlightthickness=0)
        self.canvas.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def _draw_initial_map(self):
        """绘制初始的校园地图，包括所有路径和地点"""
        self.canvas.delete("all")
        
        # --- MODIFICATION START: 绘制背景图 ---
        # 4. 在画布的最底层绘制背景图
        if self.bg_image_tk:
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.bg_image_tk)
        # --- MODIFICATION END ---
        
        self.path_lines = {}
        self.location_nodes = {}
        self.location_texts = {}

        # 绘制所有路径（灰色）
        for start_id, neighbors in self.edges.items():
            for end_id, _ in neighbors:
                if start_id < end_id:
                    pos1 = self.locations[start_id]['pos']
                    pos2 = self.locations[end_id]['pos']
                    line = self.canvas.create_line(pos1, pos2, fill=COLOR_PATH_DEFAULT, width=PATH_WIDTH_DEFAULT, tags="path")
                    self.path_lines[(start_id, end_id)] = line

        # 绘制所有地点（蓝色圆点和名称）
        for loc_id, data in self.locations.items():
            x, y = data['pos']
            node = self.canvas.create_oval(x - NODE_RADIUS, y - NODE_RADIUS, x + NODE_RADIUS, y + NODE_RADIUS,
                                           fill=COLOR_NODE_DEFAULT, outline=COLOR_NODE_DEFAULT, tags="location")
            # 稍微调整文本背景，使其在复杂背景下更易读
            text_bg = self.canvas.create_rectangle(self.canvas.bbox(node), fill="white", outline="white", tags="text_bg")
            text = self.canvas.create_text(x, y - NODE_RADIUS - 8, text=data['name'], font=("微软雅黑", 9, "bold"), fill=COLOR_TEXT, tags="text")
            self.canvas.tag_raise(text, text_bg) # 确保文本在背景之上
            
            self.location_nodes[loc_id] = node
            self.location_texts[loc_id] = text

    # ... 其他所有方法 (_bind_events, start_navigation, 等等) 保持不变 ...
    # ... (此处省略未变化的代码，直接复制粘贴你原来的即可) ...
    def _bind_events(self):
        """绑定画布的缩放和拖动事件"""
        # self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)  # Windows/macOS
        self.canvas.bind("<Button-4>", self._on_mouse_wheel)    # Linux
        self.canvas.bind("<Button-5>", self._on_mouse_wheel)    # Linux
        self.canvas.bind("<ButtonPress-1>", self._on_button_press)
        self.canvas.bind("<B1-Motion>", self._on_move)

    def _on_mouse_wheel(self, event):
        """处理鼠标滚轮事件以缩放画布"""
        scale_factor = 1.1 if (event.delta > 0 or event.num == 4) else 0.9
        self.canvas.scale("all", event.x, event.y, scale_factor, scale_factor)

    def _on_button_press(self, event):
        """记录鼠标按下的位置，用于拖动"""
        self.canvas.scan_mark(event.x, event.y)

    def _on_move(self, event):
        """处理鼠标拖动事件以平移画布"""
        self.canvas.scan_dragto(event.x, event.y, gain=1)

    def start_navigation(self):
        """开始导航的核心逻辑"""
        self.reset_path_and_animation()

        start_name = self.start_combo.get()
        end_name = self.end_combo.get()

        if not start_name or not end_name:
            messagebox.showwarning("提示", "请选择起点和终点！")
            return
        
        if start_name == end_name:
            messagebox.showinfo("提示", "起点和终点相同，无需导航。")
            self.update_result_text(f"您已在 {start_name}，无需移动。")
            start_id = self.location_name_to_id[start_name]
            self.canvas.itemconfig(self.location_nodes[start_id], fill=COLOR_NODE_START, outline=COLOR_NODE_START)
            return

        start_id = self.location_name_to_id[start_name]
        end_id = self.location_name_to_id[end_name]

        # 运行Dijkstra算法
        distances, predecessors = dijkstra(self.edges, start_id)
        path = reconstruct_path(predecessors, start_id, end_id)
        
        if not path:
            messagebox.showerror("错误", f"无法找到从 {start_name} 到 {end_name} 的路径。")
            return

        total_distance = distances[end_id]
        
        # 更新UI
        self._highlight_path(path)
        self._update_travel_info(path, total_distance)
        self._start_roaming_animation(path)

    def _highlight_path(self, path):
        """在地图上高亮显示最短路径"""
        # 高亮起点和终点
        self.canvas.itemconfig(self.location_nodes[path[0]], fill=COLOR_NODE_START, outline=COLOR_NODE_START)
        self.canvas.itemconfig(self.location_nodes[path[-1]], fill=COLOR_NODE_END, outline=COLOR_NODE_END)

        # 高亮路径
        for i in range(len(path) - 1):
            u, v = sorted((path[i], path[i+1])) # 确保键的顺序
            if (u, v) in self.path_lines:
                self.canvas.itemconfig(self.path_lines[(u, v)], fill=COLOR_PATH_HIGHLIGHT, width=PATH_WIDTH_HIGHLIGHT)
                self.canvas.tag_raise(self.path_lines[(u, v)]) # 将高亮路径置于顶层

    def _update_travel_info(self, path, total_distance):
        """计算并显示出行信息"""
        path_names = [self.locations[loc_id]['name'] for loc_id in path]
        path_str = " -> ".join(path_names)

        # 计算时间
        walk_time_sec = total_distance / WALKING_SPEED
        cycle_time_sec = total_distance / CYCLING_SPEED
        
        walk_time_min = round(walk_time_sec / 60, 1)
        cycle_time_min = round(cycle_time_sec / 60, 1)

        # 推荐出行方式
        recommendation = "步行" if total_distance < RECOMMEND_CYCLING_THRESHOLD else "骑行"

        # 格式化输出
        info = (
            f"最短路径: {path_str}\n\n"
            f"总路程: {total_distance:.0f} 米\n\n"
            "--- 出行方式 ---\n"
            f"🚶 步行预计耗时: {walk_time_min} 分钟\n"
            f"🚲 骑行预计耗时: {cycle_time_min} 分钟\n\n"
            f"⭐ 推荐方式: {recommendation}"
        )
        self.update_result_text(info)

    def _start_roaming_animation(self, path):
        """开始路径漫游动画"""
        if len(path) < 2:
            return

        self.roaming_dot = self.canvas.create_oval(0, 0, 0, 0, fill="red", outline="red", tags="roaming_dot")
        self.current_segment = 0
        self.animation_path = path
        self._animate_segment()

    def _animate_segment(self):
        """动画的每一帧，移动漫游点"""
        if self.current_segment >= len(self.animation_path) - 1:
            self.canvas.delete("roaming_dot") # 动画结束，删除点
            return

        start_id = self.animation_path[self.current_segment]
        end_id = self.animation_path[self.current_segment + 1]
        
        start_pos = self.locations[start_id]['pos']
        end_pos = self.locations[end_id]['pos']

        # 简单的线性插值动画
        steps = 30 # 每一段路径的动画帧数
        dx = (end_pos[0] - start_pos[0]) / steps
        dy = (end_pos[1] - start_pos[1]) / steps

        def move_step(step_n):
            if step_n > steps:
                self.current_segment += 1
                self.animation_id = self.after(10, self._animate_segment) # 移动到下一段
                return

            cx = start_pos[0] + step_n * dx
            cy = start_pos[1] + step_n * dy
            self.canvas.coords(self.roaming_dot, cx - 5, cy - 5, cx + 5, cy + 5)
            self.animation_id = self.after(20, lambda: move_step(step_n + 1)) # 20ms后移动下一步

        move_step(0)

    def update_result_text(self, content):
        """安全地更新结果文本框的内容"""
        self.result_text.config(state='normal')
        self.result_text.delete('1.0', tk.END)
        self.result_text.insert('1.0', content)
        self.result_text.config(state='disabled')

    def reset_path_and_animation(self):
        """重置路径高亮和动画，但不重置整个地图"""
        if self.animation_id:
            self.after_cancel(self.animation_id)
            self.animation_id = None
        
        self.canvas.delete("roaming_dot")

        # 恢复所有路径和节点的默认样式
        for line in self.path_lines.values():
            self.canvas.itemconfig(line, fill=COLOR_PATH_DEFAULT, width=PATH_WIDTH_DEFAULT)
        for node in self.location_nodes.values():
            self.canvas.itemconfig(node, fill=COLOR_NODE_DEFAULT, outline=COLOR_NODE_DEFAULT)
        
        # 确保节点和文本在路径之上
        self.canvas.tag_raise("location")
        self.canvas.tag_raise("text")

    def reset_all(self):
        """重置所有内容到初始状态"""
        self.reset_path_and_animation()
        self.start_combo.set('')
        self.end_combo.set('')
        self.update_result_text("")
        messagebox.showinfo("重置", "导航系统已重置。")


if __name__ == "__main__":
    app = CampusNavigationApp()
    app.mainloop()