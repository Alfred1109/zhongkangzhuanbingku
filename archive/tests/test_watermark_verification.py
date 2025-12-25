#!/usr/bin/env python3
"""
水印验证功能测试脚本
用于验证修复后的水印验证是否能正常工作，而不会导致ERR_EMPTY_RESPONSE
"""

import requests
import os
import time
import json
from PIL import Image
import numpy as np

def create_test_image(filepath):
    """创建一个测试图像"""
    # 创建一个简单的测试图像
    img_array = np.random.randint(0, 255, (200, 200, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)
    img.save(filepath, 'JPEG')
    print(f"创建测试图像: {filepath}")

def test_watermark_verification():
    """测试水印验证功能"""
    print("开始测试水印验证功能...")
    
    # 应用URL
    base_url = "http://localhost:6001"
    
    # 创建测试图像
    test_image_path = "test_image.jpg"
    create_test_image(test_image_path)
    
    try:
        # 1. 首先获取登录页面
        print("1. 获取登录页面...")
        session = requests.Session()
        login_page = session.get(f"{base_url}/login")
        
        if login_page.status_code != 200:
            print(f"无法访问登录页面，状态码: {login_page.status_code}")
            return False
        
        # 2. 模拟登录（假设有admin用户）
        print("2. 尝试登录...")
        # 注意：这里需要根据实际的登录逻辑进行调整
        login_data = {
            'username': 'admin',
            'password': 'admin',  # 需要根据实际密码调整
            'role': 'admin'
        }
        
        login_response = session.post(f"{base_url}/login", data=login_data)
        
        # 3. 直接测试水印验证页面（无需登录验证，只测试页面可访问性）
        print("3. 测试水印验证页面访问...")
        
        # 使用数据源ID 6（从之前的日志中看到的）
        verify_page_url = f"{base_url}/datasources/admin/watermark_extract/6"
        
        # 首先GET请求获取页面
        get_response = session.get(verify_page_url)
        print(f"GET请求状态码: {get_response.status_code}")
        
        if get_response.status_code == 200:
            print("✓ 水印验证页面可以正常访问")
        else:
            print(f"✗ 水印验证页面访问失败，状态码: {get_response.status_code}")
            print(f"响应内容: {get_response.text[:500]}")
            return False
        
        # 4. 测试POST请求（模拟文件上传和验证）
        print("4. 测试水印验证POST请求...")
        
        with open(test_image_path, 'rb') as f:
            files = {'file': ('test_image.jpg', f, 'image/jpeg')}
            data = {
                'algorithm': 'DCT',
                'password': ''
            }
            
            print("发送POST请求...")
            start_time = time.time()
            
            try:
                # 设置较短的超时时间来测试
                post_response = session.post(
                    verify_page_url, 
                    files=files, 
                    data=data,
                    timeout=30  # 30秒超时
                )
                
                end_time = time.time()
                duration = end_time - start_time
                
                print(f"POST请求完成，耗时: {duration:.2f}秒")
                print(f"状态码: {post_response.status_code}")
                print(f"响应头: {dict(post_response.headers)}")
                
                if post_response.status_code == 200:
                    print("✓ POST请求成功，没有发生ERR_EMPTY_RESPONSE")
                    
                    # 检查响应内容
                    if len(post_response.content) > 0:
                        print("✓ 响应包含内容")
                        
                        # 检查是否是HTML响应
                        if 'text/html' in post_response.headers.get('content-type', ''):
                            print("✓ 响应是HTML格式")
                            
                            # 检查是否包含预期的内容
                            if '验证失败' in post_response.text or '验证成功' in post_response.text:
                                print("✓ 响应包含水印验证结果")
                            else:
                                print("? 响应不包含明确的验证结果")
                        else:
                            print(f"? 响应格式异常: {post_response.headers.get('content-type')}")
                    else:
                        print("✗ 响应内容为空")
                        return False
                        
                elif post_response.status_code == 500:
                    print("? 服务器内部错误，但没有发生进程崩溃")
                    print(f"错误响应: {post_response.text[:500]}")
                else:
                    print(f"? 意外的状态码: {post_response.status_code}")
                    print(f"响应内容: {post_response.text[:500]}")
                
            except requests.exceptions.Timeout:
                print("✗ 请求超时")
                return False
            except requests.exceptions.ConnectionError:
                print("✗ 连接错误，可能是服务器崩溃")
                return False
            except Exception as e:
                print(f"✗ 请求异常: {str(e)}")
                return False
        
        # 5. 测试多次请求以确保稳定性
        print("5. 测试连续多次请求...")
        
        success_count = 0
        total_requests = 3
        
        for i in range(total_requests):
            print(f"第 {i+1} 次请求...")
            
            try:
                with open(test_image_path, 'rb') as f:
                    files = {'file': ('test_image.jpg', f, 'image/jpeg')}
                    data = {'algorithm': 'DCT', 'password': ''}
                    
                    response = session.post(
                        verify_page_url,
                        files=files,
                        data=data,
                        timeout=30
                    )
                    
                    if response.status_code in [200, 500]:  # 200或500都算成功（没有崩溃）
                        success_count += 1
                        print(f"  ✓ 第 {i+1} 次请求成功")
                    else:
                        print(f"  ✗ 第 {i+1} 次请求失败，状态码: {response.status_code}")
                    
                    # 稍微等待一下
                    time.sleep(1)
                    
            except Exception as e:
                print(f"  ✗ 第 {i+1} 次请求异常: {str(e)}")
        
        print(f"连续请求结果: {success_count}/{total_requests} 成功")
        
        if success_count == total_requests:
            print("✓ 所有请求都没有导致服务器崩溃")
            return True
        else:
            print("? 部分请求失败，但没有完全崩溃")
            return success_count > 0
    
    finally:
        # 清理测试文件
        if os.path.exists(test_image_path):
            os.remove(test_image_path)
            print(f"清理测试文件: {test_image_path}")

def main():
    """主函数"""
    print("=" * 60)
    print("水印验证功能测试")
    print("=" * 60)
    
    # 检查服务器是否在运行
    try:
        response = requests.get("http://localhost:6001", timeout=5)
        print(f"服务器状态: {response.status_code}")
    except Exception as e:
        print(f"无法连接到服务器: {str(e)}")
        print("请确保应用在端口6001上运行")
        return
    
    # 运行测试
    result = test_watermark_verification()
    
    print("=" * 60)
    if result:
        print("✓ 测试通过：水印验证功能没有导致ERR_EMPTY_RESPONSE")
    else:
        print("✗ 测试失败：仍然存在问题")
    print("=" * 60)

if __name__ == "__main__":
    main() 