#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片检索程序（基于OCR）
通过OCR识别图片中的文字，根据关键字搜索匹配的图片
"""

import os
import sys
import json
import hashlib
from pathlib import Path
from typing import List, Dict
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import threading


class ImageSearchApp:
    """图片检索应用程序（基于OCR）"""

    def __init__(self, root):
        self.root = root
        self.root.title("图片检索工具 (OCR)")
        self.root.geometry("1200x800")

        # 图片文件夹路径
        self.image_folder = ""

        # 所有图片文件列表
        self.all_images = []

        # 当前搜索结果
        self.search_results = []

        # 支持的图片格式
        self.supported_formats = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}

        # OCR识别结果缓存 {图片路径: 识别文本}
        self.ocr_cache = {}

        # 缓存文件路径
        self.cache_file = "ocr_cache.json"

        # OCR引擎（延迟初始化）
        self.ocr = None

        # OCR进度
        self.ocr_progress = 0
        self.ocr_total = 0

        # 加载缓存
        self.load_cache()

        # 创建界面
        self.create_widgets()

    def load_cache(self):
        """从文件加载OCR缓存"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self.ocr_cache = json.load(f)
                print(f"已加载缓存: {len(self.ocr_cache)} 条记录")
            except Exception as e:
                print(f"加载缓存失败: {e}")
                self.ocr_cache = {}

    def save_cache(self):
        """保存OCR缓存到文件"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.ocr_cache, f, ensure_ascii=False, indent=2)
            print(f"已保存缓存: {len(self.ocr_cache)} 条记录")
        except Exception as e:
            print(f"保存缓存失败: {e}")

    def init_ocr(self):
        """初始化OCR引擎"""
        if self.ocr is None:
            try:
                from paddleocr import PaddleOCR
                # 初始化OCR，使用中英文模型
                self.ocr = PaddleOCR(lang='ch')
                print("OCR引擎初始化成功")
            except Exception as e:
                messagebox.showerror("错误", f"OCR引擎初始化失败: {str(e)}")
                return False
        return True

    def create_widgets(self):
        """创建界面组件"""

        # 顶部控制面板
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.pack(fill=tk.X, side=tk.TOP)

        # 文件夹选择
        ttk.Label(top_frame, text="图片文件夹:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)

        self.folder_var = tk.StringVar()
        folder_entry = ttk.Entry(top_frame, textvariable=self.folder_var, width=60, state='readonly')
        folder_entry.grid(row=0, column=1, padx=5, pady=5)

        browse_btn = ttk.Button(top_frame, text="浏览...", command=self.browse_folder)
        browse_btn.grid(row=0, column=2, padx=5, pady=5)

        # OCR识别按钮
        ocr_btn = ttk.Button(top_frame, text="识别图片文字", command=self.start_ocr_recognition)
        ocr_btn.grid(row=0, column=3, padx=5, pady=5)

        # 关键字输入
        ttk.Label(top_frame, text="搜索关键字:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=5)

        self.keyword_var = tk.StringVar()
        keyword_entry = ttk.Entry(top_frame, textvariable=self.keyword_var, width=60)
        keyword_entry.grid(row=1, column=1, padx=5, pady=5)
        keyword_entry.bind('<Return>', lambda e: self.search_images())

        search_btn = ttk.Button(top_frame, text="搜索", command=self.search_images)
        search_btn.grid(row=1, column=2, padx=5, pady=5)

        # 提示标签
        hint_label = ttk.Label(
            top_frame,
            text="提示: 先点击'识别图片文字'按钮，然后输入关键字搜索图片内容",
            foreground='gray'
        )
        hint_label.grid(row=2, column=0, columnspan=4, sticky=tk.W, padx=5, pady=2)

        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            top_frame,
            variable=self.progress_var,
            maximum=100,
            mode='determinate'
        )
        self.progress_bar.grid(row=3, column=0, columnspan=4, sticky='ew', padx=5, pady=5)

        # 结果统计
        self.result_label = ttk.Label(top_frame, text="", foreground='blue')
        self.result_label.grid(row=4, column=0, columnspan=4, sticky=tk.W, padx=5, pady=5)

        # 分隔线
        separator = ttk.Separator(self.root, orient='horizontal')
        separator.pack(fill=tk.X, padx=10, pady=5)

        # 创建滚动区域显示图片
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # 创建Canvas和滚动条
        self.canvas = tk.Canvas(main_frame, bg='white')
        scrollbar_y = ttk.Scrollbar(main_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        scrollbar_x = ttk.Scrollbar(main_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)

        self.scrollable_frame = ttk.Frame(self.canvas)

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)

        # 布局
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)

        # 鼠标滚轮绑定
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        """鼠标滚轮事件"""
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def browse_folder(self):
        """浏览选择文件夹"""
        folder = filedialog.askdirectory(title="选择图片文件夹")
        if folder:
            self.folder_var.set(folder)
            self.image_folder = folder
            self.scan_images()

    def scan_images(self):
        """扫描文件夹中的所有图片"""
        if not self.image_folder:
            return

        self.all_images = []

        try:
            # 遍历文件夹
            for root, dirs, files in os.walk(self.image_folder):
                for file in files:
                    file_path = Path(root) / file
                    if file_path.suffix.lower() in self.supported_formats:
                        self.all_images.append(str(file_path))

            # 统计已识别的图片数量
            recognized_count = sum(1 for img in self.all_images if img in self.ocr_cache)

            messagebox.showinfo(
                "扫描完成",
                f"找到 {len(self.all_images)} 张图片\n已识别: {recognized_count} 张\n未识别: {len(self.all_images) - recognized_count} 张"
            )

        except Exception as e:
            messagebox.showerror("错误", f"扫描文件夹时出错: {str(e)}")

    def start_ocr_recognition(self):
        """开始OCR识别（在后台线程中运行）"""
        if not self.image_folder:
            messagebox.showwarning("警告", "请先选择图片文件夹")
            return

        if not self.all_images:
            messagebox.showwarning("警告", "未找到任何图片")
            return

        # 初始化OCR引擎
        if not self.init_ocr():
            return

        # 在后台线程中执行OCR
        thread = threading.Thread(target=self.ocr_recognize_all, daemon=True)
        thread.start()

    def ocr_recognize_all(self):
        """OCR识别所有图片"""
        # 过滤出未识别的图片
        unrecognized_images = [img for img in self.all_images if img not in self.ocr_cache]

        if not unrecognized_images:
            self.root.after(0, lambda: messagebox.showinfo("提示", "所有图片已识别完毕"))
            return

        self.ocr_total = len(unrecognized_images)
        self.ocr_progress = 0

        self.root.after(0, lambda: self.result_label.config(
            text=f"正在识别图片文字... 0/{self.ocr_total}"
        ))

        for idx, img_path in enumerate(unrecognized_images):
            try:
                # OCR识别
                text = self.ocr_recognize_image(img_path)
                self.ocr_cache[img_path] = text

                # 更新进度
                self.ocr_progress = idx + 1
                progress = (self.ocr_progress / self.ocr_total) * 100

                self.root.after(0, lambda p=progress, c=self.ocr_progress: self.update_progress(p, c))

                # 每识别10张图片保存一次缓存
                if (idx + 1) % 10 == 0:
                    self.save_cache()

            except Exception as e:
                print(f"识别图片 {img_path} 失败: {e}")
                self.ocr_cache[img_path] = ""

        # 最终保存缓存
        self.save_cache()

        # 识别完成
        self.root.after(0, lambda: messagebox.showinfo(
            "完成",
            f"OCR识别完成！\n成功识别 {self.ocr_progress} 张图片"
        ))
        self.root.after(0, lambda: self.result_label.config(
            text=f"OCR识别完成：{self.ocr_progress}/{self.ocr_total} 张图片"
        ))

    def update_progress(self, progress, count):
        """更新进度条"""
        self.progress_var.set(progress)
        self.result_label.config(
            text=f"正在识别图片文字... {count}/{self.ocr_total} ({progress:.1f}%)"
        )

    def ocr_recognize_image(self, img_path):
        """OCR识别单张图片"""
        try:
            result = self.ocr.predict(img_path)

            # 从新版API的返回格式中提取文字
            if result and len(result) > 0:
                ocr_result = result[0]
                if hasattr(ocr_result, 'json') and 'res' in ocr_result.json:
                    rec_texts = ocr_result.json['res'].get('rec_texts', [])
                    if rec_texts:
                        return ' '.join(rec_texts)
            return ""
        except Exception as e:
            print(f"OCR识别失败 {img_path}: {e}")
            return ""

    def search_images(self):
        """根据关键字搜索图片"""
        if not self.image_folder:
            messagebox.showwarning("警告", "请先选择图片文件夹")
            return

        if not self.all_images:
            messagebox.showwarning("警告", "未找到任何图片")
            return

        if not self.ocr_cache:
            messagebox.showwarning("警告", "请先点击'识别图片文字'按钮进行OCR识别")
            return

        keywords = self.keyword_var.get().strip()
        if not keywords:
            messagebox.showwarning("警告", "请输入搜索关键字")
            return

        # 分割关键字
        keyword_list = [k.strip().lower() for k in keywords.split() if k.strip()]

        # 搜索匹配的图片
        self.search_results = []
        for img_path in self.all_images:
            # 获取OCR识别的文字
            ocr_text = self.ocr_cache.get(img_path, "").lower()

            # 检查是否所有关键字都在OCR文字中
            if all(keyword in ocr_text for keyword in keyword_list):
                self.search_results.append(img_path)

        # 更新结果标签
        self.result_label.config(
            text=f"找到 {len(self.search_results)} 张匹配的图片 (共 {len(self.all_images)} 张)"
        )

        # 显示结果
        self.display_results()

    def display_results(self):
        """显示搜索结果"""
        # 清空现有内容
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        if not self.search_results:
            no_result_label = ttk.Label(
                self.scrollable_frame,
                text="未找到匹配的图片",
                font=('Arial', 14),
                foreground='red'
            )
            no_result_label.pack(pady=50)
            return

        # 创建网格布局显示图片
        columns = 4  # 每行显示4张图片

        for idx, img_path in enumerate(self.search_results):
            try:
                # 创建图片框架
                row = idx // columns
                col = idx % columns

                frame = ttk.Frame(self.scrollable_frame, relief=tk.RAISED, borderwidth=2)
                frame.grid(row=row, column=col, padx=10, pady=10, sticky='nsew')

                # 加载并缩放图片
                image = Image.open(img_path)
                image.thumbnail((250, 250), Image.Resampling.LANCZOS)
                photo = ImageTk.PhotoImage(image)

                # 显示图片
                img_label = ttk.Label(frame, image=photo)
                img_label.image = photo  # 保持引用
                img_label.pack(padx=5, pady=5)

                # 显示文件名
                filename = Path(img_path).name
                name_label = ttk.Label(
                    frame,
                    text=filename,
                    wraplength=240,
                    justify=tk.CENTER,
                    font=('Arial', 9)
                )
                name_label.pack(padx=5, pady=5)

                # 显示识别的文字（前50个字符）
                ocr_text = self.ocr_cache.get(img_path, "")
                if ocr_text:
                    ocr_preview = ocr_text[:50] + "..." if len(ocr_text) > 50 else ocr_text
                    ocr_label = ttk.Label(
                        frame,
                        text=f"文字: {ocr_preview}",
                        wraplength=240,
                        justify=tk.CENTER,
                        font=('Arial', 8),
                        foreground='green'
                    )
                    ocr_label.pack(padx=5, pady=2)

                # 编辑按钮
                edit_btn = ttk.Button(
                    frame,
                    text="编辑图片",
                    command=lambda path=img_path: self.open_image_editor(path)
                )
                edit_btn.pack(padx=5, pady=5)

            except Exception as e:
                print(f"无法加载图片 {img_path}: {str(e)}")

        # 配置网格权重
        for i in range(columns):
            self.scrollable_frame.grid_columnconfigure(i, weight=1)

    def open_image_location(self, image_path):
        """打开图片所在文件夹"""
        try:
            if sys.platform == 'win32':
                os.startfile(os.path.dirname(image_path))
            elif sys.platform == 'darwin':  # macOS
                os.system(f'open "{os.path.dirname(image_path)}"')
            else:  # Linux
                os.system(f'xdg-open "{os.path.dirname(image_path)}"')
        except Exception as e:
            messagebox.showerror("错误", f"无法打开文件夹: {str(e)}")

    def open_image_editor(self, image_path):
        """打开图片编辑器"""
        try:
            # 确保OCR引擎已初始化
            if not self.ocr:
                self.init_ocr()

            # 导入编辑器
            from image_editor import ImageEditor

            # 创建编辑器窗口
            editor = ImageEditor(self.root, image_path, self.ocr)

        except Exception as e:
            messagebox.showerror("错误", f"无法打开编辑器: {str(e)}")


def main():
    """主函数"""
    root = tk.Tk()
    app = ImageSearchApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
