#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
调试数据录入功能
测试相关API的响应
"""

import requests
import json
import time

# 测试配置
BASE_URL = "http://localhost:6001"

def test_api_without_login():
    """测试未登录状态下的API响应"""
    print("=== 测试未登录状态下的API响应 ===")
    
    # 测试数据集信息API
    try:
        response = requests.get(f"{BASE_URL}/api/datasets/1/info")
        print(f"数据集信息API状态码: {response.status_code}")
        
        if response.status_code == 200:
            # 检查是否返回了HTML（重定向到登录页面）
            content_type = response.headers.get('Content-Type', '')
            if 'text/html' in content_type:
                print("✅ 正确重定向到登录页面")
            else:
                print("⚠️  返回了非HTML内容")
                try:
                    data = response.json()
                    print(f"   JSON响应: {data}")
                except:
                    print(f"   响应内容: {response.text[:200]}...")
        elif response.status_code == 302:
            print("✅ 正确重定向到登录页面")
        elif response.status_code == 401:
            print("✅ 正确返回未授权状态")
        else:
            print(f"⚠️  意外的状态码: {response.status_code}")
            
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
    
    # 测试自定义字段API
    try:
        response = requests.get(f"{BASE_URL}/api/datasets/1/custom_fields")
        print(f"自定义字段API状态码: {response.status_code}")
        
        if response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            if 'text/html' in content_type:
                print("✅ 正确重定向到登录页面")
            else:
                print("⚠️  返回了非HTML内容")
        elif response.status_code in [302, 401]:
            print("✅ 正确处理未登录状态")
        else:
            print(f"⚠️  意外的状态码: {response.status_code}")
            
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
    
    # 测试db_custom_fields API
    try:
        response = requests.get(f"{BASE_URL}/api/datasets/1/db_custom_fields")
        print(f"db_custom_fields API状态码: {response.status_code}")
        
        if response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            if 'text/html' in content_type:
                print("✅ 正确重定向到登录页面")
            else:
                print("⚠️  返回了非HTML内容")
        elif response.status_code in [302, 401]:
            print("✅ 正确处理未登录状态")
        else:
            print(f"⚠️  意外的状态码: {response.status_code}")
            
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")

def test_login_and_api():
    """测试登录后的API调用"""
    print("\n=== 测试登录后的API调用 ===")
    
    # 创建会话
    session = requests.Session()
    
    try:
        # 首先获取登录页面以获取CSRF token
        login_page = session.get(f"{BASE_URL}/")
        print(f"获取登录页面状态码: {login_page.status_code}")
        
        # 简单的CSRF token提取（这里简化处理）
        csrf_token = "dummy_token"  # 实际应用中需要从页面提取
        
        # 尝试登录（这里可能会因为验证码而失败，但我们主要是测试API结构）
        login_data = {
            'username': 'admin',
            'password': 'admin123',
            'captcha': '1234',  # 可能不正确
            'role': 'admin',
            'csrf_token': csrf_token
        }
        
        login_response = session.post(f"{BASE_URL}/login", data=login_data)
        print(f"登录尝试状态码: {login_response.status_code}")
        
        # 即使登录失败，我们也可以测试API的结构
        # 测试数据集信息API
        api_response = session.get(f"{BASE_URL}/api/datasets/1/info")
        print(f"登录后数据集信息API状态码: {api_response.status_code}")
        
        if api_response.status_code == 200:
            content_type = api_response.headers.get('Content-Type', '')
            if 'application/json' in content_type:
                try:
                    data = api_response.json()
                    print("✅ 返回JSON数据")
                    print(f"   响应结构: {list(data.keys()) if isinstance(data, dict) else 'non-dict'}")
                except:
                    print("⚠️  JSON解析失败")
            else:
                print("⚠️  返回非JSON内容")
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")

def check_database_data():
    """检查数据库中是否有测试数据"""
    print("\n=== 检查数据库数据 ===")
    
    try:
        import sqlite3
        import os
        
        # 查找数据库文件
        db_paths = [
            'instance/zl_geniusmedvault.db',
            'zl_geniusmedvault.db',
            '/home/alfred/multiproject/gmvback/tiantan/instance/zl_geniusmedvault.db'
        ]
        
        db_path = None
        for path in db_paths:
            if os.path.exists(path):
                db_path = path
                break
        
        if not db_path:
            print("❌ 找不到数据库文件")
            return
        
        print(f"✅ 找到数据库文件: {db_path}")
        
        # 连接数据库
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # 检查数据集表
        cursor.execute("SELECT COUNT(*) FROM data_set")
        dataset_count = cursor.fetchone()[0]
        print(f"数据集总数: {dataset_count}")
        
        if dataset_count > 0:
            # 获取第一个数据集的信息
            cursor.execute("SELECT id, name, custom_fields FROM data_set LIMIT 1")
            result = cursor.fetchone()
            if result:
                dataset_id, name, custom_fields = result
                print(f"第一个数据集: ID={dataset_id}, 名称={name}")
                
                if custom_fields:
                    try:
                        fields = json.loads(custom_fields)
                        print(f"自定义字段数量: {len(fields)}")
                        if fields:
                            print(f"第一个字段: {fields[0].get('name', 'Unknown')}")
                    except:
                        print("⚠️  自定义字段JSON解析失败")
                else:
                    print("⚠️  该数据集没有自定义字段")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ 数据库检查失败: {str(e)}")

def main():
    """主测试函数"""
    print("🔧 数据录入功能调试")
    print("=" * 60)
    
    # 测试未登录状态的API
    test_api_without_login()
    
    # 测试登录后的API
    test_login_and_api()
    
    # 检查数据库数据
    check_database_data()
    
    print("\n" + "=" * 60)
    print("📋 调试总结")
    print("=" * 60)
    print("1. 检查API是否正确处理未登录状态")
    print("2. 检查API响应格式是否正确")
    print("3. 检查数据库中是否有测试数据")
    print("4. 如果数据录入仍然卡住，可能的原因：")
    print("   - 前端JavaScript错误")
    print("   - API权限检查问题")
    print("   - 数据集没有自定义字段")
    print("   - 网络请求被阻止")
    
    print("\n🎯 建议检查:")
    print("- 浏览器开发者工具的Console和Network标签")
    print("- 确保数据集有自定义字段定义")
    print("- 检查用户是否有访问数据集的权限")

if __name__ == "__main__":
    main()
