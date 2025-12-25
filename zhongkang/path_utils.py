import os
import sys
import platform

def normalize_path(path):
    """
    规范化路径，处理不同操作系统的路径分隔符
    """
    if path is None:
        return ""  # 返回空字符串而不是None
    return os.path.normpath(path)

def store_path_in_db(path):
    """
    将路径转换为适合存储在数据库中的格式
    """
    if path is None:
        return None
    # 统一使用正斜杠存储在数据库中
    return path.replace('\\', '/')

def check_file_exists(path):
    """
    检查文件是否存在
    """
    if path is None:
        return False
    return os.path.exists(path)

def join_paths(*paths):
    """
    连接多个路径部分
    """
    return os.path.join(*paths)

def get_platform_type():
    """
    获取当前平台类型
    """
    system = platform.system().lower()
    if system == 'windows':
        return 'windows'
    elif system == 'linux':
        return 'linux'
    elif system == 'darwin':
        return 'macos'
    else:
        return 'unknown'

def convert_path_for_platform(path, target_platform=None):
    """
    将路径转换为指定平台格式
    如果未指定目标平台，则转换为当前平台格式
    """
    if path is None:
        return None
        
    if target_platform is None:
        target_platform = get_platform_type()
    
    # 首先标准化为正斜杠
    normalized_path = path.replace('\\', '/')
    
    # 根据目标平台转换
    if target_platform == 'windows':
        return normalized_path.replace('/', '\\')
    else:
        return normalized_path 