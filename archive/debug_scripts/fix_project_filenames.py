#!/usr/bin/env python3
"""
修复项目文件名的脚本
将数据库中包含UUID前缀的文件名恢复为原始文件名
"""

from app import app, db, ProjectFile
import re

def fix_project_filenames():
    """修复项目文件名"""
    
    with app.app_context():
        # 获取所有项目文件
        files = ProjectFile.query.all()
        
        print(f"找到 {len(files)} 个项目文件")
        
        fixed_count = 0
        
        for file in files:
            original_filename = file.filename
            
            # 检查文件名是否包含UUID前缀
            # UUID模式：32位十六进制字符 + 下划线 + 原始文件名
            uuid_pattern = r'^[a-f0-9]{32}_(.+)$'
            match = re.match(uuid_pattern, original_filename)
            
            if match:
                # 提取原始文件名
                clean_filename = match.group(1)
                
                print(f"修复文件 ID {file.id}:")
                print(f"  原文件名: {original_filename}")
                print(f"  新文件名: {clean_filename}")
                
                # 更新数据库
                file.filename = clean_filename
                fixed_count += 1
            else:
                print(f"文件 ID {file.id} 文件名正常: {original_filename}")
        
        if fixed_count > 0:
            # 提交更改
            try:
                db.session.commit()
                print(f"\n✓ 成功修复 {fixed_count} 个文件名")
            except Exception as e:
                db.session.rollback()
                print(f"\n✗ 修复失败: {str(e)}")
        else:
            print("\n没有需要修复的文件名")

def preview_changes():
    """预览将要进行的更改，不实际修改数据库"""
    
    with app.app_context():
        files = ProjectFile.query.all()
        
        print(f"预览模式：找到 {len(files)} 个项目文件")
        
        changes = []
        
        for file in files:
            original_filename = file.filename
            
            # 检查文件名是否包含UUID前缀
            uuid_pattern = r'^[a-f0-9]{32}_(.+)$'
            match = re.match(uuid_pattern, original_filename)
            
            if match:
                clean_filename = match.group(1)
                changes.append({
                    'id': file.id,
                    'project_id': file.project_id,
                    'old_name': original_filename,
                    'new_name': clean_filename
                })
        
        if changes:
            print(f"\n将要修复 {len(changes)} 个文件名:")
            for change in changes:
                print(f"  项目 {change['project_id']}, 文件 ID {change['id']}:")
                print(f"    {change['old_name']} -> {change['new_name']}")
        else:
            print("\n没有需要修复的文件名")
        
        return changes

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--preview':
        print("=== 预览模式 ===")
        preview_changes()
    elif len(sys.argv) > 1 and sys.argv[1] == '--fix':
        print("=== 修复模式 ===")
        fix_project_filenames()
    else:
        print("用法:")
        print("  python fix_project_filenames.py --preview  # 预览更改")
        print("  python fix_project_filenames.py --fix     # 执行修复")
