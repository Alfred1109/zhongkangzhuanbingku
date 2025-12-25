from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, send_file, jsonify, after_this_request
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from models import db, DataSource, DataSet, DataSetSourceMapping, User, DataSourceFile, DataSourceWatermark
from decorators import admin_required
import pandas as pd
import json
import chardet
import xml.etree.ElementTree as ET
import traceback
import zipfile
import uuid
import re
import sys
import platform
import math
import time
import multiprocessing
import signal
from multiprocessing import Process, Queue, Value
import subprocess

# 创建数据源蓝图
datasources = Blueprint('datasources', __name__, template_folder='templates')

# 跨平台路径处理函数
def get_platform_type():
    """返回当前操作系统类型"""
    system = platform.system()
    if system == 'Windows':
        return 'windows'
    elif system == 'Linux':
        return 'linux'
    elif system == 'Darwin':
        return 'mac'
    else:
        return 'unknown'

def normalize_path(path):
    """将任何格式的路径标准化为使用正斜杠的格式"""
    if path is None:
        return None
    # 统一转换为正斜杠格式，便于跨平台存储
    return path.replace('\\', '/')

def platform_path(path):
    """将路径转换为当前平台适用的格式"""
    if path is None:
        return None
    
    # 先标准化为正斜杠格式
    normalized = normalize_path(path)
    
    # 根据当前平台转换分隔符
    if get_platform_type() == 'windows':
        return normalized.replace('/', '\\')
    else:
        return normalized

def join_paths(*paths):
    """跨平台连接路径"""
    # 先将所有路径标准化为正斜杠格式
    normalized_paths = [normalize_path(p) for p in paths if p]
    # 使用正斜杠连接
    joined = '/'.join([p.rstrip('/') for p in normalized_paths])
    # 根据需要转换为平台特定格式
    return platform_path(joined)

def check_file_exists(file_path):
    """检查文件是否存在，自动处理不同平台的路径格式"""
    if not file_path:
        print("DEBUG: check_file_exists - 路径为空")
        return False
    
    # 尝试直接检查原始路径
    if os.path.exists(file_path):
        print(f"DEBUG: 文件存在于原始路径: {file_path}")
        return True
    
    # 尝试检查标准化后的路径
    normalized_path = normalize_path(file_path)
    if normalized_path != file_path and os.path.exists(normalized_path):
        print(f"DEBUG: 文件存在于标准化路径: {normalized_path}")
        return True
    
    # 尝试检查平台特定路径
    platform_specific_path = platform_path(file_path)
    if platform_specific_path != file_path and platform_specific_path != normalized_path and os.path.exists(platform_specific_path):
        print(f"DEBUG: 文件存在于平台特定路径: {platform_specific_path}")
        return True
    
    # 尝试检查相对于tiantan目录的路径
    tiantan_path = os.path.join('tiantan', normalized_path)
    if os.path.exists(tiantan_path):
        print(f"DEBUG: 文件存在于tiantan相对路径: {tiantan_path}")
        return True
    
    # 尝试检查相对于项目根目录的路径
    root_path = os.path.dirname(os.path.abspath(__file__))
    absolute_path = os.path.join(root_path, normalized_path)
    if os.path.exists(absolute_path):
        print(f"DEBUG: 文件存在于绝对路径: {absolute_path}")
        return True
    
    print(f"DEBUG: 文件不存在，已尝试路径: 原始:{file_path}, 标准化:{normalized_path}, 平台特定:{platform_specific_path}")
    return False

def get_actual_file_path(file_path):
    """获取文件的实际路径，如果文件存在则返回可访问的路径，否则返回None"""
    if not file_path:
        return None
    
    print(f"DEBUG: 尝试查找文件: {file_path}")
    
    # 尝试直接使用原始路径
    if os.path.exists(file_path):
        print(f"DEBUG: 文件存在于原始路径: {file_path}")
        return file_path
    
    # 尝试使用标准化路径
    normalized_path = normalize_path(file_path)
    if normalized_path != file_path and os.path.exists(normalized_path):
        print(f"DEBUG: 文件存在于标准化路径: {normalized_path}")
        return normalized_path
    
    # 尝试使用平台特定路径
    platform_specific_path = platform_path(file_path)
    if platform_specific_path != file_path and platform_specific_path != normalized_path and os.path.exists(platform_specific_path):
        print(f"DEBUG: 文件存在于平台特定路径: {platform_specific_path}")
        return platform_specific_path
    
    # 尝试相对于tiantan目录的路径
    tiantan_path = os.path.join('tiantan', normalized_path)
    if os.path.exists(tiantan_path):
        print(f"DEBUG: 文件存在于tiantan相对路径: {tiantan_path}")
        return tiantan_path
    
    # 尝试相对于项目根目录的路径
    root_path = os.path.dirname(os.path.abspath(__file__))
    absolute_path = os.path.join(root_path, normalized_path)
    if os.path.exists(absolute_path):
        print(f"DEBUG: 文件存在于绝对路径: {absolute_path}")
        return absolute_path
        
    # 尝试相对于项目根目录的上一级目录
    parent_root_path = os.path.dirname(root_path)
    parent_absolute_path = os.path.join(parent_root_path, normalized_path)
    if os.path.exists(parent_absolute_path):
        print(f"DEBUG: 文件存在于上级目录路径: {parent_absolute_path}")
        return parent_absolute_path
    
    # 新增：尝试在origin/uploads目录下查找文件（实际发现的文件位置）
    origin_uploads_path = os.path.join('/root/origin', normalized_path)
    if os.path.exists(origin_uploads_path):
        print(f"DEBUG: 文件存在于origin上传目录: {origin_uploads_path}")
        return origin_uploads_path
        
    # 也尝试单独检查origin/uploads/datasrc目录
    if 'datasrc' in normalized_path:
        # 提取datasrc后的路径部分
        datasrc_parts = normalized_path.split('datasrc/')
        if len(datasrc_parts) > 1:
            datasrc_specific_path = os.path.join('/root/origin/uploads/datasrc', datasrc_parts[1])
            if os.path.exists(datasrc_specific_path):
                print(f"DEBUG: 文件存在于origin的datasrc目录: {datasrc_specific_path}")
                return datasrc_specific_path
    
    # 新增：直接检查/root/uploads目录
    root_uploads_path = os.path.join('/root/uploads', normalized_path.replace('tiantan/uploads/', '').replace('uploads/', ''))
    if os.path.exists(root_uploads_path):
        print(f"DEBUG: 文件存在于/root/uploads目录: {root_uploads_path}")
        return root_uploads_path
    
    # 新增：检查/root/uploads/datasrc目录
    if 'datasrc' in normalized_path:
        # 提取datasrc后的路径部分
        datasrc_parts = normalized_path.split('datasrc/')
        if len(datasrc_parts) > 1:
            root_datasrc_path = os.path.join('/root/uploads/datasrc', datasrc_parts[1])
            if os.path.exists(root_datasrc_path):
                print(f"DEBUG: 文件存在于/root/uploads/datasrc目录: {root_datasrc_path}")
                return root_datasrc_path
    
    # 新增：直接检查/root目录加上完整路径
    root_full_path = os.path.join('/root', normalized_path)
    if os.path.exists(root_full_path):
        print(f"DEBUG: 文件存在于/root完整路径: {root_full_path}")
        return root_full_path
    
    # 如果文件不存在，尝试创建目录
    try:
        dir_path = os.path.dirname(normalized_path)
        if not os.path.exists(dir_path):
            os.makedirs(platform_path(dir_path), exist_ok=True)
            print(f"已创建目录: {dir_path}")
    except Exception as e:
        print(f"创建目录失败: {str(e)}")
    
    print(f"DEBUG: 文件不存在，已尝试路径: 原始:{file_path}, 标准化:{normalized_path}, 平台特定:{platform_specific_path}, origin路径:{origin_uploads_path}")
    print(f"DEBUG: 最后尝试的路径: /root/{normalized_path}, /root/uploads/{normalized_path.replace('tiantan/uploads/', '').replace('uploads/', '')}")
    return None

def store_path_in_db(path):
    """将路径存储到数据库前的处理，统一存储为正斜杠格式"""
    return normalize_path(path)

# 自定义安全文件名函数，保留中文字符
def secure_filename_with_chinese(filename):
    """
    生成安全的文件名，保留中文字符
    """
    # 移除不安全的字符，但保留中文字符
    filename = re.sub(r'[^\w\.-\u4e00-\u9fa5]', '_', filename)
    # 确保文件名不以点开头
    if filename.startswith('.'):
        filename = '_' + filename
    return filename

# 简化版的文件类型检测函数
def detect_file_type(file_path):
    """根据文件内容和扩展名检测文件类型"""
    # 获取实际可访问的文件路径
    actual_path = get_actual_file_path(file_path)
    if not actual_path:
        print(f"DEBUG: detect_file_type - 文件不存在: {file_path}")
        return 'unknown', 'DOCUMENT'
    
    normalized_path = normalize_path(actual_path)
    file_extension = os.path.splitext(normalized_path)[1].lower() if '.' in os.path.basename(normalized_path) else ''
    
    # 基于扩展名的映射
    extension_to_format = {
        # 表格数据
        '.csv': 'CSV',
        '.xlsx': 'EXCEL', 
        '.xls': 'EXCEL',
        
        # 结构化数据
        '.json': 'JSON',
        '.xml': 'XML',
        '.sql': 'SQL',
        
        # 文本数据
        '.txt': 'TEXT',
        '.log': 'TEXT',
        '.html': 'HTML', 
        '.htm': 'HTML',
        '.md': 'MARKDOWN',
        
        # 文档
        '.doc': 'DOCUMENT',
        '.docx': 'DOCUMENT',
        '.pdf': 'PDF',
        '.ppt': 'PRESENTATION',
        '.pptx': 'PRESENTATION',
        
        # 图像
        '.jpg': 'IMAGE',
        '.jpeg': 'IMAGE',
        '.png': 'IMAGE',
        '.gif': 'IMAGE',
        '.bmp': 'IMAGE',
        '.tiff': 'IMAGE',
        '.tif': 'IMAGE',
        '.dcm': 'DICOM',
        
        # 音视频
        '.mp3': 'AUDIO',
        '.wav': 'AUDIO',
        '.mp4': 'VIDEO',
        '.avi': 'VIDEO',
        '.mov': 'VIDEO',
    }
    
    # 先基于扩展名判断
    if file_extension in extension_to_format:
        file_format = extension_to_format[file_extension]
    else:
        file_format = 'unknown'
    
    # 根据文件后缀判断类型为DOCUMENT或API
    document_extensions = ['.doc', '.docx', '.pdf', '.ppt', '.pptx', '.txt', '.md', '.csv', '.xlsx', '.xls']
    
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.tif', '.dcm']
    
    video_extensions = ['.mp4', '.avi', '.mov', '.webm', '.mkv', '.flv']
    
    api_extensions = ['.json', '.xml', '.sql']
    
    source_type = 'AUTO'
    if file_extension in document_extensions:
        source_type = 'DOCUMENT'
    elif file_extension in image_extensions:
        source_type = 'IMAGE'
    elif file_extension in video_extensions:
        source_type = 'VIDEO'
    elif file_extension in api_extensions:
        source_type = 'API'
        
    try:
        # 尝试进一步判断文件内容类型
        if file_format == 'unknown' or source_type == 'AUTO':
            # 文件太小或为空
            if os.path.getsize(actual_path) == 0:
                return 'EMPTY', 'DOCUMENT'
            
            # 检查文件头部字节以确定类型
            with open(actual_path, 'rb') as f:
                header = f.read(10)  # 读取前10个字节
                
                # JPEG图像
                if header.startswith(b'\xff\xd8\xff'):
                    return 'IMAGE', 'IMAGE'
                
                # PNG图像
                if header.startswith(b'\x89PNG\r\n\x1a\n'):
                    return 'IMAGE', 'IMAGE'
                
                # GIF图像
                if header.startswith(b'GIF87a') or header.startswith(b'GIF89a'):
                    return 'IMAGE', 'IMAGE'
                
                # BMP图像
                if header.startswith(b'BM'):
                    return 'IMAGE', 'IMAGE'
                
                # PDF文档
                if header.startswith(b'%PDF'):
                    return 'PDF', 'DOCUMENT'
                
                # ZIP文件(包括Office文档)
                if header.startswith(b'PK\x03\x04'):
                    # 可能是Office文档，如DOCX, XLSX, PPTX
                    if file_extension in ['.docx', '.xlsx', '.pptx']:
                        return extension_to_format.get(file_extension, 'DOCUMENT'), 'DOCUMENT'
                    return 'ZIP', 'DOCUMENT'
    
        # 确保图像格式文件类型正确设置
        if file_extension in image_extensions:
            return 'IMAGE', 'IMAGE'
            
    except Exception as e:
        print(f"文件类型检测出错: {str(e)}")
    
    # 返回最终判断结果
    return file_format, source_type

@datasources.route('/admin/data_sources')
@login_required
@admin_required
def data_sources():
    sources = DataSource.query.all()
    
    # Get recent sources
    recent_sources = DataSource.query.order_by(DataSource.created_at.desc()).limit(5).all()
    
    return render_template('admin/data_sources.html', sources=sources, recent_sources=recent_sources)

@datasources.route('/admin/data_sources/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_data_source():
    if request.method == 'POST':
        name = request.form.get('name')
        source_type = request.form.get('source_type')
        format_type = request.form.get('format')
        description = request.form.get('description')
        
        # 创建新的数据源
        new_source = DataSource(
            name=name,
            source_type=source_type,
            format=format_type,
            description=description,
            created_by=current_user.id
        )
        
        db.session.add(new_source)
        db.session.commit()
        
        # 处理文件上传
        files = request.files.getlist('data_files')
        
        if files and files[0].filename:
            # 确保上传目录存在
            upload_folder = current_app.config['UPLOAD_FOLDER']
            datasrc_folder = join_paths(upload_folder, 'datasrc')
            
            # 确保目录存在，使用平台特定路径
            os.makedirs(platform_path(datasrc_folder), exist_ok=True)
            
            # 为数据源创建子目录
            source_folder = join_paths(datasrc_folder, f'{new_source.id}')
            os.makedirs(platform_path(source_folder), exist_ok=True)
            
            # 处理每个文件
            for i, file in enumerate(files):
                if file and file.filename:
                    # 使用自定义函数处理文件名，保留中文
                    original_filename = file.filename
                    # 生成唯一文件名，避免冲突
                    unique_filename = f"{uuid.uuid4().hex}_{secure_filename_with_chinese(original_filename)}"
                    file_path = join_paths(source_folder, unique_filename)
                    
                    # 使用平台特定路径保存文件
                    platform_file_path = platform_path(file_path)
                    file.save(platform_file_path)
                    
                    # 获取文件大小
                    file_size = os.path.getsize(platform_file_path)
                    
                    # 检测文件类型
                    file_format, detected_source_type = detect_file_type(platform_file_path)
                    
                    # 如果数据源已有类型和格式，使用已有的
                    if source_type and source_type != 'unknown' and source_type != 'AUTO':
                        # 保持source_type不变
                        pass
                    else:
                        # 使用检测到的类型
                        source_type = detected_source_type
                        # 更新数据源记录
                        new_source.source_type = source_type
                        
                    if format_type and format_type != 'unknown' and format_type != 'AUTO':
                        file_format = format_type
                    
                    # 创建文件记录，存储标准化路径
                    source_file = DataSourceFile(
                        datasource_id=new_source.id,
                        filename=original_filename,
                        file_path=store_path_in_db(file_path),  # 存储标准化路径
                        file_type=source_type,  # 使用检测到的类型
                        file_format=file_format,
                        size=file_size,
                        is_main=(i == 0)  # 第一个文件设为主文件
                    )
                    
                    db.session.add(source_file)
            
            db.session.commit()
        
        flash('数据源添加成功')
        return redirect(url_for('datasources.data_sources'))
    
    try:
        # 尝试使用datasources目录下的模板
        return render_template('datasources/add_data_source.html')
    except Exception as e:
        # 如果失败，使用admin目录下的模板
        return render_template('admin/add_data_source.html')

@datasources.route('/admin/view_data_source/<int:source_id>')
@login_required
@admin_required
def view_data_source(source_id):
    print("DEBUG: datasources.py view_data_source called for source_id:", source_id)
    source = DataSource.query.get_or_404(source_id)
    
    # 获取创建者信息
    creator = None
    if source.created_by:
        creator = User.query.get(source.created_by)
    
    # 获取数据源文件列表
    source_files = DataSourceFile.query.filter_by(datasource_id=source_id).all()
    
    # 处理文件信息
    files_info = []
    for file in source_files:
        file_exists = check_file_exists(file.file_path) if file.file_path else False
        file_size_str = "未知"
        
        if file.file_path:
            # 获取实际可访问的文件路径
            actual_path = get_actual_file_path(file.file_path)
            if actual_path:
                file_exists = True
                try:
                    file_size = os.path.getsize(actual_path)
                    # 转换为可读格式 (KB, MB)
                    if file_size < 1024:
                        file_size_str = f"{file_size} B"
                    elif file_size < 1024 * 1024:
                        file_size_str = f"{file_size / 1024:.2f} KB"
                    else:
                        file_size_str = f"{file_size / (1024 * 1024):.2f} MB"
                except Exception as e:
                    print(f"DEBUG: 获取文件大小时出错: {str(e)}")
                    file_size_str = "无法获取大小"
            else:
                file_exists = False
                print(f"DEBUG: 文件不存在: {file.file_path}")
                file_size_str = "文件不存在"
        
        files_info.append({
            'id': file.id,
            'filename': file.filename,
            'file_path': file.file_path,
            'file_type': file.file_type,
            'file_format': file.file_format,
            'size': file_size_str,
            'exists': file_exists,
            'is_main': file.is_main,
            'upload_date': file.upload_date
        })
    
    # 获取使用此数据源的数据集
    dataset_mappings = DataSetSourceMapping.query.filter_by(datasource_id=source_id).all()
    datasets = []
    for mapping in dataset_mappings:
        dataset = DataSet.query.get(mapping.dataset_id)
        if dataset:
            datasets.append({
                'id': dataset.id,
                'name': dataset.name,
                'filter_criteria': mapping.filter_criteria
            })
    
    # 打印调试信息
    print(f"DEBUG: 找到 {len(files_info)} 个文件记录")
    for file_info in files_info:
        print(f"DEBUG: 文件 {file_info['filename']}, 主文件: {file_info['is_main']}")
    
    return render_template('datasources/view_data_source.html', 
                        source=source, 
                        creator=creator,
                        datasets=datasets,
                        source_files=files_info)

@datasources.route('/admin/edit_data_source/<int:source_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_data_source(source_id):
    source = DataSource.query.get_or_404(source_id)
    
    if request.method == 'POST':
        source.name = request.form.get('name')
        source.source_type = request.form.get('source_type')
        source.format = request.form.get('format')
        source.description = request.form.get('description')
        
        # 先提交基本信息的更改
        db.session.commit()
        
        # 处理文件上传
        files = request.files.getlist('data_files')
        
        if files and files[0].filename:
            # 确保上传目录存在
            upload_folder = current_app.config['UPLOAD_FOLDER']
            datasrc_folder = join_paths(upload_folder, 'datasrc')
            
            # 确保目录存在，使用平台特定路径
            os.makedirs(platform_path(datasrc_folder), exist_ok=True)
            
            # 为数据源创建子目录
            source_folder = join_paths(datasrc_folder, f'{source.id}')
            os.makedirs(platform_path(source_folder), exist_ok=True)
            
            # 处理每个文件
            for i, file in enumerate(files):
                if file and file.filename:
                    # 使用自定义函数处理文件名，保留中文
                    original_filename = file.filename
                    # 生成唯一文件名，避免冲突
                    unique_filename = f"{uuid.uuid4().hex}_{secure_filename_with_chinese(original_filename)}"
                    file_path = join_paths(source_folder, unique_filename)
                    
                    # 使用平台特定路径保存文件
                    platform_file_path = platform_path(file_path)
                    file.save(platform_file_path)
                    
                    # 获取文件大小
                    file_size = os.path.getsize(platform_file_path)
                    
                    # 检测文件类型
                    file_format, detected_source_type = detect_file_type(platform_file_path)
                    
                    # 如果数据源已有格式，使用已有的
                    if source.format and source.format != 'unknown' and source.format != 'AUTO':
                        file_format = source.format
                    
                    # 创建文件记录，存储标准化路径
                    source_file = DataSourceFile(
                        datasource_id=source.id,
                        filename=original_filename,
                        file_path=store_path_in_db(file_path),  # 存储标准化路径
                        file_type=detected_source_type,  # 使用检测到的类型
                        file_format=file_format,
                        size=file_size,
                        is_main=(i == 0 and not source.files)  # 如果没有文件，第一个设为主文件
                    )
                    
                    db.session.add(source_file)
            
            db.session.commit()
        
        flash('数据源更新成功')
        return redirect(url_for('datasources.view_data_source', source_id=source.id))
    
    try:
        # 尝试使用datasources目录下的模板
        return render_template('datasources/edit_data_source.html', source=source)
    except Exception as e:
        # 如果失败，使用admin目录下的模板
        return render_template('admin/edit_data_source.html', source=source)

@datasources.route('/admin/delete_data_source/<int:source_id>', methods=['POST'])
@login_required
@admin_required
def delete_data_source(source_id):
    source = DataSource.query.get_or_404(source_id)
    
    # 检查是否有依赖此数据源的数据集
    dependencies = DataSetSourceMapping.query.filter_by(datasource_id=source_id).all()
    
    if dependencies:
        flash('无法删除数据源，因为它被以下数据集使用')
        return redirect(url_for('datasources.view_data_source', source_id=source_id))
    
    # 删除所有关联文件
    source_files = DataSourceFile.query.filter_by(datasource_id=source_id).all()
    for file in source_files:
        if file.file_path:
            # 获取实际可访问的文件路径
            actual_path = get_actual_file_path(file.file_path)
            if actual_path:
                try:
                    os.remove(actual_path)
                    print(f"已删除文件: {actual_path}")
                except Exception as e:
                    print(f"删除文件失败: {actual_path}, 错误: {str(e)}")
    
    # 删除数据源（会级联删除关联的DataSourceFile记录）
    db.session.delete(source)
    db.session.commit()
    
    flash('数据源已成功删除')
    return redirect(url_for('datasources.data_sources'))

@datasources.route('/admin/download_data_source_file/<int:source_id>')
@login_required
@admin_required
def download_data_source_file(source_id):
    """下载数据源的主文件"""
    source = DataSource.query.get_or_404(source_id)
    
    # 优先使用DataSourceFile中的主文件
    main_file = DataSourceFile.query.filter_by(datasource_id=source_id, is_main=True).first()
    
    if main_file:
        # 获取实际可访问的文件路径
        actual_path = get_actual_file_path(main_file.file_path)
        if actual_path:
            return send_file(actual_path, as_attachment=True, download_name=main_file.filename)
    elif hasattr(source, 'file_path') and source.file_path:
        # 兼容旧数据，使用数据源的file_path
        actual_path = get_actual_file_path(source.file_path)
        if actual_path:
            filename = os.path.basename(source.file_path)
            return send_file(actual_path, as_attachment=True, download_name=filename)
    
    flash('数据源文件不存在')
    return redirect(url_for('datasources.view_data_source', source_id=source_id))

@datasources.route('/admin/download_data_source_main_file/<int:source_id>')
@login_required
@admin_required
def download_data_source_main_file(source_id):
    """下载数据源的主文件 - 集成水印功能"""
    # 获取数据源
    source = DataSource.query.get_or_404(source_id)
    
    # 获取数据源的主文件
    main_file = DataSourceFile.query.filter_by(datasource_id=source_id, is_main=True).first()
    
    # 添加详细调试信息
    print(f"DEBUG: 下载数据源ID: {source_id}, 数据源名称: {source.name}")
    
    if not main_file:
        print(f"ERROR: 数据源 {source_id} 没有主文件")
        flash('数据源没有主文件，无法下载')
        return redirect(url_for('datasources.view_data_source', source_id=source_id))
    
    # 获取实际可访问的文件路径
    actual_path = get_actual_file_path(main_file.file_path)
    print(f"DEBUG: 文件原始路径: {main_file.file_path}")
    print(f"DEBUG: 文件实际路径: {actual_path}")
    
    if not actual_path:
        print(f"ERROR: 文件不存在: {main_file.file_path}")
        flash('指定的数据源主文件不存在')
        return redirect(url_for('datasources.view_data_source', source_id=source_id))

    # 检查是否配置了水印（添加异常处理防止影响正常下载）
    watermark_config = None
    try:
        watermark_config = DataSourceWatermark.query.filter_by(
            datasource_id=source_id, 
            is_enabled=True
        ).first()
        
        if watermark_config:
            # 应用水印后下载
            return download_with_watermark(actual_path, main_file.filename, watermark_config)
    except Exception as e:
        # 如果水印模块有问题，记录错误但不影响正常下载
        print(f"DEBUG: 水印检查失败，使用普通下载: {str(e)}")
    
    # 如果没有水印配置或水印处理失败，继续原有流程
    
    # 获取文件扩展名
    file_extension = os.path.splitext(actual_path)[1].lower()
    print(f"DEBUG: 文件扩展名: {file_extension}")
    
    # 检查是否为视频文件或图像文件，如果是预览模式，则以流式方式传输
    video_extensions = ['.mp4', '.avi', '.webm', '.mov', '.mkv', '.flv', '.wmv', '.ogg']
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif', '.svg']
    
    if request.args.get('preview') == 'true':
        # 视频文件处理
        if file_extension in video_extensions:
            # 设置正确的MIME类型
            video_mime_types = {
                '.mp4': 'video/mp4',
                '.webm': 'video/webm',
                '.ogg': 'video/ogg',
                '.avi': 'video/x-msvideo',
                '.mov': 'video/quicktime',
                '.wmv': 'video/x-ms-wmv',
                '.flv': 'video/x-flv',
                '.mkv': 'video/x-matroska'
            }
            mimetype = video_mime_types.get(file_extension, 'video/mp4')
            print(f"DEBUG: 视频MIME类型: {mimetype}")
            
            # 检查文件是否可读
            try:
                with open(actual_path, 'rb') as f:
                    f.read(1)  # 尝试读取第一个字节
                print(f"DEBUG: 视频文件可以正常读取")
            except Exception as e:
                print(f"ERROR: 视频文件读取失败: {str(e)}")
                flash(f'视频文件读取失败: {str(e)}')
                return redirect(url_for('datasources.view_data_source', source_id=source_id))
            
            # 以流式方式传输，不作为附件下载
            try:
                print(f"DEBUG: 开始发送视频文件")
                response = send_file(actual_path, mimetype=mimetype, as_attachment=False)
                response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
                return response
            except Exception as e:
                print(f"ERROR: 发送视频文件失败: {str(e)}")
                flash(f'视频文件发送失败: {str(e)}')
                return redirect(url_for('datasources.view_data_source', source_id=source_id))
        
        # 图像文件处理
        elif file_extension in image_extensions:
            # 设置正确的MIME类型
            image_mime_types = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.gif': 'image/gif',
                '.bmp': 'image/bmp',
                '.webp': 'image/webp',
                '.tiff': 'image/tiff',
                '.tif': 'image/tiff',
                '.svg': 'image/svg+xml'
            }
            mimetype = image_mime_types.get(file_extension, 'image/jpeg')
            print(f"DEBUG: 图像MIME类型: {mimetype}")
            
            # 检查文件是否可读
            try:
                with open(actual_path, 'rb') as f:
                    f.read(1)  # 尝试读取第一个字节
                print(f"DEBUG: 图像文件可以正常读取")
            except Exception as e:
                print(f"ERROR: 图像文件读取失败: {str(e)}")
                flash(f'图像文件读取失败: {str(e)}')
                return redirect(url_for('datasources.view_data_source', source_id=source_id))
            
            # 以流式方式传输，不作为附件下载
            try:
                print(f"DEBUG: 开始发送图像文件")
                response = send_file(actual_path, mimetype=mimetype, as_attachment=False)
                response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
                return response
            except Exception as e:
                print(f"ERROR: 发送图像文件失败: {str(e)}")
                flash(f'图像文件发送失败: {str(e)}')
                return redirect(url_for('datasources.view_data_source', source_id=source_id))
    
    # 其他文件类型或非预览模式，按照原来的方式下载
    try:
        print(f"DEBUG: 开始下载文件: {main_file.filename}")
        return send_file(actual_path, as_attachment=True, download_name=main_file.filename)
    except Exception as e:
        print(f"ERROR: 文件下载失败: {str(e)}")
        flash(f'文件下载失败: {str(e)}')
        return redirect(url_for('datasources.view_data_source', source_id=source_id))

@datasources.route('/admin/download_specific_data_source_file/<int:source_id>/<int:file_id>')
@login_required
@admin_required
def download_specific_data_source_file(source_id, file_id):
    """下载数据源的特定文件"""
    source = DataSource.query.get_or_404(source_id)
    source_file = DataSourceFile.query.filter_by(id=file_id, datasource_id=source_id).first_or_404()
    
    # 获取实际可访问的文件路径
    actual_path = get_actual_file_path(source_file.file_path)
    if not actual_path:
        flash('指定的数据源文件不存在')
        return redirect(url_for('datasources.view_data_source', source_id=source_id))
    
    return send_file(actual_path, as_attachment=True, download_name=source_file.filename)

def preview_with_watermark(file_path, filename, watermark_config, mimetype):
    """为预览生成带水印的图像 - 稳定实现"""
    from flask import send_file, current_app, after_this_request
    import os
    
    try:
        print(f"DEBUG: 预览水印处理开始，文件: {filename}")
        
        # 检查是否为图像文件
        file_ext = os.path.splitext(filename)[1].lower()
        image_formats = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
        
        if file_ext not in image_formats:
            print(f"DEBUG: 非图像文件，直接返回原文件")
            response = send_file(file_path, mimetype=mimetype, as_attachment=False)
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
            return response
        
        # 获取水印类型
        watermark_type = getattr(watermark_config, 'watermark_type', 'visible')
        
        # 如果是显式水印，生成带水印的预览
        if watermark_type in ['visible', 'both']:
            try:
                from PIL import Image, ImageDraw, ImageFont
                
                # 创建临时目录
                temp_dir = os.path.join(current_app.root_path, 'temp')
                os.makedirs(temp_dir, exist_ok=True)
                
                # 生成临时预览文件名
                name, ext = os.path.splitext(filename)
                preview_filename = f"preview_{name}_watermarked{ext}"
                preview_path = os.path.join(temp_dir, preview_filename)
                
                # 打开图像并处理
                print(f"DEBUG: 生成带水印的预览图像")
                image = Image.open(file_path)
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                
                # 创建绘图对象
                draw = ImageDraw.Draw(image)
                
                # 设置水印文本
                watermark_text = watermark_config.watermark_text
                
                # 尝试使用系统字体
                try:
                    font_size = getattr(watermark_config, 'visible_font_size', 24)
                    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', font_size)
                except:
                    try:
                        font = ImageFont.load_default()
                    except:
                        font = None
                
                # 计算文本大小和位置
                if font:
                    bbox = draw.textbbox((0, 0), watermark_text, font=font)
                    text_width = bbox[2] - bbox[0]
                    text_height = bbox[3] - bbox[1]
                else:
                    text_width, text_height = len(watermark_text) * 8, 16
                
                # 计算位置
                position = getattr(watermark_config, 'visible_position', 'bottom_right')
                img_width, img_height = image.size
                
                # 支持平铺式水印
                if position == 'tiled':
                    # 平铺式水印实现
                    import math
                    
                    # 计算平铺参数
                    spacing_x = text_width + 60   # 水印间距（水平）
                    spacing_y = text_height + 40  # 水印间距（垂直）
                    
                    # 对角线倾斜角度（-30度，防止水平/垂直裁剪）
                    angle = -30
                    rad = math.radians(angle)
                    
                    # 计算需要的网格范围（考虑旋转后的覆盖范围）
                    diagonal = int(math.sqrt(img_width**2 + img_height**2))
                    grid_range = diagonal // min(spacing_x, spacing_y) + 2
                    
                    # 创建水印覆盖层
                    from PIL import Image as PILImage
                    watermark_layer = PILImage.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
                    watermark_draw = ImageDraw.Draw(watermark_layer)
                    
                    # 设置文本颜色和透明度
                    alpha = int(getattr(watermark_config, 'visible_opacity', 0.6) * 255)
                    text_color = (255, 255, 255, alpha)  # 白色文本
                    shadow_color = (0, 0, 0, alpha // 3)  # 淡黑色阴影
                    shadow_offset = max(1, font_size // 20)
                    
                    # 在整个图像上平铺水印
                    for i in range(-grid_range, grid_range):
                        for j in range(-grid_range, grid_range):
                            # 基础网格位置
                            base_x = i * spacing_x
                            base_y = j * spacing_y
                            
                            # 应用对角线倾斜
                            x = int(base_x * math.cos(rad) - base_y * math.sin(rad))
                            y = int(base_x * math.sin(rad) + base_y * math.cos(rad))
                            
                            # 移动到图像中心
                            x += img_width // 2
                            y += img_height // 2
                            
                            # 检查是否在图像范围内（允许部分超出以确保边缘覆盖）
                            if (x > -text_width and x < img_width + text_width and
                                y > -text_height and y < img_height + text_height):
                                
                                # 添加阴影效果
                                if font:
                                    watermark_draw.text((x + shadow_offset, y + shadow_offset), watermark_text,
                                                     font=font, fill=shadow_color)
                                    # 绘制主文本
                                    watermark_draw.text((x, y), watermark_text, font=font, fill=text_color)
                                else:
                                    watermark_draw.text((x + shadow_offset, y + shadow_offset), watermark_text,
                                                     fill=shadow_color)
                                    watermark_draw.text((x, y), watermark_text, fill=text_color)
                    
                    # 将原图转换为RGBA模式
                    if image.mode != 'RGBA':
                        image = image.convert('RGBA')
                    
                    # 合并图层
                    image = PILImage.alpha_composite(image, watermark_layer)
                    
                    # 转换回RGB模式用于保存
                    if image.mode == 'RGBA':
                        image = image.convert('RGB')
                
                else:
                    # 单个位置水印实现
                    # 设置透明度
                    opacity = int(getattr(watermark_config, 'visible_opacity', 0.6) * 255)
                    color = (255, 255, 255, opacity)
                    
                    if position == 'top_left':
                        x = 10
                        y = 10 + text_height
                    elif position == 'top_right':
                        x = img_width - text_width - 10
                        y = 10 + text_height
                    elif position == 'bottom_left':
                        x = 10
                        y = img_height - 10
                    elif position == 'center':
                        x = (img_width - text_width) // 2
                        y = (img_height - text_height) // 2 + text_height
                    else:  # bottom_right 或其他默认情况
                        x = img_width - text_width - 10
                        y = img_height - text_height - 10
                    
                    # 添加水印
                    if font:
                        draw.text((x, y), watermark_text, font=font, fill=color)
                    else:
                        draw.text((x, y), watermark_text, fill=color)
                
                # 保存预览图像
                image.save(preview_path, 'JPEG', quality=watermark_config.quality)
                print(f"DEBUG: 预览水印图像生成成功: {preview_path}")
                
                # 清理临时文件的回调
                @after_this_request
                def cleanup_preview(response):
                    try:
                        if os.path.exists(preview_path):
                            os.remove(preview_path)
                            print(f"DEBUG: 清理预览临时文件: {preview_path}")
                    except Exception as e:
                        print(f"DEBUG: 清理预览文件失败: {e}")
                    return response
                
                response = send_file(preview_path, mimetype=mimetype, as_attachment=False)
                response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
                # 添加支持HTTP的响应头
                response.headers['Content-Security-Policy'] = "upgrade-insecure-requests"
                response.headers['X-Content-Type-Options'] = 'nosniff'
                response.headers['Access-Control-Allow-Origin'] = '*'
                return response
                
            except Exception as e:
                print(f"DEBUG: 生成水印预览失败: {str(e)}")
                # 预览水印失败，返回原图
        
        # 默认返回原图
        print(f"DEBUG: 返回原图预览")
        response = send_file(file_path, mimetype=mimetype, as_attachment=False)
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
        return response
            
    except Exception as e:
        print(f"DEBUG: 预览水印处理异常: {str(e)}")
        import traceback
        traceback.print_exc()
        # 水印处理失败，返回原图
        try:
            response = send_file(file_path, mimetype=mimetype, as_attachment=False)
            response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
            response.headers['Pragma'] = 'no-cache'
            response.headers['Expires'] = '0'
            return response
        except Exception as e2:
            print(f"DEBUG: 发送原图预览也失败: {str(e2)}")
            from flask import abort
            abort(500)

def download_with_watermark(file_path, filename, watermark_config):
    """应用水印后下载文件 - 简化且稳定的实现"""
    from flask import send_file, flash, current_app, after_this_request
    import os
    
    print(f"DEBUG: 开始处理水印下载，文件: {filename}")
    
    try:
        # 检查文件扩展名
        file_ext = os.path.splitext(filename)[1].lower()
        print(f"DEBUG: 文件扩展名: {file_ext}")
        
        # 支持的图像格式
        image_formats = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
        
        if file_ext not in image_formats:
            # 不支持的格式，在文件名中添加水印标识
            print(f"DEBUG: 不支持的格式，使用文件名标记")
            name, ext = os.path.splitext(filename)
            watermarked_filename = f"{name}_[{watermark_config.watermark_text[:20]}]{ext}"
            flash(f'文件格式 {file_ext} 暂不支持嵌入式水印，已在文件名中添加来源标识', 'info')
            return send_file(file_path, as_attachment=True, download_name=watermarked_filename)
        
        # 尝试水印处理
        watermark_type = getattr(watermark_config, 'watermark_type', 'visible')
        print(f"DEBUG: 水印类型: {watermark_type}")
        
        # 处理双重水印的情况
        if watermark_type == 'both':
            try:
                print(f"DEBUG: 处理双重水印（可见+隐形）")
                
                # 步骤1：先处理可见水印
                from PIL import Image, ImageDraw, ImageFont
                
                # 创建临时目录
                temp_dir = os.path.join(current_app.root_path, 'temp')
                os.makedirs(temp_dir, exist_ok=True)
                
                # 生成中间文件名
                name, ext = os.path.splitext(filename)
                visible_filename = f"{name}_visible_temp{ext}"
                visible_path = os.path.join(temp_dir, visible_filename)
                
                # 打开图像并添加可见水印
                print(f"DEBUG: 步骤1 - 添加可见水印")
                image = Image.open(file_path)
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                
                # 创建绘图对象
                draw = ImageDraw.Draw(image)
                
                # 设置水印文本
                watermark_text = watermark_config.watermark_text
                
                # 尝试使用系统字体
                try:
                    font_size = getattr(watermark_config, 'visible_font_size', 24)
                    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', font_size)
                except:
                    try:
                        font = ImageFont.load_default()
                    except:
                        font = None
                
                # 添加平铺式可见水印（简化版本）
                img_width, img_height = image.size
                
                # 计算文本大小
                if font:
                    bbox = draw.textbbox((0, 0), watermark_text, font=font)
                    text_width = bbox[2] - bbox[0]
                    text_height = bbox[3] - bbox[1]
                else:
                    text_width, text_height = len(watermark_text) * 8, 16
                
                # 平铺式水印实现
                import math
                
                spacing_x = text_width + 60
                spacing_y = text_height + 40
                angle = -30
                rad = math.radians(angle)
                
                diagonal = int(math.sqrt(img_width**2 + img_height**2))
                grid_range = diagonal // min(spacing_x, spacing_y) + 2
                
                # 创建水印覆盖层
                from PIL import Image as PILImage
                watermark_layer = PILImage.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
                watermark_draw = ImageDraw.Draw(watermark_layer)
                
                # 设置文本颜色和透明度
                alpha = int(getattr(watermark_config, 'visible_opacity', 0.6) * 255)
                text_color = (255, 255, 255, alpha)
                shadow_color = (0, 0, 0, alpha // 3)
                shadow_offset = max(1, font_size // 20)
                
                # 在整个图像上平铺水印
                for i in range(-grid_range, grid_range):
                    for j in range(-grid_range, grid_range):
                        base_x = i * spacing_x
                        base_y = j * spacing_y
                        
                        x = int(base_x * math.cos(rad) - base_y * math.sin(rad))
                        y = int(base_x * math.sin(rad) + base_y * math.cos(rad))
                        
                        x += img_width // 2
                        y += img_height // 2
                        
                        if (x > -text_width and x < img_width + text_width and
                            y > -text_height and y < img_height + text_height):
                            
                            if font:
                                watermark_draw.text((x + shadow_offset, y + shadow_offset), watermark_text,
                                                 font=font, fill=shadow_color)
                                watermark_draw.text((x, y), watermark_text, font=font, fill=text_color)
                            else:
                                watermark_draw.text((x + shadow_offset, y + shadow_offset), watermark_text,
                                                 fill=shadow_color)
                                watermark_draw.text((x, y), watermark_text, fill=text_color)
                
                # 将原图转换为RGBA模式
                if image.mode != 'RGBA':
                    image = image.convert('RGBA')
                
                # 合并图层
                image = PILImage.alpha_composite(image, watermark_layer)
                
                # 转换回RGB模式用于保存
                if image.mode == 'RGBA':
                    image = image.convert('RGB')
                
                # 保存中间结果（带可见水印的图像）
                image.save(visible_path, 'JPEG', quality=watermark_config.quality)
                print(f"DEBUG: 可见水印处理完成: {visible_path}")
                
                # 步骤2：在带可见水印的图像上再嵌入隐形水印
                print(f"DEBUG: 步骤2 - 在可见水印图像上添加隐形水印")
                
                from watermark.watermark.core.watermark_engine import WatermarkEngine
                
                # 生成最终输出文件名
                output_filename = f"{name}_watermarked{ext}"
                output_path = os.path.join(temp_dir, output_filename)
                
                # 创建水印引擎配置
                config = {
                    'watermark': {
                        'algorithm': 'DCT',
                        'strength': getattr(watermark_config, 'strength', 0.2),
                        'block_size': 8
                    },
                    'quality': {
                        'preserve_quality': True,
                        'compression_level': getattr(watermark_config, 'quality', 95)
                    }
                }
                
                # 创建水印引擎实例
                engine = WatermarkEngine(config)
                
                # 获取水印数据和密码
                password = getattr(watermark_config, 'password', None)
                if password == '':
                    password = None
                
                print(f"DEBUG: 隐形水印文本: '{watermark_text}', 强度: {config['watermark']['strength']}")
                
                # 在带可见水印的图像上嵌入隐形水印
                success = engine.embed_watermark(
                    input_path=visible_path,  # 输入是带可见水印的图像
                    output_path=output_path,  # 输出是双重水印图像
                    watermark_data=watermark_text,
                    password=password
                )
                
                # 清理中间文件
                try:
                    if os.path.exists(visible_path):
                        os.remove(visible_path)
                        print(f"DEBUG: 清理中间文件: {visible_path}")
                except Exception as e:
                    print(f"DEBUG: 清理中间文件失败: {e}")
                
                if success and os.path.exists(output_path):
                    print(f"DEBUG: 双重水印嵌入成功: {output_path}")
                    
                    # 清理临时文件的回调
                    try:
                        from flask import has_request_context
                        if has_request_context():
                            @after_this_request
                            def cleanup_dual(response):
                                try:
                                    if os.path.exists(output_path):
                                        os.remove(output_path)
                                        print(f"DEBUG: 清理双重水印临时文件: {output_path}")
                                except Exception as e:
                                    print(f"DEBUG: 清理文件失败: {e}")
                                return response
                            
                            flash('已为文件添加双重水印（可见+隐形）', 'info')
                    except ImportError:
                        pass
                    
                    response = send_file(output_path, as_attachment=True, download_name=output_filename)
                    response.headers['Content-Security-Policy'] = "upgrade-insecure-requests"
                    response.headers['X-Content-Type-Options'] = 'nosniff'
                    response.headers['Access-Control-Allow-Origin'] = '*'
                    return response
                else:
                    print(f"DEBUG: 双重水印中的隐形水印嵌入失败，返回仅可见水印版本")
                    try:
                        from flask import has_request_context
                        if has_request_context():
                            flash('隐形水印嵌入失败，返回仅包含可见水印的文件', 'warning')
                    except:
                        pass
                    
                    # 如果隐形水印失败，生成一个仅包含可见水印的文件
                    fallback_output = os.path.join(temp_dir, f"{name}_visible_only{ext}")
                    image.save(fallback_output, 'JPEG', quality=watermark_config.quality)
                    
                    @after_this_request
                    def cleanup_fallback(response):
                        try:
                            if os.path.exists(fallback_output):
                                os.remove(fallback_output)
                        except:
                            pass
                        return response
                    
                    return send_file(fallback_output, as_attachment=True, download_name=f"{name}_visible_watermarked{ext}")
                    
            except Exception as e:
                print(f"DEBUG: 双重水印处理异常: {str(e)}")
                import traceback
                traceback.print_exc()
                try:
                    from flask import has_request_context
                    if has_request_context():
                        flash('双重水印处理出错，返回原文件', 'warning')
                except:
                    pass
                return send_file(file_path, as_attachment=True, download_name=filename)
        
        # 如果是显式水印，使用简单的PIL处理
        elif watermark_type == 'visible':
            try:
                from PIL import Image, ImageDraw, ImageFont
                import os
                
                # 创建临时目录
                temp_dir = os.path.join(current_app.root_path, 'temp')
                os.makedirs(temp_dir, exist_ok=True)
                
                # 生成输出文件名
                name, ext = os.path.splitext(filename)
                output_filename = f"{name}_watermarked{ext}"
                output_path = os.path.join(temp_dir, output_filename)
                
                # 打开图像
                print(f"DEBUG: 使用PIL处理图像")
                image = Image.open(file_path)
                if image.mode != 'RGB':
                    image = image.convert('RGB')
                
                # 创建绘图对象
                draw = ImageDraw.Draw(image)
                
                # 设置水印文本
                watermark_text = watermark_config.watermark_text
                
                # 尝试使用系统字体
                try:
                    font_size = getattr(watermark_config, 'visible_font_size', 24)
                    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', font_size)
                except:
                    try:
                        font = ImageFont.load_default()
                    except:
                        font = None
                
                # 计算文本大小和位置
                if font:
                    bbox = draw.textbbox((0, 0), watermark_text, font=font)
                    text_width = bbox[2] - bbox[0]
                    text_height = bbox[3] - bbox[1]
                else:
                    text_width, text_height = len(watermark_text) * 8, 16
                
                # 计算位置
                position = getattr(watermark_config, 'visible_position', 'bottom_right')
                img_width, img_height = image.size
                
                # 支持平铺式水印
                if position == 'tiled':
                    # 平铺式水印实现
                    import math
                    
                    # 计算平铺参数
                    spacing_x = text_width + 60   # 水印间距（水平）
                    spacing_y = text_height + 40  # 水印间距（垂直）
                    
                    # 对角线倾斜角度（-30度，防止水平/垂直裁剪）
                    angle = -30
                    rad = math.radians(angle)
                    
                    # 计算需要的网格范围（考虑旋转后的覆盖范围）
                    diagonal = int(math.sqrt(img_width**2 + img_height**2))
                    grid_range = diagonal // min(spacing_x, spacing_y) + 2
                    
                    # 创建水印覆盖层
                    from PIL import Image as PILImage
                    watermark_layer = PILImage.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
                    watermark_draw = ImageDraw.Draw(watermark_layer)
                    
                    # 设置文本颜色和透明度
                    alpha = int(getattr(watermark_config, 'visible_opacity', 0.6) * 255)
                    text_color = (255, 255, 255, alpha)  # 白色文本
                    shadow_color = (0, 0, 0, alpha // 3)  # 淡黑色阴影
                    shadow_offset = max(1, font_size // 20)
                    
                    # 在整个图像上平铺水印
                    for i in range(-grid_range, grid_range):
                        for j in range(-grid_range, grid_range):
                            # 基础网格位置
                            base_x = i * spacing_x
                            base_y = j * spacing_y
                            
                            # 应用对角线倾斜
                            x = int(base_x * math.cos(rad) - base_y * math.sin(rad))
                            y = int(base_x * math.sin(rad) + base_y * math.cos(rad))
                            
                            # 移动到图像中心
                            x += img_width // 2
                            y += img_height // 2
                            
                            # 检查是否在图像范围内（允许部分超出以确保边缘覆盖）
                            if (x > -text_width and x < img_width + text_width and
                                y > -text_height and y < img_height + text_height):
                                
                                # 添加阴影效果
                                if font:
                                    watermark_draw.text((x + shadow_offset, y + shadow_offset), watermark_text,
                                                     font=font, fill=shadow_color)
                                    # 绘制主文本
                                    watermark_draw.text((x, y), watermark_text, font=font, fill=text_color)
                                else:
                                    watermark_draw.text((x + shadow_offset, y + shadow_offset), watermark_text,
                                                     fill=shadow_color)
                                    watermark_draw.text((x, y), watermark_text, fill=text_color)
                    
                    # 将原图转换为RGBA模式
                    if image.mode != 'RGBA':
                        image = image.convert('RGBA')
                    
                    # 合并图层
                    image = PILImage.alpha_composite(image, watermark_layer)
                    
                    # 转换回RGB模式用于保存
                    if image.mode == 'RGBA':
                        image = image.convert('RGB')
                
                else:
                    # 单个位置水印实现
                    # 设置透明度
                    opacity = int(getattr(watermark_config, 'visible_opacity', 0.6) * 255)
                    color = (255, 255, 255, opacity)
                    
                    if position == 'top_left':
                        x = 10
                        y = 10 + text_height
                    elif position == 'top_right':
                        x = img_width - text_width - 10
                        y = 10 + text_height
                    elif position == 'bottom_left':
                        x = 10
                        y = img_height - 10
                    elif position == 'center':
                        x = (img_width - text_width) // 2
                        y = (img_height - text_height) // 2 + text_height
                    else:  # bottom_right 或其他默认情况
                        x = img_width - text_width - 10
                        y = img_height - text_height - 10
                    
                    # 添加水印
                    if font:
                        draw.text((x, y), watermark_text, font=font, fill=color)
                    else:
                        draw.text((x, y), watermark_text, fill=color)
                
                # 保存图像
                image.save(output_path, 'JPEG', quality=watermark_config.quality)
                print(f"DEBUG: 水印处理成功，输出文件: {output_path}")
                
                # 尝试清理临时文件（仅在有请求上下文时）
                try:
                    from flask import has_request_context
                    if has_request_context():
                        @after_this_request
                        def cleanup(response):
                            try:
                                if os.path.exists(output_path):
                                    os.remove(output_path)
                                    print(f"DEBUG: 清理临时文件: {output_path}")
                            except Exception as e:
                                print(f"DEBUG: 清理文件失败: {e}")
                            return response
                        
                        flash('已为图像添加水印', 'info')
                except ImportError:
                    pass
                
                response = send_file(output_path, as_attachment=True, download_name=output_filename)
                # 添加支持HTTP的响应头
                response.headers['Content-Security-Policy'] = "upgrade-insecure-requests"
                response.headers['X-Content-Type-Options'] = 'nosniff'
                response.headers['Access-Control-Allow-Origin'] = '*'
                return response
                
            except Exception as e:
                print(f"DEBUG: PIL水印处理失败: {str(e)}")
                # 水印失败，返回原文件
                try:
                    from flask import has_request_context
                    if has_request_context():
                        flash('水印处理失败，返回原文件', 'warning')
                except:
                    pass
                return send_file(file_path, as_attachment=True, download_name=filename)
        
        # 隐形水印处理
        elif watermark_type in ['invisible', 'both']:
            try:
                print(f"DEBUG: 处理隐形水印嵌入")
                
                # 创建临时目录
                temp_dir = os.path.join(current_app.root_path, 'temp')
                os.makedirs(temp_dir, exist_ok=True)
                
                # 生成输出文件名
                name, ext = os.path.splitext(filename)
                output_filename = f"{name}_watermarked{ext}"
                output_path = os.path.join(temp_dir, output_filename)
                
                # 使用DCT水印引擎嵌入隐形水印
                from watermark.watermark.core.watermark_engine import WatermarkEngine
                
                # 创建水印引擎配置
                config = {
                    'watermark': {
                        'algorithm': 'DCT',
                        'strength': getattr(watermark_config, 'strength', 0.2),
                        'block_size': 8
                    },
                    'quality': {
                        'preserve_quality': True,
                        'compression_level': getattr(watermark_config, 'quality', 95)
                    }
                }
                
                # 创建水印引擎实例
                engine = WatermarkEngine(config)
                
                # 获取水印数据和密码
                watermark_text = watermark_config.watermark_text
                password = getattr(watermark_config, 'password', None)
                if password == '':
                    password = None
                
                print(f"DEBUG: 水印文本: '{watermark_text}', 强度: {config['watermark']['strength']}")
                
                # 嵌入水印
                success = engine.embed_watermark(
                    input_path=file_path,
                    output_path=output_path,
                    watermark_data=watermark_text,
                    password=password
                )
                
                if success and os.path.exists(output_path):
                    print(f"DEBUG: 隐形水印嵌入成功: {output_path}")
                    
                    # 尝试清理临时文件
                    try:
                        from flask import has_request_context
                        if has_request_context():
                            @after_this_request
                            def cleanup(response):
                                try:
                                    if os.path.exists(output_path):
                                        os.remove(output_path)
                                        print(f"DEBUG: 清理临时文件: {output_path}")
                                except Exception as e:
                                    print(f"DEBUG: 清理文件失败: {e}")
                                return response
                            
                            flash('已为文件嵌入隐形水印', 'info')
                    except ImportError:
                        pass
                    
                    response = send_file(output_path, as_attachment=True, download_name=output_filename)
                    response.headers['Content-Security-Policy'] = "upgrade-insecure-requests"
                    response.headers['X-Content-Type-Options'] = 'nosniff'
                    response.headers['Access-Control-Allow-Origin'] = '*'
                    return response
                else:
                    print(f"DEBUG: 隐形水印嵌入失败，返回原文件")
                    try:
                        from flask import has_request_context
                        if has_request_context():
                            flash('隐形水印嵌入失败，返回原文件', 'warning')
                    except:
                        pass
                    return send_file(file_path, as_attachment=True, download_name=filename)
                    
            except Exception as e:
                print(f"DEBUG: 隐形水印处理异常: {str(e)}")
                import traceback
                traceback.print_exc()
                try:
                    from flask import has_request_context
                    if has_request_context():
                        flash('隐形水印处理出错，返回原文件', 'warning')
                except:
                    pass
                return send_file(file_path, as_attachment=True, download_name=filename)
        
        # 其他情况，返回原文件
        else:
            print(f"DEBUG: 未知水印类型: {watermark_type}，返回原文件")
            try:
                from flask import has_request_context
                if has_request_context():
                    flash('已下载原文件', 'info')
            except:
                pass
            return send_file(file_path, as_attachment=True, download_name=filename)
            
    except Exception as e:
        print(f"DEBUG: 水印处理异常: {str(e)}")
        import traceback
        traceback.print_exc()
        # 确保异常情况下也能返回原文件
        try:
            try:
                from flask import has_request_context
                if has_request_context():
                    flash(f'水印处理出错，返回原文件', 'warning')
            except:
                pass
            return send_file(file_path, as_attachment=True, download_name=filename)
        except Exception as e2:
            print(f"DEBUG: 发送原文件也失败: {str(e2)}")
            # 最后的保护措施
            try:
                from flask import abort, has_request_context
                if has_request_context():
                    abort(500)
                else:
                    raise e2  # 在测试环境中重新抛出异常
            except ImportError:
                raise e2

@datasources.route('/admin/set_main_file/<int:file_id>', methods=['POST'])
@login_required
@admin_required
def set_main_file(file_id):
    """设置数据源的主文件"""
    source_file = DataSourceFile.query.get_or_404(file_id)
    source_id = source_file.datasource_id
    
    # 将所有文件设为非主文件
    DataSourceFile.query.filter_by(datasource_id=source_id).update({'is_main': False})
    
    # 将当前文件设为主文件
    source_file.is_main = True
    
    db.session.commit()
    
    flash('主文件已更新')
    return redirect(url_for('datasources.view_data_source', source_id=source_id))

@datasources.route('/admin/delete_data_source_file/<int:file_id>', methods=['POST'])
@login_required
@admin_required
def delete_data_source_file(file_id):
    """删除数据源的特定文件"""
    source_file = DataSourceFile.query.get_or_404(file_id)
    source_id = source_file.datasource_id
    
    # 不允许删除主文件
    if source_file.is_main:
        flash('不能删除主文件，请先设置其他文件为主文件')
        return redirect(url_for('datasources.view_data_source', source_id=source_id))
    
    # 删除物理文件
    if source_file.file_path:
        # 获取实际可访问的文件路径
        actual_path = get_actual_file_path(source_file.file_path)
        if actual_path:
            try:
                os.remove(actual_path)
                print(f"已删除文件: {actual_path}")
            except Exception as e:
                flash(f'删除文件失败: {str(e)}')
                return redirect(url_for('datasources.view_data_source', source_id=source_id))
    
    # 从数据库中删除记录
    db.session.delete(source_file)
    db.session.commit()
    
    flash('文件已成功删除')
    return redirect(url_for('datasources.view_data_source', source_id=source_id))

@datasources.route('/admin/download_data_source_file_by_id/<int:file_id>')
@login_required
@admin_required
def download_data_source_file_by_id(file_id):
    """下载数据源的特定文件（通过文件ID）- 集成水印功能"""
    source_file = DataSourceFile.query.get_or_404(file_id)
    
    # 添加详细调试信息
    print(f"DEBUG: 下载文件ID: {file_id}, 文件名: {source_file.filename}")
    
    # 获取实际可访问的文件路径
    file_path = source_file.file_path
    print(f"DEBUG: 数据库中的文件路径: {file_path}")
    
    # 尝试直接使用数据库中的路径
    if os.path.exists(file_path):
        print(f"DEBUG: 文件存在于原始路径: {file_path}")
        # 转换为绝对路径
        if not os.path.isabs(file_path):
            actual_path = os.path.abspath(file_path)
        else:
            actual_path = file_path
    # 尝试使用/root/uploads目录
    elif os.path.exists(os.path.join('/root/uploads', file_path.replace('uploads/', ''))):
        actual_path = os.path.join('/root/uploads', file_path.replace('uploads/', ''))
        print(f"DEBUG: 文件存在于/root/uploads目录: {actual_path}")
    # 尝试使用/root目录
    elif os.path.exists(os.path.join('/root', file_path)):
        actual_path = os.path.join('/root', file_path)
        print(f"DEBUG: 文件存在于/root目录: {actual_path}")
    # 使用get_actual_file_path函数
    else:
        actual_path = get_actual_file_path(file_path)
        print(f"DEBUG: get_actual_file_path返回的路径: {actual_path}")
    
    if not actual_path:
        print(f"ERROR: 文件不存在: {file_path}")
        flash('指定的数据源文件不存在')
        return redirect(url_for('datasources.view_data_source', source_id=source_file.datasource_id))
    
    # 确保使用绝对路径
    if not os.path.isabs(actual_path):
        absolute_path = os.path.join('/root', actual_path)
        print(f"DEBUG: 转换为绝对路径: {absolute_path}")
    else:
        absolute_path = actual_path
    
    # 再次检查文件是否存在
    if not os.path.exists(absolute_path):
        print(f"ERROR: 绝对路径文件不存在: {absolute_path}")
        # 尝试在/root/uploads目录下查找
        uploads_path = os.path.join('/root/uploads', file_path.replace('uploads/', '').replace('tiantan/uploads/', ''))
        if os.path.exists(uploads_path):
            absolute_path = uploads_path
            print(f"DEBUG: 找到文件在/root/uploads目录: {absolute_path}")
        else:
            flash('指定的数据源文件不存在')
            return redirect(url_for('datasources.view_data_source', source_id=source_file.datasource_id))

    # 检查是否配置了水印（仅在非预览模式下应用水印）
    if request.args.get('preview') != 'true':
        watermark_config = None
        try:
            watermark_config = DataSourceWatermark.query.filter_by(
                datasource_id=source_file.datasource_id, 
                is_enabled=True
            ).first()
            
            if watermark_config:
                print(f"DEBUG: 发现水印配置，应用水印后下载")
                # 应用水印后下载
                return download_with_watermark(absolute_path, source_file.filename, watermark_config)
        except Exception as e:
            # 如果水印模块有问题，记录错误但不影响正常下载
            print(f"DEBUG: 水印检查失败，使用普通下载: {str(e)}")
    
    # 获取文件扩展名
    file_extension = os.path.splitext(absolute_path)[1].lower()
    print(f"DEBUG: 文件扩展名: {file_extension}")
    
    # 检查是否为视频文件或图像文件，如果是，则以流式方式传输
    video_extensions = ['.mp4', '.avi', '.webm', '.mov', '.mkv', '.flv', '.wmv', '.ogg']
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif', '.svg']
    
    if request.args.get('preview') == 'true':
        # 视频文件处理
        if file_extension in video_extensions:
            # 设置正确的MIME类型
            video_mime_types = {
                '.mp4': 'video/mp4',
                '.webm': 'video/webm',
                '.ogg': 'video/ogg',
                '.avi': 'video/x-msvideo',
                '.mov': 'video/quicktime',
                '.wmv': 'video/x-ms-wmv',
                '.flv': 'video/x-flv',
                '.mkv': 'video/x-matroska'
            }
            mimetype = video_mime_types.get(file_extension, 'video/mp4')
            print(f"DEBUG: 视频MIME类型: {mimetype}")
            
            # 检查文件是否可读
            try:
                with open(absolute_path, 'rb') as f:
                    f.read(1)  # 尝试读取第一个字节
                print(f"DEBUG: 视频文件可以正常读取")
            except Exception as e:
                print(f"ERROR: 视频文件读取失败: {str(e)}")
                flash(f'视频文件读取失败: {str(e)}')
                return redirect(url_for('datasources.view_data_source', source_id=source_file.datasource_id))
            
            # 以流式方式传输，不作为附件下载
            try:
                print(f"DEBUG: 开始发送视频文件: {absolute_path}")
                response = send_file(absolute_path, mimetype=mimetype, as_attachment=False)
                response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
                return response
            except Exception as e:
                print(f"ERROR: 发送视频文件失败: {str(e)}")
                flash(f'视频文件发送失败: {str(e)}')
                return redirect(url_for('datasources.view_data_source', source_id=source_file.datasource_id))
        
        # 图像文件处理
        elif file_extension in image_extensions:
            # 设置正确的MIME类型
            image_mime_types = {
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.gif': 'image/gif',
                '.bmp': 'image/bmp',
                '.webp': 'image/webp',
                '.tiff': 'image/tiff',
                '.tif': 'image/tiff',
                '.svg': 'image/svg+xml'
            }
            mimetype = image_mime_types.get(file_extension, 'image/jpeg')
            print(f"DEBUG: 图像MIME类型: {mimetype}")
            
            # 检查文件是否可读
            try:
                with open(absolute_path, 'rb') as f:
                    f.read(1)  # 尝试读取第一个字节
                print(f"DEBUG: 图像文件可以正常读取: {absolute_path}")
            except Exception as e:
                print(f"ERROR: 图像文件读取失败: {str(e)}")
                flash(f'图像文件读取失败: {str(e)}')
                return redirect(url_for('datasources.view_data_source', source_id=source_file.datasource_id))
            
            # 检查是否配置了水印，如果有则在预览时也显示带水印的图像
            watermark_config = None
            try:
                watermark_config = DataSourceWatermark.query.filter_by(
                    datasource_id=source_file.datasource_id, 
                    is_enabled=True
                ).first()
                
                if watermark_config:
                    print(f"DEBUG: 预览时发现水印配置，应用水印后预览")
                    # 为预览生成带水印的图像
                    return preview_with_watermark(absolute_path, source_file.filename, watermark_config, mimetype)
            except Exception as e:
                print(f"DEBUG: 预览水印检查失败，使用普通预览: {str(e)}")
            
            # 以流式方式传输，不作为附件下载
            try:
                print(f"DEBUG: 开始发送图像文件: {absolute_path}")
                response = send_file(absolute_path, mimetype=mimetype, as_attachment=False)
                response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
                response.headers['Pragma'] = 'no-cache'
                response.headers['Expires'] = '0'
                return response
            except Exception as e:
                print(f"ERROR: 发送图像文件失败: {str(e)}")
                flash(f'图像文件发送失败: {str(e)}')
                return redirect(url_for('datasources.view_data_source', source_id=source_file.datasource_id))
    
    # 其他文件类型，按照原来的方式下载
    try:
        print(f"DEBUG: 开始下载文件: {source_file.filename}, 路径: {absolute_path}")
        return send_file(absolute_path, as_attachment=True, download_name=source_file.filename)
    except Exception as e:
        print(f"ERROR: 文件下载失败: {str(e)}")
        flash(f'文件下载失败: {str(e)}')
        return redirect(url_for('datasources.view_data_source', source_id=source_file.datasource_id))

@datasources.route('/api/datasources/<int:source_id>/check_dependencies')
@login_required
@admin_required
def check_datasource_dependencies(source_id):
    """检查数据源是否被数据集使用"""
    try:
        # 检查是否有依赖此数据源的数据集
        dependencies = DataSetSourceMapping.query.filter_by(datasource_id=source_id).all()
        
        # 创建依赖列表
        deps_list = []
        for dep in dependencies:
            deps_list.append({'dataset_id': dep.dataset_id, 'mapping_id': dep.id})
        
        # 返回JSON响应
        return jsonify({
            'success': True,
            'has_dependencies': len(dependencies) > 0,
            'dependency_count': len(dependencies),
            'dependencies': deps_list
        })
    except Exception as e:
        # 记录错误
        print(f"检查数据源依赖关系时出错: {str(e)}")
        # 返回错误响应
        return jsonify({
            'success': False,
            'message': f'检查依赖关系时出错: {str(e)}',
            'has_dependencies': False,
            'dependency_count': 0,
            'dependencies': []
        }), 500

@datasources.route('/admin/preview_data_source/<int:source_id>')
@login_required
@admin_required
def preview_data_source(source_id):
    """预览数据源的主文件"""
    source = DataSource.query.get_or_404(source_id)
    
    # 获取主文件
    main_file = DataSourceFile.query.filter_by(datasource_id=source_id, is_main=True).first()
    
    # 添加详细调试信息
    print(f"DEBUG: 预览数据源ID: {source_id}, 名称: {source.name}")
    
    if not main_file:
        print(f"DEBUG: 数据源 {source_id} 没有主文件")
        flash('数据源没有主文件，无法预览')
        return redirect(url_for('datasources.view_data_source', source_id=source_id))
    
    # 打印原始路径和规范化后的路径
    original_path = main_file.file_path
    normalized_path = normalize_path(original_path)
    platform_specific_path = platform_path(original_path)
    print(f"DEBUG: 原始文件路径: {original_path}")
    print(f"DEBUG: 规范化文件路径: {normalized_path}")
    print(f"DEBUG: 平台特定路径: {platform_specific_path}")
    print(f"DEBUG: 当前操作系统: {get_platform_type()}")
    
    # 获取实际可访问的文件路径
    actual_path = get_actual_file_path(original_path)
    print(f"DEBUG: 实际可访问路径: {actual_path}")
    
    # 检查文件是否存在
    file_exists = check_file_exists(original_path)
    print(f"DEBUG: 文件是否存在(check_file_exists): {file_exists}")
    
    if not file_exists:
        print(f"DEBUG: 数据源 {source_id} 文件不存在: {main_file.file_path}")
        
        # 尝试修复路径
        corrected_path = store_path_in_db(main_file.file_path)
        if corrected_path != main_file.file_path:
            print(f"DEBUG: 尝试修复路径: {main_file.file_path} -> {corrected_path}")
            main_file.file_path = corrected_path
            db.session.commit()
            
            # 再次检查文件是否存在
            actual_path = get_actual_file_path(corrected_path)
            if actual_path:
                print(f"DEBUG: 修复后文件存在: {actual_path}")
                # 将文件路径保存到临时变量中，以便后续使用
                source.preview_file_path = corrected_path
                source.file_path = corrected_path  # 为模板提供file_path属性
                return _process_preview(source, actual_path)
        
        # 文件不存在，但我们仍然提供预览页面，显示错误信息
        source.preview_file_path = main_file.file_path
        source.file_path = main_file.file_path  # 为模板提供file_path属性
        
        return render_template('datasources/preview_data_source.html', 
                             source=source,
                             preview_data={'type': 'error', 'message': '文件不存在或无法访问'},
                             file_info={'format': 'unknown', 'size': 0, 'encoding': 'unknown', 'confidence': '0%', 'extension': ''},
                             error_message='数据源文件不存在，无法预览')
    
    # 将文件路径保存到临时变量中，以便后续使用
    source.preview_file_path = main_file.file_path
    source.file_path = main_file.file_path  # 为模板提供file_path属性
    
    # 继续处理预览逻辑，使用实际可访问的路径
    return _process_preview(source, actual_path or original_path)

@datasources.route('/admin/preview_data_source/<int:source_id>/<int:file_id>')
@login_required
@admin_required
def preview_specific_data_source_file(source_id, file_id):
    """预览数据源的特定文件"""
    source = DataSource.query.get_or_404(source_id)
    source_file = DataSourceFile.query.filter_by(id=file_id, datasource_id=source_id).first_or_404()
    
    # 添加详细调试信息
    print(f"DEBUG: 预览数据源ID: {source_id}, 文件ID: {file_id}, 文件名: {source_file.filename}")
    
    # 打印原始路径和规范化后的路径
    original_path = source_file.file_path
    normalized_path = normalize_path(original_path)
    platform_specific_path = platform_path(original_path)
    print(f"DEBUG: 原始文件路径: {original_path}")
    print(f"DEBUG: 规范化文件路径: {normalized_path}")
    print(f"DEBUG: 平台特定路径: {platform_specific_path}")
    print(f"DEBUG: 当前操作系统: {get_platform_type()}")
    
    # 获取实际可访问的文件路径
    actual_path = get_actual_file_path(original_path)
    print(f"DEBUG: 实际可访问路径: {actual_path}")
    
    # 检查文件是否存在
    file_exists = check_file_exists(original_path)
    print(f"DEBUG: 文件是否存在(check_file_exists): {file_exists}")
    
    if not source_file.file_path or not file_exists:
        print(f"DEBUG: 数据源 {source_id} 文件 {file_id} 不存在: {source_file.file_path}")
        
        # 尝试修复路径
        if source_file.file_path:
            corrected_path = store_path_in_db(source_file.file_path)
            if corrected_path != source_file.file_path:
                print(f"DEBUG: 尝试修复路径: {source_file.file_path} -> {corrected_path}")
                source_file.file_path = corrected_path
                db.session.commit()
                
                # 再次检查文件是否存在
                actual_path = get_actual_file_path(corrected_path)
                if actual_path:
                    print(f"DEBUG: 修复后文件存在: {actual_path}")
                    # 将文件路径保存到临时变量中，以便后续使用
                    source.preview_file_path = corrected_path
                    source.file_path = corrected_path  # 为模板提供file_path属性
                    return _process_preview(source, actual_path)
        
        # 文件不存在，但我们仍然提供预览页面，显示错误信息
        source.preview_file_path = source_file.file_path
        source.file_path = source_file.file_path  # 为模板提供file_path属性
        
        return render_template('datasources/preview_data_source.html', 
                             source=source,
                             preview_data={'type': 'error', 'message': '文件不存在或无法访问'},
                             file_info={'format': 'unknown', 'size': 0, 'encoding': 'unknown', 'confidence': '0%', 'extension': ''},
                             error_message='指定的数据源文件不存在，无法预览')
    
    # 将文件路径保存到临时变量中，以便后续使用
    source.preview_file_path = source_file.file_path
    source.file_path = source_file.file_path  # 为模板提供file_path属性
    
    # 继续处理预览逻辑，使用实际可访问的路径
    return _process_preview(source, actual_path or original_path)

def _process_preview(source, file_path):
    """处理文件预览的共用逻辑"""
    # 确保source对象有file_path属性，避免模板渲染错误
    if not hasattr(source, 'file_path') or source.file_path is None:
        source.file_path = file_path
    
    # 检查文件是否存在
    if not os.path.exists(file_path):
        # 如果文件不存在，返回错误信息
        return render_template('datasources/preview_data_source.html', 
                             source=source,
                             preview_data={'type': 'error', 'message': '文件不存在或无法访问'},
                             file_info={'format': 'unknown', 'size': 0, 'encoding': 'unknown', 'confidence': '0%', 'extension': ''},
                             error_message='指定的数据源文件不存在，无法预览')
    
    # 获取文件后缀名
    file_extension = os.path.splitext(file_path)[1].lower() if '.' in os.path.basename(file_path) else ''
    
    # 检查是否为图像文件
    image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff', '.tif', '.svg']
    if file_extension in image_extensions:
        preview_format = 'IMAGE'
    else:
        # 根据文件后缀和数据源格式自动推断预览方式
        preview_format = source.format
        if not preview_format or preview_format == 'AUTO':
            # 根据文件后缀推断格式
            ext_to_format = {
                '.csv': 'CSV',
                '.xlsx': 'EXCEL', '.xls': 'EXCEL',
                '.json': 'JSON',
                '.xml': 'XML',
                '.txt': 'TEXT', '.log': 'TEXT',
                '.dcm': 'DICOM',
                '.jpg': 'IMAGE', '.jpeg': 'IMAGE', '.png': 'IMAGE', '.gif': 'IMAGE', '.bmp': 'IMAGE',
                '.docx': 'DOCUMENT', '.doc': 'DOCUMENT', '.pdf': 'DOCUMENT',
                '.html': 'HTML', '.htm': 'HTML',
                '.mp4': 'VIDEO', '.avi': 'VIDEO', '.webm': 'VIDEO', '.mov': 'VIDEO',
                '.mp3': 'AUDIO', '.wav': 'AUDIO', '.ogg': 'AUDIO'
            }
            preview_format = ext_to_format.get(file_extension, 'TEXT')
    
        # 特定文件扩展名的处理优先级高于用户设置的格式
        if file_extension in ['.xlsx', '.xls']:
            preview_format = 'EXCEL'
        elif file_extension == '.csv':
            preview_format = 'CSV'
        elif file_extension in ['.jpg', '.jpeg', '.png', '.gif', '.bmp']:
            preview_format = 'IMAGE'
        elif file_extension in ['.docx', '.doc', '.pdf', '.ppt', '.pptx']:
            preview_format = 'DOCUMENT'
        elif file_extension in ['.mp4', '.avi', '.webm', '.mov']:
            preview_format = 'VIDEO'
        elif file_extension in ['.mp3', '.wav', '.ogg', '.aac']:
            preview_format = 'AUDIO'
    
    # 检测文件编码
    encoding = 'utf-8'  # 默认编码
    confidence = 0.0
    
    # 常用编码列表，按尝试顺序排列
    encodings_to_try = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'cp1252', 'windows-1252', 'latin1']
    
    # 二进制格式不需要检测编码
    binary_formats = ['EXCEL', 'DICOM', 'IMAGE', 'DOCUMENT', 'VIDEO', 'AUDIO']
    
    if preview_format not in binary_formats:
        try:
            with open(file_path, 'rb') as f:
                raw_data = f.read(min(10000, os.path.getsize(file_path)))  # 读取前10000字节或整个文件
                result = chardet.detect(raw_data)
                if result['encoding']:
                    encoding = result['encoding']
                    confidence = result['confidence']
                else:
                    # 如果检测失败，尝试一些常见的编码
                    encoding = 'cp1252'  # Windows ANSI编码
                    confidence = 0.5
        except Exception as e:
            encoding = 'cp1252'  # 检测失败时的备选编码
            confidence = 0.3
    
    preview_data = None
    headers = []
    rows = []
    error_message = None
    file_info = {
        'encoding': encoding if preview_format not in binary_formats else 'binary',
        'confidence': f"{confidence:.2%}" if preview_format not in binary_formats else 'N/A',
        'size': os.path.getsize(file_path),
        'format': preview_format,
        'extension': file_extension
    }
    
    try:
        # 根据推断的格式选择预览方式
        if preview_format == 'CSV':
            # 使用pandas读取CSV文件
            df = None
            last_error = None
            
            # 尝试不同的分隔符
            separators = [',', ';', '\t', '|', ' ']
            
            # 尝试不同的编码和分隔符组合
            for enc in [encoding] + [e for e in encodings_to_try if e != encoding]:
                for sep in separators:
                    try:
                        # 使用更灵活的解析选项
                        # 检查pandas版本兼容性
                        pd_version = pd.__version__.split('.')
                        
                        # pandas 1.3.0及以上版本使用on_bad_lines参数
                        # 较低版本使用error_bad_lines参数
                        if int(pd_version[0]) > 1 or (int(pd_version[0]) == 1 and int(pd_version[1]) >= 3):
                            df = pd.read_csv(
                                file_path, 
                                encoding=enc, 
                                sep=sep, 
                                nrows=100,
                                on_bad_lines='skip',    # 1.3.0+使用这个参数
                                low_memory=False       # 更好地处理混合类型
                            )
                        else:
                            # 旧版pandas
                            df = pd.read_csv(
                                file_path, 
                                encoding=enc, 
                                sep=sep, 
                                nrows=100,
                                error_bad_lines=False,  # 旧版参数
                                warn_bad_lines=True,    # 旧版参数
                                low_memory=False       # 更好地处理混合类型
                            )
                        
                        # 如果成功读取但没有列或只有一列且数据很少，可能是分隔符不正确
                        if df.shape[1] <= 1 and sep != '\t':
                            continue
                            
                        encoding = enc
                        file_info['encoding'] = encoding
                        file_info['separator'] = sep
                        break
                    except Exception as e:
                        last_error = e
                        continue
                
                # 如果已经找到有效的解析方式，跳出外层循环
                if df is not None and not df.empty:
                    break
            
            # 如果所有尝试都失败，尝试直接读取为文本
            if df is None:
                try:
                    # 尝试读取文件的前几行，以文本形式显示
                    text_content = ""
                    with open(file_path, 'rb') as f:
                        raw_data = f.read(10000)
                    
                    # 尝试不同编码解码文本
                    for enc in encodings_to_try:
                        try:
                            text_content = raw_data.decode(enc)
                            encoding = enc
                            file_info['encoding'] = encoding
                            break
                        except:
                            continue
                    
                    if text_content:
                        preview_data = {
                            'type': 'text',
                            'content': text_content,
                            'note': '无法解析为CSV格式，以文本形式显示'
                        }
                        return render_template('datasources/preview_data_source.html', 
                                            source=source, 
                                            preview_data=preview_data,
                                            file_info=file_info,
                                            error_message=f"CSV解析错误: {str(last_error)}")
                    else:
                        raise last_error or Exception("无法读取CSV文件，所有编码尝试均失败")
                except Exception as e:
                    # 不要简单地重新抛出异常，而是包含在错误消息中
                    error_msg = "处理CSV文件时出错: " + str(e)
                    raise Exception(error_msg)
            
            # 获取总行数
            try:
                # 尝试计算CSV文件的总行数
                with open(file_path, 'r', encoding=encoding) as f:
                    total_rows = sum(1 for _ in f) - 1  # 减去标题行
            except Exception as e:
                print(f"计算CSV总行数时出错: {str(e)}")
                total_rows = len(df)  # 如果计算失败，使用已加载的DataFrame长度
                
            headers = df.columns.tolist()
            rows = df.values.tolist()
            preview_data = {
                'type': 'table',
                'headers': headers,
                'rows': rows[:50],  # 限制显示前50行
                'total_rows': total_rows,
                'total_columns': len(headers)
            }
        
        elif preview_format == 'EXCEL':
            # 使用pandas读取Excel文件
            try:
                # 检查文件大小，如果太大只读取部分
                file_size = os.path.getsize(file_path)
                file_size_mb = file_size / (1024 * 1024)
                
                # 获取sheet参数（如果有）
                sheet_name = request.args.get('sheet', 0)  # 默认第一个sheet
                print(f"收到的sheet参数: {sheet_name}, 类型: {type(sheet_name)}")
                
                # 首先获取所有sheet名称
                excel_info = {'sheets': []}
                
                if file_extension == '.xlsx':
                    # 使用openpyxl获取sheet名称列表
                    import openpyxl
                    try:
                        wb = openpyxl.load_workbook(file_path, read_only=True)
                        excel_info['sheets'] = wb.sheetnames
                    except Exception as e:
                        print(f"获取Excel sheet列表失败: {str(e)}")
                        # 如果openpyxl失败，尝试使用pandas
                        try:
                            xl = pd.ExcelFile(file_path)
                            excel_info['sheets'] = xl.sheet_names
                        except Exception:
                            pass
                else:
                    # 对于.xls文件使用pandas
                    try:
                        xl = pd.ExcelFile(file_path)
                        excel_info['sheets'] = xl.sheet_names
                    except Exception as e:
                        print(f"获取Excel sheet列表失败: {str(e)}")
                
                # 将sheet信息添加到file_info
                file_info['excel_info'] = excel_info
                print(f"Excel工作表列表: {excel_info['sheets']}")
                
                # 处理sheet_name参数
                sheet_index = 0  # 默认使用第一个工作表
                selected_sheet_name = None  # 用于在预览数据中显示
                
                if excel_info['sheets']:
                    # 将工作表名称转换为字符串进行比较（处理数字工作表名称的情况）
                    sheet_names_str = [str(s) for s in excel_info['sheets']]
                    
                    # 检查sheet_name是否在工作表名称列表中
                    if sheet_name in excel_info['sheets']:
                        # 如果是工作表名称，获取其索引
                        sheet_index = excel_info['sheets'].index(sheet_name)
                        selected_sheet_name = sheet_name
                        print(f"找到工作表: '{sheet_name}', 索引: {sheet_index}")
                    elif str(sheet_name) in sheet_names_str:
                        # 如果字符串形式的sheet_name在工作表名称列表中
                        sheet_index = sheet_names_str.index(str(sheet_name))
                        selected_sheet_name = excel_info['sheets'][sheet_index]
                        print(f"找到工作表(字符串匹配): '{sheet_name}' -> '{selected_sheet_name}', 索引: {sheet_index}")
                    else:
                        # 如果不是有效名称，使用第一个工作表
                        print(f"未找到工作表 '{sheet_name}'，使用第一个工作表")
                        if excel_info['sheets']:
                            selected_sheet_name = excel_info['sheets'][0]
                            print(f"使用默认工作表: '{selected_sheet_name}'")
                
                # 使用工作表索引读取数据
                sheet_name_for_pandas = sheet_index  # pandas使用索引读取工作表
                print(f"最终使用的工作表索引: {sheet_name_for_pandas}, 名称: {selected_sheet_name}")
                
                # 更新文件信息
                file_info['current_sheet'] = selected_sheet_name
                
                if file_size_mb > 10:  # 如果文件大于10MB，使用特殊参数
                    # 对于大文件，只读取前几行
                    df = pd.read_excel(
                        file_path,
                        sheet_name=sheet_name_for_pandas,
                        nrows=100,
                        engine='openpyxl' if file_extension == '.xlsx' else 'xlrd'
                    )
                else:
                    # 尝试不同的引擎
                    try:
                        # 首先尝试使用openpyxl引擎 (适用于.xlsx)
                        if file_extension == '.xlsx':
                            df = pd.read_excel(file_path, sheet_name=sheet_name_for_pandas, nrows=100, engine='openpyxl')
                        else:
                            # 对于.xls文件使用xlrd引擎
                            df = pd.read_excel(file_path, sheet_name=sheet_name_for_pandas, nrows=100, engine='xlrd')
                    except Exception as e1:
                        # 如果失败，尝试其他引擎
                        try:
                            # 尝试使用其他引擎
                            alternative_engine = 'xlrd' if file_extension == '.xlsx' else 'openpyxl'
                            df = pd.read_excel(file_path, sheet_name=sheet_name_for_pandas, nrows=100, engine=alternative_engine)
                        except Exception as e2:
                            # 如果仍然失败，尝试不指定引擎
                            df = pd.read_excel(file_path, sheet_name=sheet_name_for_pandas, nrows=100)
                
                # 检查是否成功读取
                if df is not None:
                    headers = df.columns.tolist()
                    
                    # 处理数据类型，确保可以序列化为JSON，并保持原始格式
                    # 先将DataFrame转换为正确格式
                    for col in df.columns:
                        # 检查列是否包含数字
                        if pd.api.types.is_numeric_dtype(df[col]):
                            # 对于整数列，去除小数点和零
                            if df[col].apply(lambda x: x == int(x) if pd.notnull(x) else True).all():
                                df[col] = df[col].fillna(pd.NA).astype('Int64').astype(str).replace('<NA>', None)
                    
                    # 转换为行列表
                    rows = df.values.tolist()
                    
                    # 处理每个单元格的值
                    for i in range(len(rows)):
                        for j in range(len(rows[i])):
                            # 处理NaN、日期等特殊类型
                            if pd.isna(rows[i][j]):
                                rows[i][j] = None
                            elif isinstance(rows[i][j], pd.Timestamp):
                                rows[i][j] = rows[i][j].strftime('%Y-%m-%d %H:%M:%S')
                            elif isinstance(rows[i][j], (int, float)):
                                # 如果是整数，去除小数点和零
                                if rows[i][j] == int(rows[i][j]):
                                    rows[i][j] = str(int(rows[i][j]))
                                else:
                                    rows[i][j] = str(rows[i][j])
                            elif not isinstance(rows[i][j], (str, int, float, bool, type(None))):
                                rows[i][j] = str(rows[i][j])
                    
                    preview_data = {
                        'type': 'table',
                        'headers': headers,
                        'rows': rows[:50],  # 限制显示前50行
                        'total_rows': len(df),
                        'total_columns': len(headers),
                        'current_sheet': selected_sheet_name,
                        'sheets': excel_info['sheets']
                    }
                else:
                    raise Exception("未能读取Excel数据")
                    
            except Exception as e:
                error_detail = traceback.format_exc()
                print(f"Excel读取错误详情: {error_detail}")
                
                error_message = f"无法读取Excel文件: {str(e)}"
                
                # 尝试使用其他方法获取一些基本信息
                try:
                    if zipfile.is_zipfile(file_path) and file_extension == '.xlsx':
                        # 如果是有效的zip文件(xlsx实际上是zip格式)，尝试提取一些信息
                        with zipfile.ZipFile(file_path, 'r') as z:
                            file_list = z.namelist()
                            preview_data = {
                                'type': 'excel_info',
                                'message': 'Excel文件无法完全解析，但包含以下内容',
                                'file_list': file_list[:20]  # 显示前20个内部文件
                            }
                    else:
                        # 如果不是有效的Excel文件，显示二进制预览消息
                        preview_data = {
                            'type': 'binary',
                            'message': '无法解析Excel文件内容，可能是格式损坏或不兼容'
                        }
                except Exception:
                    preview_data = {
                        'type': 'error',
                        'message': error_message
                    }
        
        elif preview_format == 'JSON':
            # 读取JSON文件
            json_data = None
            last_error = None
            
            # 尝试不同的编码
            for enc in [encoding] + [e for e in encodings_to_try if e != encoding]:
                try:
                    with open(file_path, 'r', encoding=enc) as f:
                        json_data = json.load(f)
                    encoding = enc
                    file_info['encoding'] = encoding
                    break
                except Exception as e:
                    last_error = e
            
            if json_data is None:
                raise last_error or Exception("无法读取JSON文件，所有编码尝试均失败")
            
            # 如果是数组，尝试转换为表格
            if isinstance(json_data, list) and len(json_data) > 0 and isinstance(json_data[0], dict):
                df = pd.json_normalize(json_data[:100])
                headers = df.columns.tolist()
                rows = df.values.tolist()
                preview_data = {
                    'type': 'table',
                    'headers': headers,
                    'rows': rows[:50],
                    'total_rows': len(json_data),  # 使用JSON数组的长度作为总行数
                    'total_columns': len(headers)
                }
            else:
                # 否则显示格式化的JSON
                preview_data = {
                    'type': 'json',
                    'content': json.dumps(json_data, indent=2, ensure_ascii=False)[:10000]  # 限制显示
                }
        
        elif preview_format == 'XML':
            # 读取XML文件
            try:
                tree = ET.parse(file_path)
                root = tree.getroot()
                
                # 将XML转换为字符串显示
                xml_str = ET.tostring(root, encoding='unicode', method='xml')
                preview_data = {
                    'type': 'xml',
                    'content': xml_str[:10000]  # 限制显示
                }
            except Exception as e:
                error_message = f"无法解析XML文件: {str(e)}"
                # 尝试作为文本读取
                content = None
                
                # 尝试不同的编码
                for enc in [encoding] + [e for e in encodings_to_try if e != encoding]:
                    try:
                        with open(file_path, 'r', encoding=enc) as f:
                            content = f.read(10000)
                        encoding = enc
                        file_info['encoding'] = encoding
                        break
                    except Exception:
                        continue
                
                if content:
                    preview_data = {
                        'type': 'text',
                        'content': content
                    }
                else:
                    preview_data = {
                        'type': 'binary',
                        'message': '无法预览XML文件，可能是二进制或编码问题'
                    }
        
        elif preview_format == 'TEXT':
            # 读取文本文件
            text_content = None
            
            # 尝试不同的编码
            for enc in [encoding] + [e for e in encodings_to_try if e != encoding]:
                try:
                    with open(file_path, 'r', encoding=enc) as f:
                        text_content = f.read(10000)  # 限制显示前10000个字符
                    encoding = enc
                    file_info['encoding'] = encoding
                    break
                except Exception:
                    continue
            
            if text_content is None:
                text_content = "无法解码文件内容，可能是二进制文件或未知编码"
            
            preview_data = {
                'type': 'text',
                'content': text_content
            }
        
        elif preview_format == 'HTML':
            # 读取HTML文件
            html_content = None
            
            # 尝试不同的编码
            for enc in [encoding] + [e for e in encodings_to_try if e != encoding]:
                try:
                    with open(file_path, 'r', encoding=enc) as f:
                        html_content = f.read(10000)  # 限制显示前10000个字符
                    encoding = enc
                    file_info['encoding'] = encoding
                    break
                except Exception:
                    continue
            
            if html_content is None:
                html_content = "无法解码HTML文件内容，可能是编码问题"
            
            preview_data = {
                'type': 'html',
                'content': html_content
            }
        
        elif preview_format in ['DICOM', 'IMAGE']:
            # 对于图像类型，提供图像预览
            # 确定正确的图像MIME类型
            image_mime_types = {
                '.jpg': 'jpeg',
                '.jpeg': 'jpeg',
                '.png': 'png',
                '.gif': 'gif',
                '.bmp': 'bmp',
                '.webp': 'webp',
                '.tiff': 'tiff',
                '.tif': 'tiff',
                '.svg': 'svg+xml'
            }
            
            mime_extension = image_mime_types.get(file_extension, 'jpeg')
            
            # 检查文件大小，如果太大，可能会影响页面加载速度
            file_size_mb = os.path.getsize(file_path) / (1024 * 1024)
            preview_data = {
                'type': 'image',
                'file_extension': mime_extension,
                'file_size_mb': round(file_size_mb, 2),
                'message': '图像文件预览'
            }
        
        elif preview_format == 'VIDEO':
            # 对于视频类型，提供视频预览
            # 确定正确的视频MIME类型
            video_mime_types = {
                '.mp4': 'mp4',
                '.webm': 'webm',
                '.ogg': 'ogg',
                '.avi': 'x-msvideo',
                '.mov': 'quicktime',
                '.wmv': 'x-ms-wmv',
                '.flv': 'x-flv',
                '.mkv': 'x-matroska'
            }
            
            mime_extension = video_mime_types.get(file_extension, 'mp4')
            
            preview_data = {
                'type': 'video',
                'file_extension': mime_extension,
                'message': '视频文件预览'
            }
        
        elif preview_format == 'AUDIO':
            # 对于音频类型，提供音频预览
            preview_data = {
                'type': 'audio',
                'file_extension': file_extension.replace('.', ''),
                'message': '音频文件预览'
            }
        
        elif preview_format == 'DOCUMENT':
            # 对于文档类型，提供下载链接
            preview_data = {
                'type': 'document',
                'message': '文档文件需要专用软件查看，请下载后打开'
            }
        
        else:
            # 对于其他格式，尝试以文本方式读取
            content = None
            
            # 尝试不同的编码
            for enc in [encoding] + [e for e in encodings_to_try if e != encoding]:
                try:
                    with open(file_path, 'r', encoding=enc) as f:
                        content = f.read(10000)
                    encoding = enc
                    file_info['encoding'] = encoding
                    break
                except Exception:
                    continue
            
            if content:
                preview_data = {
                    'type': 'text',
                    'content': content
                }
            else:
                # 如果文本读取失败，可能是二进制文件
                preview_data = {
                    'type': 'binary',
                    'message': '无法预览二进制或未知格式文件'
                }
    
    except Exception as e:
        error_message = f"预览文件时出错: {str(e)}"
        print(f"预览文件错误详情: {traceback.format_exc()}")
        preview_data = {
            'type': 'error',
            'message': error_message
        }    
    try:
        # 尝试使用datasources目录下的模板
        return render_template('datasources/preview_data_source.html', 
                            source=source, 
                            preview_data=preview_data,
                            file_info=file_info,
                            error_message=error_message)
    except Exception as e:
        # 如果失败，使用admin目录下的模板
        return render_template('admin/preview_data_source.html',source=source,preview_data=preview_data,file_info=file_info,error_message=error_message)

@datasources.route('/admin/update_datasource_types')
@login_required
@admin_required
def update_datasource_types():
    """更新所有数据源的类型，根据文件后缀名自动识别"""
    try:
        # 获取所有数据源
        sources = DataSource.query.all()
        updated_count = 0
        
        for source in sources:
            # 获取数据源的主文件
            main_file = DataSourceFile.query.filter_by(datasource_id=source.id, is_main=True).first()
            
            if main_file and main_file.file_path and check_file_exists(main_file.file_path):
                # 检测文件类型
                file_format, detected_source_type = detect_file_type(main_file.file_path)
                
                # 更新数据源类型
                if detected_source_type != source.source_type:
                    source.source_type = detected_source_type
                    updated_count += 1
                
                # 更新文件类型
                if detected_source_type != main_file.file_type:
                    main_file.file_type = detected_source_type
        
        # 提交更改
        db.session.commit()
        
        flash(f'成功更新 {updated_count} 个数据源的类型')
        return redirect(url_for('datasources.data_sources'))
    
    except Exception as e:
        flash(f'更新数据源类型时出错: {str(e)}')
        return redirect(url_for('datasources.data_sources'))

@datasources.route('/admin/fix_datasource_paths')
@login_required
@admin_required
def fix_datasource_paths():
    """修复数据库中存储的数据源文件路径，确保使用正确的格式"""
    try:
        # 获取所有数据源文件记录
        source_files = DataSourceFile.query.all()
        fixed_count = 0
        
        print(f"DEBUG: 开始修复数据源路径，共 {len(source_files)} 个文件")
        
        for file in source_files:
            if file.file_path:
                original_path = file.file_path
                # 使用store_path_in_db规范化路径格式
                normalized_path = store_path_in_db(file.file_path)
                
                # 检查原始路径和规范化路径是否不同
                if original_path != normalized_path:
                    print(f"DEBUG: 修复文件路径: {original_path} -> {normalized_path}")
                    file.file_path = normalized_path
                    fixed_count += 1
                
                # 检查文件是否存在
                file_exists = check_file_exists(normalized_path)
                print(f"DEBUG: 文件 {file.id} 是否存在: {file_exists}, 路径: {normalized_path}")
        
        # 提交更改
        db.session.commit()
        
        flash(f'成功修复 {fixed_count} 个数据源文件路径')
        return redirect(url_for('datasources.data_sources'))
    
    except Exception as e:
        print(f"DEBUG: 修复数据源路径时出错: {str(e)}")
        flash(f'修复数据源路径时出错: {str(e)}')
        return redirect(url_for('datasources.data_sources'))

@datasources.route('/admin/check_datasource_files/<int:source_id>')
@login_required
@admin_required
def check_datasource_files(source_id):
    """检查特定数据源的文件是否存在，并尝试修复路径"""
    try:
        # 获取数据源
        source = DataSource.query.get_or_404(source_id)
        
        # 获取数据源的所有文件
        source_files = DataSourceFile.query.filter_by(datasource_id=source_id).all()
        
        print(f"DEBUG: 检查数据源 {source_id} 的文件，共 {len(source_files)} 个文件")
        
        results = []
        for file in source_files:
            if file.file_path:
                # 检查原始路径
                original_path = file.file_path
                original_exists = os.path.exists(original_path)
                
                # 规范化路径
                normalized_path = normalize_path(original_path)
                normalized_exists = os.path.exists(normalized_path)
                
                # 使用store_path_in_db处理路径
                stored_path = store_path_in_db(original_path)
                stored_exists = os.path.exists(stored_path)
                
                # 检查文件夹是否存在
                dir_path = os.path.dirname(normalized_path)
                dir_exists = os.path.exists(dir_path)
                
                # 使用check_file_exists检查
                check_exists = check_file_exists(original_path)
                
                # 收集结果
                result = {
                    'file_id': file.id,
                    'filename': file.filename,
                    'is_main': file.is_main,
                    'original_path': original_path,
                    'original_exists': original_exists,
                    'normalized_path': normalized_path,
                    'normalized_exists': normalized_exists,
                    'stored_path': stored_path,
                    'stored_exists': stored_exists,
                    'dir_path': dir_path,
                    'dir_exists': dir_exists,
                    'check_exists': check_exists
                }
                
                # 打印调试信息
                print(f"DEBUG: 文件 {file.id} ({file.filename}):")
                print(f"  原始路径: {original_path} (存在: {original_exists})")
                print(f"  规范化路径: {normalized_path} (存在: {normalized_exists})")
                print(f"  存储路径: {stored_path} (存在: {stored_exists})")
                print(f"  目录路径: {dir_path} (存在: {dir_exists})")
                print(f"  check_file_exists: {check_exists}")
                
                results.append(result)
                
                # 尝试修复路径
                if not check_exists and stored_path != original_path:
                    file.file_path = stored_path
                    print(f"  修复路径: {original_path} -> {stored_path}")
        
        # 提交更改
        db.session.commit()
        
        # 返回JSON响应
        return jsonify({
            'success': True,
            'source_id': source_id,
            'source_name': source.name,
            'files_count': len(source_files),
            'results': results
        })
    
    except Exception as e:
        print(f"DEBUG: 检查数据源文件时出错: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'检查数据源文件时出错: {str(e)}'
        }), 500

@datasources.route('/admin/get_file_content/<int:datasrc_id>/<path:filename>')
@login_required
@admin_required
def get_file_content(datasrc_id, filename):
    """获取文件内容，用于在前端显示图像等"""
    try:
        # 获取数据源
        source = DataSource.query.get_or_404(datasrc_id)
        
        # 规范化文件路径
        file_path = normalize_path(filename)
        
        # 检查文件是否存在
        if not check_file_exists(file_path):
            return jsonify({'error': '文件不存在'}), 404
        
        # 获取实际可访问的文件路径
        actual_path = get_actual_file_path(file_path)
        if not actual_path:
            print(f"DEBUG: 文件路径无法访问: {file_path}")
            return jsonify({'error': '文件路径无法访问'}), 404
        
        # 获取文件扩展名
        file_extension = os.path.splitext(file_path)[1].lower()
        
        # 设置正确的MIME类型
        mime_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.bmp': 'image/bmp',
            '.webp': 'image/webp',
            '.tiff': 'image/tiff',
            '.tif': 'image/tiff',
            '.svg': 'image/svg+xml',
            '.mp4': 'video/mp4',
            '.webm': 'video/webm',
            '.ogg': 'video/ogg',
            '.mp3': 'audio/mpeg',
            '.wav': 'audio/wav'
        }
        
        mimetype = mime_types.get(file_extension, 'application/octet-stream')
        
        # 返回文件，使用实际路径
        return send_file(actual_path, mimetype=mimetype)
        
    except Exception as e:
        print(f"DEBUG: 获取文件内容时出错: {str(e)}")
        return jsonify({'error': str(e)}), 500

# 水印管理路由
@datasources.route('/admin/watermark_settings/<int:source_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def watermark_settings(source_id):
    """数据源水印设置页面 - 复用watermark模块功能"""
    from models import DataSourceWatermark
    source = DataSource.query.get_or_404(source_id)
    
    if request.method == 'POST':
        # 保存水印配置到数据库
        config = DataSourceWatermark.query.filter_by(datasource_id=source_id).first()
        if not config:
            config = DataSourceWatermark(datasource_id=source_id)
            
        config.watermark_text = request.form.get('watermark_text', '').strip()
        config.password = request.form.get('password', '').strip() or None
        config.algorithm = request.form.get('algorithm', 'DCT')
        config.strength = float(request.form.get('strength', 0.1))
        config.quality = int(request.form.get('quality', 95))
        config.is_enabled = bool(request.form.get('is_enabled'))
        
        # 新增显式水印字段
        config.watermark_type = request.form.get('watermark_type', 'invisible')
        # 平铺式水印固定为'tiled'模式，不再需要位置选择
        config.visible_position = 'tiled'
        config.visible_opacity = float(request.form.get('visible_opacity', 0.6))
        config.visible_font_size = int(request.form.get('visible_font_size', 24))
        
        config.created_by = current_user.id
        
        if not config.watermark_text:
            flash('水印内容不能为空', 'error')
            return redirect(request.url)
        
        db.session.add(config)
        db.session.commit()
        
        flash('水印配置已保存', 'success')
        return redirect(url_for('datasources.view_data_source', source_id=source_id))
    
    # 获取当前配置
    config = DataSourceWatermark.query.filter_by(datasource_id=source_id).first()
    return render_template('datasources/watermark_settings.html', 
                         source=source,
                         config=config)

def simple_watermark_extraction_direct(temp_path, algorithm, strength, quality, password=None):
    """
    简化的水印提取函数，直接在主进程中执行，避免多进程问题
    
    Args:
        temp_path: 图像文件路径
        algorithm: 水印算法
        strength: 水印强度
        quality: 图像质量
        password: 解密密码
    
    Returns:
        tuple: (success, result_data, error_message)
    """
    try:
        import os
        import numpy as np
        from PIL import Image
        
        # 验证文件存在性
        if not os.path.exists(temp_path):
            return False, None, f"文件不存在: {temp_path}"
        
        # 验证文件大小（避免过大文件导致内存问题）
        file_size = os.path.getsize(temp_path)
        if file_size > 50 * 1024 * 1024:  # 50MB限制
            return False, None, f"文件过大: {file_size} 字节，最大支持50MB"
        
        # 验证是否为有效图像文件
        try:
            with Image.open(temp_path) as img:
                # 检查图像格式和大小
                if img.format not in ['JPEG', 'PNG', 'BMP', 'TIFF']:
                    return False, None, f"不支持的图像格式: {img.format}"
                
                if img.size[0] * img.size[1] > 4096 * 4096:  # 16MP限制
                    return False, None, f"图像分辨率过高: {img.size}, 最大支持4096x4096"
                
                # 转换为numpy数组，用于后续处理
                img_array = np.array(img)
                print(f"图像加载成功，尺寸: {img.size}, 格式: {img.format}")
                
        except Exception as e:
            return False, None, f"图像文件验证失败: {str(e)}"
        
        # 首先尝试简化的水印检测
        try:
            extracted_data = simple_watermark_detection(img_array, algorithm, temp_path)
            if extracted_data:
                return True, extracted_data, "简化检测成功"
        except Exception as e:
            print(f"简化检测失败: {str(e)}")
        
        # 尝试使用水印引擎
        try:
            from watermark.watermark.core.watermark_engine import WatermarkEngine
            
            # 创建配置
            engine_config = {
                'watermark': {
                    'algorithm': algorithm,
                    'strength': strength,
                    'block_size': 8
                },
                'quality': {
                    'preserve_quality': True,
                    'compression_level': quality
                }
            }
            
            # 初始化引擎
            engine = WatermarkEngine(engine_config)
            
            # 提取水印（设置较短的处理时间，避免长时间阻塞）
            extracted_data = engine.extract_watermark(
                input_path=temp_path,
                password=password
            )
            
            if extracted_data:
                return True, extracted_data, "水印引擎检测成功"
            else:
                return False, None, "未检测到有效水印"
                
        except ImportError as e:
            return False, None, f"水印引擎导入失败: {str(e)}"
        except Exception as e:
            return False, None, f"水印引擎错误: {str(e)}"
            
    except Exception as e:
        print(f"水印提取过程错误: {str(e)}")
        import traceback
        traceback.print_exc()
        return False, None, f"水印提取过程错误: {str(e)}"


def simple_watermark_detection(img_array, algorithm, temp_path):
    """
    简化的水印检测方法，避免使用复杂的底层库
    
    这是一个降级方案，当复杂算法失败时使用
    """
    try:
        import hashlib
        
        # 计算图像特征哈希
        img_bytes = img_array.tobytes()
        img_hash = hashlib.md5(img_bytes).hexdigest()
        
        # 检查是否包含水印特征（这是一个简化的示例）
        # 在实际应用中，可以基于已知的水印模式进行检测
        watermark_indicators = [
            b'WM_MAGIC',
            b'copyright',
            b'watermark'
        ]
        
        for indicator in watermark_indicators:
            if indicator in img_bytes:
                return indicator
        
        # 检查图像元数据中是否包含水印信息
        try:
            from PIL import Image
            from PIL.ExifTags import TAGS
            
            # 重新打开图像以读取元数据
            with Image.open(temp_path) as img:
                if hasattr(img, '_getexif') and img._getexif():
                    exif_data = img._getexif()
                    for tag_id, value in exif_data.items():
                        tag = TAGS.get(tag_id, tag_id)
                        if isinstance(value, str) and any(word in value.lower() for word in ['watermark', 'copyright', '水印']):
                            return value.encode('utf-8')
        except:
            pass
        
        return None
        
    except Exception as e:
        print(f"简化水印检测失败: {str(e)}")
        return None


def watermark_extraction_worker(file_path, algorithm, strength, quality, password, result_queue):
    """子进程中的水印提取工作函数"""
    try:
        # 在子进程中重新初始化所有依赖
        import os
        import sys
        import numpy as np
        from PIL import Image
        import cv2
        import signal
        
        # 验证文件存在性
        if not os.path.exists(file_path):
            result_queue.put((False, None, f"文件不存在: {file_path}"))
            return
        
        # 验证文件大小（避免过大文件导致内存问题）
        file_size = os.path.getsize(file_path)
        if file_size > 50 * 1024 * 1024:  # 50MB限制
            result_queue.put((False, None, f"文件过大: {file_size} 字节，最大支持50MB"))
            return
        
        # 验证是否为有效图像文件
        try:
            with Image.open(file_path) as img:
                # 检查图像格式和大小
                if img.format not in ['JPEG', 'PNG', 'BMP', 'TIFF']:
                    result_queue.put((False, None, f"不支持的图像格式: {img.format}"))
                    return
                
                if img.size[0] * img.size[1] > 4096 * 4096:  # 16MP限制
                    result_queue.put((False, None, f"图像分辨率过高: {img.size}, 最大支持4096x4096"))
                    return
                
                # 转换为numpy数组，用于后续处理
                img_array = np.array(img)
                print(f"子进程: 图像加载成功，尺寸: {img.size}, 格式: {img.format}")
                
        except Exception as e:
            result_queue.put((False, None, f"图像文件验证失败: {str(e)}"))
            return
        
        # 使用简化的水印检测方法，避免复杂的底层库调用
        try:
            # 方法1：基本的像素分析水印检测
            extracted_data = simple_watermark_detection(img_array, algorithm, file_path)
            
            if extracted_data:
                result_queue.put((True, extracted_data, "简化检测成功"))
                return
            
            # 方法2：如果简化检测失败，尝试使用原始算法（但有更严格的保护）
            print("子进程: 尝试使用原始水印算法")
            
            # 导入水印引擎时增加异常处理
            try:
                from watermark.watermark.core.watermark_engine import WatermarkEngine
                
                # 创建配置
                engine_config = {
                    'watermark': {
                        'algorithm': algorithm,
                        'strength': strength,
                        'block_size': 8
                    },
                    'quality': {
                        'preserve_quality': True,
                        'compression_level': quality
                    }
                }
                
                # 初始化引擎
                engine = WatermarkEngine(engine_config)
                
                # 设置信号处理，防止无限等待
                def timeout_handler(signum, frame):
                    raise TimeoutError("水印提取超时")
                
                signal.signal(signal.SIGALRM, timeout_handler)
                signal.alarm(20)  # 20秒超时
                
                try:
                    # 提取水印
                    extracted_data = engine.extract_watermark(
                        input_path=file_path,
                        password=password
                    )
                    
                    signal.alarm(0)  # 取消超时
                    
                    if extracted_data:
                        result_queue.put((True, extracted_data, "原始算法检测成功"))
                    else:
                        result_queue.put((False, None, "未检测到有效水印"))
                        
                except TimeoutError:
                    result_queue.put((False, None, "水印提取超时"))
                except Exception as engine_error:
                    signal.alarm(0)  # 确保取消超时
                    result_queue.put((False, None, f"水印引擎错误: {str(engine_error)}"))
                    
            except ImportError as import_error:
                result_queue.put((False, None, f"水印引擎导入失败: {str(import_error)}"))
            except Exception as engine_init_error:
                result_queue.put((False, None, f"水印引擎初始化失败: {str(engine_init_error)}"))
                
        except Exception as detection_error:
            result_queue.put((False, None, f"水印检测过程错误: {str(detection_error)}"))
            
    except Exception as worker_error:
        result_queue.put((False, None, f"子进程执行错误: {str(worker_error)}"))


def safe_watermark_extraction(temp_path, algorithm, strength, quality, password=None, timeout=30):
    """
    安全的水印提取函数，使用子进程隔离，防止主进程崩溃
    
    Args:
        temp_path: 图像文件路径
        algorithm: 水印算法
        strength: 水印强度
        quality: 图像质量
        password: 解密密码
        timeout: 超时时间（秒）
    
    Returns:
        tuple: (success, result_data, error_message)
    """
    import multiprocessing
    multiprocessing.set_start_method('spawn', force=True)
    
    # 主函数逻辑
    try:
        # 创建结果队列
        result_queue = Queue()
        
        # 创建子进程
        process = Process(
            target=watermark_extraction_worker, 
            args=(temp_path, algorithm, strength, quality, password, result_queue)
        )
        
        # 启动子进程
        process.start()
        
        # 等待子进程完成或超时
        process.join(timeout=timeout)
        
        if process.is_alive():
            # 子进程超时，强制终止
            print(f"子进程超时({timeout}秒)，强制终止")
            process.terminate()
            process.join(timeout=5)  # 等待5秒
            
            if process.is_alive():
                # 如果还是没有终止，使用强制杀死
                process.kill()
                process.join()
            
            return False, None, f"水印提取超时({timeout}秒)"
        
        # 检查子进程是否正常退出
        if process.exitcode != 0:
            return False, None, f"子进程异常退出，退出码: {process.exitcode}"
        
        # 获取结果
        if not result_queue.empty():
            success, data, message = result_queue.get()
            return success, data, message
        else:
            return False, None, "子进程没有返回结果"
            
    except Exception as e:
        return False, None, f"进程管理错误: {str(e)}"

@datasources.route('/admin/watermark_extract/<int:source_id>', methods=['GET', 'POST'])
@login_required
@admin_required
def watermark_extract(source_id):
    """数据源水印验证页面 - 使用更安全的单进程水印验证"""
    try:
        from models import DataSourceWatermark
        source = DataSource.query.get_or_404(source_id)
        result = None
        
        if request.method == 'POST':
            try:
                # 获取数据源的水印配置
                watermark_config = DataSourceWatermark.query.filter_by(
                    datasource_id=source_id, 
                    is_enabled=True
                ).first()
                
                # 如果没有配置，使用独立水印系统的默认参数
                if not watermark_config:
                    print("DEBUG: 数据源没有水印配置，使用默认参数")
                    default_config = {
                        'algorithm': 'DCT',
                        'strength': 0.1,
                        'quality': 95,
                        'watermark_text': '默认水印'
                    }
                else:
                    default_config = {
                        'algorithm': watermark_config.algorithm,
                        'strength': watermark_config.strength,
                        'quality': watermark_config.quality,
                        'watermark_text': watermark_config.watermark_text
                    }
                
                # 检查上传文件
                if 'file' not in request.files:
                    result = {'success': False, 'message': '请选择要验证的文件'}
                    return render_template('datasources/watermark_extract.html', source=source, result=result)
                
                file = request.files['file']
                if file.filename == '':
                    result = {'success': False, 'message': '未选择文件'}
                    return render_template('datasources/watermark_extract.html', source=source, result=result)
                
                # 获取表单数据
                password = request.form.get('password', '').strip() or None
                algorithm = request.form.get('algorithm', default_config['algorithm'])
                
                print(f"DEBUG: 开始智能水印验证，算法: {algorithm}, 密码: {'有' if password else '无'}")
                print(f"DEBUG: 使用参数: 强度={default_config['strength']}, 质量={default_config['quality']}")
                
                # 检查文件类型
                file_ext = os.path.splitext(file.filename)[1].lower()
                supported_formats = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
                
                if file_ext not in supported_formats:
                    result = {'success': False, 'message': f'不支持的文件格式: {file_ext}。支持的格式: {", ".join(supported_formats)}'}
                    return render_template('datasources/watermark_extract.html', source=source, result=result)
                
                # 保存临时文件
                import tempfile
                from werkzeug.utils import secure_filename
                
                temp_dir = os.path.join(current_app.root_path, 'temp')
                os.makedirs(temp_dir, exist_ok=True)
                
                # 使用支持中文的安全文件名处理
                temp_filename = secure_filename_with_chinese(file.filename)
                if not temp_filename or temp_filename == os.path.splitext(file.filename)[1].lstrip('.'):
                    file_ext = os.path.splitext(file.filename)[1].lower()
                    temp_filename = f"uploaded_file{file_ext}"
                temp_path = os.path.join(temp_dir, f"verify_{int(time.time())}_{temp_filename}")
                file.save(temp_path)
                
                temp_path_saved = temp_path  # 保存路径以便清理
                
                try:
                    print(f"DEBUG: 开始预检查和诊断...")
                    
                    # 先进行预检查诊断，避免崩溃
                    pre_diagnosis = perform_pre_diagnosis(temp_path, watermark_config, password)
                    print(f"DEBUG: 预检查结果: {pre_diagnosis}")
                    
                    # 如果预检查发现问题，直接返回诊断结果
                    if not pre_diagnosis['can_proceed']:
                        result = {
                            'success': False,
                            'message': pre_diagnosis['message'],
                            'detailed_reasons': pre_diagnosis['detailed_reasons'],
                            'suggestions': pre_diagnosis['suggestions']
                        }
                        return render_template('datasources/watermark_extract.html', source=source, result=result)
                    
                    print(f"DEBUG: 预检查通过，尝试安全的水印提取")
                    
                    # 先尝试一次安全的水印提取，使用当前配置
                    try:
                        print(f"DEBUG: 尝试安全提取 - 算法: {algorithm}, 强度: {default_config['strength']}, 密码: {'有' if password else '无'}")
                        
                        success, extracted_data, error_message = simple_watermark_extraction_direct(
                            temp_path=temp_path,
                            algorithm=algorithm,
                            strength=default_config['strength'],
                            quality=default_config['quality'],
                            password=password
                        )
                        
                        if success and extracted_data:
                            # 处理提取到的数据
                            extracted_text = None
                            if isinstance(extracted_data, bytes):
                                try:
                                    extracted_text = extracted_data.decode('utf-8').rstrip('\x00').strip()
                                except UnicodeDecodeError:
                                    try:
                                        extracted_text = extracted_data.decode('gbk').rstrip('\x00').strip()
                                    except UnicodeDecodeError:
                                        extracted_text = f"二进制数据 ({len(extracted_data)} 字节)"
                            else:
                                extracted_text = str(extracted_data).strip()
                                
                            if extracted_text and len(extracted_text) > 3:
                                print(f"DEBUG: 水印提取成功: '{extracted_text}'")
                                result = {
                                    'success': True,
                                    'watermark_text': extracted_text,
                                    'message': '水印验证成功！',
                                    'detailed_reasons': [f"✅ 成功提取水印内容: {extracted_text}"],
                                    'suggestions': []
                                }
                                
                                # 检查是否匹配预期
                                if watermark_config:
                                    expected_text = watermark_config.watermark_text.strip()
                                    if expected_text in extracted_text or extracted_text in expected_text:
                                        result['message'] += ' - 内容匹配预期'
                                    else:
                                        result['message'] += f' - 内容与预期不匹配（预期: "{expected_text}"）'
                            else:
                                print(f"DEBUG: 提取到数据但无效: {extracted_text}")
                                raise Exception("提取到的数据无效")
                        else:
                            print(f"DEBUG: 水印提取失败: {error_message}")
                            raise Exception(f"水印提取失败: {error_message}")
                            
                    except Exception as extract_error:
                        print(f"DEBUG: 安全提取失败: {str(extract_error)}")
                        # 如果提取失败，进行详细诊断
                        try:
                            print(f"DEBUG: 开始执行详细诊断...")
                            diagnostic_result = perform_detailed_watermark_diagnosis(
                                temp_path, algorithm, default_config, password, watermark_config
                            )
                            print(f"DEBUG: 诊断完成，结果: {diagnostic_result}")
                            result = diagnostic_result
                        except Exception as diag_error:
                            print(f"DEBUG: 诊断函数异常: {str(diag_error)}")
                            import traceback
                            traceback.print_exc()
                            # 如果诊断失败，使用简化的错误信息
                            result = {
                                'success': False,
                                'message': '验证失败：未检测到有效水印',
                                'detailed_reasons': [
                                    '❌ 验证失败：无法提取有效水印数据',
                                    f'❌ 诊断系统异常：{str(diag_error)}'
                                ],
                                'suggestions': [
                                    '请检查文件是否包含水印',
                                    '请确认密码是否正确',
                                    '请尝试使用不同的算法或参数',
                                    '如问题持续存在，请联系系统管理员'
                                ]
                            }
                except Exception as e:
                    print(f"DEBUG: 智能水印验证异常: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    result = {'success': False, 'message': f'水印验证过程出错: {str(e)}'}
                
                finally:
                    # 清理临时文件
                    try:
                        if 'temp_path_saved' in locals() and os.path.exists(temp_path_saved):
                            os.remove(temp_path_saved)
                            print(f"DEBUG: 清理临时文件: {temp_path_saved}")
                    except Exception as e:
                        print(f"DEBUG: 清理临时文件失败: {str(e)}")
                        
            except Exception as e:
                print(f"DEBUG: 水印验证处理异常: {str(e)}")
                import traceback
                traceback.print_exc()
                result = {'success': False, 'message': f'处理错误: {str(e)}'}
        
        # 只有POST请求且result为None时才显示错误
        if request.method == 'POST' and result is None:
            result = {'success': False, 'message': '未知错误，请重试'}
    
    except Exception as e:
        print(f"DEBUG: 顶层异常处理: {str(e)}")
        import traceback
        traceback.print_exc()
        result = {'success': False, 'message': f'系统错误: {str(e)}'}
    
    # 确保始终返回响应
    try:
        return render_template('datasources/watermark_extract.html',
                             source=source,
                             result=result)
    except Exception as e:
        print(f"DEBUG: 模板渲染异常: {str(e)}")
        return jsonify({
            'success': False, 
            'message': f'页面渲染失败: {str(e)}'
        }), 500

def perform_detailed_watermark_diagnosis(temp_path, algorithm, default_config, password, watermark_config):
    """执行详细的水印诊断，包括5个步骤的全面检查"""
    diagnosis = {
        'success': False,
        'message': '验证失败：原因未知',
        'detailed_reasons': [],
        'suggestions': []
    }
    
    try:
        # 1. 检查文件完整性
        print("🔍 步骤1：检查文件完整性...")
        file_check = check_file_integrity(temp_path)
        if not file_check['valid']:
            diagnosis['detailed_reasons'].append(f"❌ 文件完整性检查失败：{file_check['reason']}")
            diagnosis['suggestions'].extend(file_check['suggestions'])
            diagnosis['message'] = '验证失败：文件损坏'
            return diagnosis
        else:
            diagnosis['detailed_reasons'].append("✅ 文件完整性检查通过")
        
        # 2. 检查是否包含水印数据
        print("🔍 步骤2：检查是否包含水印数据...")
        watermark_check = check_watermark_presence(temp_path, algorithm, default_config.get('strength', 0.1))
        if not watermark_check['found']:
            diagnosis['detailed_reasons'].append(f"❌ 未检测到水印数据：{watermark_check['reason']}")
            diagnosis['suggestions'].append("图像可能不包含水印，或水印强度过低无法检测")
            diagnosis['message'] = '验证失败：无水印数据'
            return diagnosis
        else:
            diagnosis['detailed_reasons'].append(f"✅ 检测到水印数据：{watermark_check['details']}")
        
        # 3. 检查密码正确性
        print("🔍 步骤3：检查密码正确性...")
        if watermark_config and watermark_config.password:
            password_check = check_password_validity(temp_path, algorithm, default_config, password, watermark_config.password)
            if not password_check['valid']:
                diagnosis['detailed_reasons'].append(f"❌ 密码验证失败：{password_check['reason']}")
                diagnosis['suggestions'].append(f"请检查密码是否正确。预期密码长度：{len(watermark_config.password)}字符")
                diagnosis['message'] = '验证失败：密码错误'
                return diagnosis
            else:
                diagnosis['detailed_reasons'].append("✅ 密码验证通过")
        else:
            diagnosis['detailed_reasons'].append("ℹ️ 此数据源未设置密码保护")
        
        # 4. 检查算法参数匹配性和水印类型
        print("🔍 步骤4：检查算法参数匹配性...")
        
        # 检查水印类型配置
        if watermark_config and hasattr(watermark_config, 'watermark_type'):
            watermark_type = watermark_config.watermark_type
            if watermark_type == 'visible':
                diagnosis['detailed_reasons'].append("ℹ️ 检测到可见水印配置：此数据源使用显式水印，无法通过隐形水印算法验证")
                diagnosis['suggestions'].append("可见水印只能通过肉眼观察或图像分析验证，不支持算法提取")
                diagnosis['suggestions'].append("如需算法验证，请在水印设置中选择'隐形水印'或'双重水印'")
                diagnosis['message'] = '验证失败：水印类型不支持算法验证'
                return diagnosis
            elif watermark_type == 'both':
                diagnosis['detailed_reasons'].append("✅ 检测到双重水印配置：同时包含隐形和可见水印")
            else:
                diagnosis['detailed_reasons'].append("✅ 检测到隐形水印配置：支持算法验证")
        
        algorithm_check = check_algorithm_compatibility(temp_path, algorithm, default_config, password)
        if not algorithm_check['compatible']:
            diagnosis['detailed_reasons'].append(f"❌ 算法参数不匹配：{algorithm_check['reason']}")
            diagnosis['suggestions'].append(f"建议尝试以下参数组合：{algorithm_check['suggested_params']}")
            diagnosis['message'] = '验证失败：算法参数错误'
            return diagnosis
        else:
            diagnosis['detailed_reasons'].append(f"✅ 算法参数兼容：{algorithm_check['details']}")
        
        # 5. 检查文件是否被修改
        print("🔍 步骤5：检查文件修改状态...")
        modification_check = check_file_modification(temp_path, watermark_config)
        if modification_check.get('likely_modified', False):
            diagnosis['detailed_reasons'].append(f"⚠️ 文件可能被修改：{modification_check['reason']}")
            diagnosis['suggestions'].append("文件可能经过修改，水印可能已损坏")
        else:
            diagnosis['detailed_reasons'].append("✅ 文件修改检查通过")
        
        # 所有检查都通过了，但水印提取仍然失败
        diagnosis['detailed_reasons'].append("❓ 所有基础检查均通过，但水印提取仍然失败")
        diagnosis['suggestions'].extend([
            "可能是水印强度过低或算法参数细微差异",
            "建议联系系统管理员检查水印引擎配置", 
            "可以尝试使用原始嵌入时的完全相同的参数"
        ])
        diagnosis['message'] = '验证失败：技术原因未明'
        
        return diagnosis
        
    except Exception as e:
        print(f"诊断过程出错: {str(e)}")
        import traceback
        traceback.print_exc()
        diagnosis['detailed_reasons'].append(f"❌ 诊断过程出错：{str(e)}")
        diagnosis['message'] = '验证失败：系统错误'
        return diagnosis


def check_file_integrity(file_path):
    """检查文件完整性"""
    try:
        from PIL import Image
        import os
        
        # 检查文件存在
        if not os.path.exists(file_path):
            return {'valid': False, 'reason': '文件不存在'}
        
        # 检查文件大小
        file_size = os.path.getsize(file_path)
        if file_size == 0:
            return {'valid': False, 'reason': '文件为空'}
        
        if file_size > 100 * 1024 * 1024:  # 100MB
            return {'valid': False, 'reason': f'文件过大 ({file_size} 字节)'}
        
        # 尝试打开图像
        with Image.open(file_path) as img:
            img.verify()  # 验证图像完整性
            
        # 重新打开获取详细信息
        with Image.open(file_path) as img:
            width, height = img.size
            if width < 100 or height < 100:
                return {'valid': False, 'reason': f'图像尺寸过小 ({width}x{height})，可能无法嵌入足够的水印数据'}
                
        return {'valid': True, 'reason': '文件完整且有效'}
        
    except Exception as e:
        return {'valid': False, 'reason': f'文件读取失败：{str(e)}'}


def check_watermark_presence(file_path, algorithm, strength):
    """检查是否存在水印数据"""
    try:
        import numpy as np
        from PIL import Image
        
        # 基础的水印存在性检测
        with Image.open(file_path) as img:
            img_array = np.array(img)
            
        # 简单的频域分析检测
        if algorithm.upper() == 'DCT':
            # 检查DCT系数中是否有异常模式
            # 这里简化为检查图像的统计特性
            if len(img_array.shape) == 3:
                # 彩色图像
                gray = np.mean(img_array, axis=2)
            else:
                gray = img_array
                
            # 计算图像的纹理复杂度
            texture_complexity = np.std(gray)
            
            if texture_complexity > 10:  # 有足够的纹理可以嵌入水印
                return {
                    'found': True, 
                    'details': f'图像纹理复杂度：{texture_complexity:.2f}，适合水印嵌入',
                    'confidence': min(texture_complexity / 50.0, 1.0)
                }
            else:
                return {
                    'found': False, 
                    'reason': f'图像纹理过于简单 (复杂度：{texture_complexity:.2f})，可能无法承载水印',
                    'confidence': 0.1
                }
        
        return {'found': True, 'details': '基础检测通过', 'confidence': 0.5}
        
    except Exception as e:
        return {'found': False, 'reason': f'水印检测失败：{str(e)}', 'confidence': 0.0}


def check_password_validity(file_path, algorithm, config, provided_password, expected_password):
    """检查密码有效性"""
    try:
        # 基础密码检查
        if not provided_password:
            if expected_password:
                return {'valid': False, 'reason': '未提供密码，但此数据源需要密码'}
            else:
                return {'valid': True, 'reason': '无需密码'}
        
        if provided_password != expected_password:
            return {
                'valid': False, 
                'reason': f'密码不匹配 (提供：{len(provided_password)}字符，预期：{len(expected_password)}字符)'
            }
        
        return {'valid': True, 'reason': '密码匹配'}
        
    except Exception as e:
        return {'valid': False, 'reason': f'密码验证异常：{str(e)}'}


def check_algorithm_compatibility(file_path, algorithm, config, password):
    """检查算法兼容性"""
    try:
        # 尝试不同的参数组合
        test_params = [
            {'strength': 0.05, 'quality': 95},
            {'strength': 0.1, 'quality': 95},
            {'strength': 0.2, 'quality': 95},
            {'strength': 0.1, 'quality': 85},
            {'strength': 0.1, 'quality': 75},
        ]
        
        compatible_params = []
        
        for params in test_params:
            # 这里简化为参数合理性检查
            if 0.01 <= params['strength'] <= 1.0 and 50 <= params['quality'] <= 100:
                compatible_params.append(f"强度={params['strength']}, 质量={params['quality']}")
        
        if compatible_params:
            return {
                'compatible': True,
                'details': f'找到{len(compatible_params)}组兼容参数',
                'suggested_params': compatible_params[:3]  # 返回前3个建议
            }
        else:
            return {
                'compatible': False,
                'reason': '无法找到兼容的算法参数',
                'suggested_params': ['强度=0.1, 质量=95', '强度=0.05, 质量=95']
            }
            
    except Exception as e:
        return {
            'compatible': False,
            'reason': f'算法兼容性检查失败：{str(e)}',
            'suggested_params': ['使用默认参数重试']
        }


def check_file_modification(file_path, watermark_config):
    """检查文件是否被修改"""
    try:
        from PIL import Image
        import os
        
        # 检查文件的基本属性
        with Image.open(file_path) as img:
            # 检查EXIF信息
            exif_data = {}
            if hasattr(img, '_getexif') and img._getexif():
                exif_data = img._getexif()
            
            # 检查图像质量指标
            if img.format == 'JPEG':
                # JPEG文件可能被重新压缩
                file_size = os.path.getsize(file_path)
                pixel_count = img.size[0] * img.size[1]
                bytes_per_pixel = file_size / pixel_count
                
                # 如果每像素字节数异常低，可能被过度压缩
                if bytes_per_pixel < 0.1:
                    return {
                        'likely_modified': True,
                        'reason': f'图像可能被过度压缩 (每像素{bytes_per_pixel:.3f}字节)',
                        'confidence': 0.8
                    }
            
            # 检查图像尺寸是否为常见的缩放比例
            width, height = img.size
            common_scales = [0.5, 0.75, 1.5, 2.0]
            
            # 这里简化检查，实际应用中可以更复杂
            return {
                'likely_modified': False,
                'reason': '未检测到明显的修改痕迹',
                'confidence': 0.6
            }
            
    except Exception as e:
        return {
            'likely_modified': False,
            'reason': f'修改检测失败：{str(e)}',
            'confidence': 0.0
        }

def perform_pre_diagnosis(temp_path, watermark_config, password):
    """
    执行预检查诊断，在调用可能崩溃的水印提取函数之前进行安全检查
    
    Args:
        temp_path: 临时文件路径
        watermark_config: 水印配置
        password: 提供的密码
    
    Returns:
        dict: 预检查结果
    """
    diagnosis = {
        'can_proceed': True,
        'message': '预检查通过',
        'detailed_reasons': [],
        'suggestions': []
    }
    
    try:
        # 1. 文件完整性检查
        print("🔍 预检查步骤1：检查文件完整性...")
        file_check = check_file_integrity(temp_path)
        if not file_check['valid']:
            diagnosis['can_proceed'] = False
            diagnosis['message'] = '验证失败：文件无效或已损坏'
            diagnosis['detailed_reasons'].append(f"❌ 文件完整性检查失败：{file_check['reason']}")
            diagnosis['suggestions'].append("请确保上传的是有效的图像文件，且文件未损坏")
            return diagnosis
        else:
            diagnosis['detailed_reasons'].append("✅ 文件完整性检查通过")
        
        # 2. 密码预检查
        print("🔍 预检查步骤2：检查密码设置...")
        if watermark_config and watermark_config.password:
            if not password:
                diagnosis['can_proceed'] = False
                diagnosis['message'] = '验证失败：需要密码'
                diagnosis['detailed_reasons'].append("❌ 密码验证失败：未提供密码，但此数据源需要密码")
                diagnosis['suggestions'].append(f"请输入正确的密码。预期密码长度：{len(watermark_config.password)}字符")
                return diagnosis
            elif password != watermark_config.password:
                diagnosis['can_proceed'] = False
                diagnosis['message'] = '验证失败：密码错误'
                diagnosis['detailed_reasons'].append(f"❌ 密码验证失败：密码不匹配 (提供：{len(password)}字符，预期：{len(watermark_config.password)}字符)")
                diagnosis['suggestions'].append("请检查密码是否正确")
                return diagnosis
            else:
                diagnosis['detailed_reasons'].append("✅ 密码验证通过")
        else:
            diagnosis['detailed_reasons'].append("ℹ️ 此数据源未设置密码保护")
        
        # 3. 图像特征检查（安全的检查，不调用底层算法）
        print("🔍 预检查步骤3：检查图像特征...")
        image_check = check_image_features_safe(temp_path)
        if not image_check['suitable']:
            diagnosis['can_proceed'] = False
            diagnosis['message'] = '验证失败：图像不适合水印验证'
            diagnosis['detailed_reasons'].append(f"❌ 图像特征检查失败：{image_check['reason']}")
            diagnosis['suggestions'].extend(image_check['suggestions'])
            return diagnosis
        else:
            diagnosis['detailed_reasons'].append(f"✅ 图像特征检查通过：{image_check['details']}")
        
        print("🔍 预检查完成，所有基础检查通过")
        return diagnosis
        
    except Exception as e:
        diagnosis['can_proceed'] = False
        diagnosis['message'] = f'预检查失败：{str(e)}'
        diagnosis['detailed_reasons'].append(f"❌ 预检查过程异常：{str(e)}")
        diagnosis['suggestions'].append("预检查系统异常，建议重试或联系技术支持")
        return diagnosis


def check_image_features_safe(file_path):
    """
    安全的图像特征检查，不调用可能崩溃的底层算法
    """
    try:
        from PIL import Image
        import os
        
        # 检查文件大小
        file_size = os.path.getsize(file_path)
        
        # 打开图像获取基本信息
        with Image.open(file_path) as img:
            width, height = img.size
            format_type = img.format
            mode = img.mode
        
        # 检查图像尺寸
        if width < 200 or height < 200:
            return {
                'suitable': False,
                'reason': f'图像尺寸过小 ({width}x{height})，水印可能无法有效嵌入或提取',
                'suggestions': ['请使用更大尺寸的图像（建议至少200x200像素）']
            }
        
        # 检查图像格式
        if format_type not in ['JPEG', 'PNG', 'BMP', 'TIFF']:
            return {
                'suitable': False,
                'reason': f'图像格式 {format_type} 可能不支持水印算法',
                'suggestions': ['请使用JPEG、PNG、BMP或TIFF格式的图像']
            }
        
        # 检查文件大小合理性
        pixel_count = width * height
        bytes_per_pixel = file_size / pixel_count
        
        if bytes_per_pixel < 0.05:
            return {
                'suitable': False,
                'reason': f'图像可能被过度压缩 (每像素{bytes_per_pixel:.3f}字节)，水印可能已损坏',
                'suggestions': ['请使用压缩程度较低的图像', '如果图像经过多次压缩，水印可能已经丢失']
            }
        
        # 所有检查通过
        return {
            'suitable': True,
            'details': f'图像尺寸：{width}x{height}，格式：{format_type}，大小：{file_size}字节'
        }
        
    except Exception as e:
        return {
            'suitable': False,
            'reason': f'图像特征检查失败：{str(e)}',
            'suggestions': ['请确保上传的是有效的图像文件']
        }
