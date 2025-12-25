#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
简化的API测试脚本 - 直接生成API key并测试上传
"""

import requests
import json
import os
import tempfile

# 测试配置
BASE_URL = "http://127.0.0.1:6000"
UPLOAD_API_URL = f"{BASE_URL}/api/upload"

def generate_api_key_directly():
    """直接在数据库中为admin用户生成API key"""
    print("=== 直接生成API key ===")
    
    try:
        # 直接调用数据库操作
        from app import app, db, User
        with app.app_context():
            admin = User.query.filter_by(username='admin').first()
            if not admin:
                print("Admin用户不存在")
                return None
            
            # 生成API key
            api_key = admin.generate_api_key()
            db.session.commit()
            
            print(f"为用户 {admin.username} 生成API key: {api_key}")
            return api_key
    
    except Exception as e:
        print(f"生成API key失败: {e}")
        return None

def test_file_upload_with_api_key(api_key):
    """测试文件上传API"""
    print("\n=== 测试文件上传API ===")
    
    if not api_key:
        print("没有API key，跳过文件上传测试")
        return
    
    # 创建临时测试文件
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        f.write("这是一个测试文件\n")
        f.write("用于测试API文件上传功能\n")
        f.write("测试时间: " + str(os.path.getmtime(f.name)))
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
            try:
                error_data = response.json()
                print(f"错误信息: {error_data.get('message')}")
            except:
                pass
        else:
            print("✗ 应该拒绝没有API key的请求")
        
        # 2. 测试正确的API key
        print("\n2. 测试正确的API key...")
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('test.txt', f, 'text/plain')}
            headers = {'X-API-Key': api_key}
            response = requests.post(UPLOAD_API_URL, files=files, headers=headers)
        
        print(f"正确API key上传响应: {response.status_code}")
        print(f"响应内容: {response.text}")
        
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
        
        # 3. 测试Authorization头格式
        print("\n3. 测试Authorization头格式...")
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('test2.txt', f, 'text/plain')}
            headers = {'Authorization': f'Bearer {api_key}'}
            response = requests.post(UPLOAD_API_URL, files=files, headers=headers)
        
        print(f"Authorization头上传响应: {response.status_code}")
        if response.status_code == 200:
            print("✓ Authorization头格式也工作正常")
            try:
                upload_data = response.json()
                print(f"上传信息: {json.dumps(upload_data.get('data'), indent=2, ensure_ascii=False)}")
            except:
                pass
        else:
            print(f"✗ Authorization头格式失败: {response.text}")
        
        # 4. 测试错误的API key
        print("\n4. 测试错误的API key...")
        with open(temp_file_path, 'rb') as f:
            files = {'file': ('test3.txt', f, 'text/plain')}
            headers = {'X-API-Key': 'invalid_api_key_12345'}
            response = requests.post(UPLOAD_API_URL, files=files, headers=headers)
        
        print(f"错误API key上传响应: {response.status_code}")
        if response.status_code == 401:
            print("✓ 正确拒绝了错误的API key")
            try:
                error_data = response.json()
                print(f"错误信息: {error_data.get('message')}")
            except:
                pass
        else:
            print("✗ 应该拒绝错误的API key")
    
    finally:
        # 清理临时文件
        if os.path.exists(temp_file_path):
            os.unlink(temp_file_path)

def check_uploads_directory():
    """检查uploads目录"""
    print("\n=== 检查uploads目录 ===")
    uploads_dir = "uploads"
    if os.path.exists(uploads_dir):
        files = os.listdir(uploads_dir)
        print(f"uploads目录存在，包含 {len(files)} 个文件:")
        for f in files[:10]:  # 只显示前10个文件
            file_path = os.path.join(uploads_dir, f)
            size = os.path.getsize(file_path)
            print(f"  - {f} ({size} bytes)")
        if len(files) > 10:
            print(f"  ... 还有 {len(files) - 10} 个文件")
    else:
        print("uploads目录不存在")

def main():
    """主测试函数"""
    print("开始测试API key和文件上传功能...")
    
    # 直接生成API key
    api_key = generate_api_key_directly()
    
    # 测试文件上传
    test_file_upload_with_api_key(api_key)
    
    # 检查uploads目录
    check_uploads_directory()
    
    print("\n测试完成！")

if __name__ == "__main__":
    main()
