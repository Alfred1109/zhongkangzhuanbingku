#!/usr/bin/env python3
"""
分析当前上传接口的命名逻辑
"""

import re
import uuid
import os
from werkzeug.utils import secure_filename

def simulate_current_upload_logic(original_file_name):
    """
    模拟当前上传接口的完整命名逻辑
    """
    print(f"\n=== 处理文件: {original_file_name} ===")
    
    # 步骤1: 文件名处理（projects.py 第266-283行的逻辑）
    try:
        # 尝试从文件名中提取出文件名和扩展名
        filename_parts = original_file_name.rsplit('.', 1)
        file_extension = filename_parts[1].lower() if len(filename_parts) > 1 else ''
        name_part = filename_parts[0]
        
        # 仅对文件名部分进行处理，保留中文字符
        # 移除不安全字符但保留中文
        safe_name_part = re.sub(r'[^\w\u4e00-\u9fa5\-\.]', '_', name_part)
        
        # 重新组合文件名
        processed_filename = f"{safe_name_part}.{file_extension}" if file_extension else safe_name_part
        print(f"步骤1 - 文件名处理: {original_file_name} -> {processed_filename}")
        
    except Exception as e:
        # 如果处理失败，使用默认方法
        print(f"文件名处理失败: {str(e)}")
        processed_filename = secure_filename(original_file_name)
        print(f"步骤1 - 备用处理: {original_file_name} -> {processed_filename}")
    
    # 步骤2: 版本号处理（如果有同名文件）
    # 这里我们假设没有同名文件，所以跳过版本号处理
    original_filename = processed_filename
    print(f"步骤2 - 版本号处理: {original_filename} (假设无同名文件)")
    
    # 步骤3: 生成物理存储文件名（projects.py 第354-359行的逻辑）
    filename_parts = original_filename.rsplit('.', 1)
    if len(filename_parts) > 1:
        ext = filename_parts[1]
        unique_filename = f"{uuid.uuid4().hex}.{ext}"
    else:
        unique_filename = f"{uuid.uuid4().hex}"
    
    print(f"步骤3 - 物理存储文件名: {unique_filename}")
    
    # 步骤4: 数据库存储（projects.py 第374-382行的逻辑）
    database_filename = original_filename  # 存储到数据库的filename字段
    file_path = f"projectfiles/2/other/{unique_filename}"  # 存储到数据库的file_path字段
    
    print(f"步骤4 - 数据库存储:")
    print(f"  filename字段: {database_filename}")
    print(f"  file_path字段: {file_path}")
    
    # 步骤5: 前端显示（通过extract_display_filename函数）
    from projects import extract_display_filename
    display_name = extract_display_filename(database_filename)
    print(f"步骤5 - 前端显示: {display_name}")
    
    # 总结
    print(f"\n总结:")
    print(f"  原始文件名: {original_file_name}")
    print(f"  物理存储名: {unique_filename}")
    print(f"  数据库存储: {database_filename}")
    print(f"  前端显示名: {display_name}")
    
    # 检查是否会出现UUID命名问题
    has_uuid_in_db = len(database_filename) > 32 and database_filename[:32].replace('_', '').replace('-', '').isalnum()
    print(f"  数据库文件名包含UUID: {'是' if has_uuid_in_db else '否'}")
    
    return {
        'original': original_file_name,
        'physical': unique_filename,
        'database': database_filename,
        'display': display_name,
        'has_uuid_in_db': has_uuid_in_db
    }

def test_various_filenames():
    """测试各种文件名"""
    
    test_cases = [
        "测试文件.txt",
        "test_file.pdf",
        "数据文件_2025.xlsx", 
        "report-final.docx",
        "file with spaces.png",
        "特殊字符@#$%.zip",
        "no_extension",
        "中文文件名.csv",
        "mixed_中英文_file.json"
    ]
    
    results = []
    
    for filename in test_cases:
        result = simulate_current_upload_logic(filename)
        results.append(result)
    
    # 统计结果
    print(f"\n=== 统计结果 ===")
    uuid_in_db_count = sum(1 for r in results if r['has_uuid_in_db'])
    print(f"总测试文件数: {len(results)}")
    print(f"数据库文件名包含UUID的数量: {uuid_in_db_count}")
    print(f"数据库文件名正常的数量: {len(results) - uuid_in_db_count}")
    
    if uuid_in_db_count > 0:
        print(f"\n❌ 警告: 发现 {uuid_in_db_count} 个文件的数据库文件名包含UUID")
    else:
        print(f"\n✅ 所有文件的数据库文件名都正常，不包含UUID")

if __name__ == "__main__":
    # 首先导入必要的模块
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    
    test_various_filenames()
