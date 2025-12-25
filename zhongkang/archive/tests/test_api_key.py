#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
测试API key生成和文件上传功能
"""

import requests
import json
import os
import tempfile

# 测试配置
BASE_URL = "http://127.0.0.1:6000"
LOGIN_URL = f"{BASE_URL}/login"
GENERATE_API_KEY_URL = f"{BASE_URL}/api/system/generate_api_key"
UPLOAD_API_URL = f"{BASE_URL}/api/upload"

def test_login_and_generate_api_key():
    """测试登录和生成API key"""
    print("=== 测试登录和生成API key ===")
    
    # 创建会话
    session = requests.Session()
    
    # 1. 获取登录页面（获取CSRF token）
    print("1. 获取登录页面...")
    login_page = session.get(LOGIN_URL)
    if login_page.status_code != 200:
        print(f"获取登录页面失败: {login_page.status_code}")
        return None

    # 尝试从页面中提取CSRF token
    csrf_token = None
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(login_page.text, 'html.parser')
        csrf_input = soup.find('input', {'name': 'csrf_token'})
        if csrf_input:
            csrf_token = csrf_input.get('value')
            print(f"找到CSRF token: {csrf_token[:20]}...")
    except ImportError:
        print("未安装BeautifulSoup，跳过CSRF token提取")
    except Exception as e:
        print(f"提取CSRF token失败: {e}")

    # 2. 登录
    print("2. 尝试登录...")
    login_data = {
        'username': 'admin',
        'password': 'admin123'
    }

    if csrf_token:
        login_data['csrf_token'] = csrf_token

    login_response = session.post(LOGIN_URL, data=login_data)
    print(f"登录响应状态码: {login_response.status_code}")
    print(f"登录响应URL: {login_response.url}")

    if login_response.status_code != 200:
        print(f"登录失败: {login_response.status_code}")
        print(f"响应内容: {login_response.text[:500]}")
        return None

    # 检查是否登录成功（通过重定向或页面内容判断）
    if 'login' in login_response.url:
        print("登录失败：仍在登录页面")
        # 尝试从响应中找到错误信息
        try:
            soup = BeautifulSoup(login_response.text, 'html.parser')
            error_msgs = soup.find_all(class_='alert-danger')
            if error_msgs:
                for msg in error_msgs:
                    print(f"错误信息: {msg.get_text().strip()}")
        except:
            pass
        return None
    
    print("登录成功！")
    
    # 3. 生成API key
    print("3. 生成API key...")
    api_key_response = session.post(GENERATE_API_KEY_URL, 
                                   headers={'Content-Type': 'application/json'})
    
    if api_key_response.status_code != 200:
        print(f"生成API key失败: {api_key_response.status_code}")
        print(f"响应内容: {api_key_response.text}")
        return None
    
    try:
        api_key_data = api_key_response.json()
        if api_key_data.get('success'):
            api_key = api_key_data.get('api_key')
            print(f"API key生成成功: {api_key}")
            return api_key
        else:
            print(f"生成API key失败: {api_key_data.get('message')}")
            return None
    except json.JSONDecodeError:
        print(f"解析API key响应失败: {api_key_response.text}")
        return None

def test_file_upload(api_key):
    """测试文件上传API"""
    print("\n=== 测试文件上传API ===")
    
    if not api_key:
        print("没有API key，跳过文件上传测试")
        return
    
    # 创建临时测试文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("这是一个测试文件\n")
        f.write("用于测试API文件上传功能\n")
        f.write("创建时间: " + str(os.path.getmtime(f.name)))
        temp_file_path = f.name
    
    try:
        # 1. 测试没有API key的情况
        print("1. 测试没有API key的上传...")
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('test.txt', f, 'text/plain')}
            response = requests.post(UPLOAD_API_URL, files=files)
        
        print(f"无API key上传响应: {response.status_code}")
        if response.status_code == 401:
            print("✓ 正确拒绝了没有API key的请求")
        else:
            print("✗ 应该拒绝没有API key的请求")
        
        # 2. 测试错误的API key
        print("2. 测试错误的API key...")
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('test.txt', f, 'text/plain')}
            headers = {'X-API-Key': 'invalid_api_key'}
            response = requests.post(UPLOAD_API_URL, files=files, headers=headers)
        
        print(f"错误API key上传响应: {response.status_code}")
        if response.status_code == 401:
            print("✓ 正确拒绝了错误的API key")
        else:
            print("✗ 应该拒绝错误的API key")
        
        # 3. 测试正确的API key
        print("3. 测试正确的API key...")
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('test.txt', f, 'text/plain')}
            headers = {'X-API-Key': api_key}
            response = requests.post(UPLOAD_API_URL, files=files, headers=headers)
        
        print(f"正确API key上传响应: {response.status_code}")
        if response.status_code == 200:
            try:
                upload_data = response.json()
                if upload_data.get('success'):
                    print("✓ 文件上传成功！")
                    print(f"上传信息: {json.dumps(upload_data.get('data'), indent=2, ensure_ascii=False)}")
                else:
                    print(f"✗ 文件上传失败: {upload_data.get('message')}")
            except json.JSONDecodeError:
                print(f"✗ 解析上传响应失败: {response.text}")
        else:
            print(f"✗ 文件上传失败: {response.status_code}")
            print(f"响应内容: {response.text}")
        
        # 4. 测试Authorization头格式
        print("4. 测试Authorization头格式...")
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('test2.txt', f, 'text/plain')}
            headers = {'Authorization': f'Bearer {api_key}'}
            response = requests.post(UPLOAD_API_URL, files=files, headers=headers)
        
        print(f"Authorization头上传响应: {response.status_code}")
        if response.status_code == 200:
            print("✓ Authorization头格式也工作正常")
        else:
            print(f"✗ Authorization头格式失败: {response.text}")
    
    finally:
        # 清理临时文件
        if os.path.exists(temp_file_path):
            os.unlink(temp_file_path)

def main():
    """主测试函数"""
    print("开始测试API key和文件上传功能...")
    
    # 测试生成API key
    api_key = test_login_and_generate_api_key()
    
    # 测试文件上传
    test_file_upload(api_key)
    
    print("\n测试完成！")

if __name__ == "__main__":
    main()
