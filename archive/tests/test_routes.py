#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试Flask路由注册情况
"""

import requests
import json

BASE_URL = "http://localhost:6001"

def test_route_registration():
    """测试路由是否正确注册"""
    print("=== 测试路由注册情况 ===")
    
    # 测试一些已知的路由
    test_routes = [
        "/",
        "/login",
        "/api/datasets/1/info",
        "/api/datasets/1/custom_fields",
        "/api/datasets/1/db_custom_fields",
        "/api/datasets/1/data",
        "/download/apk",
        "/api/qrcode/apk"
    ]
    
    for route in test_routes:
        try:
            response = requests.get(f"{BASE_URL}{route}", allow_redirects=False)
            print(f"{route:<35} -> {response.status_code}")
            
            # 特别检查404情况
            if response.status_code == 404:
                print(f"  ❌ 路由未找到: {route}")
            elif response.status_code == 302:
                location = response.headers.get('Location', '')
                print(f"  ↗️  重定向到: {location}")
            elif response.status_code == 401:
                print(f"  🔒 需要认证")
            elif response.status_code == 200:
                content_type = response.headers.get('Content-Type', '')
                if 'application/json' in content_type:
                    print(f"  ✅ 返回JSON")
                elif 'text/html' in content_type:
                    print(f"  📄 返回HTML")
                else:
                    print(f"  📄 返回: {content_type}")
                    
        except Exception as e:
            print(f"{route:<35} -> ERROR: {str(e)}")

def test_with_session():
    """使用会话测试，模拟浏览器行为"""
    print("\n=== 使用会话测试 ===")
    
    session = requests.Session()
    
    # 首先访问主页获取会话
    try:
        response = session.get(f"{BASE_URL}/")
        print(f"主页访问: {response.status_code}")
        
        # 测试API路由
        api_routes = [
            "/api/datasets/1/custom_fields",
            "/api/datasets/1/db_custom_fields"
        ]
        
        for route in api_routes:
            response = session.get(f"{BASE_URL}{route}")
            print(f"{route:<35} -> {response.status_code}")
            
            if response.status_code == 404:
                print(f"  ❌ 路由仍然未找到")
            elif response.status_code == 302:
                location = response.headers.get('Location', '')
                print(f"  ↗️  重定向到: {location}")
            elif response.status_code == 200:
                content_type = response.headers.get('Content-Type', '')
                if 'application/json' in content_type:
                    try:
                        data = response.json()
                        print(f"  ✅ JSON响应: {data.get('success', 'unknown')}")
                    except:
                        print(f"  ⚠️  JSON解析失败")
                else:
                    print(f"  📄 HTML响应")
                    
    except Exception as e:
        print(f"会话测试失败: {str(e)}")

def check_flask_routes():
    """检查Flask应用的路由列表"""
    print("\n=== 检查Flask路由列表 ===")
    
    try:
        # 这需要在应用内部运行，这里我们通过一个特殊的调试端点来获取
        # 如果应用有调试端点的话
        response = requests.get(f"{BASE_URL}/debug/routes")
        if response.status_code == 200:
            print("✅ 获取到路由列表")
            print(response.text)
        else:
            print("⚠️  没有调试路由端点")
            
    except Exception as e:
        print(f"无法获取路由列表: {str(e)}")

def main():
    """主测试函数"""
    print("🔧 Flask路由测试")
    print("=" * 60)
    
    test_route_registration()
    test_with_session()
    check_flask_routes()
    
    print("\n" + "=" * 60)
    print("📋 分析结果")
    print("=" * 60)
    print("如果API路由返回404，可能的原因：")
    print("1. 路由定义有语法错误")
    print("2. 路由被其他路由覆盖")
    print("3. 应用重启时出现错误")
    print("4. 蓝图注册问题")
    print("5. 装饰器问题")
    
    print("\n建议检查：")
    print("- 应用启动日志中的错误信息")
    print("- 路由定义的语法")
    print("- 是否有重复的路由定义")

if __name__ == "__main__":
    main()
