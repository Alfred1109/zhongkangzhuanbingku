#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
项目文件上传API测试脚本

用于测试新增的 /api/projects/upload 接口功能
"""

import requests
import os
import sys
import json
from datetime import datetime

def test_project_upload_api():
    """测试项目文件上传API"""
    
    # 配置参数 - 请根据实际情况修改
    BASE_URL = "http://localhost:6003"  # 服务器地址
    API_KEY = "your_api_key_here"  # 请替换为实际的API Key
    PROJECT_ID = "1"  # 请替换为实际的项目ID
    
    # 创建测试文件
    test_filename = f"test_upload_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    test_content = f"""这是一个测试文件
创建时间: {datetime.now()}
用于测试项目文件上传API功能
"""
    
    with open(test_filename, 'w', encoding='utf-8') as f:
        f.write(test_content)
    
    print(f"创建测试文件: {test_filename}")
    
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
            'description': '通过测试脚本上传的文件'
        }
        
        print(f"发送请求到: {url}")
        print(f"项目ID: {PROJECT_ID}")
        print(f"文件类型: data")
        print(f"描述: 通过测试脚本上传的文件")
        
        # 发送请求
        response = requests.post(url, headers=headers, files=files, data=data)
        
        # 关闭文件
        files['file'][1].close()
        
        # 处理响应
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应头: {dict(response.headers)}")
        
        try:
            response_data = response.json()
            print(f"响应内容: {json.dumps(response_data, indent=2, ensure_ascii=False)}")
            
            if response.status_code == 200 and response_data.get('success'):
                print("\n✅ 测试成功！文件已成功上传到项目")
                if 'data' in response_data:
                    file_info = response_data['data']
                    print(f"文件ID: {file_info.get('file_id')}")
                    print(f"文件名: {file_info.get('filename')}")
                    print(f"项目名: {file_info.get('project_name')}")
                    print(f"文件大小: {file_info.get('size')} 字节")
            else:
                print(f"\n❌ 测试失败: {response_data.get('message', '未知错误')}")
                
        except json.JSONDecodeError:
            print(f"响应内容 (非JSON): {response.text}")
            
    except requests.exceptions.RequestException as e:
        print(f"\n❌ 请求失败: {e}")
        
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")
        
    finally:
        # 清理测试文件
        if os.path.exists(test_filename):
            os.remove(test_filename)
            print(f"\n清理测试文件: {test_filename}")

def test_api_connectivity():
    """测试API连通性"""
    BASE_URL = "http://localhost:6003"
    
    try:
        # 测试基本连通性
        response = requests.get(f"{BASE_URL}/api/ping", timeout=5)
        print(f"API连通性测试: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ 服务器连接正常")
            return True
        else:
            print("❌ 服务器响应异常")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ 无法连接到服务器: {e}")
        return False

def main():
    """主函数"""
    print("=" * 50)
    print("项目文件上传API测试脚本")
    print("=" * 50)
    
    # 检查配置
    print("\n1. 检查配置...")
    print("请确保已正确配置以下参数:")
    print("- BASE_URL: 服务器地址")
    print("- API_KEY: 有效的API密钥")
    print("- PROJECT_ID: 存在的项目ID")
    
    # 测试连通性
    print("\n2. 测试服务器连通性...")
    if not test_api_connectivity():
        print("请检查服务器地址和网络连接")
        return
    
    # 确认继续
    print("\n3. 准备测试项目文件上传...")
    confirm = input("是否继续测试? (y/N): ").strip().lower()
    if confirm != 'y':
        print("测试已取消")
        return
    
    # 执行测试
    print("\n4. 执行测试...")
    test_project_upload_api()
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)

if __name__ == "__main__":
    main()
