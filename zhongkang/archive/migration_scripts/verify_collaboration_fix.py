#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
验证协作功能修复
"""

from app import app, db, User, AnalysisProject
import json

def verify_collaboration_fix():
    """验证协作功能修复"""
    print("🔍 验证协作功能修复")
    print("="*50)
    
    with app.app_context():
        # 1. 验证数据库数据
        print("1. 验证数据库数据...")
        
        # 查找李医生
        doctor2 = User.query.filter_by(username='doctor2').first()
        if not doctor2:
            print("❌ 李医生用户不存在")
            return
        print(f"✅ 李医生存在: {doctor2.name} (ID: {doctor2.id})")
        
        # 查找多中心项目
        multi_center_projects = AnalysisProject.query.filter_by(is_multi_center=True).all()
        print(f"✅ 多中心项目数量: {len(multi_center_projects)}")
        
        # 检查协作项目
        collaboration_project = None
        for project in multi_center_projects:
            if project.collaborators:
                try:
                    collaborators = json.loads(project.collaborators)
                    if str(doctor2.id) in map(str, collaborators):
                        collaboration_project = project
                        print(f"✅ 找到协作项目: {project.name}")
                        break
                except:
                    pass
        
        if not collaboration_project:
            print("❌ 没有找到李医生参与的协作项目")
            return
        
        # 2. 验证User模型方法
        print("\\n2. 验证User模型方法...")
        
        # 测试is_admin属性
        print(f"✅ is_admin属性: {doctor2.is_admin}")
        
        # 测试has_permission方法
        try:
            has_view_permission = doctor2.has_permission(collaboration_project.id, 'view')
            has_invite_permission = doctor2.has_permission(collaboration_project.id, 'invite')
            has_edit_permission = doctor2.has_permission(collaboration_project.id, 'edit')
            has_delete_permission = doctor2.has_permission(collaboration_project.id, 'delete')
            
            print(f"✅ has_permission方法正常工作:")
            print(f"  - 查看权限: {has_view_permission}")
            print(f"  - 邀请权限: {has_invite_permission}")
            print(f"  - 编辑权限: {has_edit_permission}")
            print(f"  - 删除权限: {has_delete_permission}")
            
            # 协作者应该有查看和邀请权限，但没有编辑和删除权限
            if has_view_permission and has_invite_permission and not has_edit_permission and not has_delete_permission:
                print("✅ 协作者权限设置正确")
            else:
                print("⚠️ 协作者权限设置可能有问题")
                
        except Exception as e:
            print(f"❌ has_permission方法出错: {e}")
            import traceback
            traceback.print_exc()
        
        # 3. 验证路由功能
        print("\\n3. 验证路由功能...")
        
        # 模拟doctor_my_projects路由逻辑
        try:
            # 获取医生创建的项目
            projects = AnalysisProject.query.filter_by(created_by=doctor2.id).all()
            print(f"✅ 李医生创建的项目: {len(projects)}")
            
            # 查询协作项目
            collaborative_projects = []
            if doctor2.role == 'doctor':
                all_multi_center_projects = AnalysisProject.query.filter_by(is_multi_center=True).all()
                for project in all_multi_center_projects:
                    if project.created_by != doctor2.id and project.collaborators:
                        try:
                            collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                            if str(doctor2.id) in map(str, collaborators) or doctor2.id in collaborators:
                                project.is_collaborator = True
                                collaborative_projects.append(project)
                        except:
                            pass
            
            print(f"✅ 李医生参与的协作项目: {len(collaborative_projects)}")
            
            # 合并项目列表
            all_projects = projects + collaborative_projects
            print(f"✅ 李医生总项目数: {len(all_projects)}")
            
            if len(all_projects) > 0:
                print("✅ 路由逻辑正常 - 李医生能看到项目")
                for project in all_projects:
                    is_collab = getattr(project, 'is_collaborator', False)
                    print(f"  - {project.name} ({'协作项目' if is_collab else '自创项目'})")
            else:
                print("❌ 路由逻辑异常 - 李医生看不到任何项目")
                
        except Exception as e:
            print(f"❌ 路由逻辑验证出错: {e}")
            import traceback
            traceback.print_exc()
        
        # 4. 总结
        print("\\n" + "="*50)
        print("🎯 修复验证总结")
        print("="*50)
        
        checks = [
            ("数据库协作数据", collaboration_project is not None),
            ("User.is_admin属性", hasattr(doctor2, 'is_admin')),
            ("User.has_permission方法", hasattr(doctor2, 'has_permission')),
            ("协作项目查询逻辑", len(collaborative_projects) > 0),
            ("项目总数正确", len(all_projects) > 0)
        ]
        
        all_passed = True
        for check_name, check_result in checks:
            status = "✅" if check_result else "❌"
            print(f"{status} {check_name}")
            if not check_result:
                all_passed = False
        
        if all_passed:
            print("\\n🎉 所有检查通过！协作功能修复成功！")
            print("\\n📱 现在可以用李医生账户登录测试:")
            print("   用户名: doctor2")
            print("   密码: doctor123")
            print("   访问'我的项目'页面应该能看到协作项目")
        else:
            print("\\n⚠️ 部分检查未通过，可能还有问题需要修复")

if __name__ == "__main__":
    verify_collaboration_fix()
