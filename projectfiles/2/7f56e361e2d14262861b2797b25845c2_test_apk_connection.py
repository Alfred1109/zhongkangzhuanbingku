#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试APK连接的脚本 - 模拟APK的连接测试流程
"""

import requests
import json
import os
import tempfile
from datetime import datetime

# 测试配置
BASE_URL = "http://localhost:6003"

def test_ping_endpoints():
    """测试ping端点"""
    print("=== 测试连通性端点 ===")
    
    endpoints = [
        ("/ping", "基本ping测试"),
        ("/api/ping", "API ping测试"),
        ("/health", "健康检查测试")
    ]
    
    for endpoint, description in endpoints:
        try:
            url = f"{BASE_URL}{endpoint}"
            print(f"\n{description}: {url}")
            
            response = requests.get(url, timeout=10)
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"响应: {json.dumps(data, indent=2, ensure_ascii=False)}")
                print("✅ 测试通过")
            else:
                print(f"❌ 测试失败: HTTP {response.status_code}")
                print(f"响应内容: {response.text}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ 连接失败: {e}")
        except Exception as e:
            print(f"❌ 其他错误: {e}")

def generate_api_key():
    """生成API key用于测试"""
    print("\n=== 生成API key ===")
    
    try:
        # 导入应用模块
        import sys
        sys.path.append('.')
        from app import app, db, User
        
        with app.app_context():
            # 查找admin用户
            admin = User.query.filter_by(username='admin').first()
            if not admin:
                print("❌ Admin用户不存在")
                return None
            
            # 生成API key
            api_key = admin.generate_api_key()
            db.session.commit()
            
            print(f"✅ 为用户 {admin.username} 生成API key: {api_key}")
            return api_key
            
    except Exception as e:
        print(f"❌ 生成API key失败: {e}")
        return None

def test_upload_api(api_key):
    """测试文件上传API"""
    print("\n=== 测试文件上传API ===")
    
    if not api_key:
        print("❌ 没有API key，跳过上传测试")
        return
    
    # 创建测试文件
    test_content = f"测试文件内容 - {datetime.now().isoformat()}"
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        test_file_path = f.name
    
    try:
        # 测试基本上传API
        print(f"\n测试基本上传API: {BASE_URL}/api/upload")
        
        with open(test_file_path, 'rb') as f:
            files = {'file': ('test.txt', f, 'text/plain')}
            data = {'folder': 'test_folder'}
            headers = {'X-API-Key': api_key}
            
            response = requests.post(
                f"{BASE_URL}/api/upload",
                files=files,
                data=data,
                headers=headers,
                timeout=30
            )
            
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
                print("✅ 基本上传测试通过")
            else:
                print(f"❌ 基本上传测试失败: HTTP {response.status_code}")
                print(f"响应内容: {response.text}")
                
    except Exception as e:
        print(f"❌ 上传测试失败: {e}")
    
    finally:
        # 清理测试文件
        try:
            os.unlink(test_file_path)
        except:
            pass

def test_project_upload_api(api_key):
    """测试项目文件上传API"""
    print("\n=== 测试项目文件上传API ===")
    
    if not api_key:
        print("❌ 没有API key，跳过项目上传测试")
        return
    
    # 创建测试文件
    test_content = f"项目测试文件内容 - {datetime.now().isoformat()}"
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        test_file_path = f.name
    
    try:
        # 测试项目上传API
        print(f"\n测试项目上传API: {BASE_URL}/api/projects/upload")
        
        with open(test_file_path, 'rb') as f:
            files = {'file': ('project_test.txt', f, 'text/plain')}
            data = {
                'project_id': '1',  # 假设项目ID为1
                'file_type': 'data',
                'description': 'APK测试上传文件'
            }
            headers = {'X-API-Key': api_key}
            
            response = requests.post(
                f"{BASE_URL}/api/projects/upload",
                files=files,
                data=data,
                headers=headers,
                timeout=30
            )
            
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
                print("✅ 项目上传测试通过")
            elif response.status_code == 404:
                print("⚠️ 项目不存在，这是正常的（如果没有ID为1的项目）")
            elif response.status_code == 403:
                print("⚠️ 权限不足，这是正常的（如果admin用户不是项目创建者）")
            else:
                print(f"❌ 项目上传测试失败: HTTP {response.status_code}")
                print(f"响应内容: {response.text}")
                
    except Exception as e:
        print(f"❌ 项目上传测试失败: {e}")
    
    finally:
        # 清理测试文件
        try:
            os.unlink(test_file_path)
        except:
            pass

def test_project_file_upload_service_config():
    """测试'项目文件上传服务'配置"""
    print("\n=== 测试'项目文件上传服务'配置 ===")

    # 模拟APK的'项目文件上传服务'配置
    config = {
        "name": "项目文件上传服务",
        "host": "localhost",
        "port": 6003,
        "protocol": "HTTP",
        "rootPath": "/api",
        "serverType": "PROJECT_API",
        "authType": "API_KEY",
        "username": "admin",
        "projectId": "2",  # 使用现有的测试项目
        "apiKey": "11b271b96cc355a1fef4fbb96b4a97e66cc809ffe806da74975c4efe325e8628",  # 使用最新生成的API Key
        "fileType": "data",
        "fileDescription": "项目数据文件"
    }

    print(f"配置信息: {json.dumps(config, indent=2, ensure_ascii=False)}")

    # 测试项目文件上传
    test_content = f"项目文件上传服务测试 - {datetime.now().isoformat()}"

    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write(test_content)
        test_file_path = f.name

    try:
        print(f"\n测试项目文件上传: {BASE_URL}/api/projects/upload")

        with open(test_file_path, 'rb') as f:
            files = {'file': ('project_service_test.txt', f, 'text/plain')}
            data = {
                'project_id': config['projectId'],
                'file_type': config['fileType'],
                'description': config['fileDescription']
            }
            headers = {'X-API-Key': config['apiKey']}

            response = requests.post(
                f"{BASE_URL}/api/projects/upload",
                files=files,
                data=data,
                headers=headers,
                timeout=30
            )

            print(f"状态码: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
                print("✅ '项目文件上传服务'配置测试通过")
                return True
            else:
                print(f"❌ '项目文件上传服务'配置测试失败: HTTP {response.status_code}")
                print(f"响应内容: {response.text}")
                return False

    except Exception as e:
        print(f"❌ '项目文件上传服务'配置测试失败: {e}")
        return False

    finally:
        # 清理测试文件
        try:
            os.unlink(test_file_path)
        except:
            pass

def main():
    """主测试函数"""
    print("开始测试APK连接功能...")
    print(f"测试目标: {BASE_URL}")

    # 1. 测试连通性端点
    test_ping_endpoints()

    # 2. 生成API key
    api_key = generate_api_key()

    # 3. 测试文件上传
    test_upload_api(api_key)

    # 4. 测试项目文件上传
    test_project_upload_api(api_key)

    # 5. 测试'项目文件上传服务'配置
    project_service_success = test_project_file_upload_service_config()

    print("\n" + "="*50)
    print("测试完成！")

    if project_service_success:
        print("\n🎉 推荐使用 '项目文件上传服务' 配置！")
        print("这是专门为项目文件上传优化的配置，测试完全通过。")

    print("\n如果所有测试都通过，APK应该能够正常连接。")
    print("如果仍有问题，请检查：")
    print("1. 服务器是否在6003端口运行")
    print("2. APK配置的服务器地址是否正确")
    print("3. APK是否配置了正确的API key")
    print("4. 网络连接是否正常")
    print("\n📋 APK推荐配置：")
    print("- 配置名称: 项目文件上传服务")
    print("- 服务器类型: PROJECT_API")
    print("- 认证方式: API Key")
    print("- 项目ID: 1（根据实际项目修改）")

if __name__ == "__main__":
    main()
