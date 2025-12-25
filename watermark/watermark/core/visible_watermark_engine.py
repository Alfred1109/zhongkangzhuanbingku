"""
显式水印引擎模块 - 处理可见水印的嵌入
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from typing import Union, Dict, Any, Optional, Tuple
from pathlib import Path
import logging

class VisibleWatermarkEngine:
    """
    显式水印引擎 - 为图像和视频添加可见水印
    
    支持功能：
    - 图片显式水印 (JPG, PNG, BMP, TIFF)
    - 视频显式水印 (MP4, AVI, MOV)
    - 多种位置选择
    - 透明度调节
    - 字体大小调节
    """
    
    def __init__(self):
        """初始化显式水印引擎"""
        self.logger = logging.getLogger('VisibleWatermarkEngine')
        self.image_formats = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
        self.video_formats = ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv']
        
    def add_visible_watermark(self,
                            input_path: Union[str, Path],
                            output_path: Union[str, Path],
                            watermark_text: str,
                            position: str = 'bottom_right',
                            opacity: float = 0.6,
                            font_size: int = 24) -> bool:
        """
        添加显式水印到文件
        
        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            watermark_text: 水印文本
            position: 水印位置 (top_left, top_right, bottom_left, bottom_right, center)
            opacity: 透明度 (0.1-1.0)
            font_size: 字体大小
            
        Returns:
            操作是否成功
        """
        try:
            file_ext = Path(input_path).suffix.lower()
            
            if file_ext in self.image_formats:
                return self._add_image_watermark(
                    input_path, output_path, watermark_text, 
                    position, opacity, font_size
                )
            elif file_ext in self.video_formats:
                return self._add_video_watermark(
                    input_path, output_path, watermark_text,
                    position, opacity, font_size
                )
            else:
                self.logger.warning(f"不支持的文件格式: {file_ext}")
                return False
                
        except Exception as e:
            self.logger.error(f"添加显式水印失败: {str(e)}")
            return False
    
    def _add_image_watermark(self,
                           input_path: Union[str, Path],
                           output_path: Union[str, Path],
                           watermark_text: str,
                           position: str,
                           opacity: float,
                           font_size: int) -> bool:
        """为图像添加平铺式显式水印"""
        try:
            # 使用PIL加载图像
            image = Image.open(input_path)
            
            # 确保图像为RGBA模式以支持透明度
            if image.mode != 'RGBA':
                image = image.convert('RGBA')
            
            # 创建水印图层
            watermark_layer = Image.new('RGBA', image.size, 0)
            draw = ImageDraw.Draw(watermark_layer)
            
            # 尝试加载支持中文的字体
            font = self._load_chinese_font(font_size)
            
            # 计算文本尺寸
            bbox = draw.textbbox((0, 0), watermark_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # 设置文本颜色和透明度
            alpha = int(255 * opacity)
            text_color = (255, 255, 255, alpha)  # 白色文本
            shadow_color = (0, 0, 0, alpha // 3)  # 淡黑色阴影
            shadow_offset = max(1, font_size // 20)
            
            # 计算平铺参数
            spacing_x = text_width + 60   # 水印间距（水平）
            spacing_y = text_height + 40  # 水印间距（垂直）
            
            # 对角线倾斜角度（-30度，防止水平/垂直裁剪）
            import math
            angle = -30
            rad = math.radians(angle)
            
            # 平铺水印覆盖整个图像
            image_width, image_height = image.size
            
            # 计算需要的网格范围（考虑旋转后的覆盖范围）
            diagonal = int(math.sqrt(image_width**2 + image_height**2))
            grid_range = diagonal // min(spacing_x, spacing_y) + 2
            
            # 在整个图像上平铺水印
            for i in range(-grid_range, grid_range):
                for j in range(-grid_range, grid_range):
                    # 基础网格位置
                    base_x = i * spacing_x
                    base_y = j * spacing_y
                    
                    # 应用对角线倾斜
                    x = int(base_x * math.cos(rad) - base_y * math.sin(rad))
                    y = int(base_x * math.sin(rad) + base_y * math.cos(rad))
                    
                    # 移动到图像中心
                    x += image_width // 2
                    y += image_height // 2
                    
                    # 检查是否在图像范围内（允许部分超出以确保边缘覆盖）
                    if (x > -text_width and x < image_width + text_width and
                        y > -text_height and y < image_height + text_height):
                        
                        # 添加阴影效果
                        draw.text((x + shadow_offset, y + shadow_offset), watermark_text,
                                 font=font, fill=shadow_color)
                        
                        # 绘制主文本
                        draw.text((x, y), watermark_text, font=font, fill=text_color)
            
            # 合并图层
            watermarked_image = Image.alpha_composite(image, watermark_layer)
            
            # 保存图像
            if Path(output_path).suffix.lower() in ['.jpg', '.jpeg']:
                # JPEG不支持透明度，转换为RGB
                watermarked_image = watermarked_image.convert('RGB')
            
            watermarked_image.save(output_path, quality=95)
            
            self.logger.info(f"图像平铺式显式水印添加成功: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"图像显式水印添加失败: {str(e)}")
            return False
    
    def _add_video_watermark(self,
                           input_path: Union[str, Path],
                           output_path: Union[str, Path],
                           watermark_text: str,
                           position: str,
                           opacity: float,
                           font_size: int) -> bool:
        """为视频添加平铺式显式水印"""
        try:
            # 打开视频
            cap = cv2.VideoCapture(str(input_path))
            
            # 获取视频属性
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            # 设置输出视频编码器
            fourcc = cv2.VideoWriter.fourcc(*'mp4v')
            out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
            
            # 使用PIL创建中文文本图像
            text_img, alpha_mask, text_width, text_height = self._create_chinese_text_image(
                watermark_text, font_size, (255, 255, 255)
            )
            
            if text_img is None or alpha_mask is None:
                self.logger.error("无法创建中文文本图像")
                return False
            
            # 计算平铺参数
            spacing_x = text_width + 80   # 水印间距（水平）
            spacing_y = text_height + 60  # 水印间距（垂直）
            
            # 对角线倾斜角度（-25度，适合视频观看）
            import math
            angle = -25
            rad = math.radians(angle)
            
            # 计算平铺位置
            diagonal = int(math.sqrt(width**2 + height**2))
            grid_range = diagonal // min(spacing_x, spacing_y) + 2
            
            # 预计算所有水印位置
            watermark_positions = []
            for i in range(-grid_range, grid_range):
                for j in range(-grid_range, grid_range):
                    # 基础网格位置
                    base_x = i * spacing_x
                    base_y = j * spacing_y
                    
                    # 应用对角线倾斜
                    x = int(base_x * math.cos(rad) - base_y * math.sin(rad))
                    y = int(base_x * math.sin(rad) + base_y * math.cos(rad))
                    
                    # 移动到视频中心
                    x += width // 2
                    y += height // 2 + text_height  # 调整y以正确显示文本
                    
                    # 检查是否在视频范围内
                    if (x > -text_width and x < width + text_width and
                        y > 0 and y < height + text_height):
                        watermark_positions.append((x, y))
            
            # 处理每一帧
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # 创建水印覆盖层
                overlay = frame.copy()
                
                # 在所有位置添加中文水印
                for x, y in watermark_positions:
                    # 确保坐标在有效范围内
                    if (x >= 0 and y >= 0 and 
                        x + text_width <= width and y + text_height <= height):
                        
                        # 获取要叠加的区域
                        roi = overlay[y:y+text_height, x:x+text_width]
                        
                        # 应用alpha混合
                        for c in range(3):  # BGR三个通道
                            roi[:, :, c] = (alpha_mask * text_img[:, :, c] + 
                                          (1 - alpha_mask) * roi[:, :, c])
                        
                        # 将结果写回overlay
                        overlay[y:y+text_height, x:x+text_width] = roi
                
                # 应用透明度（降低opacity使水印更自然）
                video_opacity = min(opacity * 0.7, 0.4)  # 视频水印透明度稍低
                cv2.addWeighted(overlay, video_opacity, frame, 1 - video_opacity, 0, frame)
                
                # 写入输出视频
                out.write(frame)
            
            # 释放资源
            cap.release()
            out.release()
            
            self.logger.info(f"视频平铺式显式水印添加成功: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"视频显式水印添加失败: {str(e)}")
            return False
    
    def _calculate_position(self,
                          image_width: int,
                          image_height: int,
                          text_width: int,
                          text_height: int,
                          position: str) -> Tuple[int, int]:
        """计算水印位置坐标"""
        margin = 20  # 边距
        
        if position == 'top_left':
            return (margin, margin + text_height)
        elif position == 'top_right':
            return (image_width - text_width - margin, margin + text_height)
        elif position == 'bottom_left':
            return (margin, image_height - margin)
        elif position == 'bottom_right':
            return (image_width - text_width - margin, image_height - margin)
        elif position == 'center':
            return ((image_width - text_width) // 2, 
                   (image_height - text_height) // 2 + text_height)
        else:
            # 默认右下角
            return (image_width - text_width - margin, image_height - margin)
    
    def _load_chinese_font(self, font_size: int):
        """加载支持中文的字体"""
        # 中文字体路径（按优先级排序）
        chinese_font_paths = [
            # Linux 常见中文字体
            '/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc',
            '/usr/share/fonts/truetype/wqy/wqy-microhei.ttc',
            '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc', 
            '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            '/usr/share/fonts/truetype/arphic/uming.ttc',
            '/usr/share/fonts/truetype/arphic/ukai.ttc',
            '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',  # 备用西文字体
            # macOS 中文字体
            '/System/Library/Fonts/PingFang.ttc',
            '/System/Library/Fonts/Hiragino Sans GB.ttc',
            '/System/Library/Fonts/STHeiti Light.ttc',
            '/System/Library/Fonts/Arial Unicode MS.ttf',
            # Windows 中文字体
            'C:/Windows/Fonts/simsun.ttc',
            'C:/Windows/Fonts/simhei.ttf',
            'C:/Windows/Fonts/msyh.ttc',
            'C:/Windows/Fonts/arial.ttf',
        ]
        
        try:
            for font_path in chinese_font_paths:
                if os.path.exists(font_path):
                    try:
                        font = ImageFont.truetype(font_path, font_size)
                        # 测试字体是否支持中文
                        test_text = "测试中文"
                        bbox = font.getbbox(test_text)
                        if bbox[2] > bbox[0]:  # 如果有宽度，说明字体支持中文
                            self.logger.info(f"使用中文字体: {font_path}")
                            return font
                    except Exception as e:
                        self.logger.debug(f"字体加载失败 {font_path}: {str(e)}")
                        continue
            
            # 如果没有找到合适的字体，使用默认字体
            self.logger.warning("未找到支持中文的字体，使用默认字体")
            return ImageFont.load_default()
            
        except Exception as e:
            self.logger.error(f"字体加载出错: {str(e)}")
            return ImageFont.load_default()
    
    def _create_chinese_text_image(self, text: str, font_size: int, color: Tuple[int, int, int] = (255, 255, 255)):
        """使用PIL创建支持中文的文本图像，用于视频水印"""
        try:
            # 加载字体
            font = self._load_chinese_font(font_size)
            
            # 计算文本尺寸
            bbox = font.getbbox(text)
            text_width = bbox[2] - bbox[0] + 10  # 添加一些边距
            text_height = bbox[3] - bbox[1] + 10
            
            # 创建透明背景的图像
            img = Image.new('RGBA', (text_width, text_height), 0)
            draw = ImageDraw.Draw(img)
            
            # 绘制文本
            draw.text((5, 5), text, font=font, fill=(*color, 255))
            
            # 转换为numpy数组
            img_array = np.array(img)
            
            # 转换为BGR格式（OpenCV格式）
            if img_array.shape[2] == 4:  # RGBA
                # 提取RGB和Alpha通道
                rgb = img_array[:, :, :3]
                alpha = img_array[:, :, 3] / 255.0
                
                # 转换为BGR
                bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
                return bgr, alpha, text_width, text_height
            
            return None, None, 0, 0
            
        except Exception as e:
            self.logger.error(f"创建中文文本图像失败: {str(e)}")
            return None, None, 0, 0

    def is_supported_format(self, file_path: Union[str, Path]) -> bool:
        """检查文件格式是否支持显式水印"""
        ext = Path(file_path).suffix.lower()
        return ext in self.image_formats or ext in self.video_formats 