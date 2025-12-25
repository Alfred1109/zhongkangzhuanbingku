"""
图像处理器模块 - 处理各种格式的图片水印操作
"""
import numpy as np
import cv2
from PIL import Image
from typing import Union, Dict, Any, Optional
from pathlib import Path
import logging

class ImageProcessor:
    """
    图像水印处理器
    
    支持格式：JPG, PNG, BMP, TIFF
    支持功能：
    - DCT/DWT水印嵌入
    - 色彩空间处理
    - 图像质量保持
    """
    
    def __init__(self):
        """初始化图像处理器"""
        self.logger = logging.getLogger('ImageProcessor')
        self.supported_formats = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
    
    def embed(self, 
              input_path: Union[str, Path],
              output_path: Union[str, Path],
              watermark_data: Union[str, bytes],
              config: Dict[str, Any]) -> bool:
        """
        在图像中嵌入水印
        
        Args:
            input_path: 输入图像路径
            output_path: 输出图像路径
            watermark_data: 水印数据
            config: 配置参数
            
        Returns:
            操作是否成功
        """
        try:
            # 读取图像
            image = self._load_image(input_path)
            if image is None:
                return False
            
            # 选择水印算法
            algorithm = config.get('watermark', {}).get('algorithm', 'DCT')
            
            if algorithm == 'DCT':
                watermarked_image = self._embed_dct_watermark(image, watermark_data, config)
            elif algorithm == 'DWT':
                watermarked_image = self._embed_dwt_watermark(image, watermark_data, config)
            else:
                raise ValueError(f"不支持的水印算法: {algorithm}")
            
            # 保存图像
            success = self._save_image(watermarked_image, output_path, config)
            
            if success:
                self.logger.info(f"图像水印嵌入成功: {output_path}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"图像水印嵌入失败: {str(e)}")
            return False
    
    def extract(self,
               input_path: Union[str, Path],
               config: Dict[str, Any]) -> Optional[bytes]:
        """
        从图像中提取水印
        
        Args:
            input_path: 输入图像路径
            config: 配置参数
            
        Returns:
            提取的水印数据
        """
        try:
            # 读取图像
            image = self._load_image(input_path)
            if image is None:
                return None
            
            # 选择水印算法
            algorithm = config.get('watermark', {}).get('algorithm', 'DCT')
            
            if algorithm == 'DCT':
                watermark_data = self._extract_dct_watermark(image, config)
            elif algorithm == 'DWT':
                watermark_data = self._extract_dwt_watermark(image, config)
            else:
                raise ValueError(f"不支持的水印算法: {algorithm}")
            
            if watermark_data is not None:
                self.logger.info("图像水印提取成功")
            
            return watermark_data
            
        except Exception as e:
            self.logger.error(f"图像水印提取失败: {str(e)}")
            return None
    
    def _load_image(self, image_path: Union[str, Path]) -> Optional[np.ndarray]:
        """加载图像文件"""
        try:
            image_path = Path(image_path)
            
            # 检查文件格式
            if image_path.suffix.lower() not in self.supported_formats:
                raise ValueError(f"不支持的图像格式: {image_path.suffix}")
            
            # 使用OpenCV读取图像
            image = cv2.imread(str(image_path))
            
            if image is None:
                # 尝试使用PIL读取
                pil_image = Image.open(image_path)
                image = np.array(pil_image)
                
                # 如果是RGB格式，转换为BGR（OpenCV格式）
                if len(image.shape) == 3 and image.shape[2] == 3:
                    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)
            
            return image
            
        except Exception as e:
            self.logger.error(f"图像加载失败: {str(e)}")
            return None
    
    def _save_image(self, 
                   image: np.ndarray,
                   output_path: Union[str, Path],
                   config: Dict[str, Any]) -> bool:
        """保存图像文件"""
        try:
            output_path = Path(output_path)
            
            # 获取质量配置
            quality_config = config.get('quality', {})
            compression_level = quality_config.get('compression_level', 95)
            
            # 根据文件格式设置保存参数
            ext = output_path.suffix.lower()
            
            if ext in ['.jpg', '.jpeg']:
                # JPEG格式
                cv2.imwrite(
                    str(output_path), 
                    image,
                    [cv2.IMWRITE_JPEG_QUALITY, compression_level]
                )
            elif ext == '.png':
                # PNG格式（无损压缩）
                compression = int((100 - compression_level) / 10)  # 0-9
                cv2.imwrite(
                    str(output_path),
                    image,
                    [cv2.IMWRITE_PNG_COMPRESSION, compression]
                )
            else:
                # 其他格式
                cv2.imwrite(str(output_path), image)
            
            return True
            
        except Exception as e:
            self.logger.error(f"图像保存失败: {str(e)}")
            return False
    
    def _embed_dct_watermark(self,
                           image: np.ndarray,
                           watermark_data: Union[str, bytes],
                           config: Dict[str, Any]) -> np.ndarray:
        """使用DCT算法嵌入水印"""
        from ..algorithms.dct_watermark import DCTWatermark
        
        # 获取DCT参数
        watermark_config = config.get('watermark', {})
        block_size = watermark_config.get('block_size', 8)
        strength = watermark_config.get('strength', 0.1)
        
        # 创建DCT水印算法实例
        dct_watermark = DCTWatermark(block_size=block_size, alpha=strength)
        
        # 嵌入水印
        watermarked_image = dct_watermark.embed_watermark(image, watermark_data)
        
        return watermarked_image
    
    def _extract_dct_watermark(self,
                             image: np.ndarray,
                             config: Dict[str, Any]) -> Optional[bytes]:
        """使用DCT算法提取水印"""
        from ..algorithms.dct_watermark import DCTWatermark
        
        # 获取DCT参数
        watermark_config = config.get('watermark', {})
        block_size = watermark_config.get('block_size', 8)
        strength = watermark_config.get('strength', 0.1)
        
        # 创建DCT水印算法实例
        dct_watermark = DCTWatermark(block_size=block_size, alpha=strength)
        
        try:
            # 计算最大可能的水印容量
            h, w = image.shape[:2]
            max_capacity = dct_watermark.get_capacity((h, w))
            
            # 首先尝试提取标准长度的水印（包含WM_MAGIC头部，长度至少为96字节）
            min_length = (8 + 4 + 1) * 8  # 魔术数字 + 长度字段 + 至少1字节数据
            standard_lengths = [96 * 8, 128 * 8, 192 * 8, 256 * 8, 384 * 8, 512 * 8]
            
            for watermark_length in standard_lengths:
                if watermark_length > max_capacity:
                    continue
                    
                try:
                    # 提取水印比特
                    bits = dct_watermark.extract_watermark(image, watermark_length)
                    
                    # 转换为字节
                    data = dct_watermark._bits_to_data(bits, check_magic=True)
                    
                    # 检查数据有效性
                    if data is not None and len(data) > 0 and self._validate_watermark_data(data):
                        self.logger.info(f"DCT提取成功，数据长度: {len(data)} 字节")
                        return data
                except Exception as e:
                    self.logger.debug(f"尝试长度 {watermark_length//8} 字节失败: {str(e)}")
            
            # 如果标准长度提取失败，尝试启发式方法提取
            result = self._heuristic_watermark_extraction(dct_watermark, image, max_capacity)
            if result is not None:
                return result
                
            # 如果还是失败，尝试最小长度作为最后的尝试
            try:
                bits = dct_watermark.extract_watermark(image, min_length)
                data = dct_watermark._bits_to_data(bits, check_magic=False)
                
                if data is not None and len(data) > 0:
                    self.logger.info(f"DCT最小长度提取，数据长度: {len(data)} 字节")
                    return data
            except Exception:
                pass
                
            return None
            
        except Exception as e:
            self.logger.error(f"DCT水印提取失败: {str(e)}")
            return None
    
    def _validate_watermark_data(self, data: bytes) -> bool:
        """验证提取的水印数据是否有效"""
        # 检查数据是否为空
        if not data or len(data) == 0:
            return False
            
        # 首先检查是否包含WM_MAGIC标记，这是最可靠的水印标识
        magic = b'WM_MAGIC'
        if data.startswith(magic):
            return True
            
        # 检查是否包含常见的文本特征
        if any(marker in data for marker in [b'http', b'www', b'copyright', b'(c)', b'\xe7\x89\x88\xe6\x9d\x83']):  # 后两者为(c)和"版权"的UTF-8编码
            return True
            
        # 检查是否可能是UTF-8编码的文本
        try:
            text = data.decode('utf-8', errors='ignore')
            # 必须包含足够多的可打印字符才认为是有效文本
            printable_chars = sum(1 for c in text if c.isprintable())
            if printable_chars / len(text) > 0.7 and len(text.strip()) >= 3:
                # 包含中文字符
                if any('\u4e00' <= c <= '\u9fff' for c in text):
                    return True
                    
                # 或包含足够多的字母数字且非空
                if sum(1 for c in text if c.isalnum()) > len(text) * 0.5:
                    return True
        except:
            pass
            
        # 检查是否可能是GBK编码的文本
        try:
            text = data.decode('gbk', errors='ignore')
            if len(text) >= 3 and any('\u4e00' <= c <= '\u9fff' for c in text):
                # 确保中文字符占比足够高
                chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
                if chinese_chars / len(text) > 0.3:  # 至少30%是中文字符
                    return True
        except:
            pass
            
        # 检查数据结构特征
        # 1. 检查是否包含常见的文件头特征
        common_headers = [
            b'PK\x03\x04',  # ZIP
            b'%PDF',        # PDF
            b'\xff\xd8\xff',  # JPEG
            b'GIF',         # GIF
            b'\x89PNG',     # PNG
            b'BM'           # BMP
        ]
        
        if any(data.startswith(header) for header in common_headers):
            return True
            
        # 2. 检查是否像加密数据（熵值高且长度合理）
        if len(data) >= 32:  # 加密数据通常至少32字节（如AES加密）
            # 简单计算熵值
            try:
                byte_counts = {}
                for b in data:
                    byte_counts[b] = byte_counts.get(b, 0) + 1
                    
                entropy = 0
                for count in byte_counts.values():
                    prob = count / len(data)
                    entropy -= prob * np.log2(prob)
                    
                # 加密数据通常熵值接近8，且字节分布均匀
                if entropy > 7.5 and len(byte_counts) > 200:
                    return True
            except:
                pass
                
        # 默认情况下，需要满足更严格的要求
        # 不再接受任意长度>=8的数据作为有效水印
        return False
    
    def _heuristic_watermark_extraction(self, 
                                      dct_watermark, 
                                      image: np.ndarray, 
                                      max_capacity: int) -> Optional[bytes]:
        """启发式水印提取方法"""
        try:
            # 首先尝试提取固定长度的水印（从较短到较长）
            common_lengths = [64 * 8, 128 * 8, 256 * 8]  # 以比特为单位
            
            for length in common_lengths:
                if length > max_capacity:
                    continue
                    
                bits = dct_watermark.extract_watermark(image, length)
                data = dct_watermark._bits_to_data(bits, check_magic=False)
                
                if data and self._validate_watermark_data(data):
                    self.logger.info(f"启发式提取成功，长度: {length//8} 字节")
                    return data
            
            # 如果固定长度失败，尝试一个更灵活的方法：提取较长的数据然后检查各种切片
            long_length = min(512 * 8, max_capacity)
            bits = dct_watermark.extract_watermark(image, long_length)
            
            # 尝试各种长度的切片
            slice_lengths = [32, 48, 64, 96, 128, 256]
            for slice_len in slice_lengths:
                slice_bits = bits[:slice_len * 8]
                data = dct_watermark._bits_to_data(slice_bits, check_magic=False)
                
                if data and self._validate_watermark_data(data):
                    self.logger.info(f"启发式切片提取成功，长度: {slice_len} 字节")
                    return data
            
            # 尝试直接将比特转换为文本
            for encoding in ['utf-8', 'gbk', 'latin1']:
                try:
                    # 转换为字节序列
                    byte_data = bytearray()
                    for i in range(0, min(len(bits), 256 * 8), 8):
                        if i + 8 <= len(bits):
                            byte_bits = bits[i:i+8]
                            byte_value = 0
                            for j, bit in enumerate(byte_bits):
                                byte_value |= (int(bit) << (7-j))
                            byte_data.append(byte_value)
                    
                    # 尝试解码
                    text = bytes(byte_data).decode(encoding, errors='ignore')
                    
                    # 检查是否包含有意义的文本
                    if any('\u4e00' <= c <= '\u9fff' for c in text) or len([c for c in text if c.isalpha()]) > 10:
                        self.logger.info(f"启发式文本解码成功，编码: {encoding}")
                        return bytes(byte_data)
                except:
                    pass
            
            return None
            
        except Exception as e:
            self.logger.error(f"启发式水印提取失败: {str(e)}")
            return None
    
    def _score_candidate(self, data: bytes) -> float:
        """评估水印数据候选项的质量"""
        score = 0.0
        
        # 检查长度是否合理
        if 48 <= len(data) <= 512:
            score += 1.0
        elif len(data) > 512:
            score -= (len(data) - 512) / 512  # 过长的候选项扣分
        
        # 检查数据的熵（随机性）
        unique_bytes = len(set(data))
        entropy_ratio = unique_bytes / len(data)
        if 0.3 <= entropy_ratio <= 0.8:  # 加密数据通常有较高的熵
            score += 1.0
        
        # 检查零字节比例
        zero_ratio = data.count(0) / len(data)
        if zero_ratio < 0.1:  # 加密数据中零字节通常较少
            score += 1.0
        
        # 检查数据头部是否符合加密数据特征
        # 盐值和IV通常具有较高的熵
        salt = data[:16]
        iv = data[16:32]
        salt_unique = len(set(salt))
        iv_unique = len(set(iv))
        if salt_unique >= 12 and iv_unique >= 12:  # 盐值和IV应该有较高的唯一字节数
            score += 2.0
            
        return score
    
    def _score_text_candidate(self, data: bytes) -> float:
        """评估水印数据是否为文本数据"""
        score = 0.0
        
        # 检查数据是否为空
        if not data or len(data) == 0:
            return 0.0
            
        # 检查是否包含可打印字符
        printable_chars = sum(1 for b in data if 32 <= b <= 126)
        printable_ratio = printable_chars / len(data)
        
        if printable_ratio > 0.8:
            score += 2.0  # 大部分是可打印字符
        elif printable_ratio > 0.5:
            score += 1.0  # 一半以上是可打印字符
            
        # 检查是否以空字符结尾（常见的C风格字符串）
        if data.endswith(b'\x00'):
            score += 0.5
            
        # 尝试解码为UTF-8
        try:
            text = data.decode('utf-8').rstrip('\x00')
            if text and len(text) > 0:
                # 检查是否包含常见的文本模式
                if any(pattern in text.lower() for pattern in ['版权', '水印', 'copyright', 'watermark', '@']):
                    score += 2.0
                    
                # 检查是否全是有效字符
                if all(c.isprintable() for c in text):
                    score += 1.0
        except UnicodeDecodeError:
            # 尝试其他编码
            try:
                text = data.decode('gbk', errors='ignore').rstrip('\x00')
                if text and len(text) > 0:
                    score += 0.5
            except:
                pass
                
        # 检查是否为乱码中文（UTF-8数据被当作GBK解码）
        try:
            # 尝试修复常见的中文乱码
            fixed_text = self._fix_chinese_garbled_text(data)
            if fixed_text and any('\u4e00' <= c <= '\u9fff' for c in fixed_text):
                score += 3.0  # 如果能修复为有效中文，给予高分
                self.logger.info(f"检测到可修复的中文乱码: {fixed_text}")
        except:
            pass
                
        return score
    
    def _fix_chinese_garbled_text(self, data: bytes) -> Optional[str]:
        """
        尝试修复中文乱码
        常见情况：UTF-8编码的中文被当作GBK/GB2312解码，或反之
        """
        # 情况1：UTF-8被当作GBK解码导致的乱码
        try:
            # 先用GBK解码得到乱码字符串
            garbled = data.decode('gbk', errors='ignore')
            # 再将乱码字符串编码为GBK
            garbled_bytes = garbled.encode('latin1', errors='ignore')
            # 最后用UTF-8解码
            fixed = garbled_bytes.decode('utf-8', errors='ignore')
            
            # 检查是否包含中文字符
            if any('\u4e00' <= c <= '\u9fff' for c in fixed):
                return fixed
        except:
            pass
            
        # 情况2：GBK被当作UTF-8解码导致的乱码
        try:
            # 先用UTF-8解码得到乱码字符串
            garbled = data.decode('utf-8', errors='ignore')
            # 再将乱码字符串编码为Latin1（保持字节值不变）
            garbled_bytes = garbled.encode('latin1', errors='ignore')
            # 最后用GBK解码
            fixed = garbled_bytes.decode('gbk', errors='ignore')
            
            # 检查是否包含中文字符
            if any('\u4e00' <= c <= '\u9fff' for c in fixed):
                return fixed
        except:
            pass
            
        # 情况3：直接尝试GB18030（超集，包含GBK和GB2312）
        try:
            text = data.decode('gb18030', errors='ignore')
            if any('\u4e00' <= c <= '\u9fff' for c in text):
                return text
        except:
            pass
            
        return None
    
    def _embed_dwt_watermark(self,
                           image: np.ndarray,
                           watermark_data: Union[str, bytes],
                           config: Dict[str, Any]) -> np.ndarray:
        """使用DWT算法嵌入水印"""
        from ..algorithms.dwt_watermark import DWTWatermark
        
        # 获取DWT参数
        watermark_config = config.get('watermark', {})
        strength = watermark_config.get('strength', 0.1)
        
        # 创建DWT水印算法实例
        dwt_watermark = DWTWatermark(alpha=strength)
        
        # 嵌入水印
        watermarked_image = dwt_watermark.embed_watermark(image, watermark_data)
        
        return watermarked_image
    
    def _extract_dwt_watermark(self,
                             image: np.ndarray,
                             config: Dict[str, Any]) -> Optional[bytes]:
        """使用DWT算法提取水印"""
        from ..algorithms.dwt_watermark import DWTWatermark
        
        # 获取DWT参数
        watermark_config = config.get('watermark', {})
        strength = watermark_config.get('strength', 0.1)
        
        # 创建DWT水印算法实例
        dwt_watermark = DWTWatermark(alpha=strength)
        
        # 提取水印（需要知道原始水印的大小）
        # 这里简化处理
        watermark_data = dwt_watermark.extract_watermark(image)
        
        return watermark_data
    
    def get_image_info(self, image_path: Union[str, Path]) -> Dict[str, Any]:
        """获取图像信息"""
        try:
            image = self._load_image(image_path)
            if image is None:
                return {}
            
            height, width = image.shape[:2]
            channels = image.shape[2] if len(image.shape) == 3 else 1
            
            # 计算水印容量
            from ..algorithms.dct_watermark import DCTWatermark
            dct_watermark = DCTWatermark()
            capacity = dct_watermark.get_capacity((height, width))
            
            return {
                'width': width,
                'height': height,
                'channels': channels,
                'format': Path(image_path).suffix.lower(),
                'watermark_capacity_bits': capacity,
                'watermark_capacity_bytes': capacity // 8
            }
            
        except Exception as e:
            self.logger.error(f"获取图像信息失败: {str(e)}")
            return {} 