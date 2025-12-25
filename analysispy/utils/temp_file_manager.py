#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
临时文件管理模块
负责处理分析过程中的临时文件
"""

import os
import shutil
import tempfile
import logging
import uuid
from datetime import datetime, timedelta

# 配置日志记录器
logger = logging.getLogger(__name__)

# 临时文件目录
TEMP_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'cache', 'temp')
os.makedirs(TEMP_DIR, exist_ok=True)

class TempFileManager:
    """临时文件管理类，用于创建、跟踪和清理临时文件"""
    
    @staticmethod
    def create_temp_file(prefix='temp_', suffix=None, content=None, binary=False):
        """
        创建临时文件
        
        参数:
        prefix: 文件名前缀
        suffix: 文件扩展名
        content: 文件内容
        binary: 是否为二进制内容
        
        返回:
        str: 临时文件路径
        """
        try:
            # 生成唯一文件名
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            unique_id = uuid.uuid4().hex[:8]
            
            if suffix:
                if not suffix.startswith('.'):
                    suffix = '.' + suffix
                filename = f"{prefix}{timestamp}_{unique_id}{suffix}"
            else:
                filename = f"{prefix}{timestamp}_{unique_id}"
            
            file_path = os.path.join(TEMP_DIR, filename)
            
            # 创建文件
            mode = 'wb' if binary else 'w'
            with open(file_path, mode) as f:
                if content is not None:
                    f.write(content)
            
            logger.debug(f"创建临时文件: {file_path}")
            return file_path
            
        except Exception as e:
            logger.error(f"创建临时文件失败: {str(e)}")
            return None
    
    @staticmethod
    def create_temp_dir(prefix='temp_dir_'):
        """
        创建临时目录
        
        参数:
        prefix: 目录名前缀
        
        返回:
        str: 临时目录路径
        """
        try:
            # 生成唯一目录名
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            unique_id = uuid.uuid4().hex[:8]
            dirname = f"{prefix}{timestamp}_{unique_id}"
            
            dir_path = os.path.join(TEMP_DIR, dirname)
            os.makedirs(dir_path, exist_ok=True)
            
            logger.debug(f"创建临时目录: {dir_path}")
            return dir_path
            
        except Exception as e:
            logger.error(f"创建临时目录失败: {str(e)}")
            return None
    
    @staticmethod
    def delete_temp_file(file_path):
        """
        删除临时文件
        
        参数:
        file_path: 文件路径
        
        返回:
        bool: 是否成功删除
        """
        try:
            if not os.path.exists(file_path):
                logger.warning(f"临时文件不存在: {file_path}")
                return False
            
            if os.path.isdir(file_path):
                shutil.rmtree(file_path)
            else:
                os.remove(file_path)
                
            logger.debug(f"删除临时文件: {file_path}")
            return True
            
        except Exception as e:
            logger.error(f"删除临时文件失败: {file_path}, 错误: {str(e)}")
            return False
    
    @staticmethod
    def cleanup_old_files(hours=24):
        """
        清理指定时间之前的临时文件
        
        参数:
        hours: 清理多少小时之前的文件
        
        返回:
        int: 清理的文件数量
        """
        try:
            cutoff_time = datetime.now() - timedelta(hours=hours)
            count = 0
            
            for item in os.listdir(TEMP_DIR):
                item_path = os.path.join(TEMP_DIR, item)
                item_mtime = datetime.fromtimestamp(os.path.getmtime(item_path))
                
                if item_mtime < cutoff_time:
                    try:
                        if os.path.isdir(item_path):
                            shutil.rmtree(item_path)
                        else:
                            os.remove(item_path)
                        count += 1
                        logger.debug(f"清理旧临时文件: {item_path}")
                    except Exception as e:
                        logger.warning(f"清理文件失败: {item_path}, 错误: {str(e)}")
            
            logger.info(f"清理了{count}个旧临时文件")
            return count
            
        except Exception as e:
            logger.error(f"清理旧临时文件失败: {str(e)}")
            return 0 