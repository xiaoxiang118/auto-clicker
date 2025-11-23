import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import time
import threading
import pyautogui
import keyboard
from datetime import datetime
import os

class AutoClicker:
    def __init__(self, root):
        self.root = root
        self.root.title("自动点击脚本 v1.0")
        self.root.geometry("800x600")
        self.root.resizable(True, True)
        
        # 脚本状态
        self.is_running = False
        self.is_paused = False
        self.current_loop = 0
        self.total_loops = 1
        self.click_sequence = []
        self.script_thread = None
        
        # 创建界面
        self.create_interface()
        
        # 加载默认配置
        self.load_default_config()
        
    def create_interface(self):
        # 主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # 控制按钮区域
        control_frame = ttk.LabelFrame(main_frame, text="控制面板", padding="5")
        control_frame.grid(row=0, column=0, columnspan=2, sticky="we", pady=5)
        
        # 控制按钮
        self.start_btn = ttk.Button(control_frame, text="开始", command=self.start_script)
        self.start_btn.grid(row=0, column=0, padx=5)
        
        self.pause_btn = ttk.Button(control_frame, text="暂停", command=self.pause_script, state=tk.DISABLED)
        self.pause_btn.grid(row=0, column=1, padx=5)
        
        self.stop_btn = ttk.Button(control_frame, text="停止", command=self.stop_script, state=tk.DISABLED)
        self.stop_btn.grid(row=0, column=2, padx=5)
        
        self.record_btn = ttk.Button(control_frame, text="记录点击", command=self.start_recording)
        self.record_btn.grid(row=0, column=3, padx=5)
        
        # 循环设置
        loop_frame = ttk.LabelFrame(main_frame, text="循环设置", padding="5")
        loop_frame.grid(row=1, column=0, columnspan=2, sticky="we", pady=5)
        
        ttk.Label(loop_frame, text="循环次数:").grid(row=0, column=0, padx=5)
        self.loop_var = tk.StringVar(value="1")
        self.loop_entry = ttk.Entry(loop_frame, textvariable=self.loop_var, width=10)
        self.loop_entry.grid(row=0, column=1, padx=5)
        
        ttk.Label(loop_frame, text="无限循环").grid(row=0, column=2, padx=5)
        self.infinite_var = tk.BooleanVar()
        self.infinite_check = ttk.Checkbutton(loop_frame, variable=self.infinite_var)
        self.infinite_check.grid(row=0, column=3, padx=5)
        
        # 点击序列显示区域
        sequence_frame = ttk.LabelFrame(main_frame, text="点击序列", padding="5")
        sequence_frame.grid(row=2, column=0, columnspan=2, sticky="wesn", pady=5)
        sequence_frame.columnconfigure(0, weight=1)
        sequence_frame.rowconfigure(0, weight=1)
        
        # 创建Treeview显示点击序列
        columns = ("序号", "X坐标", "Y坐标", "延时(ms)", "操作类型")
        self.sequence_tree = ttk.Treeview(sequence_frame, columns=columns, show="headings", height=10)
        
        for col in columns:
            self.sequence_tree.heading(col, text=col)
            self.sequence_tree.column(col, width=100)
        
        self.sequence_tree.grid(row=0, column=0, sticky="wesn")
        
        # 滚动条
        scrollbar = ttk.Scrollbar(sequence_frame, orient=tk.VERTICAL, command=self.sequence_tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.sequence_tree.configure(yscrollcommand=scrollbar.set)
        
        # 序列操作按钮
        seq_btn_frame = ttk.Frame(sequence_frame)
        seq_btn_frame.grid(row=1, column=0, columnspan=2, pady=5)
        
        ttk.Button(seq_btn_frame, text="添加点击", command=self.add_click_point).pack(side=tk.LEFT, padx=5)
        ttk.Button(seq_btn_frame, text="编辑选中", command=self.edit_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(seq_btn_frame, text="删除选中", command=self.delete_selected).pack(side=tk.LEFT, padx=5)
        ttk.Button(seq_btn_frame, text="清空序列", command=self.clear_sequence).pack(side=tk.LEFT, padx=5)
        
        # 状态显示
        status_frame = ttk.LabelFrame(main_frame, text="状态信息", padding="5")
        status_frame.grid(row=3, column=0, columnspan=2, sticky="we", pady=5)
        
        self.status_var = tk.StringVar(value="就绪")
        self.status_label = ttk.Label(status_frame, textvariable=self.status_var)
        self.status_label.grid(row=0, column=0, sticky="w")
        
        self.progress_var = tk.StringVar(value="进度: 0/0")
        self.progress_label = ttk.Label(status_frame, textvariable=self.progress_var)
        self.progress_label.grid(row=0, column=1, sticky="e")
        
        # 文件操作
        file_frame = ttk.Frame(main_frame)
        file_frame.grid(row=4, column=0, columnspan=2, pady=5)
        
        ttk.Button(file_frame, text="保存配置", command=self.save_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_frame, text="加载配置", command=self.load_config).pack(side=tk.LEFT, padx=5)
        
        # 热键设置
        hotkey_frame = ttk.LabelFrame(main_frame, text="热键设置", padding="5")
        hotkey_frame.grid(row=5, column=0, columnspan=2, sticky="we", pady=5)
        
        ttk.Label(hotkey_frame, text="开始/停止热键:").grid(row=0, column=0, padx=5)
        self.hotkey_var = tk.StringVar(value="F6")
        ttk.Entry(hotkey_frame, textvariable=self.hotkey_var, width=10).grid(row=0, column=1, padx=5)
        
        # 配置网格权重
        main_frame.rowconfigure(2, weight=1)
        
    def load_default_config(self):
        """加载默认配置"""
        self.click_sequence = []
        self.update_sequence_display()
        
    def start_recording(self):
        """开始记录点击位置"""
        self.status_var.set("准备记录点击位置...")
        self.root.after(1000, self.wait_for_click)
        
    def wait_for_click(self):
        """等待用户点击"""
        self.status_var.set("请在5秒内点击目标位置...")
        self.root.after(5000, self.capture_click_position)
        
    def capture_click_position(self):
        """捕获点击位置"""
        try:
            x, y = pyautogui.position()
            self.add_click_to_sequence(x, y)
            self.status_var.set(f"已记录点击位置: ({x}, {y})")
        except Exception as e:
            messagebox.showerror("错误", f"记录点击位置时出错: {str(e)}")
            self.status_var.set("记录失败")
            
    def add_click_to_sequence(self, x, y, delay=1000, action="左键点击"):
        """添加点击点到序列"""
        click_point = {
            "x": x,
            "y": y,
            "delay": delay,
            "action": action
        }
        self.click_sequence.append(click_point)
        self.update_sequence_display()
        
    def update_sequence_display(self):
        """更新序列显示"""
        # 清空现有显示
        for item in self.sequence_tree.get_children():
            self.sequence_tree.delete(item)
            
        # 添加新数据
        for i, point in enumerate(self.click_sequence, 1):
            self.sequence_tree.insert("", "end", values=(
                i,
                point["x"],
                point["y"],
                point["delay"],
                point["action"]
            ))
            
    def add_click_point(self):
        """手动添加点击点"""
        dialog = ClickPointDialog(self.root, self)
        self.root.wait_window(dialog.top)
        
    def edit_selected(self):
        """编辑选中的点击点"""
        selection = self.sequence_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择一个点击点进行编辑")
            return
            
        item = selection[0]
        index = self.sequence_tree.index(item)
        
        if 0 <= index < len(self.click_sequence):
            dialog = ClickPointDialog(self.root, self, self.click_sequence[index], index)
            self.root.wait_window(dialog.top)
            
    def delete_selected(self):
        """删除选中的点击点"""
        selection = self.sequence_tree.selection()
        if not selection:
            messagebox.showwarning("警告", "请先选择要删除的点击点")
            return
            
        if messagebox.askyesno("确认删除", "确定要删除选中的点击点吗？"):
            for item in reversed(selection):
                index = self.sequence_tree.index(item)
                if 0 <= index < len(self.click_sequence):
                    del self.click_sequence[index]
            self.update_sequence_display()
            
    def clear_sequence(self):
        """清空点击序列"""
        if messagebox.askyesno("确认清空", "确定要清空所有点击序列吗？"):
            self.click_sequence.clear()
            self.update_sequence_display()
            
    def start_script(self):
        """开始执行脚本"""
        if not self.click_sequence:
            messagebox.showwarning("警告", "请先添加点击序列")
            return
            
        try:
            self.total_loops = int(self.loop_var.get()) if not self.infinite_var.get() else 0
        except ValueError:
            messagebox.showwarning("警告", "请输入有效的循环次数")
            return
            
        self.is_running = True
        self.is_paused = False
        self.current_loop = 0
        
        # 更新按钮状态
        self.start_btn.config(state=tk.DISABLED)
        self.pause_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.NORMAL)
        self.record_btn.config(state=tk.DISABLED)
        
        # 在新线程中执行脚本
        self.script_thread = threading.Thread(target=self.run_script)
        self.script_thread.daemon = True
        self.script_thread.start()
        
    def pause_script(self):
        """暂停/继续脚本"""
        if self.is_paused:
            self.is_paused = False
            self.pause_btn.config(text="暂停")
            self.status_var.set("继续执行")
        else:
            self.is_paused = True
            self.pause_btn.config(text="继续")
            self.status_var.set("已暂停")
            
    def stop_script(self):
        """停止脚本"""
        self.is_running = False
        self.is_paused = False
        
        # 更新按钮状态
        self.start_btn.config(state=tk.NORMAL)
        self.pause_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.DISABLED)
        self.record_btn.config(state=tk.NORMAL)
        
        self.status_var.set("已停止")
        self.progress_var.set("进度: 0/0")
        
    def run_script(self):
        """执行脚本的主逻辑"""
        try:
            while self.is_running and (self.total_loops == 0 or self.current_loop < self.total_loops):
                if not self.is_running:
                    break
                    
                # 等待暂停状态结束
                while self.is_paused and self.is_running:
                    time.sleep(0.1)
                    
                if not self.is_running:
                    break
                    
                self.current_loop += 1
                self.update_progress()
                
                # 执行点击序列
                for i, point in enumerate(self.click_sequence):
                    if not self.is_running:
                        break
                        
                    # 等待暂停状态结束
                    while self.is_paused and self.is_running:
                        time.sleep(0.1)
                        
                    if not self.is_running:
                        break
                        
                    # 移动鼠标并点击
                    pyautogui.moveTo(point["x"], point["y"], duration=0.1)
                    
                    if point["action"] == "左键点击":
                        pyautogui.click()
                    elif point["action"] == "右键点击":
                        pyautogui.rightClick()
                    elif point["action"] == "双击":
                        pyautogui.doubleClick()
                        
                    # 延时
                    time.sleep(point["delay"] / 1000.0)
                    
                    # 更新状态
                    self.root.after(0, lambda: self.status_var.set(
                        f"执行中 - 第{self.current_loop}轮, 第{i+1}个点"
                    ))
                    
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("错误", f"执行脚本时出错: {str(e)}"))
            
        finally:
            self.root.after(0, self.stop_script)
            
    def update_progress(self):
        """更新进度显示"""
        if self.total_loops == 0:
            self.progress_var.set(f"进度: 第{self.current_loop}轮 (无限循环)")
        else:
            self.progress_var.set(f"进度: {self.current_loop}/{self.total_loops}")
            
    def save_config(self):
        """保存配置到文件"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".json",
                filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")]
            )
            if filename:
                config = {
                    "click_sequence": self.click_sequence,
                    "total_loops": self.total_loops if not self.infinite_var.get() else 0,
                    "is_infinite": self.infinite_var.get(),
                    "hotkey": self.hotkey_var.get(),
                    "save_time": datetime.now().isoformat()
                }
                
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(config, f, indent=2, ensure_ascii=False)
                    
                messagebox.showinfo("成功", "配置已保存")
                
        except Exception as e:
            messagebox.showerror("错误", f"保存配置时出错: {str(e)}")
            
    def load_config(self):
        """从文件加载配置"""
        try:
            filename = filedialog.askopenfilename(
                filetypes=[("JSON文件", "*.json"), ("所有文件", "*.*")]
            )
            if filename:
                with open(filename, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                    
                self.click_sequence = config.get("click_sequence", [])
                if not config.get("is_infinite", False):
                    self.loop_var.set(str(config.get("total_loops", 1)))
                self.infinite_var.set(config.get("is_infinite", False))
                self.hotkey_var.set(config.get("hotkey", "F6"))
                
                self.update_sequence_display()
                messagebox.showinfo("成功", "配置已加载")
                
        except Exception as e:
            messagebox.showerror("错误", f"加载配置时出错: {str(e)}")


class ClickPointDialog:
    def __init__(self, parent, auto_clicker, point=None, index=None):
        self.auto_clicker = auto_clicker
        self.point = point or {"x": 0, "y": 0, "delay": 1000, "action": "左键点击"}
        self.index = index
        self.is_editing = point is not None
        
        self.top = tk.Toplevel(parent)
        self.top.title("添加点击点" if not self.is_editing else "编辑点击点")
        self.top.geometry("300x200")
        self.top.transient(parent)
        self.top.grab_set()
        
        self.create_widgets()
        
    def create_widgets(self):
        main_frame = ttk.Frame(self.top, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # X坐标
        ttk.Label(main_frame, text="X坐标:").grid(row=0, column=0, sticky="w", pady=5)
        self.x_var = tk.StringVar(value=str(self.point["x"]))
        ttk.Entry(main_frame, textvariable=self.x_var).grid(row=0, column=1, sticky="we", pady=5)
        
        # Y坐标
        ttk.Label(main_frame, text="Y坐标:").grid(row=1, column=0, sticky="w", pady=5)
        self.y_var = tk.StringVar(value=str(self.point["y"]))
        ttk.Entry(main_frame, textvariable=self.y_var).grid(row=1, column=1, sticky="we", pady=5)
        
        # 延时
        ttk.Label(main_frame, text="延时(ms):").grid(row=2, column=0, sticky="w", pady=5)
        self.delay_var = tk.StringVar(value=str(self.point["delay"]))
        ttk.Entry(main_frame, textvariable=self.delay_var).grid(row=2, column=1, sticky="we", pady=5)
        
        # 操作类型
        ttk.Label(main_frame, text="操作类型:").grid(row=3, column=0, sticky="w", pady=5)
        self.action_var = tk.StringVar(value=self.point["action"])
        action_combo = ttk.Combobox(main_frame, textvariable=self.action_var, 
                                   values=["左键点击", "右键点击", "双击"], state="readonly")
        action_combo.grid(row=3, column=1, sticky="we", pady=5)
        
        # 按钮区域
        btn_frame = ttk.Frame(main_frame)
        btn_frame.grid(row=4, column=0, columnspan=2, pady=10)
        
        ttk.Button(btn_frame, text="确定", command=self.ok).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="取消", command=self.cancel).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="获取当前位置", command=self.get_current_position).pack(side=tk.LEFT, padx=5)
        
        # 配置权重
        main_frame.columnconfigure(1, weight=1)
        
    def get_current_position(self):
        """获取当前鼠标位置"""
        try:
            x, y = pyautogui.position()
            self.x_var.set(str(x))
            self.y_var.set(str(y))
        except Exception as e:
            messagebox.showerror("错误", f"获取位置时出错: {str(e)}")
            
    def ok(self):
        """确认添加/编辑"""
        try:
            point = {
                "x": int(self.x_var.get()),
                "y": int(self.y_var.get()),
                "delay": int(self.delay_var.get()),
                "action": self.action_var.get()
            }
            
            if self.is_editing and self.index is not None:
                self.auto_clicker.click_sequence[self.index] = point
            else:
                self.auto_clicker.click_sequence.append(point)
                
            self.auto_clicker.update_sequence_display()
            self.top.destroy()
            
        except ValueError:
            messagebox.showerror("错误", "请输入有效的数字")
            
    def cancel(self):
        """取消操作"""
        self.top.destroy()


def main():
    # 检查依赖
    try:
        import pyautogui
        import keyboard
    except ImportError as e:
        print(f"缺少必要的依赖库: {e}")
        print("请运行: pip install pyautogui keyboard")
        return
        
    root = tk.Tk()
    app = AutoClicker(root)
    root.mainloop()


if __name__ == "__main__":
    main()