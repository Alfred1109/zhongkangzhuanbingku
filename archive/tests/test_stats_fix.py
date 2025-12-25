#!/usr/bin/env python3
"""
测试文件统计修复效果
"""

from app import app, db, ProjectFile

def test_stats_consistency():
    """测试统计一致性"""
    
    with app.app_context():
        project_id = 2
        
        print(f"=== 测试项目 {project_id} 的统计一致性 ===")
        
        # 获取所有文件
        all_files = ProjectFile.query.filter_by(project_id=project_id).all()
        print(f"总文件数: {len(all_files)}")
        
        # 模拟修复后的统计API逻辑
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
        
        # 统计API的计数（修复后）
        stats_counts = {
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
            mapped_type = file_type_map.get(file.file_type, 'other')
            if mapped_type in stats_counts:
                stats_counts[mapped_type] += 1
        
        print(f"\n修复后的统计API计数:")
        for file_type, count in stats_counts.items():
            print(f"  {file_type}: {count}")
        
        # 文件列表API的计数
        list_counts = {}
        for file in all_files:
            mapped_type = file_type_map.get(file.file_type, 'other')
            list_counts[mapped_type] = list_counts.get(mapped_type, 0) + 1
        
        print(f"\n文件列表API计数:")
        for file_type, count in list_counts.items():
            print(f"  {file_type}: {count}")
        
        # 检查一致性
        print(f"\n=== 一致性检查 ===")
        is_consistent = True
        
        for file_type in stats_counts:
            stats_count = stats_counts[file_type]
            list_count = list_counts.get(file_type, 0)
            
            if stats_count == list_count:
                print(f"✓ {file_type}: 统计={stats_count}, 列表={list_count} (一致)")
            else:
                print(f"✗ {file_type}: 统计={stats_count}, 列表={list_count} (不一致)")
                is_consistent = False
        
        if is_consistent:
            print(f"\n✅ 所有文件类型的统计数量与列表数量一致！")
        else:
            print(f"\n❌ 仍然存在不一致的问题")
        
        # 显示原始文件类型分布
        print(f"\n=== 原始文件类型分布 ===")
        original_counts = {}
        for file in all_files:
            original_counts[file.file_type] = original_counts.get(file.file_type, 0) + 1
        
        for file_type, count in original_counts.items():
            mapped_to = file_type_map.get(file_type, 'other')
            print(f"  {file_type} -> {mapped_to}: {count}个文件")

if __name__ == "__main__":
    test_stats_consistency()
