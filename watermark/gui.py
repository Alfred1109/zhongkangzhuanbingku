#!/usr/bin/env python3
"""
数字水印系统图形界面

提供友好的GUI界面来使用水印系统功能
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import os
from pathlib import Path
from PIL import Image, ImageTk
import sys

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from watermark import WatermarkEngine

class WatermarkGUI:
    """水印系统图形界面"""
    
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("数字水印系统 v1.0")
        self.root.geometry("800x600")
        self.root.configure(bg="#f0f0f0")
        
        # 配置样式
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # 初始化变量
        self.input_file = tk.StringVar()
        self.output_file = tk.StringVar()
        self.watermark_text = tk.StringVar(value="版权所有 © 2024")
        self.password = tk.StringVar()
        self.algorithm = tk.StringVar(value="DCT")
        self.strength = tk.DoubleVar(value=0.1)
        self.quality = tk.IntVar(value=95)
        
        # 创建界面
        self.create_widgets()
        
        # 初始化水印引擎
        self.engine = None
        self.init_engine()
    
    def init_engine(self):
        """初始化水印引擎"""
        try:
            config = {
                'watermark': {
                    'algorithm': self.algorithm.get(),
                    'strength': self.strength.get(),
                    'block_size': 8
                },
                'quality': {
                    'compression_level': self.quality.get()
                }
            }
            self.engine = WatermarkEngine(config)
            self.log("✅ 水印引擎初始化成功")
        except Exception as e:
            self.log(f"❌ 水印引擎初始化失败: {str(e)}")
    
    def create_widgets(self):
        """创建界面组件"""
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置网格权重
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # 标题
        title_label = ttk.Label(main_frame, text="🔐 数字水印系统", 
                               font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # 文件选择区域
        self.create_file_section(main_frame, 1)
        
        # 水印设置区域
        self.create_watermark_section(main_frame, 2)
        
        # 算法设置区域
        self.create_algorithm_section(main_frame, 3)
        
        # 操作按钮区域
        self.create_button_section(main_frame, 4)
        
        # 日志显示区域
        self.create_log_section(main_frame, 5)
        
        # 图像预览区域
        self.create_preview_section(main_frame, 6)
    
    def create_file_section(self, parent, row):
        """创建文件选择区域"""
        # 文件选择框架
        file_frame = ttk.LabelFrame(parent, text="📁 文件选择", padding="10")
        file_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        file_frame.columnconfigure(1, weight=1)
        
        # 输入文件
        ttk.Label(file_frame, text="输入文件:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        ttk.Entry(file_frame, textvariable=self.input_file, width=50).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        ttk.Button(file_frame, text="浏览", command=self.browse_input_file).grid(row=0, column=2, padx=(5, 0))
        
        # 输出文件
        ttk.Label(file_frame, text="输出文件:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        ttk.Entry(file_frame, textvariable=self.output_file, width=50).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=(5, 0))
        ttk.Button(file_frame, text="保存为", command=self.browse_output_file).grid(row=1, column=2, padx=(5, 0), pady=(5, 0))
    
    def create_watermark_section(self, parent, row):
        """创建水印设置区域"""
        watermark_frame = ttk.LabelFrame(parent, text="💧 水印设置", padding="10")
        watermark_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        watermark_frame.columnconfigure(1, weight=1)
        
        # 水印内容
        ttk.Label(watermark_frame, text="水印内容:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        ttk.Entry(watermark_frame, textvariable=self.watermark_text, width=50).grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        
        # 密码
        ttk.Label(watermark_frame, text="加密密码:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        ttk.Entry(watermark_frame, textvariable=self.password, show="*", width=50).grid(row=1, column=1, sticky=(tk.W, tk.E), padx=5, pady=(5, 0))
    
    def create_algorithm_section(self, parent, row):
        """创建算法设置区域"""
        algo_frame = ttk.LabelFrame(parent, text="⚙️ 算法参数", padding="10")
        algo_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # 算法选择
        ttk.Label(algo_frame, text="算法:").grid(row=0, column=0, sticky=tk.W, padx=(0, 5))
        algo_combo = ttk.Combobox(algo_frame, textvariable=self.algorithm, values=["DCT", "DWT"], state="readonly", width=10)
        algo_combo.grid(row=0, column=1, sticky=tk.W, padx=5)
        
        # 水印强度
        ttk.Label(algo_frame, text="强度:").grid(row=0, column=2, sticky=tk.W, padx=(20, 5))
        strength_scale = ttk.Scale(algo_frame, from_=0.01, to=1.0, variable=self.strength, orient=tk.HORIZONTAL, length=150)
        strength_scale.grid(row=0, column=3, sticky=(tk.W, tk.E), padx=5)
        strength_label = ttk.Label(algo_frame, text="0.1")
        strength_label.grid(row=0, column=4, padx=(5, 0))
        
        # 图像质量
        ttk.Label(algo_frame, text="质量:").grid(row=1, column=0, sticky=tk.W, padx=(0, 5), pady=(5, 0))
        quality_scale = ttk.Scale(algo_frame, from_=1, to=100, variable=self.quality, orient=tk.HORIZONTAL, length=150)
        quality_scale.grid(row=1, column=1, columnspan=2, sticky=(tk.W, tk.E), padx=5, pady=(5, 0))
        quality_label = ttk.Label(algo_frame, text="95")
        quality_label.grid(row=1, column=3, padx=(5, 0), pady=(5, 0))
        
        # 绑定滑块更新事件
        def update_strength_label(val):
            strength_label.config(text=f"{float(val):.2f}")
            
        def update_quality_label(val):
            quality_label.config(text=f"{int(float(val))}")
            
        strength_scale.configure(command=update_strength_label)
        quality_scale.configure(command=update_quality_label)
    
    def create_button_section(self, parent, row):
        """创建操作按钮区域"""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=row, column=0, columnspan=3, pady=10)
        
        # 创建按钮
        embed_btn = ttk.Button(button_frame, text="🔏 嵌入水印", command=self.embed_watermark)
        embed_btn.pack(side=tk.LEFT, padx=5)
        
        extract_btn = ttk.Button(button_frame, text="🔍 提取水印", command=self.extract_watermark)
        extract_btn.pack(side=tk.LEFT, padx=5)
        
        preview_btn = ttk.Button(button_frame, text="👁️ 预览图像", command=self.preview_image)
        preview_btn.pack(side=tk.LEFT, padx=5)
        
        clear_btn = ttk.Button(button_frame, text="🧹 清空日志", command=self.clear_log)
        clear_btn.pack(side=tk.LEFT, padx=5)
    
    def create_log_section(self, parent, row):
        """创建日志显示区域"""
        log_frame = ttk.LabelFrame(parent, text="📋 操作日志", padding="5")
        log_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        # 日志文本框
        self.log_text = scrolledtext.ScrolledText(log_frame, height=8, wrap=tk.WORD)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 配置父框架的网格权重
        parent.rowconfigure(row, weight=1)
    
    def create_preview_section(self, parent, row):
        """创建图像预览区域"""
        preview_frame = ttk.LabelFrame(parent, text="🖼️ 图像预览", padding="5")
        preview_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        # 预览标签
        self.preview_label = ttk.Label(preview_frame, text="选择图像文件以预览", anchor=tk.CENTER)
        self.preview_label.pack(pady=10)
    
    def browse_input_file(self):
        """浏览输入文件"""
        filename = filedialog.askopenfilename(
            title="选择输入文件",
            filetypes=[
                ("图像文件", "*.jpg *.jpeg *.png *.bmp *.tiff *.tif"),
                ("视频文件", "*.mp4 *.avi *.mov *.mkv"),
                ("PDF文件", "*.pdf"),
                ("所有文件", "*.*")
            ]
        )
        if filename:
            self.input_file.set(filename)
            self.log(f"📂 选择输入文件: {Path(filename).name}")
            
            # 自动设置输出文件名
            if not self.output_file.get():
                input_path = Path(filename)
                output_path = input_path.parent / f"{input_path.stem}_watermarked{input_path.suffix}"
                self.output_file.set(str(output_path))
    
    def browse_output_file(self):
        """浏览输出文件"""
        input_path = self.input_file.get()
        if input_path:
            input_ext = Path(input_path).suffix
            filetypes = [("相同格式", f"*{input_ext}")]
        else:
            filetypes = [("图像文件", "*.jpg *.jpeg *.png *.bmp")]
        
        filename = filedialog.asksaveasfilename(
            title="保存输出文件",
            filetypes=filetypes + [("所有文件", "*.*")]
        )
        if filename:
            self.output_file.set(filename)
            self.log(f"💾 设置输出文件: {Path(filename).name}")
    
    def log(self, message):
        """添加日志信息"""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
    
    def clear_log(self):
        """清空日志"""
        self.log_text.delete(1.0, tk.END)
    
    def preview_image(self):
        """预览图像"""
        if not self.input_file.get():
            messagebox.showwarning("警告", "请先选择输入文件")
            return
        
        try:
            # 打开图像
            image_path = self.input_file.get()
            if not image_path.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif')):
                messagebox.showinfo("提示", "只能预览图像文件")
                return
            
            # 加载并缩放图像
            image = Image.open(image_path)
            # 计算缩放比例以适应预览区域
            max_size = (300, 200)
            image.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            # 转换为tkinter可用的格式
            photo = ImageTk.PhotoImage(image)
            self.preview_label.configure(image=photo, text="")
            self.preview_label.image = photo  # 保持引用
            
            self.log(f"🖼️ 预览图像: {Path(image_path).name} ({image.size[0]}x{image.size[1]})")
            
        except Exception as e:
            messagebox.showerror("错误", f"预览图像失败: {str(e)}")
            self.log(f"❌ 预览失败: {str(e)}")
    
    def embed_watermark(self):
        """嵌入水印"""
        if not self.input_file.get() or not self.output_file.get():
            messagebox.showwarning("警告", "请选择输入和输出文件")
            return
        
        if not self.watermark_text.get():
            messagebox.showwarning("警告", "请输入水印内容")
            return
        
        # 在新线程中执行，避免界面冻结
        def embed_task():
            try:
                self.log("🔄 开始嵌入水印...")
                
                # 更新引擎配置
                self.init_engine()
                
                success = self.engine.embed_watermark(
                    input_path=self.input_file.get(),
                    output_path=self.output_file.get(),
                    watermark_data=self.watermark_text.get(),
                    password=self.password.get() if self.password.get() else None
                )
                
                if success:
                    self.log("✅ 水印嵌入成功！")
                    messagebox.showinfo("成功", "水印嵌入成功！")
                else:
                    self.log("❌ 水印嵌入失败")
                    messagebox.showerror("失败", "水印嵌入失败")
                    
            except Exception as e:
                error_msg = f"水印嵌入出错: {str(e)}"
                self.log(f"❌ {error_msg}")
                messagebox.showerror("错误", error_msg)
        
        threading.Thread(target=embed_task, daemon=True).start()
    
    def extract_watermark(self):
        """提取水印"""
        if not self.input_file.get():
            messagebox.showwarning("警告", "请选择输入文件")
            return
        
        def extract_task():
            try:
                self.log("🔄 开始提取水印...")
                
                # 更新引擎配置
                self.init_engine()
                
                watermark_data = self.engine.extract_watermark(
                    input_path=self.input_file.get(),
                    password=self.password.get() if self.password.get() else None
                )
                
                if watermark_data:
                    if isinstance(watermark_data, bytes):
                        try:
                            text = watermark_data.decode('utf-8').rstrip('\x00')
                            self.log(f"✅ 提取到水印: {text}")
                            messagebox.showinfo("成功", f"提取到水印:\n{text}")
                        except UnicodeDecodeError:
                            self.log(f"✅ 提取到水印数据: {len(watermark_data)} 字节")
                            messagebox.showinfo("成功", f"提取到水印数据: {len(watermark_data)} 字节")
                    else:
                        self.log(f"✅ 提取到水印: {watermark_data}")
                        messagebox.showinfo("成功", f"提取到水印:\n{watermark_data}")
                else:
                    self.log("❌ 未检测到水印或密码错误")
                    messagebox.showwarning("失败", "未检测到水印或密码错误")
                    
            except Exception as e:
                error_msg = f"水印提取出错: {str(e)}"
                self.log(f"❌ {error_msg}")
                messagebox.showerror("错误", error_msg)
        
        threading.Thread(target=extract_task, daemon=True).start()
    
    def run(self):
        """运行GUI"""
        self.log("🎯 数字水印系统已启动")
        self.log("💡 支持格式: JPG, PNG, BMP, TIFF, MP4, AVI, MOV, PDF")
        self.root.mainloop()

def main():
    """主函数"""
    try:
        app = WatermarkGUI()
        app.run()
    except Exception as e:
        print(f"启动GUI失败: {str(e)}")
        messagebox.showerror("错误", f"启动GUI失败: {str(e)}")

if __name__ == "__main__":
    main() 