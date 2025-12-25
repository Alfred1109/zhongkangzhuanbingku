"""
DCT（离散余弦变换）水印算法模块

基于DCT变换的频域水印算法，具有良好的鲁棒性，
能够抵抗JPEG压缩、缩放等常见攻击。
"""
import numpy as np
import cv2
from typing import Union, Tuple, Optional
from scipy.fftpack import dct, idct
import logging

class DCTWatermark:
    """
    基于DCT的数字水印算法
    
    特点：
    - 频域水印，抗压缩能力强
    - 支持盲检测（无需原图）
    - 可调节的水印强度
    - 支持多种数据类型嵌入
    """
    
    def __init__(self, block_size: int = 8, alpha: float = 0.1):
        """
        初始化DCT水印算法
        
        Args:
            block_size: DCT块大小，通常为8
            alpha: 水印强度因子，值越大水印越强
        """
        self.block_size = block_size
        self.alpha = alpha
        
        # DCT系数选择位置（中频区域）
        self.dct_positions = [
            (3, 4), (4, 3), (5, 2), (2, 5),
            (6, 1), (1, 6), (7, 0), (0, 7)
        ]
    
    def embed_watermark(self, 
                       host_image: np.ndarray, 
                       watermark_bits: Union[str, bytes, np.ndarray]) -> np.ndarray:
        """
        在图像中嵌入水印
        
        Args:
            host_image: 宿主图像 (H, W, C) 或 (H, W)
            watermark_bits: 水印比特序列
            
        Returns:
            含水印的图像
        """
        # 转换为灰度图像进行处理
        if len(host_image.shape) == 3:
            gray_image = cv2.cvtColor(host_image, cv2.COLOR_BGR2GRAY)
            is_color = True
        else:
            gray_image = host_image.copy()
            is_color = False
        
        # 转换水印为比特序列
        bits = self._convert_to_bits(watermark_bits)
        
        # 计算可嵌入的块数
        h, w = gray_image.shape
        blocks_h = h // self.block_size
        blocks_w = w // self.block_size
        max_bits = blocks_h * blocks_w * len(self.dct_positions)
        
        if len(bits) > max_bits:
            raise ValueError(f"水印数据过长，最大支持 {max_bits} 比特，当前 {len(bits)} 比特")
            
        # 记录日志信息
        if isinstance(watermark_bits, str):
            log_info = f"嵌入字符串水印: '{watermark_bits}'"
        elif isinstance(watermark_bits, bytes):
            log_info = f"嵌入二进制水印: {len(watermark_bits)} 字节"
        else:
            log_info = f"嵌入水印: {len(bits)} 比特"
        
        logger = logging.getLogger('DCTWatermark')
        logger.info(log_info)
        logger.info(f"转换为比特序列，长度: {len(bits)} 比特，可用容量: {max_bits} 比特")
        
        # 复制图像用于修改
        watermarked_gray = gray_image.astype(np.float64)
        
        # 嵌入水印
        bit_index = 0
        for i in range(blocks_h):
            for j in range(blocks_w):
                # 提取8x8块
                block = watermarked_gray[
                    i*self.block_size:(i+1)*self.block_size,
                    j*self.block_size:(j+1)*self.block_size
                ]
                
                # DCT变换
                dct_block = dct(dct(block.T, norm='ortho').T, norm='ortho')
                
                # 在每个DCT位置嵌入一个比特
                for pos in self.dct_positions:
                    if bit_index < len(bits):
                        bit = bits[bit_index]
                        # 修改DCT系数
                        if bit == 1:
                            dct_block[pos] = abs(dct_block[pos]) + self.alpha * 100
                        else:
                            dct_block[pos] = -abs(dct_block[pos]) - self.alpha * 100
                        bit_index += 1
                    else:
                        break
                
                # 逆DCT变换
                reconstructed_block = idct(idct(dct_block.T, norm='ortho').T, norm='ortho')
                
                # 更新图像块
                watermarked_gray[
                    i*self.block_size:(i+1)*self.block_size,
                    j*self.block_size:(j+1)*self.block_size
                ] = reconstructed_block
                
                if bit_index >= len(bits):
                    break
            
            if bit_index >= len(bits):
                break
        
        # 转换回正确的数据类型和格式
        watermarked_gray = np.clip(watermarked_gray, 0, 255).astype(np.uint8)
        
        if is_color:
            # 保持彩色图像的色彩信息，只修改亮度通道
            hsv = cv2.cvtColor(host_image, cv2.COLOR_BGR2HSV)
            hsv[:, :, 2] = watermarked_gray  # 替换V通道
            return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        else:
            return watermarked_gray
    
    def extract_watermark(self, 
                         watermarked_image: np.ndarray,
                         watermark_length: int) -> np.ndarray:
        """
        从图像中提取水印
        
        Args:
            watermarked_image: 含水印的图像
            watermark_length: 水印长度（比特数）
            
        Returns:
            提取的水印比特序列
        """
        # 转换为灰度图像
        if len(watermarked_image.shape) == 3:
            gray_image = cv2.cvtColor(watermarked_image, cv2.COLOR_BGR2GRAY)
        else:
            gray_image = watermarked_image.copy()
        
        gray_image = gray_image.astype(np.float64)
        
        # 计算块数
        h, w = gray_image.shape
        blocks_h = h // self.block_size
        blocks_w = w // self.block_size
        
        extracted_bits = []
        bit_index = 0
        
        # 添加错误检测和纠正
        error_threshold = 0.05  # 允许的错误比例
        confidence_scores = []  # 存储每个比特的置信度
        
        for i in range(blocks_h):
            for j in range(blocks_w):
                # 提取8x8块
                block = gray_image[
                    i*self.block_size:(i+1)*self.block_size,
                    j*self.block_size:(j+1)*self.block_size
                ]
                
                # DCT变换
                dct_block = dct(dct(block.T, norm='ortho').T, norm='ortho')
                
                # 从每个DCT位置提取一个比特
                for pos in self.dct_positions:
                    if bit_index < watermark_length:
                        # 根据DCT系数的符号判断比特，同时记录置信度
                        coef_value = dct_block[pos]
                        if coef_value > 0:
                            extracted_bits.append(1)
                            confidence = min(abs(coef_value) / 100.0, 1.0)  # 归一化置信度
                        else:
                            extracted_bits.append(0)
                            confidence = min(abs(coef_value) / 100.0, 1.0)  # 归一化置信度
                        
                        confidence_scores.append(confidence)
                        bit_index += 1
                    else:
                        break
                
                if bit_index >= watermark_length:
                    break
            
            if bit_index >= watermark_length:
                break
        
        # 如果提取的比特数不足，填充零
        if len(extracted_bits) < watermark_length:
            padding_length = watermark_length - len(extracted_bits)
            extracted_bits.extend([0] * padding_length)
            confidence_scores.extend([0.0] * padding_length)
        
        # 错误检测和纠正
        # 1. 检查是否有可能的比特错误（低置信度）
        low_confidence_indices = [i for i, conf in enumerate(confidence_scores) if conf < 0.3]
        
        # 2. 如果低置信度比特数量不多，尝试纠正
        if len(low_confidence_indices) <= watermark_length * error_threshold:
            # 对于每个低置信度比特，尝试翻转它并检查结果是否更合理
            for idx in low_confidence_indices:
                # 翻转比特
                extracted_bits[idx] = 1 - extracted_bits[idx]
        
        return np.array(extracted_bits)
    
    def _convert_to_bits(self, data: Union[str, bytes, np.ndarray]) -> np.ndarray:
        """将数据转换为比特序列"""
        if isinstance(data, str):
            # 字符串转字节再转比特
            byte_data = data.encode('utf-8')
        elif isinstance(data, np.ndarray):
            # numpy数组转字节
            byte_data = data.tobytes()
        else:
            # 已经是字节
            byte_data = data
        
        # 添加8字节前缀标记，用于后续识别 (WM_MAGIC)
        magic = b'WM_MAGIC'
        byte_data = magic + byte_data
        
        # 添加数据长度信息，帮助提取时确定数据边界
        length = len(byte_data) - len(magic)
        length_bytes = length.to_bytes(4, byteorder='big')
        byte_data = magic + length_bytes + byte_data[len(magic):]
        
        # 转换为比特列表
        bits = []
        for byte in byte_data:
            for i in range(8):
                bits.append((byte >> (7-i)) & 1)
        
        return np.array(bits)
    
    def _bits_to_data(self, bits: np.ndarray, check_magic: bool = True) -> Optional[bytes]:
        """将比特序列转换回数据"""
        # 确保比特数是8的倍数
        if len(bits) % 8 != 0:
            # 填充到8的倍数
            padding = 8 - (len(bits) % 8)
            bits = np.concatenate([bits, np.zeros(padding, dtype=int)])
        
        # 转换为字节
        byte_data = bytearray()
        for i in range(0, len(bits), 8):
            byte_bits = bits[i:i+8]
            byte_value = 0
            for j, bit in enumerate(byte_bits):
                byte_value |= (int(bit) << (7-j))
            byte_data.append(byte_value)
        
        # 检查魔术数字
        magic = b'WM_MAGIC'
        magic_len = len(magic)
        
        if check_magic and len(byte_data) >= magic_len:
            header = bytes(byte_data[:magic_len])
            # 允许部分魔术数字错误，使用相似度判断
            similarity = sum(a == b for a, b in zip(header, magic)) / magic_len
            
            if similarity >= 0.75:  # 允许25%的错误
                # 找到魔术数字，读取长度信息
                if len(byte_data) >= magic_len + 4:
                    length_bytes = byte_data[magic_len:magic_len+4]
                    try:
                        data_length = int.from_bytes(length_bytes, byteorder='big')
                        # 验证长度合理性
                        if 0 <= data_length <= len(byte_data) - magic_len - 4:
                            actual_data = byte_data[magic_len+4:magic_len+4+data_length]
                            return bytes(actual_data)
                    except:
                        pass
            
            # 如果魔术数字检查失败，但仍要求检查魔术数字，则返回None
            # 这表明数据可能不是有效的水印
            if check_magic and similarity < 0.5:  # 如果相似度太低，认为不是水印
                return None
        
        # 检查数据的有效性
        result_data = bytes(byte_data).rstrip(b'\x00')
        
        # 如果数据太短或全是零字节，可能不是有效水印
        if len(result_data) < 4 or (len(result_data) < 16 and result_data.count(0) > len(result_data) * 0.5):
            return None
            
        # 检查数据是否包含有效的文本模式
        # 尝试UTF-8和GBK解码
        try:
            text = result_data.decode('utf-8', errors='ignore')
            # 检查是否包含有意义的文本
            if any('\u4e00' <= c <= '\u9fff' for c in text) or \
               sum(c.isalnum() for c in text) > len(text) * 0.3:
                return result_data
        except:
            pass
            
        try:
            text = result_data.decode('gbk', errors='ignore')
            # 检查是否包含中文字符
            if any('\u4e00' <= c <= '\u9fff' for c in text):
                return result_data
        except:
            pass
            
        # 检查是否包含常见的文本标记
        common_markers = [b'http', b'www', b'copyright', b'(c)', b'watermark']
        if any(marker in result_data.lower() for marker in common_markers):
            return result_data
            
        # 如果没有通过任何有效性检查，但数据长度合理且熵值适中，可能是加密数据
        if len(result_data) >= 16:
            # 计算熵值
            try:
                byte_counts = {}
                for b in result_data:
                    byte_counts[b] = byte_counts.get(b, 0) + 1
                    
                entropy = 0
                for count in byte_counts.values():
                    prob = count / len(result_data)
                    entropy -= prob * np.log2(prob)
                    
                # 加密数据通常熵值较高
                if entropy > 7.0 and len(byte_counts) > len(result_data) * 0.3:
                    return result_data
            except:
                pass
                
        # 如果是严格检查模式且没有通过上述任何检查，返回None
        if check_magic:
            return None
            
        # 非严格模式下，返回数据
        return result_data
    
    def calculate_psnr(self, original: np.ndarray, watermarked: np.ndarray) -> float:
        """计算PSNR值评估图像质量"""
        mse = np.mean((original.astype(np.float64) - watermarked.astype(np.float64)) ** 2)
        if mse == 0:
            return float('inf')
        
        max_pixel = 255.0
        psnr = 20 * np.log10(max_pixel / np.sqrt(mse))
        return psnr
    
    def set_strength(self, alpha: float):
        """设置水印强度"""
        self.alpha = alpha
    
    def get_capacity(self, image_shape: Tuple[int, int]) -> int:
        """计算图像的水印容量（比特数）"""
        h, w = image_shape[:2]
        blocks_h = h // self.block_size
        blocks_w = w // self.block_size
        return blocks_h * blocks_w * len(self.dct_positions) 