#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试路由是否正常工作
"""

import requests
import json

def test_route():
    """测试路由"""
    session = requests.Session()
    
    # 1. 登录
    print("1. 尝试登录...")
    login_response = session.get("http://localhost:6001/login")
    print(f"登录页面状态码: {login_response.status_code}")
    
    # 2. 测试我的项目路由
    print("2. 测试我的项目路由...")
    my_projects_response = session.get("http://localhost:6001/doctor/my_projects")
    print(f"我的项目页面状态码: {my_projects_response.status_code}")
    
    if my_projects_response.status_code == 302:
        print("重定向到:", my_projects_response.headers.get('Location'))
    elif my_projects_response.status_code == 404:
        print("❌ 路由不存在")
    elif my_projects_response.status_code == 200:
        print("✅ 路由正常工作")
    
    # 3. 测试其他医生路由
    print("3. 测试其他医生路由...")
    dashboard_response = session.get("http://localhost:6001/doctor/dashboard")
    print(f"仪表板页面状态码: {dashboard_response.status_code}")
    
    datasets_response = session.get("http://localhost:6001/doctor/my_datasets")
    print(f"我的数据集页面状态码: {datasets_response.status_code}")

if __name__ == "__main__":
    test_route()
