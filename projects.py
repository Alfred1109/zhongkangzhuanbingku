from flask import Blueprint, request, jsonify, current_app, send_file, abort
from flask_login import login_required, current_user
from models import db, AnalysisProject, ProjectFile, User, DataSet, DatasetEntry
from werkzeug.utils import secure_filename
import os
import uuid
import json
from datetime import datetime
from decorators import doctor_required
import mimetypes
import math
from urllib.parse import quote
from sqlalchemy import text
import sys
import re

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 导入路径处理工具
from path_utils import normalize_path, store_path_in_db, check_file_exists, join_paths

# 创建蓝图
projects = Blueprint('projects', __name__)

def extract_display_filename(stored_filename):
    """
    从存储的文件名中提取显示用的文件名（去掉UUID前缀）

    Args:
        stored_filename: 存储在数据库中的文件名，可能包含UUID前缀

    Returns:
        str: 用于显示的文件名
    """
    uuid_pattern = r'^[a-f0-9]{32}_(.+)$'
    match = re.match(uuid_pattern, stored_filename)
    if match:
        return match.group(1)
    return stored_filename

def get_mapped_file_type(original_file_type):
    """
    获取映射后的文件类型，用于统一处理旧类型到新类型的映射

    Args:
        original_file_type: 数据库中存储的原始文件类型

    Returns:
        str: 映射后的文件类型
    """
    file_type_map = {
        'startup': 'startup',
        'implementation': 'implementation',
        'completion': 'completion',
        'ethics': 'ethics',
        'protocol': 'protocol',
        'raw_data': 'raw_data',
        'financial': 'financial',
        'data': 'raw_data',  # 旧类型映射到新类型
        'report': 'other',   # 旧类型映射到新类型
        'attachment': 'other',  # 旧类型映射到新类型
        'other': 'other'
    }
    return file_type_map.get(original_file_type, 'other')

# 允许的文件类型
ALLOWED_EXTENSIONS = {
    # 新的文件分类
    'startup': {'pdf', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls', 'csv', 'jpg', 'jpeg', 'png', 'gif', 'zip', 'rar', 'txt'},
    'implementation': {'pdf', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls', 'csv', 'jpg', 'jpeg', 'png', 'gif', 'zip', 'rar', 'txt'},
    'completion': {'pdf', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls', 'csv', 'jpg', 'jpeg', 'png', 'gif', 'zip', 'rar', 'txt'},
    'ethics': {'pdf', 'docx', 'doc', 'jpg', 'jpeg', 'png', 'zip'},
    'protocol': {'pdf', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls'},
    'raw_data': {'csv', 'xlsx', 'xls', 'json', 'xml', 'txt', 'dat', 'zip', 'rar'},
    'financial': {'pdf', 'docx', 'doc', 'xlsx', 'xls', 'csv'},
    
    # 保留旧的文件分类以兼容旧数据
    'data': {'csv', 'xlsx', 'xls', 'json', 'xml', 'txt', 'dat'},
    'report': {'pdf', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls', 'html', 'md'},
    'attachment': {'pdf', 'docx', 'doc', 'pptx', 'ppt', 'xlsx', 'xls', 'jpg', 'jpeg', 'png', 'gif', 'zip', 'rar'},
    'other': {'*'}  # 允许任何扩展名
}

def allowed_file(filename, file_type):
    """检查文件是否允许上传"""
    # 获取文件扩展名
    extension = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    
    # 对于 'other' 类型，允许所有扩展名
    if file_type == 'other':
        return True
    
    # 检查文件类型是否在允许的类型中
    return extension in ALLOWED_EXTENSIONS.get(file_type, {})

def get_human_readable_size(size_bytes):
    """将字节转换为人类可读的格式"""
    if size_bytes == 0:
        return "0B"
    
    size_name = ("B", "KB", "MB", "GB", "TB", "PB", "EB", "ZB", "YB")
    i = int(math.floor(math.log(size_bytes, 1024)))
    p = math.pow(1024, i)
    s = round(size_bytes / p, 2)
    
    return f"{s} {size_name[i]}"

@projects.route('/api/projects/<int:project_id>/files', methods=['GET'])
@login_required
def get_project_files(project_id):
    """获取项目文件列表"""
    # 检查项目是否存在并且用户有权限访问
    project = AnalysisProject.query.get_or_404(project_id)
    
    # 确认用户有权限访问该项目
    if project.created_by != current_user.id:
        # 检查是否为多中心项目且用户是协作者
        is_collaborator = False
        if project.is_multi_center and project.collaborators:
            try:
                collaborators = json.loads(project.collaborators)
                if str(current_user.id) in collaborators or current_user.id in collaborators:
                    is_collaborator = True
            except:
                pass
        
        if not is_collaborator:
            return jsonify({
                'success': False,
                'message': '您没有权限访问该项目的文件'
            }), 403
    
    # 获取项目文件列表
    files = ProjectFile.query.filter_by(project_id=project_id).order_by(ProjectFile.upload_date.desc()).all()
    
    # 构建文件信息列表
    file_list = []
    for file in files:
        # 转换文件类型为前端显示格式
        file_type = file.file_type
        file_type_name = file_type  # 默认使用原始类型
        
        # 使用统一的文件类型映射函数
        mapped_type = get_mapped_file_type(file_type)
        
        # 提取显示用的文件名（去掉UUID前缀）
        display_filename = extract_display_filename(file.filename)

        file_info = {
            'id': file.id,
            'filename': display_filename,  # 使用提取的原始文件名
            'stored_filename': file.filename,  # 保留完整的存储文件名，用于下载等操作
            'file_type': mapped_type,  # 使用映射后的类型
            'original_type': file_type,  # 保留原始类型
            'description': file.description,
            'size': file.size,
            'size_readable': get_human_readable_size(file.size),
            'upload_date': file.upload_date.strftime('%Y-%m-%d %H:%M:%S'),
            'uploaded_by': file.uploaded_by,
            'uploaded_by_name': file.uploaded_by_name
        }
        file_list.append(file_info)
    
    return jsonify({
        'success': True,
        'files': file_list
    })

@projects.route('/api/projects/<int:project_id>/upload', methods=['POST'])
@login_required
@doctor_required
def upload_project_file(project_id):
    """上传项目文件"""
    # 添加调试日志
    current_app.logger.info(f"开始处理文件上传请求，项目ID: {project_id}")
    current_app.logger.info(f"请求方法: {request.method}, 内容类型: {request.content_type}")
    current_app.logger.info(f"表单数据: {list(request.form.keys())}")
    current_app.logger.info(f"文件数据: {list(request.files.keys())}")
    
    # 检查项目是否存在
    project = AnalysisProject.query.get_or_404(project_id)
    current_app.logger.info(f"找到项目: {project.name}")
    
    # 确认用户有权限上传文件到该项目
    if project.created_by != current_user.id:
        # 检查是否为多中心项目且用户是协作者
        is_collaborator = False
        if project.is_multi_center and project.collaborators:
            try:
                collaborators = json.loads(project.collaborators)
                if str(current_user.id) in collaborators or current_user.id in collaborators:
                    is_collaborator = True
            except Exception as e:
                current_app.logger.error(f"解析协作者数据出错: {str(e)}")
        
        if not is_collaborator:
            current_app.logger.warning(f"用户 {current_user.id} 无权上传文件到项目 {project_id}")
            return jsonify({
                'success': False,
                'message': '您没有权限上传文件到该项目'
            }), 403
    
    # 检查是否有文件
    files = None
    if 'files[]' not in request.files:
        # 尝试使用其他可能的参数名
        found_files = False
        for key in request.files:
            if key == 'projectFileUpload' or key.startswith('file'):
                found_files = True
                files = request.files.getlist(key)
                current_app.logger.info(f"找到文件参数 '{key}'，文件数量: {len(files)}")
                break
        
        if not found_files:
            current_app.logger.error(f"没有找到文件参数。可用的参数: {list(request.files.keys())}")
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400
    else:
        files = request.files.getlist('files[]')
        current_app.logger.info(f"使用 'files[]' 参数，文件数量: {len(files)}")
    
    # 获取文件类型
    file_type = request.form.get('file_type', 'other')
    valid_file_types = ['startup', 'implementation', 'completion', 'ethics', 'protocol', 'raw_data', 'financial', 'data', 'report', 'attachment', 'other']
    if file_type not in valid_file_types:
        current_app.logger.info(f"未知文件类型 '{file_type}'，使用默认类型 'other'")
        file_type = 'other'
    else:
        current_app.logger.info(f"文件类型: {file_type}")
    
    # 获取文件描述
    description = request.form.get('description', '')
    
    # 如果没有文件
    if not files or len(files) == 0 or files[0].filename == '':
        current_app.logger.error("文件列表为空或第一个文件名为空")
        return jsonify({
            'success': False,
            'message': '没有选择文件'
        }), 400
    
    current_app.logger.info(f"准备上传文件，数量: {len(files)}")
    for i, file in enumerate(files):
        if file and file.filename:
            current_app.logger.info(f"文件 {i+1}: {file.filename}")
    
    # 项目文件目录
    project_dir = os.path.join(current_app.config.get('PROJECT_FILES_DIR', 'projectfiles'), str(project_id))
    file_type_dir = os.path.join(project_dir, file_type)
    
    # 确保目录存在
    try:
        os.makedirs(file_type_dir, exist_ok=True)
        current_app.logger.info(f"创建目录: {file_type_dir}")
    except Exception as e:
        current_app.logger.error(f"创建目录失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'创建文件目录失败: {str(e)}'
        }), 500
    
    # 上传的文件信息列表
    uploaded_files = []
    
    # 不支持的文件列表
    unsupported_files = []
    
    # 处理每个文件
    for file in files:
        if file and file.filename:
            try:
                # 文件名处理，使用原始文件名而不是secure_filename，以避免中文丢失
                try:
                    # 尝试从文件名中提取出文件名和扩展名
                    filename_parts = file.filename.rsplit('.', 1)
                    file_extension = filename_parts[1].lower() if len(filename_parts) > 1 else ''
                    name_part = filename_parts[0]
                    
                    # 仅对文件名部分进行处理，保留中文字符
                    # 移除不安全字符但保留中文
                    import re
                    safe_name_part = re.sub(r'[^\w\u4e00-\u9fa5\-\.]', '_', name_part)
                    
                    # 重新组合文件名
                    original_filename = f"{safe_name_part}.{file_extension}" if file_extension else safe_name_part
                    current_app.logger.info(f"处理文件: {original_filename}")
                except Exception as e:
                    # 如果处理失败，使用默认方法
                    current_app.logger.error(f"文件名处理失败: {str(e)}")
                    original_filename = secure_filename(file.filename)
                
                # 检查文件类型是否允许
                if not allowed_file(original_filename, file_type):
                    # 获取文件扩展名
                    extension = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else ''
                    # 获取该文件类型允许的扩展名列表
                    allowed_exts = ALLOWED_EXTENSIONS.get(file_type, {})
                    if file_type == 'other':
                        allowed_exts_str = "所有格式"
                    else:
                        allowed_exts_str = ", ".join(sorted(allowed_exts))
                    
                    current_app.logger.warning(f"文件类型不允许: {original_filename}")
                    # 添加到不支持的文件列表
                    unsupported_files.append({
                        'filename': original_filename,
                        'extension': extension,
                        'allowed_extensions': allowed_exts_str
                    })
                    continue
                
                # 处理同名文件，检查项目中是否已存在相同文件名
                # 查询当前项目中是否有同名文件
                existing_files = ProjectFile.query.filter_by(
                    project_id=project_id,
                    filename=original_filename
                ).all()
                
                # 如果存在同名文件，添加版本号
                if existing_files:
                    # 查找最大版本号
                    max_version = 0
                    version_pattern = re.compile(r'_v(\d+)(\.\w+)?$')
                    
                    for f in existing_files:
                        # 查找文件名中的版本号
                        match = version_pattern.search(f.filename)
                        if match:
                            try:
                                version = int(match.group(1))
                                if version > max_version:
                                    max_version = version
                            except ValueError:
                                pass
                    
                    # 新版本号 = 最大版本号 + 1
                    new_version = max_version + 1
                    
                    # 在保留扩展名的情况下添加版本号
                    filename_parts = original_filename.rsplit('.', 1)
                    if len(filename_parts) > 1:
                        base_name = filename_parts[0]
                        ext = filename_parts[1]
                        # 如果基础名称已经有版本号，先移除它
                        base_match = version_pattern.search(base_name)
                        if base_match:
                            base_name = base_name[:base_match.start()]
                        original_filename = f"{base_name}_v{new_version}.{ext}"
                    else:
                        # 没有扩展名的情况
                        base_name = original_filename
                        # 如果基础名称已经有版本号，先移除它
                        base_match = version_pattern.search(base_name)
                        if base_match:
                            base_name = base_name[:base_match.start()]
                        original_filename = f"{base_name}_v{new_version}"
                    
                    current_app.logger.info(f"检测到同名文件，已添加版本号: {original_filename}")
                
                # 生成唯一文件名（保留原始扩展名）- 用于实际存储，不影响显示名称
                filename_parts = original_filename.rsplit('.', 1)
                if len(filename_parts) > 1:
                    ext = filename_parts[1]
                    unique_filename = f"{uuid.uuid4().hex}.{ext}"
                else:
                    unique_filename = f"{uuid.uuid4().hex}"
                
                # 文件完整路径
                file_path = join_paths(file_type_dir, unique_filename)
                current_app.logger.info(f"保存文件到: {file_path}")
                
                # 保存文件（使用标准化的路径）
                platform_path = normalize_path(file_path)
                file.save(platform_path)
                
                # 获取文件大小
                file_size = os.path.getsize(platform_path)
                current_app.logger.info(f"文件大小: {file_size} 字节")
                
                # 创建数据库记录
                project_file = ProjectFile(
                    project_id=project_id,
                    filename=original_filename,
                    file_path=store_path_in_db(file_path),  # 使用标准化的路径存储到数据库
                    file_type=file_type,
                    description=description,
                    size=file_size,
                    uploaded_by=current_user.id
                )
                
                db.session.add(project_file)
                db.session.commit()
                current_app.logger.info(f"文件记录已保存到数据库，ID: {project_file.id}")
                
                # 添加到上传文件列表
                uploaded_files.append({
                    'id': project_file.id,
                    'filename': original_filename,
                    'file_type': file_type,
                    'size': file_size,
                    'size_readable': get_human_readable_size(file_size)
                })
            except Exception as e:
                current_app.logger.error(f"处理文件时出错: {str(e)}")
                continue
    
    # 如果没有成功上传的文件
    if not uploaded_files:
        current_app.logger.error("没有成功上传的文件")
        
        # 如果有不支持的文件，返回友好提示而不是400错误
        if unsupported_files:
            error_message = "文件格式不支持。"
            for file in unsupported_files[:3]:  # 最多显示前3个不支持的文件
                error_message += f"\n- {file['filename']} 不是支持的格式"
                if file['allowed_extensions'] != "所有格式":
                    error_message += f"，支持的格式: {file['allowed_extensions']}"
            
            if len(unsupported_files) > 3:
                error_message += f"\n...等共 {len(unsupported_files)} 个文件格式不支持"
                
            return jsonify({
                'success': False,
                'message': error_message,
                'unsupported_files': unsupported_files
            }), 200  # 返回200而不是400，前端可以根据success字段判断
        else:
            return jsonify({
                'success': False,
                'message': '没有选择文件或所有文件上传失败'
            }), 400
    
    # 如果有部分文件上传成功，部分不支持
    message = f'成功上传 {len(uploaded_files)} 个文件'
    if unsupported_files:
        message += f'，{len(unsupported_files)} 个文件因格式不支持而被跳过'
    
    current_app.logger.info(f"文件上传成功，数量: {len(uploaded_files)}")
    return jsonify({
        'success': True,
        'message': message,
        'files': uploaded_files,
        'unsupported_files': unsupported_files if unsupported_files else None
    })

@projects.route('/api/files/<int:file_id>/download', methods=['GET'])
@login_required
def download_file(file_id):
    """下载文件"""
    # 获取文件信息
    project_file = ProjectFile.query.get_or_404(file_id)
    
    # 检查用户是否有权限下载文件
    project = AnalysisProject.query.get(project_file.project_id)
    if not project:
        abort(404)
    
    # 确认用户有权限访问该项目
    if project.created_by != current_user.id:
        # 检查是否为多中心项目且用户是协作者
        is_collaborator = False
        if project.is_multi_center and project.collaborators:
            try:
                collaborators = json.loads(project.collaborators)
                if str(current_user.id) in collaborators or current_user.id in collaborators:
                    is_collaborator = True
            except:
                pass
        
        if not is_collaborator:
            abort(403)
    
    # 检查文件是否存在
    if not project_file.file_exists():
        abort(404)
    
    # 获取标准化的文件路径
    file_path = project_file.normalized_file_path
    
    # 发送文件，确保正确处理中文文件名
    from urllib.parse import quote
    
    # 创建响应对象
    response = send_file(
        file_path,
        as_attachment=True
    )
    
    # 提取显示用的文件名（去掉UUID前缀）
    display_filename = extract_display_filename(project_file.filename)

    # 针对不同浏览器设置适当的Content-Disposition头
    user_agent = request.headers.get('User-Agent', '').lower()

    # 使用更标准的RFC 5987编码方式 - 所有文件名必须被编码
    encoded_filename = quote(display_filename)
    ascii_filename = display_filename.encode('ascii', 'replace').decode('ascii')  # 用?替换非ASCII字符
    
    if 'msie' in user_agent or 'trident' in user_agent:
        # IE需要URL编码
        response.headers['Content-Disposition'] = f"attachment; filename={encoded_filename}"
    elif 'edge' in user_agent or 'chrome' in user_agent:
        # Edge和Chrome支持UTF-8编码的filename*
        response.headers['Content-Disposition'] = f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
    elif 'firefox' in user_agent:
        # Firefox完全支持RFC 5987
        response.headers['Content-Disposition'] = f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
    elif 'safari' in user_agent and 'chrome' not in user_agent:
        # Safari需要特殊处理
        response.headers['Content-Disposition'] = f"attachment; filename=\"{ascii_filename}\""
    else:
        # 其他浏览器使用标准格式
        response.headers['Content-Disposition'] = f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
    
    # 记录下载信息
    current_app.logger.info(f"用户{current_user.id}下载文件: {display_filename}")

    return response

@projects.route('/api/files/<int:file_id>/preview', methods=['GET'])
@login_required
def preview_file(file_id):
    """预览文件"""
    # 获取文件信息
    project_file = ProjectFile.query.get_or_404(file_id)
    
    # 检查用户是否有权限预览文件
    project = AnalysisProject.query.get(project_file.project_id)
    if not project:
        abort(404)
    
    # 确认用户有权限访问该项目
    if project.created_by != current_user.id:
        # 检查是否为多中心项目且用户是协作者
        is_collaborator = False
        if project.is_multi_center and project.collaborators:
            try:
                collaborators = json.loads(project.collaborators)
                if str(current_user.id) in collaborators or current_user.id in collaborators:
                    is_collaborator = True
            except:
                pass
        
        if not is_collaborator:
            abort(403)
    
    # 检查文件是否存在
    if not project_file.file_exists():
        abort(404)
    
    # 获取文件扩展名
    ext = project_file.filename.rsplit('.', 1)[1].lower() if '.' in project_file.filename else ''
    
    # 检查是否是可预览的文件类型
    previewable_extensions = ['jpg', 'jpeg', 'png', 'gif', 'pdf', 'txt', 'csv', 'md', 'html', 'mp3', 'wav', 'mp4', 'webm']
    if ext not in previewable_extensions:
        # 如果不是可预览的文件类型，返回错误
        return jsonify({
            'success': False,
            'message': '此文件类型不支持预览'
        }), 400
    
    # 发送文件用于预览
    mime_type = mimetypes.guess_type(project_file.filename)[0]
    if not mime_type:
        mime_type = 'application/octet-stream'
    
    # 处理文件名编码
    from urllib.parse import quote
    
    # 创建响应对象
    response = send_file(
        project_file.normalized_file_path,
        mimetype=mime_type,
        as_attachment=False
    )
    
    # 针对不同浏览器设置适当的Content-Disposition头
    user_agent = request.headers.get('User-Agent', '').lower()
    
    # 使用更标准的RFC 5987编码方式 - 所有文件名必须被编码
    encoded_filename = quote(project_file.filename)
    ascii_filename = project_file.filename.encode('ascii', 'replace').decode('ascii')  # 用?替换非ASCII字符
    
    if 'msie' in user_agent or 'trident' in user_agent:
        # IE需要URL编码
        response.headers['Content-Disposition'] = f"inline; filename={encoded_filename}"
    elif 'edge' in user_agent or 'chrome' in user_agent:
        # Edge和Chrome支持UTF-8编码的filename*
        response.headers['Content-Disposition'] = f"inline; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
    elif 'firefox' in user_agent:
        # Firefox完全支持RFC 5987
        response.headers['Content-Disposition'] = f"inline; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
    elif 'safari' in user_agent and 'chrome' not in user_agent:
        # Safari需要特殊处理
        response.headers['Content-Disposition'] = f"inline; filename=\"{ascii_filename}\""
    else:
        # 其他浏览器使用标准格式
        response.headers['Content-Disposition'] = f"inline; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
    
    return response

@projects.route('/api/files/<int:file_id>/content', methods=['GET'])
@login_required
def get_file_content(file_id):
    """获取文本文件内容"""
    # 获取文件信息
    project_file = ProjectFile.query.get_or_404(file_id)
    
    # 检查用户是否有权限读取文件
    project = AnalysisProject.query.get(project_file.project_id)
    if not project:
        abort(404)
    
    # 确认用户有权限访问该项目
    if project.created_by != current_user.id:
        # 检查是否为多中心项目且用户是协作者
        is_collaborator = False
        if project.is_multi_center and project.collaborators:
            try:
                collaborators = json.loads(project.collaborators)
                if str(current_user.id) in collaborators or current_user.id in collaborators:
                    is_collaborator = True
            except:
                pass
        
        if not is_collaborator:
            abort(403)
    
    # 检查文件是否存在
    if not project_file.file_exists():
        abort(404)
    
    # 获取文件扩展名
    ext = project_file.filename.rsplit('.', 1)[1].lower() if '.' in project_file.filename else ''
    
    # 仅允许读取文本文件内容
    text_extensions = ['txt', 'csv', 'json', 'xml', 'md', 'html', 'css', 'js']
    if ext not in text_extensions:
        # 返回友好提示而不是错误状态码
        return jsonify({
            'success': True,
            'is_text_file': False,
            'message': '此文件类型不支持在线查看内容，请使用预览功能或下载后查看',
            'file_type': ext,
            'file_name': project_file.filename
        })
    
    # 读取文件内容
    try:
        with open(project_file.normalized_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 限制返回内容大小，避免过大文件导致性能问题
        max_size = 100 * 1024  # 100KB
        if len(content) > max_size:
            content = content[:max_size] + "\n\n... [文件内容过长，仅显示前100KB] ..."
        
        return jsonify({
            'success': True,
            'is_text_file': True,
            'content': content,
            'file_name': project_file.filename
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'读取文件内容失败: {str(e)}'
        }), 500

@projects.route('/api/files/<int:file_id>', methods=['DELETE'])
@login_required
def delete_file(file_id):
    """删除文件"""
    # 获取文件信息
    project_file = ProjectFile.query.get_or_404(file_id)
    
    # 检查用户是否有权限删除文件
    project = AnalysisProject.query.get(project_file.project_id)
    if not project:
        return jsonify({
            'success': False,
            'message': '项目不存在'
        }), 404
    
    # 只有项目创建者可以删除文件
    if project.created_by != current_user.id:
        return jsonify({
            'success': False,
            'message': '您没有权限删除此文件'
        }), 403
    
    # 如果文件存在，则删除
    if project_file.file_exists():
        try:
            os.remove(project_file.normalized_file_path)
        except Exception as e:
            current_app.logger.error(f"删除文件时出错: {str(e)}")
            # 文件删除失败，但仍然继续删除数据库记录
    
    # 删除数据库记录
    db.session.delete(project_file)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': '文件已成功删除'
    })

@projects.route('/api/projects/<int:project_id>/complete', methods=['POST'])
@login_required
@doctor_required
def complete_project(project_id):
    """标记项目为已完成状态"""
    # 获取项目信息
    project = AnalysisProject.query.get_or_404(project_id)
    
    # 检查用户是否有权限结项
    if project.created_by != current_user.id:
        return jsonify({
            'success': False,
            'message': '您没有权限结项此项目'
        }), 403
    
    # 检查项目是否已经是完成状态
    if project.status == 'completed':
        return jsonify({
            'success': False,
            'message': '该项目已经是结项状态'
        }), 400
    
    try:
        # 更新项目状态为已完成
        project.status = 'completed'
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'项目 "{project.name}" 已成功结项'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'结项操作失败: {str(e)}'
        }), 500

@projects.route('/api/projects/<int:project_id>/delete', methods=['POST'])
@login_required
@doctor_required
def delete_project(project_id):
    """删除项目"""
    # 获取项目信息
    project = AnalysisProject.query.get_or_404(project_id)
    
    # 检查用户是否有权限删除项目
    if project.created_by != current_user.id:
        return jsonify({
            'success': False,
            'message': '您没有权限删除此项目'
        }), 403
    
    try:
        # 获取项目名称用于返回消息
        project_name = project.name
        
        # 删除项目关联的文件
        project_files = ProjectFile.query.filter_by(project_id=project_id).all()
        for file in project_files:
            # 删除物理文件
            if file.file_exists():
                try:
                    os.remove(file.normalized_file_path)
                except Exception as e:
                    current_app.logger.error(f"删除项目文件失败: {str(e)}")
            
            # 删除文件记录
            db.session.delete(file)
        
        # 删除项目
        db.session.delete(project)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'项目 "{project_name}" 已成功删除'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': f'删除项目失败: {str(e)}'
        }), 500

@projects.route('/api/available_doctors', methods=['GET'])
@login_required
@doctor_required
def get_available_doctors():
    """获取可用的医生列表，用于项目协作者选择"""
    # 获取搜索参数
    search_term = request.args.get('search', '')
    
    # 查询医生用户和管理员用户（管理员也可以作为协作者）
    query = User.query.filter(User.role.in_(['doctor', 'admin']))
    
    # 排除当前用户
    query = query.filter(User.id != current_user.id)
    
    # 如果有搜索条件，添加过滤
    if search_term:
        query = query.filter(
            (User.username.ilike(f'%{search_term}%')) |
            (User.name.ilike(f'%{search_term}%')) |
            (User.email.ilike(f'%{search_term}%'))
        )
    
    # 限制返回数量，避免返回过多数据
    doctors = query.limit(50).all()
    
    # 构建医生列表
    doctor_list = []
    for doctor in doctors:
        doctor_list.append({
            'id': doctor.id,
            'name': doctor.name or doctor.username,
            'username': doctor.username,
            'email': doctor.email,
            'hospital': doctor.center_name or doctor.institution,  # 使用center_name或institution作为hospital
            'department': doctor.department,
            'center_name': doctor.center_name,
            'institution': doctor.institution,
            'professional_title': doctor.professional_title
        })
    
    return jsonify({
        'success': True,
        'doctors': doctor_list
    })

@projects.route('/api/projects/<int:project_id>/export', methods=['POST'])
@login_required
def export_project_files(project_id):
    """导出项目文件"""
    # 获取项目信息
    project = AnalysisProject.query.get_or_404(project_id)
    
    # 检查用户是否有权限导出文件
    if project.created_by != current_user.id:
        # 检查是否为多中心项目且用户是协作者
        is_collaborator = False
        if project.is_multi_center and project.collaborators:
            try:
                collaborators = json.loads(project.collaborators)
                if str(current_user.id) in collaborators or current_user.id in collaborators:
                    is_collaborator = True
            except:
                pass
        
        if not is_collaborator:
            return jsonify({
                'success': False,
                'message': '您没有权限导出此项目文件'
            }), 403
    
    # 获取请求参数
    request_data = request.json or {}
    export_format = request_data.get('format', 'zip')  # 'zip' 或 'individual'
    
    # 获取文件类型过滤条件
    file_types = request_data.get('file_types', [])
    
    # 如果没有指定文件类型，默认导出所有类型
    if not file_types:
        file_types = ['startup', 'implementation', 'completion', 'ethics', 'raw_data', 'financial', 'other']
    
    # 兼容旧版文件类型
    type_mapping = {
        'data': 'raw_data',
        'report': 'completion',
        'attachment': 'other'
    }
    
    # 扩展文件类型列表，包含旧版映射
    expanded_types = file_types.copy()
    for old_type, new_type in type_mapping.items():
        if new_type in file_types and old_type not in file_types:
            expanded_types.append(old_type)
    
    # 查询符合条件的文件
    project_files = ProjectFile.query.filter_by(project_id=project_id).filter(
        ProjectFile.file_type.in_(expanded_types)
    ).all()
    
    # 如果没有找到符合条件的文件
    if not project_files:
        return jsonify({
            'success': False,
            'message': '没有找到符合条件的文件'
        }), 404
    
    # 根据导出格式处理
    if export_format == 'zip':
        # 创建临时目录用于存放要打包的文件
        import tempfile
        import zipfile
        import shutil
        
        temp_dir = tempfile.mkdtemp()
        zip_filename = f"{secure_filename(project.name)}_files_{datetime.now().strftime('%Y%m%d%H%M%S')}.zip"
        zip_path = os.path.join(temp_dir, zip_filename)
        
        try:
            # 创建ZIP文件
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                for file in project_files:
                    # 检查文件是否存在
                    if not file.file_exists():
                        continue
                    
                    # 获取文件类型目录名
                    file_type_dir = file.file_type
                    if file_type_dir in type_mapping.keys():
                        for new_type, old_type in type_mapping.items():
                            if file_type_dir == new_type:
                                file_type_dir = old_type
                                break
                    
                    # 提取显示用的文件名（去掉UUID前缀）
                    display_filename = extract_display_filename(file.filename)

                    # 保存文件到ZIP中，使用原始文件名(包含中文)
                    # 在ZIP中创建目录结构
                    archive_path = os.path.join(file_type_dir, display_filename)
                    zipf.write(file.normalized_file_path, archive_path)
            
            # 发送ZIP文件
            response = send_file(
                zip_path,
                as_attachment=True,
                download_name=zip_filename
            )
            
            # 设置响应头以处理中文文件名
            encoded_filename = quote(zip_filename)
            ascii_filename = zip_filename.encode('ascii', 'replace').decode('ascii')  # 用?替换非ASCII字符
            
            # 针对不同浏览器设置适当的Content-Disposition头
            user_agent = request.headers.get('User-Agent', '').lower()
            
            if 'msie' in user_agent or 'trident' in user_agent:
                # IE需要URL编码
                response.headers['Content-Disposition'] = f"attachment; filename={encoded_filename}"
            elif 'edge' in user_agent or 'chrome' in user_agent:
                # Edge和Chrome支持UTF-8编码的filename*
                response.headers['Content-Disposition'] = f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
            elif 'firefox' in user_agent:
                # Firefox完全支持RFC 5987
                response.headers['Content-Disposition'] = f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
            elif 'safari' in user_agent and 'chrome' not in user_agent:
                # Safari需要特殊处理
                response.headers['Content-Disposition'] = f"attachment; filename=\"{ascii_filename}\""
            else:
                # 其他浏览器使用标准格式
                response.headers['Content-Disposition'] = f"attachment; filename=\"{ascii_filename}\"; filename*=UTF-8''{encoded_filename}"
            
            # 设置清理函数，在请求结束后删除临时文件
            @response.call_on_close
            def cleanup():
                shutil.rmtree(temp_dir, ignore_errors=True)
            
            return response
        
        except Exception as e:
            # 清理临时目录
            shutil.rmtree(temp_dir, ignore_errors=True)
            
            current_app.logger.error(f"创建ZIP文件失败: {str(e)}")
            return jsonify({
                'success': False,
                'message': f'导出文件失败: {str(e)}'
            }), 500
    
    else:  # individual
        # 单独文件导出 - 简单地返回文件链接列表
        file_links = []
        for file in project_files:
            # 提取显示用的文件名（去掉UUID前缀）
            display_filename = extract_display_filename(file.filename)

            file_links.append({
                'id': file.id,
                'filename': display_filename,
                'download_url': f"/projects/api/files/{file.id}/download",
                'file_type': file.file_type,
                'size': file.size,
                'size_readable': get_human_readable_size(file.size)
            })
        
        return jsonify({
            'success': True,
            'files': file_links,
            'project_name': project.name,
            'export_date': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })

@projects.route('/projects/api/projects/<int:project_id>/stats', methods=['GET'])
@login_required
def get_project_stats(project_id):
    """获取项目统计数据，包括各类型文件的数量"""
    # 检查项目是否存在并且用户有权限访问
    project = AnalysisProject.query.get_or_404(project_id)
    
    # 确认用户有权限访问该项目
    if project.created_by != current_user.id:
        # 检查是否为多中心项目且用户是协作者
        is_collaborator = False
        if project.is_multi_center and project.collaborators:
            try:
                collaborators = json.loads(project.collaborators)
                if str(current_user.id) in collaborators or current_user.id in collaborators:
                    is_collaborator = True
            except:
                pass
        
        if not is_collaborator:
            return jsonify({
                'success': False,
                'message': '您没有权限访问该项目的统计数据'
            }), 403
    
    # 获取项目文件统计
    all_files = ProjectFile.query.filter_by(project_id=project_id).all()
    
    # 初始化统计数据
    stats = {
        'file_count': len(all_files),
        'startup_file_count': 0,
        'implementation_file_count': 0,
        'completion_file_count': 0,
        'ethics_file_count': 0,
        'protocol_file_count': 0,
        'raw_data_file_count': 0,
        'financial_file_count': 0,
        'other_file_count': 0
    }
    
    # 统计各类型文件数量（使用统一的映射函数）
    for file in all_files:
        # 获取映射后的文件类型
        mapped_type = get_mapped_file_type(file.file_type)

        if mapped_type == 'startup':
            stats['startup_file_count'] += 1
        elif mapped_type == 'implementation':
            stats['implementation_file_count'] += 1
        elif mapped_type == 'completion':
            stats['completion_file_count'] += 1
        elif mapped_type == 'ethics':
            stats['ethics_file_count'] += 1
        elif mapped_type == 'protocol':
            stats['protocol_file_count'] += 1
        elif mapped_type == 'raw_data':
            stats['raw_data_file_count'] += 1
        elif mapped_type == 'financial':
            stats['financial_file_count'] += 1
        else:
            stats['other_file_count'] += 1
    
    # 获取项目记录数（如果有数据集）
    record_count = 0
    if project.dataset_id:
        try:
            # 直接从dataset_entries表中获取对应dataset_id的记录数
            result = DatasetEntry.query.filter_by(dataset_id=project.dataset_id).count()
            record_count = result
            current_app.logger.info(f"项目 {project_id} 的实际记录数: {record_count}")
        except Exception as e:
            current_app.logger.error(f"获取项目记录数失败: {str(e)}")
    
    stats['record_count'] = record_count
    
    return jsonify({
        'success': True,
        **stats
    })

# 添加一个新的路由，与前端请求路径一致
@projects.route('/api/projects/<int:project_id>/stats', methods=['GET'])
@login_required
def get_project_stats_alt(project_id):
    """获取项目统计数据的替代路由，保持与前端请求一致"""
    return get_project_stats(project_id)

@projects.route('/api/files/<int:file_id>', methods=['GET'])
@login_required
def get_file_info(file_id):
    """获取文件信息"""
    # 获取文件信息
    project_file = ProjectFile.query.get_or_404(file_id)
    
    # 检查用户是否有权限访问文件
    project = AnalysisProject.query.get(project_file.project_id)
    if not project:
        return jsonify({
            'success': False,
            'message': '项目不存在'
        }), 404
    
    # 确认用户有权限访问该项目
    if project.created_by != current_user.id:
        # 检查是否为多中心项目且用户是协作者
        is_collaborator = False
        if project.is_multi_center and project.collaborators:
            try:
                collaborators = json.loads(project.collaborators)
                if str(current_user.id) in collaborators or current_user.id in collaborators:
                    is_collaborator = True
            except:
                pass
        
        if not is_collaborator:
            return jsonify({
                'success': False,
                'message': '您没有权限访问该文件'
            }), 403
    
    # 构建文件信息
    file_info = {
        'id': project_file.id,
        'filename': project_file.filename,
        'file_type': project_file.file_type,
        'description': project_file.description,
        'size': project_file.size,
        'size_readable': get_human_readable_size(project_file.size),
        'upload_date': project_file.upload_date.strftime('%Y-%m-%d %H:%M:%S'),
        'uploaded_by': project_file.uploaded_by,
        'uploaded_by_name': project_file.uploaded_by_name,
        'project_id': project_file.project_id
    }
    
    return jsonify({
        'success': True,
        'file': file_info
    })
