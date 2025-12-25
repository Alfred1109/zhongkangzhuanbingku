#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试admin用户API key上传文件到项目的功能
"""

import requests
import os
import sys
import json
from datetime import datetime

def test_admin_api_upload():
    """测试admin用户API key上传文件到项目"""
    
    # 配置参数 - 请根据实际情况修改
    BASE_URL = "http://localhost:6003"  # 服务器地址
    API_KEY = "your_admin_api_key_here"  # 请替换为admin用户的API Key
    PROJECT_ID = "1"  # 请替换为实际的项目ID
    
    print("🔧 测试admin用户API key项目文件上传功能")
    print(f"服务器地址: {BASE_URL}")
    print(f"项目ID: {PROJECT_ID}")
    print("-" * 50)
    
    # 创建测试文件
    test_filename = f"admin_test_upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    test_content = f"""这是admin用户API key测试文件
创建时间: {datetime.now()}
用于测试admin用户通过API key上传文件到项目的功能
修复后应该能够成功上传到任何项目
"""
    
    with open(test_filename, 'w', encoding='utf-8') as f:
        f.write(test_content)
    
    print(f"✅ 创建测试文件: {test_filename}")
    
    try:
        # 准备请求
        url = f"{BASE_URL}/api/projects/upload"
        headers = {
            'X-API-Key': API_KEY
        }
        
        files = {
            'file': (test_filename, open(test_filename, 'rb'), 'text/plain')
        }
        
        data = {
            'project_id': PROJECT_ID,
            'file_type': 'data',
            'description': 'admin用户API key测试上传文件'
        }
        
        print(f"📤 发送请求到: {url}")
        print(f"📁 文件类型: data")
        print(f"📝 描述: admin用户API key测试上传文件")
        
        # 发送请求
        response = requests.post(url, headers=headers, files=files, data=data)
        
        # 关闭文件
        files['file'][1].close()
        
        # 处理响应
        print(f"\n📊 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            try:
                result = response.json()
                if result.get('success'):
                    print("✅ 文件上传成功！")
                    print("📋 上传信息:")
                    data = result.get('data', {})
                    for key, value in data.items():
                        print(f"   {key}: {value}")
                else:
                    print(f"❌ 文件上传失败: {result.get('message')}")
            except json.JSONDecodeError:
                print(f"❌ 解析响应失败: {response.text}")
        elif response.status_code == 403:
            print("❌ 权限不足 - 这表明修复可能还没有生效")
            try:
                error_data = response.json()
                print(f"错误信息: {error_data.get('message')}")
            except:
                print(f"响应内容: {response.text}")
        elif response.status_code == 404:
            print("❌ 项目不存在 - 请检查项目ID是否正确")
            try:
                error_data = response.json()
                print(f"错误信息: {error_data.get('message')}")
            except:
                print(f"响应内容: {response.text}")
        elif response.status_code == 401:
            print("❌ API key无效 - 请检查API key是否正确")
            try:
                error_data = response.json()
                print(f"错误信息: {error_data.get('message')}")
            except:
                print(f"响应内容: {response.text}")
        else:
            print(f"❌ 请求失败: HTTP {response.status_code}")
            print(f"响应内容: {response.text}")
        
    except requests.exceptions.ConnectionError:
        print("❌ 连接失败 - 请检查服务器是否运行")
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
    
    finally:
        # 清理测试文件
        try:
            os.unlink(test_filename)
            print(f"🧹 清理测试文件: {test_filename}")
        except:
            pass

def print_usage():
    """打印使用说明"""
    print("""
📖 使用说明:

1. 修改脚本中的配置参数:
   - BASE_URL: 服务器地址
   - API_KEY: admin用户的API key
   - PROJECT_ID: 要上传文件的项目ID

2. 确保服务器正在运行

3. 运行测试脚本:
   python test_admin_api_upload.py

4. 检查测试结果:
   - ✅ 成功: admin用户可以上传文件到任何项目
   - ❌ 失败: 需要检查修复是否正确应用

💡 提示:
- 如果仍然提示权限不足，可能需要重启服务器使修改生效
- 确保使用的是admin用户的API key
- 确保项目ID存在且正确
""")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ['-h', '--help', 'help']:
        print_usage()
    else:
        test_admin_api_upload()
