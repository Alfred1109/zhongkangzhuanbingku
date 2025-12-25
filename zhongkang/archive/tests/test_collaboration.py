#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试协作功能是否正常工作
"""

import requests
import json

# 测试配置
BASE_URL = "http://localhost:6001"
LOGIN_URL = f"{BASE_URL}/login"
DASHBOARD_URL = f"{BASE_URL}/doctor/dashboard"
MY_PROJECTS_URL = f"{BASE_URL}/doctor/my_projects"

def test_collaboration_functionality():
    """测试协作功能"""
    print("=== 测试协作功能 ===")
    
    # 创建会话
    session = requests.Session()
    
    # 1. 测试协作者（李医生）登录
    print("1. 测试协作者登录...")
    
    # 获取登录页面
    login_page = session.get(LOGIN_URL)
    if login_page.status_code != 200:
        print(f"获取登录页面失败: {login_page.status_code}")
        return
    
    # 登录协作者账户
    login_data = {
        'username': 'doctor2',  # 李医生
        'password': 'doctor123'
    }
    
    login_response = session.post(LOGIN_URL, data=login_data)
    print(f"登录响应状态码: {login_response.status_code}")
    
    # 检查是否登录成功
    if 'login' in login_response.url:
        print("❌ 登录失败")
        return
    
    print("✅ 协作者登录成功")
    
    # 2. 测试仪表板页面是否显示协作项目
    print("\n2. 测试仪表板页面...")
    dashboard_response = session.get(DASHBOARD_URL)
    
    if dashboard_response.status_code == 200:
        dashboard_content = dashboard_response.text
        
        # 检查是否包含协作相关元素
        collaboration_checks = [
            ('协作项目标识', 'collaborator-project' in dashboard_content),
            ('协作标签', 'collaborator-badge' in dashboard_content),
            ('协作成员信息', 'collaborators-container' in dashboard_content),
            ('协作相关文字', '协作' in dashboard_content),
            ('多中心项目', 'is_multi_center' in dashboard_content or 'multi_center' in dashboard_content)
        ]
        
        print("仪表板协作功能检查:")
        for check_name, check_result in collaboration_checks:
            status = "✅" if check_result else "❌"
            print(f"  {status} {check_name}")
        
        # 检查是否有项目显示
        if 'project-card' in dashboard_content:
            print("✅ 仪表板显示项目卡片")
        else:
            print("❌ 仪表板没有显示项目卡片")
    else:
        print(f"❌ 访问仪表板失败: {dashboard_response.status_code}")
    
    # 3. 测试"我的项目"页面
    print("\n3. 测试我的项目页面...")
    my_projects_response = session.get(MY_PROJECTS_URL)
    
    if my_projects_response.status_code == 200:
        my_projects_content = my_projects_response.text
        
        # 检查是否包含协作相关元素
        my_projects_checks = [
            ('协作项目标识', 'collaborator-project' in my_projects_content),
            ('协作标签', 'collaborator-badge' in my_projects_content),
            ('协作成员信息', 'collaborators-container' in my_projects_content),
            ('项目卡片', 'project-card' in my_projects_content),
            ('协作相关CSS', 'collaborator-tag' in my_projects_content)
        ]
        
        print("我的项目页面协作功能检查:")
        for check_name, check_result in my_projects_checks:
            status = "✅" if check_result else "❌"
            print(f"  {status} {check_name}")
        
        # 检查是否有项目显示
        if 'project-card' in my_projects_content:
            print("✅ 我的项目页面显示项目卡片")
        else:
            print("❌ 我的项目页面没有显示项目卡片")
    else:
        print(f"❌ 访问我的项目页面失败: {my_projects_response.status_code}")

def test_database_collaboration_data():
    """测试数据库中的协作数据"""
    print("\n=== 测试数据库协作数据 ===")
    
    try:
        # 直接查询数据库
        import sys
        import os
        sys.path.append(os.getcwd())
        
        from app import app, db, User, AnalysisProject
        import json
        
        with app.app_context():
            # 查看协作者用户
            collaborator = User.query.filter_by(username='doctor2').first()
            if collaborator:
                print(f"✅ 协作者用户存在: {collaborator.name} (ID: {collaborator.id})")
            else:
                print("❌ 协作者用户不存在")
                return
            
            # 查看多中心项目
            multi_center_projects = AnalysisProject.query.filter_by(is_multi_center=True).all()
            print(f"✅ 多中心项目数量: {len(multi_center_projects)}")
            
            # 检查协作者是否在项目中
            collaborative_projects = []
            for project in multi_center_projects:
                if project.created_by != collaborator.id and project.collaborators:
                    try:
                        collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                        if str(collaborator.id) in map(str, collaborators) or collaborator.id in collaborators:
                            collaborative_projects.append(project)
                            print(f"✅ 协作者参与项目: {project.name}")
                    except Exception as e:
                        print(f"❌ 解析项目协作者数据失败: {e}")
            
            print(f"✅ 协作者参与的项目数量: {len(collaborative_projects)}")
            
            if len(collaborative_projects) > 0:
                print("✅ 数据库协作数据正常")
            else:
                print("❌ 协作者没有参与任何项目")
                
    except Exception as e:
        print(f"❌ 测试数据库数据失败: {e}")

def generate_collaboration_report():
    """生成协作功能报告"""
    print("\n" + "="*60)
    print("🤝 协作功能测试报告")
    print("="*60)
    
    print("\n📋 问题诊断:")
    print("   原因: '我的项目'页面只显示用户自己创建的项目")
    print("   解决: 修改路由逻辑，包含协作项目")
    
    print("\n🔧 已实施的修复:")
    print("   ✅ 修改 doctor_my_projects 路由")
    print("   ✅ 添加协作项目查询逻辑")
    print("   ✅ 更新项目模板显示")
    print("   ✅ 添加协作者信息展示")
    print("   ✅ 添加协作项目CSS样式")
    
    print("\n🎯 预期效果:")
    print("   - 协作者登录后能在'我的项目'页面看到被分配的项目")
    print("   - 协作项目有特殊的视觉标识")
    print("   - 显示项目创建者和协作成员信息")
    print("   - 协作者有相应的项目访问权限")
    
    print("\n📱 测试方法:")
    print("   1. 使用协作者账户登录 (doctor2/doctor123)")
    print("   2. 访问'我的项目'页面")
    print("   3. 查看是否显示协作项目")
    print("   4. 检查协作项目的特殊标识")

def main():
    """主测试函数"""
    print("🧪 开始测试协作功能...")
    
    # 测试数据库协作数据
    test_database_collaboration_data()
    
    # 测试Web界面协作功能
    test_collaboration_functionality()
    
    # 生成协作功能报告
    generate_collaboration_report()
    
    print("\n🎉 协作功能测试完成!")
    print("请使用协作者账户 (doctor2/doctor123) 登录测试实际效果")

if __name__ == "__main__":
    main()
