#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
调试协作功能 - 直接模拟李医生访问我的项目页面
"""

from app import app, db, User, AnalysisProject
import json

def debug_collaboration():
    """调试协作功能"""
    with app.app_context():
        # 模拟李医生登录
        doctor2 = User.query.filter_by(username='doctor2').first()
        print(f"=== 调试李医生 ({doctor2.name}, ID: {doctor2.id}) 的协作功能 ===")
        
        # 1. 获取李医生创建的项目
        projects = AnalysisProject.query.filter_by(created_by=doctor2.id).all()
        print(f"李医生创建的项目数量: {len(projects)}")
        for project in projects:
            print(f"  - {project.name} (ID: {project.id})")
        
        # 2. 查询协作项目
        collaborative_projects = []
        if doctor2.role == 'doctor':
            # 查询设置了多中心模式且包含当前用户作为协作者的项目
            all_multi_center_projects = AnalysisProject.query.filter_by(is_multi_center=True).all()
            print(f"\\n所有多中心项目数量: {len(all_multi_center_projects)}")
            
            for project in all_multi_center_projects:
                print(f"\\n检查项目: {project.name} (ID: {project.id})")
                print(f"  创建者ID: {project.created_by}")
                print(f"  李医生ID: {doctor2.id}")
                print(f"  协作者数据: {project.collaborators}")
                print(f"  协作者类型: {type(project.collaborators)}")
                
                if project.created_by != doctor2.id and project.collaborators:  # 排除自己创建的项目
                    try:
                        collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                        print(f"  解析后的协作者: {collaborators}")
                        print(f"  协作者数据类型: {[type(c) for c in collaborators]}")
                        
                        # 详细检查
                        user_id_str = str(doctor2.id)
                        user_id_int = doctor2.id
                        
                        print(f"  检查字符串 '{user_id_str}' 是否在 {collaborators} 中:")
                        print(f"    直接检查: {user_id_str in collaborators}")
                        print(f"    map检查: {user_id_str in map(str, collaborators)}")
                        
                        print(f"  检查整数 {user_id_int} 是否在 {collaborators} 中:")
                        print(f"    直接检查: {user_id_int in collaborators}")
                        
                        # 逐个检查协作者
                        for i, collab in enumerate(collaborators):
                            print(f"    协作者[{i}]: {collab} (类型: {type(collab)})")
                            print(f"      == '{user_id_str}': {collab == user_id_str}")
                            print(f"      == {user_id_int}: {collab == user_id_int}")
                        
                        if str(doctor2.id) in map(str, collaborators) or doctor2.id in collaborators:
                            # 标记为协作项目
                            project.is_collaborator = True
                            collaborative_projects.append(project)
                            print(f"  ✓ 李医生是项目 {project.name} 的协作者")
                        else:
                            print(f"  ✗ 李医生不是项目 {project.name} 的协作者")
                    except Exception as e:
                        print(f"  解析协作者数据失败: {e}")
                        import traceback
                        traceback.print_exc()
                else:
                    if project.created_by == doctor2.id:
                        print(f"  跳过：这是李医生自己创建的项目")
                    if not project.collaborators:
                        print(f"  跳过：项目没有协作者数据")
        
        # 3. 合并项目列表
        all_projects = projects + collaborative_projects
        all_projects.sort(key=lambda x: x.created_at, reverse=True)
        
        print(f"\\n=== 最终结果 ===")
        print(f"李医生的项目统计:")
        print(f"  自创建项目: {len(projects)}")
        print(f"  协作项目: {len(collaborative_projects)}")
        print(f"  总项目数: {len(all_projects)}")
        
        if len(all_projects) == 0:
            print("\\n❌ 问题确认：李医生没有任何项目显示")
            print("这就是为什么页面显示'您还没有创建任何项目'的原因")
        else:
            print("\\n✅ 李医生应该能看到以下项目:")
            for project in all_projects:
                is_collab = getattr(project, 'is_collaborator', False)
                print(f"  - {project.name} ({'协作项目' if is_collab else '自创项目'})")
        
        # 4. 检查数据库中的具体数据
        print(f"\\n=== 数据库原始数据检查 ===")
        project1 = AnalysisProject.query.get(1)  # 十四五脑心共患病颅内动脉瘤项目
        if project1:
            print(f"项目1: {project1.name}")
            print(f"  ID: {project1.id}")
            print(f"  创建者: {project1.created_by}")
            print(f"  多中心: {project1.is_multi_center}")
            print(f"  协作者原始数据: {repr(project1.collaborators)}")
            
            if project1.collaborators:
                try:
                    parsed = json.loads(project1.collaborators)
                    print(f"  协作者解析后: {parsed}")
                    print(f"  协作者类型: {[type(x) for x in parsed]}")
                except Exception as e:
                    print(f"  解析失败: {e}")

if __name__ == "__main__":
    debug_collaboration()
