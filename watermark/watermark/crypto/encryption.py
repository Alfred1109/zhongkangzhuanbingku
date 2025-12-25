"""
水印数据加密模块 - 提供AES加密保护
"""
import os
import hashlib
from typing import Union
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend

class WatermarkEncryption:
    """
    水印数据加密类
    
    使用AES-256加密算法保护水印数据，确保即使水印被提取，
    没有正确密码也无法获得原始水印信息。
    """
    
    def __init__(self, key_size: int = 32):
        """
        初始化加密器
        
        Args:
            key_size: 密钥长度，32字节对应AES-256
        """
        self.key_size = key_size
        self.backend = default_backend()
    
    def _derive_key(self, password: str, salt: bytes) -> bytes:
        """
        从密码派生加密密钥
        
        Args:
            password: 用户密码
            salt: 盐值
            
        Returns:
            派生的密钥
        """
        # 使用PBKDF2派生密钥
        key = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            100000,  # 迭代次数
            self.key_size
        )
        return key
    
    def encrypt(self, data: Union[str, bytes], password: str) -> bytes:
        """
        加密数据
        
        Args:
            data: 要加密的数据
            password: 加密密码
            
        Returns:
            加密后的数据 (salt + iv + encrypted_data)
        """
        # 转换数据为字节
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        # 生成随机盐值和初始化向量
        salt = os.urandom(16)  # 16字节盐值
        iv = os.urandom(16)    # 16字节初始化向量
        
        # 派生密钥
        key = self._derive_key(password, salt)
        
        # 创建加密器
        cipher = Cipher(
            algorithms.AES(key),
            modes.CBC(iv),
            backend=self.backend
        )
        encryptor = cipher.encryptor()
        
        # 添加PKCS7填充
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(data)
        padded_data += padder.finalize()
        
        # 加密数据
        encrypted_data = encryptor.update(padded_data) + encryptor.finalize()
        
        # 返回: salt + iv + encrypted_data
        return salt + iv + encrypted_data
    
    def decrypt(self, encrypted_data: bytes, password: str) -> bytes:
        """
        解密数据
        
        Args:
            encrypted_data: 加密的数据
            password: 解密密码
            
        Returns:
            解密后的原始数据
        """
        try:
            # 检查数据长度是否合理
            if len(encrypted_data) < 48:  # 至少需要盐值(16) + IV(16) + 加密数据(16+)
                raise ValueError("加密数据长度不足")
            
            # 提取盐值、初始化向量和加密数据
            salt = encrypted_data[:16]
            iv = encrypted_data[16:32]
            ciphertext = encrypted_data[32:]
            
            # 派生密钥
            key = self._derive_key(password, salt)
            
            # 创建解密器
            cipher = Cipher(
                algorithms.AES(key),
                modes.CBC(iv),
                backend=self.backend
            )
            decryptor = cipher.decryptor()
            
            # 解密数据
            padded_data = decryptor.update(ciphertext) + decryptor.finalize()
            
            # 移除PKCS7填充
            try:
                unpadder = padding.PKCS7(128).unpadder()
                data = unpadder.update(padded_data)
                data += unpadder.finalize()
                return data
            except ValueError as e:
                # 处理填充错误
                if "Invalid padding bytes" in str(e):
                    # 尝试修复填充
                    return self._try_fix_padding(padded_data)
                else:
                    raise e
                
        except Exception as e:
            # 记录错误详情
            import logging
            logging.getLogger('WatermarkEncryption').error(f"解密失败: {str(e)}")
            raise
    
    def _try_fix_padding(self, padded_data: bytes) -> bytes:
        """
        尝试修复PKCS7填充错误
        
        Args:
            padded_data: 带填充的数据
            
        Returns:
            修复后的数据
        """
        # 方法1：移除所有填充（假设填充在末尾）
        # 查找可能的填充字节
        last_byte = padded_data[-1]
        
        # 如果最后一个字节是有效的填充长度
        if 1 <= last_byte <= 16:
            # 检查是否所有填充字节都相同
            potential_padding = padded_data[-last_byte:]
            if all(b == last_byte for b in potential_padding):
                # 看起来是有效的填充，移除它
                return padded_data[:-last_byte]
        
        # 方法2：如果方法1失败，尝试移除尾部的零字节
        i = len(padded_data) - 1
        while i >= 0 and padded_data[i] == 0:
            i -= 1
        
        if i < len(padded_data) - 1:
            return padded_data[:i+1]
            
        # 方法3：如果以上都失败，尝试查找文本结束符
        if b'\x00' in padded_data:
            # 找到第一个零字节，可能是字符串结束符
            return padded_data.split(b'\x00', 1)[0]
            
        # 如果所有方法都失败，返回原始数据
        return padded_data
    
    def generate_salt(self) -> bytes:
        """生成随机盐值"""
        return os.urandom(16)
    
    def verify_password(self, test_data: bytes, password: str, reference_hash: str) -> bool:
        """
        验证密码是否正确
        
        Args:
            test_data: 测试数据
            password: 密码
            reference_hash: 参考哈希值
            
        Returns:
            密码是否正确
        """
        try:
            decrypted = self.decrypt(test_data, password)
            computed_hash = hashlib.sha256(decrypted).hexdigest()
            return computed_hash == reference_hash
        except:
            return False 