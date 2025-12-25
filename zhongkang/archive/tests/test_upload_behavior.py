#!/usr/bin/env python3
"""
测试上传行为的脚本
验证新上传的文件是否正确存储文件名
"""

from app import app, db, ProjectFile
from projects import extract_display_filename
import tempfile
import os

def test_upload_logic():
    """测试上传逻辑"""
    
    with app.app_context():
        print("=== 测试上传文件名处理逻辑 ===")
        
        # 模拟上传文件名处理
        test_cases = [
            "测试文件.txt",
            "test_file.pdf", 
            "数据文件_2025.xlsx",
            "report-final.docx"
        ]
        
        for original_filename in test_cases:
            print(f"\n原始文件名: {original_filename}")
            
            # 模拟当前上传逻辑
            # 1. 处理文件名（当前代码的逻辑）
            try:
                filename_parts = original_filename.rsplit('.', 1)
                file_extension = filename_parts[1].lower() if len(filename_parts) > 1 else ''
                name_part = filename_parts[0]
                
                import re
                safe_name_part = re.sub(r'[^\w\u4e00-\u9fa5\-\.]', '_', name_part)
                processed_filename = f"{safe_name_part}.{file_extension}" if file_extension else safe_name_part
                
                print(f"处理后文件名: {processed_filename}")
                
                # 2. 生成物理存储文件名
                import uuid
                if file_extension:
                    unique_filename = f"{uuid.uuid4().hex}.{file_extension}"
                else:
                    unique_filename = f"{uuid.uuid4().hex}"
                
                print(f"物理存储文件名: {unique_filename}")
                
                # 3. 数据库应该存储的文件名
                print(f"数据库存储文件名: {processed_filename}")
                
                # 4. 前端显示的文件名
                display_name = extract_display_filename(processed_filename)
                print(f"前端显示文件名: {display_name}")
                
                # 验证
                if display_name == processed_filename:
                    print("✅ 文件名处理正确")
                else:
                    print("❌ 文件名处理有问题")
                    
            except Exception as e:
                print(f"❌ 处理失败: {str(e)}")

def analyze_existing_files():
    """分析现有文件的模式"""
    
    with app.app_context():
        print("\n=== 分析现有文件模式 ===")
        
        files = ProjectFile.query.all()
        
        uuid_pattern_files = []
        normal_files = []
        
        for file in files:
            if extract_display_filename(file.filename) != file.filename:
                # 包含UUID的文件
                uuid_pattern_files.append(file)
            else:
                # 正常文件
                normal_files.append(file)
        
        print(f"包含UUID模式的文件: {len(uuid_pattern_files)}")
        print(f"正常模式的文件: {len(normal_files)}")
        
        if uuid_pattern_files:
            print("\n包含UUID的文件示例:")
            for file in uuid_pattern_files[:3]:
                print(f"  ID: {file.id}, 存储名: {file.filename}")
                print(f"       显示名: {extract_display_filename(file.filename)}")
                print(f"       上传时间: {file.upload_date}")
        
        if normal_files:
            print("\n正常文件示例:")
            for file in normal_files[:3]:
                print(f"  ID: {file.id}, 文件名: {file.filename}")
                print(f"       上传时间: {file.upload_date}")

if __name__ == "__main__":
    test_upload_logic()
    analyze_existing_files()
