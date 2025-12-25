#!/usr/bin/env python3
"""
测试项目文件API的脚本
验证文件名显示是否正确
"""

import requests
import json

def test_project_files_api():
    """测试项目文件API"""
    
    # 测试URL
    base_url = "http://localhost:6003"
    
    try:
        # 测试项目ID为2的文件列表
        project_id = 2
        url = f"{base_url}/projects/api/projects/{project_id}/files"
        
        print(f"测试项目文件API: {url}")
        
        # 发送请求（注意：实际使用时需要登录和认证）
        response = requests.get(url)
        
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("响应数据:")
            print(json.dumps(data, indent=2, ensure_ascii=False))
            
            # 检查文件名
            if 'success' in data and data['success'] and 'files' in data:
                files = data['files']
                print(f"\n找到 {len(files)} 个文件:")
                
                for i, file in enumerate(files):
                    print(f"\n文件 {i+1}:")
                    print(f"  ID: {file.get('id')}")
                    print(f"  显示文件名: {file.get('filename')}")
                    print(f"  存储文件名: {file.get('stored_filename', '未提供')}")
                    print(f"  文件类型: {file.get('file_type')}")
                    print(f"  文件大小: {file.get('size_readable')}")
                    
                    # 检查文件名是否还包含UUID
                    filename = file.get('filename', '')
                    if len(filename) > 32 and filename[:32].replace('_', '').replace('-', '').isalnum():
                        print(f"  ⚠ 警告: 文件名可能仍包含UUID前缀")
                    else:
                        print(f"  ✓ 文件名看起来正常")
            else:
                print("✗ API调用失败或数据格式错误")
        else:
            print(f"✗ HTTP请求失败: {response.status_code}")
            print(f"响应内容: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("✗ 无法连接到服务器，请确保应用程序正在运行")
    except Exception as e:
        print(f"✗ 测试失败: {str(e)}")

def test_extract_function():
    """测试文件名提取函数"""
    print("\n=== 测试文件名提取函数 ===")
    
    test_cases = [
        "7f56e361e2d14262861b2797b25845c2_test_apk_connection.py",
        "ae0ce7468bf24d088babb382f3aa7ef3_project_service_test.txt", 
        "e361057e014a43a78bb4fd9860de8ade_prefix__2025-07-30_archive.zip",
        "normal_filename.txt",
        "file_without_extension"
    ]
    
    import re
    
    def extract_display_filename(stored_filename):
        uuid_pattern = r'^[a-f0-9]{32}_(.+)$'
        match = re.match(uuid_pattern, stored_filename)
        if match:
            return match.group(1)
        return stored_filename
    
    for test_case in test_cases:
        result = extract_display_filename(test_case)
        print(f"输入: {test_case}")
        print(f"输出: {result}")
        print("---")

if __name__ == "__main__":
    test_extract_function()
    test_project_files_api()
