"""
数字水印系统 - 支持图片、视频、PDF的鲁棒水印处理

主要功能：
- 多媒体文件水印嵌入
- 加密水印保护
- 抗攻击水印检测
- 支持多种文件格式
"""

__version__ = "1.0.0"
__author__ = "Digital Watermark Team"

from .core.watermark_engine import WatermarkEngine
from .processors.image_processor import ImageProcessor
from .processors.video_processor import VideoProcessor  
from .processors.pdf_processor import PDFProcessor
from .crypto.encryption import WatermarkEncryption
from .algorithms.dct_watermark import DCTWatermark
from .algorithms.dwt_watermark import DWTWatermark

__all__ = [
    'WatermarkEngine',
    'ImageProcessor',
    'VideoProcessor', 
    'PDFProcessor',
    'WatermarkEncryption',
    'DCTWatermark',
    'DWTWatermark'
] 