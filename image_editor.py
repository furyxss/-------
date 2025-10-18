#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片编辑器
支持框选区域、OCR识别、文字编辑和打印
"""

import os
import tkinter as tk
from tkinter import ttk, messagebox, font
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageWin
import win32print
import win32ui


class ImageEditor:
    """图片编辑器窗口"""

    def __init__(self, parent, image_path, ocr_engine=None):
        self.parent = parent
        self.image_path = image_path
        self.ocr_engine = ocr_engine

        # 创建新窗口
        self.window = tk.Toplevel(parent)
        self.window.title(f"编辑图片 - {os.path.basename(image_path)}")
        self.window.geometry("1400x900")

        # 加载原始图片
        self.original_image = Image.open(image_path)
        self.edited_image = self.original_image.copy()

        # 显示用的缩放图片
        self.display_image = None
        self.photo_image = None

        # 缩放比例
        self.scale = 1.0

        # 框选相关变量
        self.is_selecting = False
        self.selection_start = None
        self.selection_rect = None
        self.selected_area = None  # (x1, y1, x2, y2) 在原图坐标系中

        # 文字编辑区域列表 [(x1, y1, x2, y2, text, font_size, color), ...]
        self.text_regions = []

        # 创建界面
        self.create_widgets()

        # 更新显示
        self.update_display()

    def create_widgets(self):
        """创建界面组件"""

        # 左侧工具栏
        toolbar = ttk.Frame(self.window, padding="10")
        toolbar.pack(side=tk.LEFT, fill=tk.Y)

        # 工具按钮
        ttk.Label(toolbar, text="编辑工具", font=('Arial', 12, 'bold')).pack(pady=10)

        # 框选按钮
        self.select_btn = ttk.Button(
            toolbar,
            text="框选区域 (拖动鼠标)",
            command=self.enable_selection
        )
        self.select_btn.pack(fill=tk.X, pady=5)

        # OCR识别按钮
        self.ocr_btn = ttk.Button(
            toolbar,
            text="识别选中区域文字",
            command=self.ocr_selected_area,
            state='disabled'
        )
        self.ocr_btn.pack(fill=tk.X, pady=5)

        # 文字编辑框
        ttk.Label(toolbar, text="编辑文字:").pack(pady=(20, 5))

        self.text_input = tk.Text(toolbar, width=30, height=10, wrap=tk.WORD)
        self.text_input.pack(fill=tk.BOTH, pady=5)

        # 字体大小
        ttk.Label(toolbar, text="字体大小:").pack(pady=(10, 5))

        self.font_size_var = tk.IntVar(value=24)
        font_size_spinbox = ttk.Spinbox(
            toolbar,
            from_=10,
            to=100,
            textvariable=self.font_size_var,
            width=10
        )
        font_size_spinbox.pack(pady=5)

        # 字体颜色
        ttk.Label(toolbar, text="文字颜色:").pack(pady=(10, 5))

        color_frame = ttk.Frame(toolbar)
        color_frame.pack(pady=5)

        self.color_var = tk.StringVar(value='black')

        colors = [
            ('黑色', 'black'),
            ('白色', 'white'),
            ('红色', 'red'),
            ('蓝色', 'blue')
        ]

        for text, color in colors:
            ttk.Radiobutton(
                color_frame,
                text=text,
                variable=self.color_var,
                value=color
            ).pack(anchor=tk.W)

        # 应用修改按钮
        self.apply_btn = ttk.Button(
            toolbar,
            text="应用文字到图片",
            command=self.apply_text_to_image,
            state='disabled'
        )
        self.apply_btn.pack(fill=tk.X, pady=20)

        # 分隔线
        ttk.Separator(toolbar, orient='horizontal').pack(fill=tk.X, pady=10)

        # 保存和打印
        ttk.Label(toolbar, text="操作", font=('Arial', 12, 'bold')).pack(pady=10)

        save_btn = ttk.Button(
            toolbar,
            text="保存图片",
            command=self.save_image
        )
        save_btn.pack(fill=tk.X, pady=5)

        print_btn = ttk.Button(
            toolbar,
            text="打印图片",
            command=self.print_image
        )
        print_btn.pack(fill=tk.X, pady=5)

        reset_btn = ttk.Button(
            toolbar,
            text="重置图片",
            command=self.reset_image
        )
        reset_btn.pack(fill=tk.X, pady=5)

        # 右侧图片显示区域
        image_frame = ttk.Frame(self.window)
        image_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 顶部信息栏
        info_frame = ttk.Frame(image_frame)
        info_frame.pack(fill=tk.X, pady=5)

        self.info_label = ttk.Label(
            info_frame,
            text="请框选需要修改的区域",
            foreground='blue'
        )
        self.info_label.pack(side=tk.LEFT)

        # Canvas显示图片
        self.canvas = tk.Canvas(image_frame, bg='gray', cursor='cross')
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # 绑定鼠标事件
        self.canvas.bind('<ButtonPress-1>', self.on_mouse_down)
        self.canvas.bind('<B1-Motion>', self.on_mouse_move)
        self.canvas.bind('<ButtonRelease-1>', self.on_mouse_up)

    def update_display(self):
        """更新图片显示"""
        # 获取Canvas大小
        self.canvas.update()
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        if canvas_width <= 1 or canvas_height <= 1:
            canvas_width = 1000
            canvas_height = 700

        # 计算缩放比例
        img_width, img_height = self.edited_image.size
        scale_w = canvas_width / img_width
        scale_h = canvas_height / img_height
        self.scale = min(scale_w, scale_h, 1.0)  # 最大不超过原始尺寸

        # 缩放图片用于显示
        new_width = int(img_width * self.scale)
        new_height = int(img_height * self.scale)

        self.display_image = self.edited_image.copy()
        self.display_image = self.display_image.resize(
            (new_width, new_height),
            Image.Resampling.LANCZOS
        )

        # 转换为PhotoImage
        self.photo_image = ImageTk.PhotoImage(self.display_image)

        # 清空Canvas并显示图片
        self.canvas.delete('all')
        self.canvas.create_image(
            canvas_width // 2,
            canvas_height // 2,
            image=self.photo_image,
            anchor=tk.CENTER
        )

    def enable_selection(self):
        """启用框选模式"""
        self.info_label.config(text="请在图片上拖动鼠标框选区域")
        self.canvas.config(cursor='cross')

    def on_mouse_down(self, event):
        """鼠标按下"""
        self.is_selecting = True
        self.selection_start = (event.x, event.y)

        # 删除之前的框选矩形
        if self.selection_rect:
            self.canvas.delete(self.selection_rect)
            self.selection_rect = None

    def on_mouse_move(self, event):
        """鼠标移动"""
        if not self.is_selecting or not self.selection_start:
            return

        # 删除之前的矩形
        if self.selection_rect:
            self.canvas.delete(self.selection_rect)

        # 绘制新矩形
        x1, y1 = self.selection_start
        x2, y2 = event.x, event.y

        self.selection_rect = self.canvas.create_rectangle(
            x1, y1, x2, y2,
            outline='red',
            width=2,
            dash=(5, 5)
        )

    def on_mouse_up(self, event):
        """鼠标释放"""
        if not self.is_selecting or not self.selection_start:
            return

        self.is_selecting = False

        # 计算选中区域（Canvas坐标）
        x1, y1 = self.selection_start
        x2, y2 = event.x, event.y

        # 确保坐标正确
        if x1 > x2:
            x1, x2 = x2, x1
        if y1 > y2:
            y1, y2 = y2, y1

        # 转换为原图坐标
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()

        # 计算图片在Canvas中的位置
        img_width = int(self.edited_image.width * self.scale)
        img_height = int(self.edited_image.height * self.scale)

        img_x = (canvas_width - img_width) // 2
        img_y = (canvas_height - img_height) // 2

        # 转换为图片坐标
        img_x1 = int((x1 - img_x) / self.scale)
        img_y1 = int((y1 - img_y) / self.scale)
        img_x2 = int((x2 - img_x) / self.scale)
        img_y2 = int((y2 - img_y) / self.scale)

        # 限制在图片范围内
        img_x1 = max(0, min(img_x1, self.edited_image.width))
        img_y1 = max(0, min(img_y1, self.edited_image.height))
        img_x2 = max(0, min(img_x2, self.edited_image.width))
        img_y2 = max(0, min(img_y2, self.edited_image.height))

        if img_x2 - img_x1 > 10 and img_y2 - img_y1 > 10:
            self.selected_area = (img_x1, img_y1, img_x2, img_y2)
            self.info_label.config(
                text=f"已选中区域: ({img_x1}, {img_y1}) -> ({img_x2}, {img_y2})"
            )
            self.ocr_btn.config(state='normal')
            self.apply_btn.config(state='normal')
        else:
            self.info_label.config(text="选择区域太小，请重新框选")

    def ocr_selected_area(self):
        """OCR识别选中区域的文字"""
        if not self.selected_area:
            messagebox.showwarning("警告", "请先框选区域")
            return

        if not self.ocr_engine:
            messagebox.showerror("错误", "OCR引擎未初始化")
            return

        try:
            # 裁剪选中区域
            x1, y1, x2, y2 = self.selected_area
            cropped = self.original_image.crop((x1, y1, x2, y2))

            # 保存临时图片
            temp_path = "temp_crop.png"
            cropped.save(temp_path)

            # OCR识别
            self.info_label.config(text="正在识别文字...")
            self.window.update()

            from paddleocr import PaddleOCR

            result = self.ocr_engine.predict(temp_path)

            # 从新版API的返回格式中提取文字
            if result and len(result) > 0:
                ocr_result = result[0]
                if hasattr(ocr_result, 'json') and 'res' in ocr_result.json:
                    rec_texts = ocr_result.json['res'].get('rec_texts', [])
                    if rec_texts:
                        recognized_text = '\n'.join(rec_texts)

                        # 显示在文本框
                        self.text_input.delete('1.0', tk.END)
                        self.text_input.insert('1.0', recognized_text)

                        self.info_label.config(text="识别完成，请编辑文字后点击'应用文字到图片'")
                    else:
                        self.info_label.config(text="未识别到文字")
                        messagebox.showinfo("提示", "未在选中区域识别到文字")
                else:
                    self.info_label.config(text="未识别到文字")
                    messagebox.showinfo("提示", "未在选中区域识别到文字")
            else:
                self.info_label.config(text="未识别到文字")
                messagebox.showinfo("提示", "未在选中区域识别到文字")

            # 删除临时文件
            if os.path.exists(temp_path):
                os.remove(temp_path)

        except Exception as e:
            messagebox.showerror("错误", f"OCR识别失败: {str(e)}")
            self.info_label.config(text="OCR识别失败")

    def apply_text_to_image(self):
        """将编辑的文字应用到图片"""
        if not self.selected_area:
            messagebox.showwarning("警告", "请先框选区域")
            return

        new_text = self.text_input.get('1.0', tk.END).strip()
        if not new_text:
            messagebox.showwarning("警告", "请输入要替换的文字")
            return

        try:
            x1, y1, x2, y2 = self.selected_area

            # 创建绘图对象
            draw = ImageDraw.Draw(self.edited_image)

            # 用白色填充选中区域（覆盖原文字）
            draw.rectangle([x1, y1, x2, y2], fill='white')

            # 准备字体
            font_size = self.font_size_var.get()
            try:
                # 尝试使用中文字体
                font_obj = ImageFont.truetype("msyh.ttc", font_size)  # 微软雅黑
            except:
                try:
                    font_obj = ImageFont.truetype("simsun.ttc", font_size)  # 宋体
                except:
                    font_obj = ImageFont.load_default()

            # 获取文字颜色
            text_color = self.color_var.get()

            # 计算文字位置（居中）
            bbox = draw.textbbox((0, 0), new_text, font=font_obj)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]

            text_x = x1 + (x2 - x1 - text_width) // 2
            text_y = y1 + (y2 - y1 - text_height) // 2

            # 绘制新文字
            draw.text((text_x, text_y), new_text, fill=text_color, font=font_obj)

            # 更新显示
            self.update_display()

            # 清除选中区域
            if self.selection_rect:
                self.canvas.delete(self.selection_rect)
                self.selection_rect = None

            self.selected_area = None
            self.info_label.config(text="文字已应用到图片，可继续编辑或打印")

            messagebox.showinfo("成功", "文字已应用到图片")

        except Exception as e:
            messagebox.showerror("错误", f"应用文字失败: {str(e)}")

    def save_image(self):
        """保存图片"""
        try:
            # 生成保存路径
            base_name = os.path.basename(self.image_path)
            name, ext = os.path.splitext(base_name)
            save_path = os.path.join(
                os.path.dirname(self.image_path),
                f"{name}_edited{ext}"
            )

            self.edited_image.save(save_path)
            messagebox.showinfo("成功", f"图片已保存到:\n{save_path}")

        except Exception as e:
            messagebox.showerror("错误", f"保存图片失败: {str(e)}")

    def print_image(self):
        """打印图片"""
        try:
            # 获取默认打印机
            printer_name = win32print.GetDefaultPrinter()

            # 创建设备上下文
            hDC = win32ui.CreateDC()
            hDC.CreatePrinterDC(printer_name)

            # 开始打印任务
            hDC.StartDoc(os.path.basename(self.image_path))
            hDC.StartPage()

            # 获取打印机分辨率
            printer_width = hDC.GetDeviceCaps(8)  # HORZRES
            printer_height = hDC.GetDeviceCaps(10)  # VERTRES

            # 计算图片缩放比例（保持比例）
            img_width, img_height = self.edited_image.size
            scale = min(printer_width / img_width, printer_height / img_height)

            new_width = int(img_width * scale)
            new_height = int(img_height * scale)

            # 居中位置
            x = (printer_width - new_width) // 2
            y = (printer_height - new_height) // 2

            # 转换图片为RGB模式（打印需要）
            print_image = self.edited_image.convert('RGB')

            # 保存为临时BMP文件
            temp_bmp = "temp_print.bmp"
            print_image.save(temp_bmp, 'BMP')

            # 加载BMP并打印
            bmp = Image.open(temp_bmp)
            dib = ImageWin.Dib(bmp)
            dib.draw(hDC.GetHandleOutput(), (x, y, x + new_width, y + new_height))

            # 结束打印
            hDC.EndPage()
            hDC.EndDoc()
            hDC.DeleteDC()

            # 删除临时文件
            if os.path.exists(temp_bmp):
                os.remove(temp_bmp)

            messagebox.showinfo("成功", f"图片已发送到打印机: {printer_name}")

        except Exception as e:
            messagebox.showerror("错误", f"打印失败: {str(e)}\n请确保已正确安装打印机")

    def reset_image(self):
        """重置图片"""
        if messagebox.askyesno("确认", "是否重置所有修改？"):
            self.edited_image = self.original_image.copy()
            self.text_regions = []
            self.selected_area = None

            if self.selection_rect:
                self.canvas.delete(self.selection_rect)
                self.selection_rect = None

            self.text_input.delete('1.0', tk.END)
            self.update_display()
            self.info_label.config(text="图片已重置")
