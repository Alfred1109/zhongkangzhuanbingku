#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys
from models import db

if __name__ == "__main__":
    # 导入app以获取应用上下文
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from app import app
    
    with app.app_context():
        # 使用原始SQL查询获取文件路径
        result = db.session.execute('SELECT id, filename, file_path, datasource_id FROM data_source_file').fetchall()
        
        print(f"数据库中共有 {len(result)} 个文件记录")
        
        for r in result:
            file_id = r[0]
            filename = r[1]
            file_path = r[2]
            datasource_id = r[3]
            
            print(f"ID: {file_id}, 数据源ID: {datasource_id}, 文件名: {filename}, 路径: {file_path}")
            
            # 检查文件是否存在
            if os.path.exists(file_path):
                print("  状态: 原始路径存在")
                continue
                
            # 检查其他可能的路径
            alt_paths = [
                os.path.join('/root', file_path),
                os.path.join('/root/tiantan', file_path),
                os.path.join('/root', file_path.replace('tiantan/uploads', 'uploads')),
                os.path.join('/root/uploads', file_path.replace('tiantan/uploads/', '').replace('uploads/', '')),
            ]
            
            found = False
            for path in alt_paths:
                if os.path.exists(path):
                    print(f"  状态: 找到于 {path}")
                    found = True
                    break
            
            if not found:
                print("  状态: 未找到文件") 