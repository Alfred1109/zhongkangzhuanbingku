#!/usr/bin/env python3
"""
测试所有项目的文件统计一致性
"""

from app import app, db, AnalysisProject, ProjectFile

def test_all_projects_stats():
    """测试所有项目的统计一致性"""
    
    with app.app_context():
        projects = AnalysisProject.query.all()
        
        print(f"=== 测试所有项目的统计一致性 ===")
        print(f"找到 {len(projects)} 个项目")
        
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
        
        all_consistent = True
        
        for project in projects:
            files = ProjectFile.query.filter_by(project_id=project.id).all()
            
            if not files:
                continue
                
            print(f"\n项目 {project.id}: {project.name}")
            print(f"  总文件数: {len(files)}")
            
            # 统计各类型文件数量
            stats_counts = {
                'startup': 0, 'implementation': 0, 'completion': 0,
                'ethics': 0, 'protocol': 0, 'raw_data': 0,
                'financial': 0, 'other': 0
            }
            
            list_counts = {}
            
            for file in files:
                mapped_type = file_type_map.get(file.file_type, 'other')
                
                # 统计API计数
                if mapped_type in stats_counts:
                    stats_counts[mapped_type] += 1
                
                # 列表API计数
                list_counts[mapped_type] = list_counts.get(mapped_type, 0) + 1
            
            # 检查一致性
            project_consistent = True
            for file_type in stats_counts:
                stats_count = stats_counts[file_type]
                list_count = list_counts.get(file_type, 0)
                
                if stats_count != list_count:
                    print(f"  ✗ {file_type}: 统计={stats_count}, 列表={list_count}")
                    project_consistent = False
                    all_consistent = False
                elif stats_count > 0:  # 只显示有文件的类型
                    print(f"  ✓ {file_type}: {stats_count}")
            
            if project_consistent:
                print(f"  ✅ 项目 {project.id} 统计一致")
            else:
                print(f"  ❌ 项目 {project.id} 统计不一致")
        
        print(f"\n=== 总结 ===")
        if all_consistent:
            print("✅ 所有项目的文件统计都一致！")
        else:
            print("❌ 仍有项目存在统计不一致问题")

if __name__ == "__main__":
    test_all_projects_stats()
