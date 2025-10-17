import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image
import os
import io
import base64
import json
import re

class ImageOptimizerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("图片优化与压缩工具 - 带配置管理")
        self.geometry("1600x900")
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # 配置文件路径
        self.config_path = "config.jsonc"
        self.config_data = None

        # --- 数据 ---
        self.original_image = None
        self.original_image_data = None
        self.original_image_path = None
        self.optimized_image = None
        self.optimized_image_data = None
        self.original_base64 = None
        self.optimized_base64 = None

        # 加载配置
        self.load_config()

        # --- 顶部控制面板 (使用 pack，不固定高度) ---
        self.control_frame = ctk.CTkFrame(self)
        self.control_frame.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="ew")
        
        # --- 底部双栏对比区域 ---
        self.comparison_frame = ctk.CTkFrame(self)
        self.comparison_frame.grid(row=1, column=0, padx=10, pady=(5, 10), sticky="nsew")
        self.comparison_frame.grid_columnconfigure(0, weight=1)
        self.comparison_frame.grid_columnconfigure(1, weight=1)
        self.comparison_frame.grid_rowconfigure(0, weight=1)

        self.create_control_widgets()
        self.create_comparison_widgets()
        
        # 从配置文件应用设置
        self.apply_config_to_ui()

    def load_config(self):
        """从 config.jsonc 加载配置"""
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                
                # 逐行移除注释
                cleaned_lines = []
                in_multiline_comment = False
                
                for line in lines:
                    # 处理多行注释
                    if '/*' in line:
                        in_multiline_comment = True
                        line = line[:line.index('/*')]
                    if '*/' in line:
                        in_multiline_comment = False
                        line = line[line.index('*/') + 2:]
                    
                    if in_multiline_comment:
                        continue
                    
                    # 处理单行注释
                    if '//' in line:
                        # 检查是否在字符串中
                        in_string = False
                        for i, char in enumerate(line):
                            if char == '"' and (i == 0 or line[i-1] != '\\'):
                                in_string = not in_string
                            elif char == '/' and i < len(line) - 1 and line[i+1] == '/' and not in_string:
                                line = line[:i]
                                break
                    
                    if line.strip():
                        cleaned_lines.append(line)
                
                content = ''.join(cleaned_lines)
                self.config_data = json.loads(content)
                print("✓ 配置文件加载成功")
            else:
                print("⚠ 配置文件不存在，使用默认设置")
                self.config_data = self.get_default_config()
        except Exception as e:
            print(f"✗ 加载配置文件失败: {e}")
            print(f"   错误详情: {type(e).__name__}")
            self.config_data = self.get_default_config()

    def get_default_config(self):
        """返回默认配置"""
        return {
            "image_optimization": {
                "enabled": True,
                "strip_metadata": True,
                "convert_to_webp": True,
                "webp_quality": 85,
                "max_width": 1920,
                "max_height": 1080,
                "fallback_format": "jpeg",
                "jpeg_quality": 85
            }
        }

    def save_config(self):
        """保存配置到 config.jsonc（保留原有注释和格式）"""
        try:
            if not os.path.exists(self.config_path):
                # 如果文件不存在，创建新的
                with open(self.config_path, 'w', encoding='utf-8') as f:
                    json.dump(self.config_data, f, indent=2, ensure_ascii=False)
                messagebox.showinfo("成功", "配置文件已创建并保存")
                return

            # 读取原始文件内容（包含注释）
            with open(self.config_path, 'r', encoding='utf-8') as f:
                original_content = f.read()

            # 更新 image_optimization 部分
            config_section = self.config_data.get("image_optimization", {})
            
            # 使用正则表达式替换 image_optimization 部分
            pattern = r'"image_optimization"\s*:\s*\{[^}]*\}'
            new_section = '"image_optimization": ' + json.dumps(config_section, indent=4, ensure_ascii=False).replace('\n', '\n    ')
            
            if re.search(pattern, original_content):
                updated_content = re.sub(pattern, new_section, original_content, flags=re.DOTALL)
            else:
                # 如果找不到该部分，在文件末尾添加
                updated_content = original_content.rstrip().rstrip('}') + ',\n  ' + new_section + '\n}'

            # 保存更新后的内容
            with open(self.config_path, 'w', encoding='utf-8') as f:
                f.write(updated_content)
            
            messagebox.showinfo("成功", "配置已保存到 config.jsonc")
            print("✓ 配置保存成功")
            
        except Exception as e:
            messagebox.showerror("错误", f"保存配置失败: {e}")
            print(f"✗ 保存配置失败: {e}")

    def apply_config_to_ui(self):
        """将配置应用到界面"""
        if not self.config_data:
            return
            
        img_opt = self.config_data.get("image_optimization", {})
        
        # 应用格式设置
        if img_opt.get("convert_to_webp", True):
            self.format_var.set("WEBP")
            self.quality_var.set(img_opt.get("webp_quality", 85))
        else:
            fallback = img_opt.get("fallback_format", "jpeg").upper()
            self.format_var.set(fallback)
            if fallback == "JPEG":
                self.quality_var.set(img_opt.get("jpeg_quality", 85))
        
        # 应用尺寸设置
        self.width_var.set(str(img_opt.get("max_width", 1920)))
        self.height_var.set(str(img_opt.get("max_height", 1080)))
        
        # 应用元数据设置
        self.strip_metadata_var.set(img_opt.get("strip_metadata", True))
        
        # 更新配置标签页的值
        if hasattr(self, 'config_enabled_var'):
            self.config_enabled_var.set(img_opt.get("enabled", True))
            self.config_strip_var.set(img_opt.get("strip_metadata", True))
            self.config_webp_var.set(img_opt.get("convert_to_webp", True))
            self.config_webp_quality_var.set(img_opt.get("webp_quality", 85))
            self.config_jpeg_quality_var.set(img_opt.get("jpeg_quality", 85))
            self.config_max_width_var.set(str(img_opt.get("max_width", 1920)))
            self.config_max_height_var.set(str(img_opt.get("max_height", 1080)))
            self.config_fallback_var.set(img_opt.get("fallback_format", "jpeg"))
        
        self.update_ui()

    def sync_ui_to_config(self):
        """将当前UI设置同步到配置数据（不保存文件）"""
        if not self.config_data:
            self.config_data = self.get_default_config()
        
        if "image_optimization" not in self.config_data:
            self.config_data["image_optimization"] = {}
        
        img_opt = self.config_data["image_optimization"]
        
        # 从配置标签页读取值
        if hasattr(self, 'config_enabled_var'):
            img_opt["enabled"] = self.config_enabled_var.get()
            img_opt["strip_metadata"] = self.config_strip_var.get()
            img_opt["convert_to_webp"] = self.config_webp_var.get()
            img_opt["webp_quality"] = self.config_webp_quality_var.get()
            img_opt["jpeg_quality"] = self.config_jpeg_quality_var.get()
            img_opt["max_width"] = int(self.config_max_width_var.get())
            img_opt["max_height"] = int(self.config_max_height_var.get())
            img_opt["fallback_format"] = self.config_fallback_var.get()

    def create_control_widgets(self):
        """创建顶部控制组件 - 使用 pack 布局"""
        # 创建一个容器来水平排列四栏
        container = ctk.CTkFrame(self.control_frame, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=5, pady=5)
        
        # --- 第1栏：文件操作 ---
        file_frame = ctk.CTkFrame(container)
        file_frame.pack(side="left", fill="both", expand=True, padx=3)
        
        ctk.CTkLabel(file_frame, text="文件操作", font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(5, 3))
        
        open_button = ctk.CTkButton(file_frame, text="📁 打开图片", command=self.open_image, height=28)
        open_button.pack(pady=3, padx=8, fill="x")

        save_button = ctk.CTkButton(file_frame, text="💾 保存优化图片", command=self.save_image, state="disabled", height=28)
        save_button.pack(pady=3, padx=8, fill="x")
        self.save_button = save_button

        # Base64 操作
        copy_original_b64 = ctk.CTkButton(file_frame, text="📋 复制原图 Base64", command=self.copy_original_base64, state="disabled", height=28)
        copy_original_b64.pack(pady=3, padx=8, fill="x")
        self.copy_original_b64_button = copy_original_b64

        copy_optimized_b64 = ctk.CTkButton(file_frame, text="📋 复制优化 Base64", command=self.copy_optimized_base64, state="disabled", height=28)
        copy_optimized_b64.pack(pady=(3, 5), padx=8, fill="x")
        self.copy_optimized_b64_button = copy_optimized_b64

        # --- 第2栏：优化设置 ---
        settings_frame = ctk.CTkFrame(container)
        settings_frame.pack(side="left", fill="both", expand=True, padx=3)

        ctk.CTkLabel(settings_frame, text="优化设置", font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(5, 3))

        # 格式转换
        format_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        format_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(format_frame, text="目标格式:", width=70).pack(side="left")
        self.format_var = ctk.StringVar(value="WEBP")
        format_menu = ctk.CTkOptionMenu(format_frame, variable=self.format_var, 
                                        values=["WEBP", "JPEG", "PNG", "保持原格式"], 
                                        command=self.update_ui, width=120)
        format_menu.pack(side="left", padx=3)
        
        # 质量滑块
        quality_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        quality_frame.pack(fill="x", padx=5, pady=2)
        self.quality_label = ctk.CTkLabel(quality_frame, text="压缩质量 (85):", width=95)
        self.quality_label.pack(side="left")
        self.quality_var = ctk.IntVar(value=85)
        self.quality_slider = ctk.CTkSlider(quality_frame, from_=1, to=100, variable=self.quality_var, 
                                           command=lambda v: self.quality_label.configure(text=f"压缩质量 ({int(v)}):"))
        self.quality_slider.pack(side="left", expand=True, fill="x", padx=3)
        
        # 尺寸调整
        self.resize_var = ctk.BooleanVar(value=True)
        resize_check = ctk.CTkCheckBox(settings_frame, text="限制输出图片最大尺寸", variable=self.resize_var, command=self.update_ui)
        resize_check.pack(anchor="w", padx=5, pady=3)
        
        size_frame = ctk.CTkFrame(settings_frame, fg_color="transparent")
        size_frame.pack(fill="x", padx=5, pady=2)
        ctk.CTkLabel(size_frame, text="最大宽:", width=55).pack(side="left")
        self.width_var = ctk.StringVar(value="1920")
        self.width_entry = ctk.CTkEntry(size_frame, textvariable=self.width_var, width=70)
        self.width_entry.pack(side="left", padx=2)
        ctk.CTkLabel(size_frame, text="最大高:", width=55).pack(side="left", padx=(5, 0))
        self.height_var = ctk.StringVar(value="1080")
        self.height_entry = ctk.CTkEntry(size_frame, textvariable=self.height_var, width=70)
        self.height_entry.pack(side="left", padx=2)

        # 其他选项
        self.strip_metadata_var = ctk.BooleanVar(value=True)
        strip_check = ctk.CTkCheckBox(settings_frame, text="清除元数据 (EXIF)", variable=self.strip_metadata_var)
        strip_check.pack(anchor="w", padx=5, pady=(3, 5))

        # --- 第3栏：执行操作 ---
        action_frame = ctk.CTkFrame(container)
        action_frame.pack(side="left", fill="both", expand=True, padx=3)
        
        ctk.CTkLabel(action_frame, text="执行优化", font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(5, 3))
        
        optimize_button = ctk.CTkButton(action_frame, text="⚡ 应用优化", command=self.apply_optimization, 
                                       state="disabled", height=40, 
                                       font=ctk.CTkFont(size=13, weight="bold"))
        optimize_button.pack(pady=15, padx=8, fill="x")
        self.optimize_button = optimize_button

        # 压缩率显示
        self.compression_label = ctk.CTkLabel(action_frame, text="压缩率: -", 
                                             font=ctk.CTkFont(size=11))
        self.compression_label.pack(pady=(5, 10))

        # --- 第4栏：配置管理 ---
        config_frame = ctk.CTkFrame(container)
        config_frame.pack(side="left", fill="both", expand=True, padx=3)
        
        ctk.CTkLabel(config_frame, text="配置管理", font=ctk.CTkFont(size=13, weight="bold")).pack(pady=(5, 3))
        
        load_config_btn = ctk.CTkButton(config_frame, text="🔄 重新加载配置", command=self.reload_config, height=28)
        load_config_btn.pack(pady=3, padx=8, fill="x")
        
        apply_to_config_btn = ctk.CTkButton(config_frame, text="📥 应用到配置", command=self.apply_ui_to_config, height=28)
        apply_to_config_btn.pack(pady=3, padx=8, fill="x")
        
        save_config_btn = ctk.CTkButton(config_frame, text="💾 保存配置文件", command=self.save_config_file, height=28)
        save_config_btn.pack(pady=3, padx=8, fill="x")
        
        view_config_btn = ctk.CTkButton(config_frame, text="⚙️ 查看配置", command=self.show_config_window, height=28)
        view_config_btn.pack(pady=(3, 5), padx=8, fill="x")

    def reload_config(self):
        """重新加载配置文件"""
        self.load_config()
        self.apply_config_to_ui()
        messagebox.showinfo("成功", "配置已从文件重新加载")

    def apply_ui_to_config(self):
        """将当前UI设置应用到配置（仅在内存中，不保存文件）"""
        self.sync_ui_to_config()
        messagebox.showinfo("成功", "当前设置已应用到配置（未保存到文件）")

    def save_config_file(self):
        """保存配置到文件"""
        self.sync_ui_to_config()
        self.save_config()

    def show_config_window(self):
        """显示配置编辑窗口"""
        config_window = ctk.CTkToplevel(self)
        config_window.title("配置编辑器 - image_optimization")
        config_window.geometry("600x700")
        
        # 主框架
        main_frame = ctk.CTkScrollableFrame(config_window)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        img_opt = self.config_data.get("image_optimization", {})
        
        # 创建配置变量
        self.config_enabled_var = ctk.BooleanVar(value=img_opt.get("enabled", True))
        self.config_strip_var = ctk.BooleanVar(value=img_opt.get("strip_metadata", True))
        self.config_webp_var = ctk.BooleanVar(value=img_opt.get("convert_to_webp", True))
        self.config_webp_quality_var = ctk.IntVar(value=img_opt.get("webp_quality", 85))
        self.config_jpeg_quality_var = ctk.IntVar(value=img_opt.get("jpeg_quality", 85))
        self.config_max_width_var = ctk.StringVar(value=str(img_opt.get("max_width", 1920)))
        self.config_max_height_var = ctk.StringVar(value=str(img_opt.get("max_height", 1080)))
        self.config_fallback_var = ctk.StringVar(value=img_opt.get("fallback_format", "jpeg"))
        
        # 标题
        ctk.CTkLabel(main_frame, text="图片优化配置 (image_optimization)", 
                    font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        
        # 启用优化
        ctk.CTkCheckBox(main_frame, text="启用图片优化 (enabled)", 
                       variable=self.config_enabled_var).pack(anchor="w", padx=10, pady=5)
        
        # 清除元数据
        ctk.CTkCheckBox(main_frame, text="清除 EXIF 元数据 (strip_metadata)", 
                       variable=self.config_strip_var).pack(anchor="w", padx=10, pady=5)
        
        # 转换为 WebP
        ctk.CTkCheckBox(main_frame, text="转换为 WebP 格式 (convert_to_webp)", 
                       variable=self.config_webp_var).pack(anchor="w", padx=10, pady=5)
        
        # WebP 质量
        webp_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        webp_frame.pack(fill="x", padx=10, pady=5)
        webp_label = ctk.CTkLabel(webp_frame, text=f"WebP 质量 ({self.config_webp_quality_var.get()}):", width=200)
        webp_label.pack(side="left")
        webp_slider = ctk.CTkSlider(webp_frame, from_=1, to=100, variable=self.config_webp_quality_var,
                                   command=lambda v: webp_label.configure(text=f"WebP 质量 ({int(v)}):"))
        webp_slider.pack(side="left", expand=True, fill="x", padx=10)
        
        # JPEG 质量
        jpeg_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        jpeg_frame.pack(fill="x", padx=10, pady=5)
        jpeg_label = ctk.CTkLabel(jpeg_frame, text=f"JPEG 质量 ({self.config_jpeg_quality_var.get()}):", width=200)
        jpeg_label.pack(side="left")
        jpeg_slider = ctk.CTkSlider(jpeg_frame, from_=1, to=100, variable=self.config_jpeg_quality_var,
                                   command=lambda v: jpeg_label.configure(text=f"JPEG 质量 ({int(v)}):"))
        jpeg_slider.pack(side="left", expand=True, fill="x", padx=10)
        
        # 最大宽度
        width_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        width_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(width_frame, text="最大宽度 (max_width):", width=200).pack(side="left")
        ctk.CTkEntry(width_frame, textvariable=self.config_max_width_var, width=100).pack(side="left", padx=10)
        
        # 最大高度
        height_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        height_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(height_frame, text="最大高度 (max_height):", width=200).pack(side="left")
        ctk.CTkEntry(height_frame, textvariable=self.config_max_height_var, width=100).pack(side="left", padx=10)
        
        # 备用格式
        fallback_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        fallback_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(fallback_frame, text="备用格式 (fallback_format):", width=200).pack(side="left")
        ctk.CTkOptionMenu(fallback_frame, variable=self.config_fallback_var, 
                         values=["jpeg", "png"], width=100).pack(side="left", padx=10)
        
        # 按钮框架
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(fill="x", padx=10, pady=20)
        
        def apply_and_close():
            self.sync_ui_to_config()
            self.apply_config_to_ui()
            config_window.destroy()
            messagebox.showinfo("成功", "配置已应用（未保存到文件）")
        
        def save_and_close():
            self.sync_ui_to_config()
            self.save_config()
            self.apply_config_to_ui()
            config_window.destroy()
        
        ctk.CTkButton(button_frame, text="应用配置", command=apply_and_close).pack(side="left", padx=5, expand=True, fill="x")
        ctk.CTkButton(button_frame, text="保存到文件", command=save_and_close).pack(side="left", padx=5, expand=True, fill="x")
        ctk.CTkButton(button_frame, text="取消", command=config_window.destroy).pack(side="left", padx=5, expand=True, fill="x")

    def create_comparison_widgets(self):
        """创建双栏对比视图"""
        # 左侧：原始图片
        left_frame = ctk.CTkFrame(self.comparison_frame)
        left_frame.grid(row=0, column=0, padx=(0, 5), pady=0, sticky="nsew")
        left_frame.grid_rowconfigure(1, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(left_frame, text="📷 原始图片", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, pady=(5, 3), sticky="ew")
        
        # 图片显示区域 - 用Frame包裹以更好地控制
        image_container_left = ctk.CTkFrame(left_frame, fg_color="#2b2b2b")
        image_container_left.grid(row=1, column=0, sticky="nsew", padx=10, pady=(3, 5))
        image_container_left.grid_rowconfigure(0, weight=1)
        image_container_left.grid_columnconfigure(0, weight=1)
        
        self.original_image_label = ctk.CTkLabel(image_container_left, text="请打开一张图片", fg_color="transparent")
        self.original_image_label.grid(row=0, column=0, sticky="")  # 居中显示
        self.original_image_container = image_container_left  # 保存容器引用
        
        # 信息显示
        self.original_info_frame = ctk.CTkFrame(left_frame)
        self.original_info_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 5))
        self.original_info_label = ctk.CTkLabel(self.original_info_frame, text="信息: -", anchor="w", justify="left")
        self.original_info_label.pack(fill="x", padx=5, pady=3)
        
        self.original_base64_label = ctk.CTkLabel(self.original_info_frame, text="Base64 长度: -", anchor="w")
        self.original_base64_label.pack(fill="x", padx=5, pady=3)

        # 右侧：优化图片
        right_frame = ctk.CTkFrame(self.comparison_frame)
        right_frame.grid(row=0, column=1, padx=(5, 0), pady=0, sticky="nsew")
        right_frame.grid_rowconfigure(1, weight=1)
        right_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right_frame, text="✨ 优化后", font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, pady=(5, 3), sticky="ew")
        
        # 图片显示区域 - 用Frame包裹以更好地控制
        image_container_right = ctk.CTkFrame(right_frame, fg_color="#2b2b2b")
        image_container_right.grid(row=1, column=0, sticky="nsew", padx=10, pady=(3, 5))
        image_container_right.grid_rowconfigure(0, weight=1)
        image_container_right.grid_columnconfigure(0, weight=1)
        
        self.optimized_image_label = ctk.CTkLabel(image_container_right, text="优化后的图片将显示在此", fg_color="transparent")
        self.optimized_image_label.grid(row=0, column=0, sticky="")  # 居中显示
        self.optimized_image_container = image_container_right  # 保存容器引用
        
        # 信息显示
        self.optimized_info_frame = ctk.CTkFrame(right_frame)
        self.optimized_info_frame.grid(row=2, column=0, sticky="ew", padx=10, pady=(0, 5))
        self.optimized_info_label = ctk.CTkLabel(self.optimized_info_frame, text="信息: -", anchor="w", justify="left")
        self.optimized_info_label.pack(fill="x", padx=5, pady=3)
        
        self.optimized_base64_label = ctk.CTkLabel(self.optimized_info_frame, text="Base64 长度: -", anchor="w")
        self.optimized_base64_label.pack(fill="x", padx=5, pady=3)

    def open_image(self):
        file_path = filedialog.askopenfilename(
            title="选择图片文件",
            filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.bmp;*.webp;*.gif;*.tiff")]
        )
        if not file_path:
            return

        try:
            with open(file_path, "rb") as f:
                self.original_image_data = f.read()
            self.original_image = Image.open(io.BytesIO(self.original_image_data))
            self.original_image_path = file_path
            
            # 生成 Base64
            self.original_base64 = base64.b64encode(self.original_image_data).decode('utf-8')
            
            # 使用 after 延迟显示图片，确保窗口布局已经稳定
            self.after(300, lambda: self.display_image(self.original_image, self.original_image_label, self.original_image_container))
            
            self.update_image_info(self.original_image, self.original_image_data, 
                                  self.original_info_label, self.original_base64_label, 
                                  self.original_base64)
            
            self.optimize_button.configure(state="normal")
            self.copy_original_b64_button.configure(state="normal")
            self.save_button.configure(state="disabled")
            self.copy_optimized_b64_button.configure(state="disabled")
            
            self.optimized_image_label.configure(image=None, text="优化后的图片将显示在此")
            self.optimized_info_label.configure(text="信息: -")
            self.optimized_base64_label.configure(text="Base64 长度: -")
            self.compression_label.configure(text="压缩率: -")

        except Exception as e:
            messagebox.showerror("错误", f"无法打开图片: {e}")

    def display_image(self, pil_image, tk_label, container):
        """在 CTkLabel 中显示 PIL Image - 先用PIL缩放再交给CTkImage"""
        # 强制更新容器以获取准确的尺寸
        self.update_idletasks()
        container.update_idletasks()
        
        # 获取容器的实际尺寸
        container_width = container.winfo_width()
        container_height = container.winfo_height()
        
        print(f"容器尺寸: {container_width}x{container_height}")  # 调试信息

        # 如果容器尺寸未初始化，使用默认值
        if container_width < 10:
            container_width = 750
        if container_height < 10:
            container_height = 600

        # 计算可用空间
        # 考虑信息框高度约70px，标题约40px，边距等，从高度中减去更多
        padding_width = 40
        padding_height = 140  # 大幅增加垂直边距
        
        max_width = container_width - padding_width
        max_height = container_height - padding_height
        
        # 确保最小尺寸
        max_width = max(max_width, 300)
        max_height = max(max_height, 200)
        
        # 额外缩小 15% 以确保完全适配
        max_width = int(max_width * 0.85)
        max_height = int(max_height * 0.85)
        
        print(f"最大显示尺寸: {max_width}x{max_height}")  # 调试信息
        print(f"原图尺寸: {pil_image.width}x{pil_image.height}")  # 调试信息

        # 先用 PIL 缩放图片
        img_copy = pil_image.copy()
        img_copy.thumbnail((max_width, max_height), Image.Resampling.LANCZOS)
        
        # 获取缩放后的尺寸
        display_width, display_height = img_copy.size
        
        print(f"缩放后尺寸: {display_width}x{display_height}")  # 调试信息
        
        # 使用 CTkImage（图片已经被 PIL 缩放过了）
        ctk_image = ctk.CTkImage(
            light_image=img_copy,
            dark_image=img_copy,
            size=(display_width, display_height)
        )
        
        tk_label.configure(image=ctk_image, text="")
        tk_label.image = ctk_image  # 保持引用

    def update_image_info(self, pil_image, image_data, info_label, base64_label, base64_str):
        """更新图片信息标签"""
        size_kb = len(image_data) / 1024
        size_mb = size_kb / 1024 if size_kb > 1024 else 0
        
        if size_mb > 1:
            size_text = f"{size_mb:.2f} MB"
        else:
            size_text = f"{size_kb:.2f} KB"
        
        info_text = (
            f"尺寸: {pil_image.width}x{pil_image.height} | "
            f"格式: {pil_image.format} | "
            f"大小: {size_text} | "
            f"模式: {pil_image.mode}"
        )
        info_label.configure(text=info_text)
        
        # Base64 信息
        base64_kb = len(base64_str) / 1024
        base64_label.configure(text=f"Base64 长度: {len(base64_str):,} 字符 ({base64_kb:.2f} KB)")

    def update_ui(self, *args):
        """根据用户选择更新UI状态"""
        format_val = self.format_var.get()
        if format_val in ["WEBP", "JPEG"]:
            self.quality_slider.configure(state="normal")
        else:
            self.quality_slider.configure(state="disabled")

        resize_enabled = self.resize_var.get()
        self.width_entry.configure(state="normal" if resize_enabled else "disabled")
        self.height_entry.configure(state="normal" if resize_enabled else "disabled")
    
    def apply_optimization(self):
        if not self.original_image:
            return

        try:
            img = self.original_image.copy()
            
            # 1. 清除元数据 (通过重新保存实现)
            if self.strip_metadata_var.get():
                img_data_list = list(img.getdata())
                img_clean = Image.new(img.mode, img.size)
                img_clean.putdata(img_data_list)
                img = img_clean

            # 2. 调整尺寸
            if self.resize_var.get():
                max_w = int(self.width_var.get())
                max_h = int(self.height_var.get())
                img.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

            # 3. 格式转换与压缩
            output_buffer = io.BytesIO()
            save_options = {}
            
            output_format = self.format_var.get()
            if output_format == "保持原格式":
                output_format = self.original_image.format

            # 处理透明通道以便保存为JPEG
            if output_format == 'JPEG' and img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[-1] if 'A' in img.mode else None)
                img = background

            if output_format in ["JPEG", "WEBP"]:
                save_options['quality'] = self.quality_var.get()

            img.save(output_buffer, format=output_format, **save_options)
            
            self.optimized_image_data = output_buffer.getvalue()
            self.optimized_image = Image.open(io.BytesIO(self.optimized_image_data))
            
            # 生成 Base64
            self.optimized_base64 = base64.b64encode(self.optimized_image_data).decode('utf-8')
            
            # 使用 after 延迟显示优化后的图片
            self.after(300, lambda: self.display_image(self.optimized_image, self.optimized_image_label, self.optimized_image_container))
            
            self.update_image_info(self.optimized_image, self.optimized_image_data, 
                                  self.optimized_info_label, self.optimized_base64_label,
                                  self.optimized_base64)
            
            self.save_button.configure(state="normal")
            self.copy_optimized_b64_button.configure(state="normal")
            
            # 计算并显示压缩效果
            original_size = len(self.original_image_data)
            optimized_size = len(self.optimized_image_data)
            reduction = (1 - optimized_size / original_size) * 100 if original_size > 0 else 0
            
            # 计算 Base64 大小对比
            original_base64_size = len(self.original_base64)
            optimized_base64_size = len(self.optimized_base64)
            base64_reduction = (1 - optimized_base64_size / original_base64_size) * 100 if original_base64_size > 0 else 0
            
            compression_text = (
                f"压缩率: {reduction:.2f}% ↓\n"
                f"原始: {original_size/1024:.2f} KB → 优化: {optimized_size/1024:.2f} KB\n"
                f"Base64 减少: {base64_reduction:.2f}%"
            )
            self.compression_label.configure(text=compression_text)
            
            messagebox.showinfo("优化完成", 
                               f"文件体积减少: {reduction:.2f}%\n"
                               f"Base64 减少: {base64_reduction:.2f}%\n"
                               f"{original_size/1024:.2f} KB → {optimized_size/1024:.2f} KB")

        except Exception as e:
            messagebox.showerror("优化失败", f"发生错误: {e}")

    def save_image(self):
        if not self.optimized_image_data:
            return

        original_path = self.original_image_path
        original_name, original_ext = os.path.splitext(os.path.basename(original_path))
        
        output_format = self.optimized_image.format.lower()
        if not output_format:  # WEBP from PIL might not have format set correctly
            output_format = self.format_var.get().lower()
            if output_format == "保持原格式":
                output_format = "png"

        save_path = filedialog.asksaveasfilename(
            initialdir=os.path.dirname(original_path),
            initialfile=f"{original_name}_optimized.{output_format}",
            defaultextension=f".{output_format}",
            filetypes=[
                ("WEBP files", "*.webp"),
                ("JPEG files", "*.jpg"),
                ("PNG files", "*.png"),
                ("All files", "*.*")
            ]
        )

        if save_path:
            try:
                with open(save_path, "wb") as f:
                    f.write(self.optimized_image_data)
                messagebox.showinfo("成功", f"图片已保存到:\n{save_path}")
            except Exception as e:
                messagebox.showerror("保存失败", f"无法保存文件: {e}")

    def copy_original_base64(self):
        """复制原始图片的 Base64 到剪贴板"""
        if self.original_base64:
            self.clipboard_clear()
            self.clipboard_append(self.original_base64)
            self.update()
            messagebox.showinfo("成功", f"原始图片 Base64 已复制到剪贴板\n长度: {len(self.original_base64):,} 字符")

    def copy_optimized_base64(self):
        """复制优化图片的 Base64 到剪贴板"""
        if self.optimized_base64:
            self.clipboard_clear()
            self.clipboard_append(self.optimized_base64)
            self.update()
            messagebox.showinfo("成功", f"优化图片 Base64 已复制到剪贴板\n长度: {len(self.optimized_base64):,} 字符")

if __name__ == "__main__":
    app = ImageOptimizerApp()
    app.mainloop()