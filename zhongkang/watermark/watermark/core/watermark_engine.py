"""
水印引擎核心模块 - 统一管理水印嵌入和提取流程
"""
import os
import logging
from typing import Union, Dict, Any, Optional
from pathlib import Path

class WatermarkEngine:
    """
    数字水印引擎 - 统一处理各种媒体文件的水印操作
    
    支持功能：
    - 图片水印 (JPG, PNG, BMP, TIFF)
    - 视频水印 (MP4, AVI, MOV)
    - PDF水印
    - 加密水印保护
    - 鲁棒性水印算法
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化水印引擎
        
        Args:
            config: 配置参数字典
        """
        self.config = config or self._default_config()
        self.logger = self._setup_logger()
        
        # 延迟导入处理器以避免循环导入
        self._processors = {}
        self._encryption = None
        
    def _default_config(self) -> Dict[str, Any]:
        """默认配置"""
        return {
            'encryption': {
                'algorithm': 'AES-256',
                'key_size': 32
            },
            'watermark': {
                'strength': 0.1,  # 水印强度
                'algorithm': 'DCT',  # DCT 或 DWT
                'block_size': 8  # DCT块大小
            },
            'quality': {
                'preserve_quality': True,
                'compression_level': 95
            }
        }
    
    def _setup_logger(self) -> logging.Logger:
        """设置日志"""
        logger = logging.getLogger('WatermarkEngine')
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    def embed_watermark(self, 
                       input_path: Union[str, Path],
                       output_path: Union[str, Path], 
                       watermark_data: Union[str, bytes],
                       password: Optional[str] = None) -> bool:
        """
        嵌入水印到文件中
        
        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径  
            watermark_data: 水印数据
            password: 加密密码
            
        Returns:
            bool: 操作是否成功
        """
        try:
            # 检查输入文件
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"输入文件不存在: {input_path}")
            
            # 获取文件类型
            file_type = self._get_file_type(input_path)
            
            # 获取对应的处理器
            processor = self._get_processor(file_type)
            
            # 加密水印数据
            if password:
                encrypted_data = self._encrypt_watermark(watermark_data, password)
            else:
                encrypted_data = watermark_data
            
            # 嵌入水印
            success = processor.embed(input_path, output_path, encrypted_data, self.config)
            
            if success:
                self.logger.info(f"水印嵌入成功: {output_path}")
            else:
                self.logger.error("水印嵌入失败")
                
            return success
            
        except Exception as e:
            self.logger.error(f"水印嵌入过程出错: {str(e)}")
            return False
    
    def extract_watermark(self,
                         input_path: Union[str, Path],
                         password: Optional[str] = None) -> Optional[Union[str, bytes]]:
        """
        从文件中提取水印
        
        Args:
            input_path: 输入文件路径
            password: 解密密码
            
        Returns:
            提取的水印数据，失败返回None
        """
        try:
            # 检查输入文件
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"输入文件不存在: {input_path}")
            
            # 获取文件类型
            file_type = self._get_file_type(input_path)
            self.logger.info(f"处理文件类型: {file_type}")
            
            # 获取对应的处理器
            processor = self._get_processor(file_type)
            
            # 获取当前配置
            watermark_config = self.config.get('watermark', {})
            algorithm = watermark_config.get('algorithm', 'DCT')
            strength = watermark_config.get('strength', 0.1)
            self.logger.info(f"使用算法: {algorithm}, 强度: {strength}")
            
            # 提取水印
            extracted_data = processor.extract(input_path, self.config)
            
            if extracted_data is None:
                self.logger.warning("未检测到水印")
                
                # 尝试切换算法再试一次
                if algorithm == 'DCT':
                    self.logger.info("尝试使用DWT算法重新提取...")
                    self.config['watermark']['algorithm'] = 'DWT'
                    extracted_data = processor.extract(input_path, self.config)
                    # 恢复原始算法设置
                    self.config['watermark']['algorithm'] = algorithm
                elif algorithm == 'DWT':
                    self.logger.info("尝试使用DCT算法重新提取...")
                    self.config['watermark']['algorithm'] = 'DCT'
                    extracted_data = processor.extract(input_path, self.config)
                    # 恢复原始算法设置
                    self.config['watermark']['algorithm'] = algorithm
                
                if extracted_data is None:
                    self.logger.warning("切换算法后仍未检测到水印")
                    return None
                else:
                    self.logger.info("切换算法后成功提取水印")
            
            # 记录提取到的原始数据
            if isinstance(extracted_data, bytes):
                self.logger.info(f"提取到原始数据: 长度={len(extracted_data)}字节, 十六进制={extracted_data.hex()[:100]}...")
            
            # 尝试解密水印数据（如果提供了密码）
            if password and extracted_data and len(extracted_data) >= 32:  # 盐值(16) + IV(16)
                try:
                    self.logger.info("尝试使用密码解密水印数据...")
                    decrypted_data = self._decrypt_watermark(extracted_data, password)
                    
                    # 检查解密结果是否有效
                    if decrypted_data:
                        self.logger.info("水印解密成功")
                        extracted_data = decrypted_data
                except Exception as e:
                    self.logger.warning(f"水印解密失败: {str(e)}")
                    # 如果解密失败，尝试去掉前32字节后再解密
                    try:
                        alt_data = extracted_data[32:]
                        if len(alt_data) >= 32:
                            self.logger.info("尝试对调整后的数据解密...")
                            decrypted_data = self._decrypt_watermark(alt_data, password)
                            if decrypted_data:
                                self.logger.info("调整后的数据解密成功")
                                extracted_data = decrypted_data
                    except:
                        pass
            
            # 检查提取的数据是否包含有效的水印标记
            if isinstance(extracted_data, bytes):
                # 检查是否包含水印魔术标记
                magic = b'WM_MAGIC'
                has_magic = False
                
                if extracted_data.startswith(magic):
                    has_magic = True
                    self.logger.info("检测到水印魔术标记")
                
                # 首先尝试标准UTF-8解码，只有失败时才尝试修复乱码
                try:
                    clean_data = extracted_data.rstrip(b'\x00')
                    utf8_text = clean_data.decode('utf-8', errors='strict')
                    # UTF-8解码成功，直接返回
                    if utf8_text.strip():
                        self.logger.info(f"成功使用UTF-8解码: {utf8_text}")
                        return utf8_text.strip()
                except UnicodeDecodeError:
                    # UTF-8解码失败，可能是其他编码或乱码，尝试修复
                    self.logger.info("UTF-8解码失败，尝试修复可能的编码问题...")
                fixed_text = self._fix_chinese_garbled_text(extracted_data)
                if fixed_text:
                    # 检查修复后的文本是否包含有意义的内容
                    if any('\u4e00' <= c <= '\u9fff' for c in fixed_text) or \
                       any(keyword in fixed_text.lower() for keyword in ['版权', '水印', 'copyright', 'watermark']):
                        self.logger.info(f"成功修复中文乱码: {fixed_text}")
                        return fixed_text
                    else:
                        # 如果没有找到有意义的内容，可能是随机噪声被错误解码
                        if not has_magic:
                            self.logger.warning("修复后的文本不包含有意义内容，可能不是水印")
                            return None
                        return fixed_text
                    
                # 如果没有乱码修复，尝试直接转换为文本
                try:
                    # 首先尝试去除任何魔术标记头部
                    if has_magic and len(extracted_data) > len(magic) + 4:
                        # 尝试读取数据长度
                        try:
                            length_bytes = extracted_data[len(magic):len(magic)+4]
                            data_length = int.from_bytes(length_bytes, byteorder='big')
                            if 0 <= data_length <= len(extracted_data) - len(magic) - 4:
                                clean_data = extracted_data[len(magic)+4:len(magic)+4+data_length]
                                self.logger.info(f"从带标记的数据中提取内容，长度: {len(clean_data)} 字节")
                                extracted_data = clean_data
                        except:
                            pass
                    
                    # 尝试UTF-8解码（优先使用）
                    clean_data = extracted_data.rstrip(b'\x00')
                    utf8_text = clean_data.decode('utf-8', errors='ignore')
                    
                    # 检查UTF-8解码结果是否有效
                    if utf8_text and utf8_text.strip():
                        # 去除控制字符和不可打印字符
                        clean_utf8_text = ''.join(c for c in utf8_text if c.isprintable()).strip()
                        
                        if clean_utf8_text:
                            # 检查是否主要是ASCII字符（英文内容）
                            ascii_chars = sum(1 for c in clean_utf8_text if ord(c) < 128)
                            ascii_ratio = ascii_chars / len(clean_utf8_text)
                            
                            # 如果主要是ASCII字符，优先返回UTF-8解码结果
                            if ascii_ratio > 0.8:
                                self.logger.info(f"成功解码为UTF-8文本（英文内容）: {clean_utf8_text}")
                                return clean_utf8_text
                            
                            # 检查是否包含有意义的UTF-8内容
                            printable_ratio = sum(1 for c in clean_utf8_text if c.isprintable()) / len(clean_utf8_text)
                            if printable_ratio > 0.9 or has_magic:
                                self.logger.info(f"成功解码为UTF-8文本: {clean_utf8_text}")
                                return clean_utf8_text
                        
                    # 只有在UTF-8解码结果不理想时，才尝试其他编码
                    # 尝试GBK解码（仅用于中文内容）
                    try:
                        gbk_text = clean_data.decode('gbk', errors='strict')
                        if gbk_text and any('\u4e00' <= c <= '\u9fff' for c in gbk_text):
                            # 检查中文字符比例
                            chinese_chars = sum(1 for c in gbk_text if '\u4e00' <= c <= '\u9fff')
                            chinese_ratio = chinese_chars / len(gbk_text)
                            if chinese_ratio > 0.3:  # 提高中文字符比例要求
                                self.logger.info(f"成功解码为GBK文本（中文内容）: {gbk_text}")
                                return gbk_text
                    except UnicodeDecodeError:
                        # GBK解码失败，说明不是GBK编码的中文
                        pass
                    
                    # 如果有部分有效的UTF-8内容，返回它
                    if utf8_text and utf8_text.strip():
                        clean_text = ''.join(c for c in utf8_text if c.isprintable()).strip()
                        if clean_text:
                            self.logger.info(f"返回部分有效的UTF-8文本: {clean_text}")
                            return clean_text
                except Exception as e:
                    self.logger.debug(f"文本转换失败: {str(e)}")
            
            # 如果提取的数据没有通过任何有效性检查，则认为没有水印
            if not has_magic and isinstance(extracted_data, bytes) and len(extracted_data) < 32:
                self.logger.warning("提取的数据不符合水印特征，可能是噪声")
                return None
                
            return extracted_data
            
        except Exception as e:
            self.logger.error(f"水印提取过程出错: {str(e)}")
            return None
    
    def _try_fix_watermark_data(self, data: bytes) -> bytes:
        """
        尝试修复损坏的水印数据
        
        Args:
            data: 原始水印数据
            
        Returns:
            修复后的数据
        """
        # 检查数据长度是否合理
        if len(data) < 48:
            # 数据太短，无法修复
            return data
            
        # 盐值和IV应该是随机数据，检查它们的有效性
        salt = data[:16]
        iv = data[16:32]
        
        # 检查盐值和IV是否包含过多的零字节
        salt_zeros = salt.count(0)
        iv_zeros = iv.count(0)
        
        if salt_zeros > 8 or iv_zeros > 8:
            self.logger.warning("检测到盐值或IV可能损坏")
            
            # 尝试修复：生成新的盐值和IV
            from ..crypto.encryption import WatermarkEncryption
            if self._encryption is None:
                self._encryption = WatermarkEncryption()
                
            new_salt = self._encryption.generate_salt()
            new_iv = os.urandom(16)
            
            # 替换可能损坏的部分
            if salt_zeros > 8:
                data = new_salt + data[16:]
                
            if iv_zeros > 8:
                data = data[:16] + new_iv + data[32:]
                
        # 检查加密数据部分
        if len(data) > 48:
            # 检查尾部是否有大量零字节
            trailing_zeros = 0
            for i in range(len(data)-1, 32, -1):
                if data[i] == 0:
                    trailing_zeros += 1
                else:
                    break
                    
            if trailing_zeros > 16:
                # 可能是填充错误，移除尾部的零字节
                self.logger.warning(f"检测到尾部有 {trailing_zeros} 个零字节，可能是填充错误")
                data = data[:len(data)-trailing_zeros]
                
        return data
    
    def _get_file_type(self, file_path: Union[str, Path]) -> str:
        """根据文件扩展名确定文件类型"""
        ext = Path(file_path).suffix.lower()
        
        image_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'}
        video_exts = {'.mp4', '.avi', '.mov', '.mkv', '.flv'}
        pdf_exts = {'.pdf'}
        
        if ext in image_exts:
            return 'image'
        elif ext in video_exts:
            return 'video' 
        elif ext in pdf_exts:
            return 'pdf'
        else:
            raise ValueError(f"不支持的文件格式: {ext}")
    
    def _get_processor(self, file_type: str):
        """获取对应的文件处理器"""
        if file_type not in self._processors:
            if file_type == 'image':
                from ..processors.image_processor import ImageProcessor
                self._processors['image'] = ImageProcessor()
            elif file_type == 'video':
                from ..processors.video_processor import VideoProcessor
                self._processors['video'] = VideoProcessor()
            elif file_type == 'pdf':
                from ..processors.pdf_processor import PDFProcessor
                self._processors['pdf'] = PDFProcessor()
            else:
                raise ValueError(f"不支持的文件类型: {file_type}")
        
        return self._processors[file_type]
    
    def _encrypt_watermark(self, data: Union[str, bytes], password: str) -> bytes:
        """加密水印数据"""
        if self._encryption is None:
            from ..crypto.encryption import WatermarkEncryption
            self._encryption = WatermarkEncryption()
        
        return self._encryption.encrypt(data, password)
    
    def _decrypt_watermark(self, encrypted_data: bytes, password: str) -> Union[str, bytes]:
        """解密水印数据"""
        if self._encryption is None:
            from ..crypto.encryption import WatermarkEncryption
            self._encryption = WatermarkEncryption()
        
        return self._encryption.decrypt(encrypted_data, password)
    
    def get_supported_formats(self) -> Dict[str, list]:
        """获取支持的文件格式"""
        return {
            'image': ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif'],
            'video': ['.mp4', '.avi', '.mov', '.mkv', '.flv'],
            'pdf': ['.pdf']
        }
    
    def _fix_chinese_garbled_text(self, data: bytes) -> Optional[str]:
        """
        尝试修复中文乱码
        常见情况：UTF-8编码的中文被当作GBK/GB2312解码，或反之
        """
        # 首先尝试UTF-8解码，如果成功且主要是ASCII字符，直接返回
        try:
            clean_data = data.rstrip(b'\x00')
            utf8_text = clean_data.decode('utf-8', errors='ignore')
            if utf8_text.strip():
                # 检查是否主要是ASCII字符（英文内容）
                ascii_chars = sum(1 for c in utf8_text if ord(c) < 128)
                if len(utf8_text) > 0 and ascii_chars / len(utf8_text) > 0.8:
                    self.logger.info(f"检测到英文内容，使用UTF-8解码: {utf8_text}")
                    return utf8_text.strip()
        except Exception:
            pass
        
        # 只有在检测到可能的中文内容时，才尝试其他编码
        encodings = ['gbk', 'gb18030', 'big5', 'utf-16', 'latin1']
        
        for encoding in encodings:
            try:
                # 移除尾部空字节
                clean_data = data.rstrip(b'\x00')
                text = clean_data.decode(encoding, errors='ignore')
                
                # 只有真正包含中文字符时才认为解码成功
                if any('\u4e00' <= c <= '\u9fff' for c in text):
                    chinese_chars = sum(1 for c in text if '\u4e00' <= c <= '\u9fff')
                    # 要求中文字符占相当比例
                    if chinese_chars / len(text) > 0.2:
                        self.logger.info(f"使用{encoding}编码成功解码中文内容: {text}")
                    return text
            except Exception as e:
                self.logger.debug(f"使用{encoding}解码失败: {str(e)}")
        
        # 尝试修复编码混乱问题
        try:
            # 情况1：UTF-8被当作GBK解码导致的乱码
            garbled = data.decode('gbk', errors='ignore')
            garbled_bytes = garbled.encode('latin1', errors='ignore')
            fixed = garbled_bytes.decode('utf-8', errors='ignore')
            
            # 检查是否包含中文字符
            if any('\u4e00' <= c <= '\u9fff' for c in fixed):
                self.logger.info(f"UTF-8被误解码为GBK导致乱码，已修复: {fixed}")
                return fixed
        except Exception:
            pass
            
        # 情况2：GBK被当作UTF-8解码导致的乱码
        try:
            garbled = data.decode('utf-8', errors='ignore')
            garbled_bytes = garbled.encode('latin1', errors='ignore')
            fixed = garbled_bytes.decode('gbk', errors='ignore')
            
            # 检查是否包含中文字符
            if any('\u4e00' <= c <= '\u9fff' for c in fixed):
                self.logger.info(f"GBK被误解码为UTF-8导致乱码，已修复: {fixed}")
                return fixed
        except Exception:
            pass
            
        # 情况3：尝试解码十六进制表示的字符串
        try:
            if all(c in b'0123456789abcdefABCDEF' for c in data):
                hex_str = data.decode('ascii').strip()
                if len(hex_str) % 2 == 0:
                    bin_data = bytes.fromhex(hex_str)
                    for encoding in encodings:
                        try:
                            text = bin_data.decode(encoding)
                            if any('\u4e00' <= c <= '\u9fff' for c in text):
                                self.logger.info(f"成功解码十六进制表示的{encoding}文本: {text}")
                                return text
                        except:
                            pass
        except Exception:
            pass
            
        # 情况4：尝试修复常见的Unicode转义序列
        try:
            text_str = str(data.decode('utf-8', 'ignore'))
            if '\\u' in text_str:
                try:
                    # 尝试解析Unicode转义序列
                    fixed = text_str.encode('utf-8').decode('unicode_escape')
                    if any('\u4e00' <= c <= '\u9fff' for c in fixed):
                        self.logger.info(f"成功解码Unicode转义序列: {fixed}")
                        return fixed
                except:
                    pass
        except:
            pass
        
        # 如果仍无法解码，返回原始字符串的显示形式
        try:
            text = str(data.decode('utf-8', errors='ignore'))
            self.logger.warning(f"无法修复乱码，返回原始形式: {text}")
            return text
        except:
            # 实在无法解码，返回十六进制表示
            self.logger.warning(f"无法解码为文本，返回十六进制表示")
            return f"[二进制数据: {data.hex()}]" 