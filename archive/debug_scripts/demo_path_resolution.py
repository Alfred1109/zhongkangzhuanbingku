#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
演示不同路径解析方式的区别
"""

import os

def demo_path_resolution():
    """演示路径解析的不同方式"""
    
    print("=" * 60)
    print("路径解析方式对比演示")
    print("=" * 60)
    
    # 1. 当前工作目录
    current_dir = os.getcwd()
    print(f"当前工作目录: {current_dir}")
    
    # 2. 脚本文件路径
    script_file = __file__
    print(f"脚本文件路径(__file__): {script_file}")
    
    # 3. 脚本文件绝对路径
    script_abs = os.path.abspath(__file__)
    print(f"脚本绝对路径: {script_abs}")
    
    # 4. 脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"脚本所在目录: {script_dir}")
    
    print("\n" + "-" * 40)
    print("不同路径解析方式对比:")
    print("-" * 40)
    
    # 方式1：相对路径（依赖工作目录）
    relative_uploads = "uploads"
    relative_abs = os.path.abspath(relative_uploads)
    print(f"1. 相对路径 'uploads':")
    print(f"   解析为: {relative_abs}")
    print(f"   依赖于: 当前工作目录")
    
    # 方式2：相对于脚本文件
    script_based_uploads = os.path.join(script_dir, "uploads")
    print(f"\n2. 相对于脚本文件:")
    print(f"   脚本目录: {script_dir}")
    print(f"   uploads路径: {script_based_uploads}")
    print(f"   依赖于: 脚本文件位置（固定）")
    
    # 方式3：绝对路径
    absolute_uploads = "/home/alfred/multiproject/gmvback/tiantan/uploads"
    print(f"\n3. 绝对路径:")
    print(f"   uploads路径: {absolute_uploads}")
    print(f"   依赖于: 硬编码路径")
    
    print("\n" + "-" * 40)
    print("模拟不同启动方式的影响:")
    print("-" * 40)
    
    # 模拟从不同目录启动的效果
    scenarios = [
        ("/home/alfred/multiproject/gmvback/tiantan", "在tiantan目录内启动"),
        ("/home/alfred/multiproject/gmvback", "在gmvback目录启动"),
        ("/home/alfred", "在用户目录启动"),
    ]
    
    for work_dir, description in scenarios:
        print(f"\n场景: {description}")
        print(f"工作目录: {work_dir}")
        
        # 相对路径的解析结果
        relative_result = os.path.join(work_dir, "uploads")
        print(f"  相对路径'uploads'解析为: {relative_result}")
        
        # 基于脚本文件的路径（不变）
        print(f"  基于脚本文件路径: {script_based_uploads} (不变)")
        
        # 检查是否在正确位置
        is_correct = relative_result == script_based_uploads
        print(f"  相对路径是否正确: {'✅' if is_correct else '❌'}")

def demo_app_config():
    """演示在Flask应用中的配置方式"""
    
    print("\n" + "=" * 60)
    print("Flask应用配置示例")
    print("=" * 60)
    
    # 模拟app.py中的配置
    APP_ROOT = os.path.dirname(os.path.abspath(__file__))
    
    print("当前配置方式对比:")
    print("-" * 30)
    
    # 原始方式（有问题）
    print("❌ 原始方式（相对路径）:")
    old_upload = "uploads"
    old_project = "projectfiles"
    print(f"   UPLOAD_FOLDER = '{old_upload}'")
    print(f"   PROJECT_FILES_DIR = '{old_project}'")
    print(f"   实际解析为: {os.path.abspath(old_upload)}")
    print("   问题: 依赖启动目录")
    
    # 推荐方式（基于应用文件）
    print("\n✅ 推荐方式（基于应用文件）:")
    new_upload = os.path.join(APP_ROOT, "uploads")
    new_project = os.path.join(APP_ROOT, "projectfiles")
    print(f"   APP_ROOT = os.path.dirname(os.path.abspath(__file__))")
    print(f"   APP_ROOT = {APP_ROOT}")
    print(f"   UPLOAD_FOLDER = os.path.join(APP_ROOT, 'uploads')")
    print(f"   UPLOAD_FOLDER = {new_upload}")
    print(f"   PROJECT_FILES_DIR = {new_project}")
    print("   优点: 不依赖启动目录，路径固定")
    
    # 灵活方式（支持环境变量）
    print("\n🔧 灵活方式（支持环境变量）:")
    env_upload = os.getenv('UPLOAD_FOLDER', os.path.join(APP_ROOT, 'uploads'))
    env_project = os.getenv('PROJECT_FILES_DIR', os.path.join(APP_ROOT, 'projectfiles'))
    print(f"   UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER',")
    print(f"                           os.path.join(APP_ROOT, 'uploads'))")
    print(f"   当前值: {env_upload}")
    print("   优点: 既有默认值，又支持环境变量覆盖")

def show_code_example():
    """显示具体的代码修改示例"""
    
    print("\n" + "=" * 60)
    print("app.py 修改示例")
    print("=" * 60)
    
    print("修改前（有问题的代码）:")
    print("-" * 30)
    print("""app.config['UPLOAD_FOLDER'] = normalize_path(os.getenv('UPLOAD_FOLDER', 'uploads'))
app.config['PROJECT_FILES_DIR'] = normalize_path(os.getenv('PROJECT_FILES_DIR', 'projectfiles'))""")
    
    print("\n修改后（推荐的代码）:")
    print("-" * 30)
    print("""# 获取应用根目录
APP_ROOT = os.path.dirname(os.path.abspath(__file__))

# 配置上传目录（基于应用文件位置）
app.config['UPLOAD_FOLDER'] = normalize_path(
    os.getenv('UPLOAD_FOLDER', os.path.join(APP_ROOT, 'uploads'))
)
app.config['PROJECT_FILES_DIR'] = normalize_path(
    os.getenv('PROJECT_FILES_DIR', os.path.join(APP_ROOT, 'projectfiles'))
)""")
    
    print("\n关键变化:")
    print("1. 添加 APP_ROOT = os.path.dirname(os.path.abspath(__file__))")
    print("2. 默认路径改为 os.path.join(APP_ROOT, 'uploads')")
    print("3. 保持环境变量支持，增加灵活性")

if __name__ == "__main__":
    demo_path_resolution()
    demo_app_config()
    show_code_example()
