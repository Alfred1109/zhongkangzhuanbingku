#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
调试文件上传路径问题
检查当前的路径配置和实际文件保存位置
"""

import os
import sys
from dotenv import load_dotenv

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from path_utils import normalize_path, join_paths

def debug_paths():
    """调试路径配置"""
    print("=" * 60)
    print("文件上传路径调试信息")
    print("=" * 60)
    
    # 加载环境变量
    load_dotenv()
    
    # 获取当前工作目录
    current_dir = os.getcwd()
    print(f"当前工作目录: {current_dir}")
    
    # 获取脚本所在目录
    script_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"脚本所在目录: {script_dir}")
    
    # 获取app.py所在目录
    app_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"app.py所在目录: {app_dir}")
    
    print("\n" + "-" * 40)
    print("环境变量配置:")
    print("-" * 40)
    
    # 检查环境变量
    upload_folder_env = os.getenv('UPLOAD_FOLDER')
    project_files_dir_env = os.getenv('PROJECT_FILES_DIR')
    
    print(f"UPLOAD_FOLDER环境变量: {upload_folder_env}")
    print(f"PROJECT_FILES_DIR环境变量: {project_files_dir_env}")
    
    print("\n" + "-" * 40)
    print("默认配置:")
    print("-" * 40)
    
    # 模拟app.py中的配置
    upload_folder = normalize_path(os.getenv('UPLOAD_FOLDER', 'uploads'))
    project_files_dir = normalize_path(os.getenv('PROJECT_FILES_DIR', 'projectfiles'))
    
    print(f"UPLOAD_FOLDER配置: {upload_folder}")
    print(f"PROJECT_FILES_DIR配置: {project_files_dir}")
    
    print("\n" + "-" * 40)
    print("路径类型分析:")
    print("-" * 40)
    
    # 检查路径是否为绝对路径
    print(f"upload_folder是绝对路径: {os.path.isabs(upload_folder)}")
    print(f"project_files_dir是绝对路径: {os.path.isabs(project_files_dir)}")
    
    # 如果是相对路径，显示相对于什么目录
    if not os.path.isabs(upload_folder):
        abs_upload_folder = os.path.abspath(upload_folder)
        print(f"upload_folder绝对路径: {abs_upload_folder}")
    
    if not os.path.isabs(project_files_dir):
        abs_project_files_dir = os.path.abspath(project_files_dir)
        print(f"project_files_dir绝对路径: {abs_project_files_dir}")
    
    print("\n" + "-" * 40)
    print("目录存在性检查:")
    print("-" * 40)
    
    # 检查目录是否存在
    upload_exists = os.path.exists(upload_folder)
    project_exists = os.path.exists(project_files_dir)
    
    print(f"uploads目录存在: {upload_exists}")
    print(f"projectfiles目录存在: {project_exists}")
    
    if upload_exists:
        upload_files = os.listdir(upload_folder)
        print(f"uploads目录内容: {upload_files[:10]}{'...' if len(upload_files) > 10 else ''}")
    
    if project_exists:
        project_files = os.listdir(project_files_dir)
        print(f"projectfiles目录内容: {project_files[:10]}{'...' if len(project_files) > 10 else ''}")
    
    print("\n" + "-" * 40)
    print("模拟文件上传路径:")
    print("-" * 40)
    
    # 模拟通用文件上传
    test_filename = "test_file.txt"
    test_upload_path = join_paths(upload_folder, test_filename)
    print(f"通用上传路径: {test_upload_path}")
    print(f"通用上传绝对路径: {os.path.abspath(test_upload_path)}")
    
    # 模拟项目文件上传
    test_project_id = "123"
    project_dir = join_paths(project_files_dir, test_project_id)
    test_project_path = join_paths(project_dir, test_filename)
    print(f"项目上传路径: {test_project_path}")
    print(f"项目上传绝对路径: {os.path.abspath(test_project_path)}")
    
    print("\n" + "-" * 40)
    print("问题分析:")
    print("-" * 40)
    
    # 分析可能的问题
    if not os.path.isabs(upload_folder):
        print("⚠️ 发现问题: UPLOAD_FOLDER使用相对路径")
        print(f"   相对路径: {upload_folder}")
        print(f"   解析为: {os.path.abspath(upload_folder)}")
        print("   这意味着文件会保存到当前工作目录的相对位置")
        
        # 检查是否在tiantan目录外
        tiantan_dir = os.path.dirname(os.path.abspath(__file__))
        abs_upload = os.path.abspath(upload_folder)
        
        if not abs_upload.startswith(tiantan_dir):
            print("❌ 确认问题: 上传目录在tiantan项目目录外！")
            print(f"   tiantan目录: {tiantan_dir}")
            print(f"   上传目录: {abs_upload}")
        else:
            print("✅ 上传目录在tiantan项目内")
    
    if not os.path.isabs(project_files_dir):
        print("⚠️ 发现问题: PROJECT_FILES_DIR使用相对路径")
        print(f"   相对路径: {project_files_dir}")
        print(f"   解析为: {os.path.abspath(project_files_dir)}")
    
    print("\n" + "-" * 40)
    print("建议的解决方案:")
    print("-" * 40)
    
    # 建议解决方案
    tiantan_dir = os.path.dirname(os.path.abspath(__file__))
    suggested_upload = os.path.join(tiantan_dir, 'uploads')
    suggested_project = os.path.join(tiantan_dir, 'projectfiles')
    
    print("1. 使用绝对路径配置:")
    print(f"   UPLOAD_FOLDER = {suggested_upload}")
    print(f"   PROJECT_FILES_DIR = {suggested_project}")
    
    print("\n2. 或者在.env文件中设置:")
    print(f"   UPLOAD_FOLDER={suggested_upload}")
    print(f"   PROJECT_FILES_DIR={suggested_project}")
    
    print("\n3. 或者修改app.py中的默认配置:")
    print("   app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')")
    print("   app.config['PROJECT_FILES_DIR'] = os.path.join(os.path.dirname(__file__), 'projectfiles')")

def check_existing_files():
    """检查现有文件的位置"""
    print("\n" + "=" * 60)
    print("检查现有上传文件位置")
    print("=" * 60)
    
    # 搜索可能的上传目录
    search_dirs = [
        os.getcwd(),  # 当前工作目录
        os.path.dirname(os.getcwd()),  # 上级目录
        os.path.dirname(os.path.abspath(__file__)),  # tiantan目录
    ]
    
    for search_dir in search_dirs:
        uploads_dir = os.path.join(search_dir, 'uploads')
        projectfiles_dir = os.path.join(search_dir, 'projectfiles')
        
        print(f"\n检查目录: {search_dir}")
        
        if os.path.exists(uploads_dir):
            files = os.listdir(uploads_dir)
            print(f"  ✅ 找到uploads目录: {uploads_dir}")
            print(f"     文件数量: {len(files)}")
            if files:
                print(f"     最近文件: {files[-3:] if len(files) > 3 else files}")
        
        if os.path.exists(projectfiles_dir):
            try:
                subdirs = [d for d in os.listdir(projectfiles_dir) if os.path.isdir(os.path.join(projectfiles_dir, d))]
                print(f"  ✅ 找到projectfiles目录: {projectfiles_dir}")
                print(f"     项目数量: {len(subdirs)}")
                if subdirs:
                    print(f"     项目ID: {subdirs[:5]}{'...' if len(subdirs) > 5 else ''}")
            except PermissionError:
                print(f"  ⚠️ 找到projectfiles目录但无权限访问: {projectfiles_dir}")

if __name__ == "__main__":
    debug_paths()
    check_existing_files()
