#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys
from models import db, DataSourceFile
import platform
import shutil

def normalize_path(path):
    """将任何格式的路径标准化为使用正斜杠的格式"""
    if path is None:
        return None
    # 统一转换为正斜杠格式，便于跨平台存储
    return path.replace('\\', '/')

def check_file_exists(file_path):
    """检查文件是否存在，返回实际路径或None"""
    # 检查绝对路径
    if os.path.exists(file_path):
        return file_path
    
    # 检查相对于/root的路径
    root_path = os.path.join('/root', file_path)
    if os.path.exists(root_path):
        return root_path
    
    # 检查tiantan前缀路径
    if not file_path.startswith('tiantan/'):
        tiantan_path = os.path.join('/root/tiantan', file_path)
        if os.path.exists(tiantan_path):
            return tiantan_path
    
    # 检查不同的uploads目录
    if 'uploads' in file_path:
        # 尝试不同的uploads路径组合
        paths_to_try = [
            os.path.join('/root', file_path),
            os.path.join('/root', file_path.replace('tiantan/uploads', 'uploads')),
            os.path.join('/root', file_path.replace('uploads', 'tiantan/uploads')),
            os.path.join('/root/tiantan', file_path.replace('tiantan/uploads', 'uploads')),
            os.path.join('/root/tiantan', file_path)
        ]
        
        for path in paths_to_try:
            if os.path.exists(path):
                return path
    
    return None

def fix_datasource_paths(force_update=False):
    """修复数据库中存储的数据源文件路径"""
    try:
        # 获取所有数据源文件记录
        source_files = DataSourceFile.query.all()
        fixed_count = 0
        missing_count = 0
        
        print(f"开始修复数据源路径，共 {len(source_files)} 个文件")
        
        for file in source_files:
            if file.file_path:
                original_path = file.file_path
                # 规范化路径
                normalized_path = normalize_path(original_path)
                
                # 检查文件是否存在
                actual_path = check_file_exists(normalized_path)
                
                if actual_path:
                    # 提取相对于/root的路径
                    if actual_path.startswith('/root/'):
                        relative_path = actual_path[6:]  # 去掉'/root/'前缀
                    else:
                        relative_path = actual_path
                    
                    # 确保路径格式一致
                    relative_path = normalize_path(relative_path)
                    
                    # 如果路径不同或强制更新，则更新
                    if force_update or relative_path != normalized_path:
                        print(f"修复文件路径: {original_path} -> {relative_path}")
                        file.file_path = relative_path
                        fixed_count += 1
                    
                    print(f"文件 {file.id} 存在: {file.filename}, 路径: {relative_path}")
                else:
                    missing_count += 1
                    print(f"文件 {file.id} 不存在: {file.filename}, 路径: {normalized_path}")
                    
                    # 尝试查找文件的其他可能位置
                    if 'uploads/datasrc' in normalized_path:
                        # 提取datasrc后的路径部分
                        datasrc_parts = normalized_path.split('datasrc/')
                        if len(datasrc_parts) > 1:
                            # 尝试在/root/uploads/datasrc目录下查找
                            new_path = f"uploads/datasrc/{datasrc_parts[1]}"
                            print(f"尝试更新路径: {normalized_path} -> {new_path}")
                            file.file_path = new_path
                            fixed_count += 1
        
        # 提交更改
        db.session.commit()
        
        print(f'成功修复 {fixed_count} 个数据源文件路径')
        print(f'找不到 {missing_count} 个文件')
        return fixed_count
    
    except Exception as e:
        print(f"修复数据源路径时出错: {str(e)}")
        db.session.rollback()
        return 0

if __name__ == "__main__":
    # 导入app以获取应用上下文
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from app import app
    
    # 检查是否有强制更新参数
    force_update = len(sys.argv) > 1 and sys.argv[1] == '--force'
    
    with app.app_context():
        fixed_count = fix_datasource_paths(force_update)
        print(f"总共修复了 {fixed_count} 个文件路径") 