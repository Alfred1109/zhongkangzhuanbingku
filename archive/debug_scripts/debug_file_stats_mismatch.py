#!/usr/bin/env python3
"""
调试文件统计数量不匹配的问题
"""

from app import app, db, ProjectFile

def debug_file_stats_mismatch():
    """调试文件统计不匹配问题"""
    
    with app.app_context():
        project_id = 2  # 使用项目2作为测试
        
        print(f"=== 调试项目 {project_id} 的文件统计问题 ===")
        
        # 获取所有文件
        all_files = ProjectFile.query.filter_by(project_id=project_id).all()
        print(f"数据库中总文件数: {len(all_files)}")
        
        # 统计原始文件类型
        original_type_counts = {}
        for file in all_files:
            file_type = file.file_type
            original_type_counts[file_type] = original_type_counts.get(file_type, 0) + 1
        
        print(f"\n原始文件类型统计:")
        for file_type, count in original_type_counts.items():
            print(f"  {file_type}: {count}")
        
        # 模拟统计API的逻辑（没有映射）
        stats_api_counts = {
            'startup': 0,
            'implementation': 0,
            'completion': 0,
            'ethics': 0,
            'protocol': 0,
            'raw_data': 0,
            'financial': 0,
            'other': 0
        }
        
        for file in all_files:
            if file.file_type == 'startup':
                stats_api_counts['startup'] += 1
            elif file.file_type == 'implementation':
                stats_api_counts['implementation'] += 1
            elif file.file_type == 'completion':
                stats_api_counts['completion'] += 1
            elif file.file_type == 'ethics':
                stats_api_counts['ethics'] += 1
            elif file.file_type == 'protocol':
                stats_api_counts['protocol'] += 1
            elif file.file_type == 'raw_data':
                stats_api_counts['raw_data'] += 1
            elif file.file_type == 'financial':
                stats_api_counts['financial'] += 1
            else:
                stats_api_counts['other'] += 1
        
        print(f"\n统计API的计数结果:")
        for file_type, count in stats_api_counts.items():
            print(f"  {file_type}: {count}")
        
        # 模拟文件列表API的映射逻辑
        file_type_map = {
            'startup': 'startup',
            'implementation': 'implementation',
            'completion': 'completion',
            'ethics': 'ethics',
            'protocol': 'protocol',
            'raw_data': 'raw_data',
            'financial': 'financial',
            'data': 'raw_data',  # 旧类型映射到新类型
            'report': 'other',   # 旧类型映射到新类型
            'attachment': 'other',  # 旧类型映射到新类型
            'other': 'other'
        }
        
        mapped_counts = {}
        for file in all_files:
            mapped_type = file_type_map.get(file.file_type, 'other')
            mapped_counts[mapped_type] = mapped_counts.get(mapped_type, 0) + 1
        
        print(f"\n文件列表API的映射计数结果:")
        for file_type, count in mapped_counts.items():
            print(f"  {file_type}: {count}")
        
        # 分析问题
        print(f"\n=== 问题分析 ===")
        
        # 检查是否有旧类型的文件
        old_types = ['data', 'report', 'attachment']
        has_old_types = any(file_type in original_type_counts for file_type in old_types)
        
        if has_old_types:
            print("✗ 发现问题：数据库中存在旧的文件类型")
            print("  统计API直接按原始类型统计，不进行映射")
            print("  文件列表API会将旧类型映射到新类型")
            print("  这导致统计数量和实际显示数量不匹配")
            
            print(f"\n具体问题:")
            for old_type in old_types:
                if old_type in original_type_counts:
                    count = original_type_counts[old_type]
                    mapped_to = file_type_map[old_type]
                    print(f"  - {count}个'{old_type}'类型文件被映射为'{mapped_to}'")
                    print(f"    统计API计入'{old_type}': 0")
                    print(f"    统计API计入'other': {count if old_type in ['report', 'attachment'] else 0}")
                    print(f"    统计API计入'raw_data': {count if old_type == 'data' else 0}")
                    print(f"    但文件列表显示为'{mapped_to}'类型")
        else:
            print("✓ 没有发现旧类型文件，问题可能在其他地方")
        
        # 建议解决方案
        print(f"\n=== 解决方案 ===")
        print("需要修改统计API，使其使用与文件列表API相同的映射逻辑")

if __name__ == "__main__":
    debug_file_stats_mismatch()
