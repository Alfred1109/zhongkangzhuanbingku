#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
最终协作功能测试
"""

import requests
from bs4 import BeautifulSoup

def test_collaboration_final():
    """最终协作功能测试"""
    print("🧪 最终协作功能测试")
    print("="*50)
    
    session = requests.Session()
    
    # 1. 获取登录页面
    print("1. 获取登录页面...")
    login_page = session.get("http://localhost:6001/login")
    if login_page.status_code != 200:
        print(f"❌ 获取登录页面失败: {login_page.status_code}")
        return
    
    # 解析CSRF token
    soup = BeautifulSoup(login_page.text, 'html.parser')
    csrf_token = soup.find('input', {'name': 'csrf_token'})
    if csrf_token:
        csrf_token = csrf_token.get('value')
        print(f"✅ 获取CSRF token: {csrf_token[:20]}...")
    else:
        print("⚠️ 未找到CSRF token，尝试不使用token登录")
        csrf_token = None
    
    # 2. 登录李医生账户
    print("2. 登录李医生账户...")
    login_data = {
        'username': 'doctor2',
        'password': 'doctor123'
    }
    if csrf_token:
        login_data['csrf_token'] = csrf_token
    
    login_response = session.post("http://localhost:6001/login", data=login_data)
    print(f"登录响应状态码: {login_response.status_code}")
    print(f"登录后URL: {login_response.url}")
    
    if 'login' in login_response.url:
        print("❌ 登录失败")
        return
    
    print("✅ 登录成功")
    
    # 3. 访问我的项目页面
    print("3. 访问我的项目页面...")
    my_projects_response = session.get("http://localhost:6001/doctor/my_projects")
    print(f"我的项目页面状态码: {my_projects_response.status_code}")
    
    if my_projects_response.status_code != 200:
        print(f"❌ 访问我的项目页面失败: {my_projects_response.status_code}")
        return
    
    # 4. 解析页面内容
    print("4. 解析页面内容...")
    soup = BeautifulSoup(my_projects_response.text, 'html.parser')
    
    # 检查是否有项目卡片
    project_cards = soup.find_all('div', class_='project-card')
    print(f"找到 {len(project_cards)} 个项目卡片")
    
    if len(project_cards) == 0:
        # 检查是否有"没有项目"的提示
        no_projects_msg = soup.find(text=lambda text: text and '没有创建任何项目' in text)
        if no_projects_msg:
            print("❌ 页面显示'您还没有创建任何项目'")
            print("这说明协作项目没有正确显示")
        else:
            print("❌ 页面没有项目卡片，也没有找到提示信息")
        return
    
    # 5. 检查协作项目特征
    print("5. 检查协作项目特征...")
    collaboration_features = {
        'collaborator_project': len(soup.find_all(class_='collaborator-project')),
        'collaborator_badge': len(soup.find_all(class_='collaborator-badge')),
        'collaborators_container': len(soup.find_all(class_='collaborators-container')),
        'collaborator_tag': len(soup.find_all(class_='collaborator-tag'))
    }
    
    print("协作功能特征检查:")
    for feature, count in collaboration_features.items():
        status = "✅" if count > 0 else "❌"
        print(f"  {status} {feature}: {count}")
    
    # 6. 检查项目内容
    print("6. 检查项目内容...")
    for i, card in enumerate(project_cards):
        print(f"项目 {i+1}:")
        
        # 项目名称
        title = card.find('h3')
        if title:
            print(f"  名称: {title.text.strip()}")
        
        # 协作标签
        collab_badge = card.find(class_='collaborator-badge')
        if collab_badge:
            print(f"  ✅ 有协作标签: {collab_badge.text.strip()}")
        else:
            print(f"  ❌ 没有协作标签")
        
        # 协作者信息
        collab_container = card.find(class_='collaborators-container')
        if collab_container:
            print(f"  ✅ 有协作者信息容器")
            collab_tags = collab_container.find_all(class_='collaborator-tag')
            print(f"  协作者数量: {len(collab_tags)}")
            for tag in collab_tags:
                print(f"    - {tag.text.strip()}")
        else:
            print(f"  ❌ 没有协作者信息容器")
    
    # 7. 总结
    print("\\n" + "="*50)
    print("🎯 测试总结")
    print("="*50)
    
    if len(project_cards) > 0:
        print("✅ 协作功能基本正常 - 李医生能看到项目")
        
        has_collaboration_features = any(count > 0 for count in collaboration_features.values())
        if has_collaboration_features:
            print("✅ 协作功能完全正常 - 有协作特征显示")
        else:
            print("⚠️ 协作功能部分正常 - 项目显示但缺少协作特征")
    else:
        print("❌ 协作功能异常 - 李医生看不到任何项目")
    
    print("\\n请在浏览器中验证实际效果！")

if __name__ == "__main__":
    test_collaboration_final()
