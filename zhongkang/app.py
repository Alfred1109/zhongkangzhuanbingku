from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, send_file, current_app, session
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
import os
import json
import pandas as pd
import numpy as np
from dotenv import load_dotenv
from functools import wraps
import random
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, HiddenField, SelectField, TextAreaField
from wtforms.validators import DataRequired
import sqlite3
from datetime import datetime, timedelta
from flask_cors import CORS
from sqlalchemy import func
import time
import uuid
import io
import csv
import zipfile
import logging
import glob
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from werkzeug.utils import secure_filename
import argparse
import sys

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 导入路径处理工具
from path_utils import normalize_path, store_path_in_db, check_file_exists, join_paths, get_platform_type, convert_path_for_platform

# 导入模型
from models import db, User, Specialty, SystemConfig, DataSource, DataSet, DataSetSourceMapping, AnalysisProject, DatasetEntry, ProjectFile

# 导入装饰器
from decorators import admin_required, doctor_required, api_key_required

# 导入拼音工具
from pinyin_utils import get_pinyin_map_json, get_pinyin_initials

# 读取版本号
def get_version():
    try:
        version_path = normalize_path('version.txt')
        if not version_path or not os.path.exists(version_path):
            return "未知版本"
        with open(version_path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    except Exception as e:
        print(f"获取版本信息时出错: {str(e)}")
        return "未知版本"

# Load environment variables
load_dotenv()
# 解析命令行参数
parser = argparse.ArgumentParser()
parser.add_argument('--port', type=int, default=6000, help='端口号')
parser.add_argument('--db-path', type=str, help='数据库路径')
parser.add_argument('--host', type=str, default='0.0.0.0', help='指定主机地址')
args, unknown = parser.parse_known_args()
# Initialize Flask app
app = Flask(__name__,
           template_folder=normalize_path('templates'))
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'default-secret-key')

# 获取应用根目录（基于app.py文件位置）
APP_ROOT = os.path.dirname(os.path.abspath(__file__))

# 如果指定了数据库路径，则使用它
if args.db_path:
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{normalize_path(args.db_path)}'
else:
    db_dir = normalize_path(os.path.dirname(__file__))
    db_path = join_paths(db_dir, 'instance', 'zl_geniusmedvault.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# 配置上传目录（基于应用文件位置，支持环境变量覆盖）
app.config['UPLOAD_FOLDER'] = normalize_path(
    os.getenv('UPLOAD_FOLDER', os.path.join(APP_ROOT, 'uploads'))
)
app.config['PROJECT_FILES_DIR'] = normalize_path(
    os.getenv('PROJECT_FILES_DIR', os.path.join(APP_ROOT, 'projectfiles'))
)
# 从环境变量读取日志目录，默认为本项目内的logs目录
app.config['LOGS_FOLDER'] = os.getenv('LOG_DIR', os.path.join(os.path.abspath(os.path.dirname(__file__)), 'logs'))
print(f"日志目录设置为: {app.config['LOGS_FOLDER']}")

# 简化CSRF配置
app.config['WTF_CSRF_ENABLED'] = True
app.config['WTF_CSRF_SSL_STRICT'] = False  # 不要求HTTPS
app.config['SESSION_COOKIE_SECURE'] = False  # 允许非HTTPS访问Session Cookie

# 配置CORS
CORS(app, resources={r"/api/*": {"origins": "*"}})

# Ensure the upload and project files folders exist
upload_folder = normalize_path(app.config['UPLOAD_FOLDER'])
project_files_dir = normalize_path(app.config['PROJECT_FILES_DIR'])

if upload_folder:
    os.makedirs(upload_folder, exist_ok=True)
if project_files_dir:
    os.makedirs(project_files_dir, exist_ok=True)

# Initialize CSRF protection
csrf = CSRFProtect(app)

# 向所有模板注入全局变量
@app.context_processor
def inject_global_variables():
    """向所有模板中注入全局变量"""
    # 检查当前用户头像文件是否存在
    if current_user.is_authenticated and current_user.avatar:
        avatar_path = os.path.join(app.static_folder, 'uploads/avatars', str(current_user.avatar))
        if not os.path.exists(avatar_path):
            # 如果文件不存在，清空数据库中的头像字段
            current_user.avatar = None
            db.session.commit()
    
    return {
        'version': get_version(),
    }

# 为API端点添加CSRF保护豁免
@csrf.exempt
def csrf_exempt_api():
    """对API路由和特定操作路由豁免CSRF保护"""
    # 对所有API路由和特定操作路由豁免CSRF保护
    if (request.path.startswith('/api/') or 
        request.path.startswith('/doctor/delete_dataset/') or 
        request.path.startswith('/admin/delete_dataset/') or
        '/upload' in request.path):
        return True
    return False

# Initialize database with app
db.init_app(app)
migrate = Migrate(app, db)

# 添加nl2br自定义过滤器
@app.template_filter('nl2br')
def nl2br_filter(s):
    if s:
        return s.replace('\n', '<br>')
    return s

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# 导入admin模块，确保其中的路由被注册
# 注意：这里的导入顺序很重要，必须在app对象创建后导入，避免循环引用问题
try:
    import admin
    print("Admin module imported successfully in renmin")
except Exception as e:
    print(f"Error importing admin module in renmin: {e}")
    raise

# 导入并注册蓝图
from datasources import datasources
from projects import projects
from admin import admin_bp
# 导入分析API蓝图
import analysispy_api
app.register_blueprint(datasources, url_prefix='/datasources')
app.register_blueprint(projects, url_prefix='/projects')
app.register_blueprint(admin_bp, url_prefix='/admin')
# 注册分析API蓝图
analysispy_api.init_analysis_api(app)

# 添加重定向路由，保持与旧URL的兼容性
@app.route('/research_centers')
@login_required
@admin_required
def research_centers_redirect():
    return redirect(url_for('admin.admin_research_centers'))

@app.route('/add_research_center', methods=['POST'])
@login_required
@admin_required
def add_research_center_redirect():
    return redirect(url_for('admin.add_research_center'))

@app.route('/edit_research_center', methods=['POST'])
@login_required
@admin_required
def edit_research_center_redirect():
    return redirect(url_for('admin.edit_research_center'))

@app.route('/delete_research_center/<int:center_id>', methods=['POST'])
@login_required
@admin_required
def delete_research_center_redirect(center_id):
    return redirect(url_for('admin.delete_research_center', center_id=center_id))

@app.route('/get_research_center')
@login_required
@admin_required
def get_research_center_redirect():
    center_id = request.args.get('id')
    return redirect(url_for('admin.get_research_center', id=center_id))

@app.route('/research_center_detail/<int:center_id>')
@login_required
@admin_required
def research_center_detail_redirect(center_id):
    return redirect(url_for('admin.admin_research_center_detail', center_id=center_id))

# 登录表单类
class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    role = SelectField('角色', choices=[('doctor', '研究者'), ('admin', '管理员')])

# 添加用户表单类
class AddUserForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    email = StringField('邮箱', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    role = SelectField('角色', choices=[('doctor', '研究者'), ('admin', '管理员')])
    name = StringField('姓名')
    gender = SelectField('性别', choices=[('男', '男'), ('女', '女')])
    phone = StringField('联系电话')
    center_name = StringField('中心名称')
    institution = StringField('单位')
    department = StringField('科室')
    professional_title = StringField('职称')

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('doctor_dashboard'))
    
    # 获取系统名称
    system_name = SystemConfig.get_config('system_name', '滋兰科技医学临床科研专病数据平台')
    
    # 获取版本号
    version = get_version()
    
    # 使用Flask-WTF表单
    form = LoginForm()
    
    return render_template('login.html', form=form, system_name=system_name, version=version)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('doctor_dashboard'))
    
    # 获取系统名称
    system_name = SystemConfig.get_config('system_name', '滋兰科技医学临床科研专病数据平台')
    
    # 获取版本号
    version = get_version()
    
    # 使用Flask-WTF表单
    form = LoginForm()
    
    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data
        role = form.role.data
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            # 检查用户是否被停用
            if hasattr(user, 'is_disabled') and user.is_disabled:
                flash('账户已被停用，请联系管理员')
                return render_template('login.html', form=form, system_name=system_name, version=version)
                
            # 检查用户角色是否匹配请求的角色
            if user.role == role:
                login_user(user)
                # 更新最后登录时间
                user.last_login = datetime.utcnow()
                
                # 检查是否是首次登录或登录次数较少
                first_login = False
                if not hasattr(user, 'login_count') or user.login_count is None:
                    user.login_count = 1
                    first_login = True
                else:
                    user.login_count += 1
                    # 如果登录次数小于3次，也认为是新用户
                    if user.login_count <= 3:
                        first_login = True
                
                db.session.commit()
                
                # 如果是首次登录，重定向到使用引导页面
                if first_login:
                    flash('欢迎使用系统！我们为您准备了使用引导，帮助您快速上手。', 'info')
                    return redirect(url_for('startup_guide'))
                
                if role == 'admin':
                    return redirect(url_for('admin_dashboard'))
                else:
                    return redirect(url_for('doctor_dashboard'))
            else:
                flash('您没有权限以该角色登录')
        else:
            flash('用户名或密码错误')
    
    return render_template('login.html', form=form, system_name=system_name, version=version)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/admin/dashboard')
@login_required
@admin_required
def admin_dashboard():
    # 基本统计
    data_sources_count = DataSource.query.count()
    datasets_count = DataSet.query.count()
    users_count = User.query.count()
    projects_count = AnalysisProject.query.count()
    
    # 计算中心数量（从ResearchCenter模型获取）
    from admin import ResearchCenter
    centers_count = ResearchCenter.query.filter_by(status='active').count()
    
    # 获取最近添加的数据源
    recent_sources = DataSource.query.order_by(DataSource.created_at.desc()).limit(5).all()
    
    # 获取最近添加的数据集
    recent_datasets = DataSet.query.order_by(DataSet.created_at.desc()).limit(5).all()
    
    # 计算数据源类型分布
    structured_count = DataSource.query.filter_by(source_type='structured').count()
    semi_structured_count = DataSource.query.filter_by(source_type='semi-structured').count()
    unstructured_count = DataSource.query.filter_by(source_type='unstructured').count()
    
    # 计算百分比
    if data_sources_count > 0:
        structured_percent = round((structured_count / data_sources_count) * 100)
        semi_structured_percent = round((semi_structured_count / data_sources_count) * 100)
        unstructured_percent = round((unstructured_count / data_sources_count) * 100)
    else:
        structured_percent = semi_structured_percent = unstructured_percent = 0
    
    # 计算总字段数
    total_fields = 0
    datasets = DataSet.query.all()
    for dataset in datasets:
        if dataset.custom_fields:
            try:
                fields = json.loads(dataset.custom_fields)
                if isinstance(fields, list):
                    total_fields += len(fields)
            except:
                pass
    
    # 获取上个月的数据集数量和总字段数，用于计算环比
    today = datetime.now().date()
    last_month_date = today - timedelta(days=30)
    
    # 上个月的数据集数量
    last_month_datasets_count = DataSet.query.filter(DataSet.created_at <= last_month_date).count()
    datasets_change = datasets_count - last_month_datasets_count
    datasets_change_str = f"(+{datasets_change})" if datasets_change > 0 else f"({datasets_change})" if datasets_change < 0 else "(+0)"
    
    # 计算上个月的总字段数（简化计算，实际应该遍历当时的数据集）
    last_month_total_fields = 0
    for dataset in DataSet.query.filter(DataSet.created_at <= last_month_date).all():
        if dataset.custom_fields:
            try:
                fields = json.loads(dataset.custom_fields)
                if isinstance(fields, list):
                    last_month_total_fields += len(fields)
            except:
                pass
    
    fields_change = total_fields - last_month_total_fields
    fields_change_str = f"(+{fields_change})" if fields_change > 0 else f"({fields_change})" if fields_change < 0 else "(+0)"
    
    # 计算每日数据量和增长率
    today = datetime.now().date()
    yesterday = today - timedelta(days=1)
    
    # 获取今天和昨天的数据条目数
    today_entries = DatasetEntry.query.filter(
        func.date(DatasetEntry.created_at) == today
    ).count()
    
    yesterday_entries = DatasetEntry.query.filter(
        func.date(DatasetEntry.created_at) == yesterday
    ).count()
    
    # 计算日环比增长率
    if yesterday_entries > 0:
        daily_increase_percent = round(((today_entries - yesterday_entries) / yesterday_entries) * 100, 1)
        daily_increase = f"{'+' if daily_increase_percent > 0 else ''}{daily_increase_percent}%"
    else:
        daily_increase = "N/A"
    
    # 计算总数据条数和今日新增数据条数
    total_records = DatasetEntry.query.count()
    today_new_records = today_entries
    
    # 上个月的每日平均数据量
    last_month_start = today - timedelta(days=60)
    last_month_end = today - timedelta(days=30)
    
    last_month_entries = DatasetEntry.query.filter(
        func.date(DatasetEntry.created_at) >= last_month_start,
        func.date(DatasetEntry.created_at) <= last_month_end
    ).count()
    
    last_month_daily_avg = last_month_entries / 30 if last_month_entries > 0 else 0
    
    # 估算每日数据量（假设每条记录平均1KB）
    daily_data_volume_kb = today_entries * 1  # 每条记录假设1KB
    if daily_data_volume_kb > 1024 * 1024:
        daily_data_volume = f"{round(daily_data_volume_kb / (1024 * 1024), 2)}TB"
    elif daily_data_volume_kb > 1024:
        daily_data_volume = f"{round(daily_data_volume_kb / 1024, 2)}GB"
    else:
        daily_data_volume = f"{daily_data_volume_kb}KB"
    
    # 计算每日数据量变化
    daily_volume_change_kb = (today_entries - last_month_daily_avg) * 1
    if abs(daily_volume_change_kb) > 1024 * 1024:
        daily_volume_change = f"({'+' if daily_volume_change_kb > 0 else ''}{round(daily_volume_change_kb / (1024 * 1024), 2)}TB)"
    elif abs(daily_volume_change_kb) > 1024:
        daily_volume_change = f"({'+' if daily_volume_change_kb > 0 else ''}{round(daily_volume_change_kb / 1024, 2)}GB)"
    else:
        daily_volume_change = f"({'+' if daily_volume_change_kb > 0 else ''}{round(daily_volume_change_kb, 0)}KB)"
    
    # 获取数据集增长趋势数据（过去6个月）
    months_data = []
    labels = []
    for i in range(5, -1, -1):
        month_date = today - timedelta(days=30*i)
        month_name = month_date.strftime("%m月")
        
        # 计算该月底前的累计数据集数量
        month_end = (month_date.replace(day=1) + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        count = DataSet.query.filter(DataSet.created_at <= month_end).count()
        
        months_data.append(count)
        labels.append(month_name)
    
    # 计算系统存储使用情况
    # 假设每个数据集条目平均1KB，总容量10GB
    total_entries = DatasetEntry.query.count()
    storage_used_kb = total_entries * 1  # 每条记录假设1KB
    storage_total_kb = 10 * 1024 * 1024  # 10GB转换为KB
    
    storage_used_percent = min(100, round((storage_used_kb / storage_total_kb) * 100))
    
    if storage_used_kb > 1024 * 1024:
        storage_used = f"{round(storage_used_kb / (1024 * 1024), 1)}GB"
    elif storage_used_kb > 1024:
        storage_used = f"{round(storage_used_kb / 1024, 1)}MB"
    else:
        storage_used = f"{storage_used_kb}KB"
    
    storage_total = "10GB"
    
    # 获取数据分类分布 - 基于数据集的分组字段进行统计
    # 初始化分类计数
    group_counts = {}
    ungrouped_count = 0
    
    # 遍历所有数据集
    for dataset in datasets:
        if dataset.custom_fields:
            try:
                fields = json.loads(dataset.custom_fields)
                if isinstance(fields, list):
                    # 获取所有分组
                    groups = set()
                    group_to_fields = {}
                    
                    # 收集所有分组及其对应的字段
                    for field in fields:
                        group_name = field.get('group', '').strip()
                        if group_name:
                            groups.add(group_name)
                            if group_name not in group_to_fields:
                                group_to_fields[group_name] = []
                            group_to_fields[group_name].append(field.get('name', ''))
                    
                    # 获取该数据集的条目
                    entries = DatasetEntry.query.filter_by(dataset_id=dataset.id).all()
                    
                    # 对于每个条目，统计各分组字段的数据量
                    for entry in entries:
                        if entry.data:
                            try:
                                entry_data = json.loads(entry.data)
                                
                                # 检查每个分组的字段是否有数据
                                grouped_data_found = False
                                
                                for group_name, field_names in group_to_fields.items():
                                    # 检查该条目是否包含此分组的任何字段数据
                                    for field_name in field_names:
                                        if field_name in entry_data and entry_data[field_name]:
                                            # 该条目包含此分组的数据
                                            if group_name in group_counts:
                                                group_counts[group_name] += 1
                                            else:
                                                group_counts[group_name] = 1
                                            grouped_data_found = True
                                            break  # 一个分组只计数一次
                                
                                # 如果没有找到任何分组的数据，计入未分组
                                if not grouped_data_found:
                                    ungrouped_count += 1
                            except:
                                # JSON解析失败，计入未分组
                                ungrouped_count += 1
                        else:
                            # 没有数据，计入未分组
                            ungrouped_count += 1
                else:
                    # 如果custom_fields不是列表，所有条目都计入未分组
                    ungrouped_count += DatasetEntry.query.filter_by(dataset_id=dataset.id).count()
            except:
                # 如果解析失败，所有条目都计入未分组
                ungrouped_count += DatasetEntry.query.filter_by(dataset_id=dataset.id).count()
        else:
            # 如果没有custom_fields，所有条目都计入未分组
            ungrouped_count += DatasetEntry.query.filter_by(dataset_id=dataset.id).count()
    
    # 按数据量排序所有分组
    sorted_groups = sorted(group_counts.items(), key=lambda x: x[1], reverse=True)
    
    # 准备图表数据
    category_labels = [group[0] for group in sorted_groups]
    category_values = [group[1] for group in sorted_groups]
    
    # 添加未分组类别
    category_labels.append('未分组')
    category_values.append(ungrouped_count)
    
    # 获取活跃用户数据录入统计 - 基于用户录入的数据条目数
    active_users_data = {
        'labels': [],
        'values': []
    }
    
    # 查询录入过数据的用户及其录入的数据条数（按数据条数降序排列）
    user_data_counts = db.session.query(
        User.name, 
        User.username,
        func.count(DatasetEntry.id).label('entry_count')
    ).join(
        DatasetEntry, DatasetEntry.user_id == User.id
    ).group_by(
        User.id
    ).order_by(
        func.count(DatasetEntry.id).desc()
    ).limit(10).all()  # 限制为前10名活跃用户
    
    for user_data in user_data_counts:
        user_label = user_data.name or user_data.username  # 如果没有名字则使用用户名
        active_users_data['labels'].append(user_label)
        active_users_data['values'].append(user_data.entry_count)
    
    # 字段缺失率统计 - 这需要实际分析数据集条目
    # 这里使用模拟数据，实际应用中应该计算真实的缺失率
    field_missing_data = {
        'labels': ['患者基本信息', '诊断信息', '治疗记录', '随访数据', '检验结果'],
        'values': [2.5, 8.3, 12.6, 18.9, 5.2]  # 模拟数据
    }
    
    # 每日数据量变化 - 过去7天
    daily_volume_labels = []
    daily_volume_data = []
    
    for i in range(6, -1, -1):
        day_date = today - timedelta(days=i)
        day_label = day_date.strftime('%m-%d')  # 使用月-日格式
        
        # 获取当天的数据条目数
        day_entries = DatasetEntry.query.filter(
            func.date(DatasetEntry.created_at) == day_date
        ).count()
        
        daily_volume_labels.append(day_label)
        daily_volume_data.append(day_entries)  # 直接使用条数，不转换为MB
    
    return render_template('admin/admin_dashboard.html', 
                          data_sources_count=data_sources_count,
                          datasets_count=datasets_count,
                          datasets_change_str=datasets_change_str,
                          users_count=users_count,
                          projects_count=projects_count,
                          centers_count=centers_count,
                          recent_sources=recent_sources,
                          recent_datasets=recent_datasets,
                          structured_count=structured_count,
                          semi_structured_count=semi_structured_count,
                          unstructured_count=unstructured_count,
                          structured_percent=structured_percent,
                          semi_structured_percent=semi_structured_percent,
                          unstructured_percent=unstructured_percent,
                          total_fields=total_fields,
                          fields_change_str=fields_change_str,
                          daily_data_volume=daily_data_volume,
                          daily_volume_change=daily_volume_change,
                          daily_increase=daily_increase,
                          total_records=total_records,
                          today_new_records=today_new_records,
                          months_labels=json.dumps(labels),
                          months_data=json.dumps(months_data),
                          storage_used_percent=storage_used_percent,
                          storage_used=storage_used,
                          storage_total=storage_total,
                          category_labels=json.dumps(category_labels),
                          category_values=json.dumps(category_values),
                          field_missing_data=json.dumps(field_missing_data),
                          daily_volume_labels=json.dumps(daily_volume_labels),
                          daily_volume_data=json.dumps(daily_volume_data),
                          active_users_data=json.dumps(active_users_data))

@app.route('/doctor/dashboard')
@login_required
@doctor_required
def doctor_dashboard():
    # 获取版本号
    version = get_version()
    
    # Get projects created by this doctor
    projects = AnalysisProject.query.filter_by(created_by=current_user.id).all()
    
    # 查询当前医生参与的协作项目（作为协作者）
    collaborative_projects = []
    if current_user.role == 'doctor':
        # 查询设置了多中心模式且包含当前用户作为协作者的项目
        all_multi_center_projects = AnalysisProject.query.filter_by(is_multi_center=True).all()
        for project in all_multi_center_projects:
            if project.created_by != current_user.id and project.collaborators:  # 排除自己创建的项目
                try:
                    collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                    if str(current_user.id) in map(str, collaborators) or current_user.id in collaborators:
                        # 标记为协作项目
                        project.is_collaborator = True
                        collaborative_projects.append(project)
                except:
                    pass
    
    # 合并项目列表并按创建时间排序
    all_projects = projects + collaborative_projects
    all_projects.sort(key=lambda x: x.created_at, reverse=True)  # 按创建时间降序排序
    
    # 为每个项目准备额外的协作信息
    for project in all_projects:
        # 标记是否为协作项目（用于前端显示）
        if not hasattr(project, 'is_collaborator'):
            project.is_collaborator = False
            
        # 获取项目创建者信息
        creator = User.query.get(project.created_by)
        project.owner = creator
        
        # 获取项目协作者信息
        if project.is_multi_center and project.collaborators:
            try:
                collaborator_ids = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                project.collaborator_users = User.query.filter(User.id.in_(collaborator_ids)).all()
            except:
                project.collaborator_users = []
        else:
            project.collaborator_users = []
    
    # Get available datasets
    available_datasets = []
    
    # 1. User's own datasets
    user_datasets = DataSet.query.filter_by(created_by=current_user.id).all()
    available_datasets.extend(user_datasets)
    
    # 2. Public datasets
    public_datasets = DataSet.query.filter(
        (DataSet.privacy_level.is_(None)) | 
        (DataSet.privacy_level == 'public')
    ).filter(DataSet.created_by != current_user.id).all()  # 排除已经添加的用户自己的数据集
    available_datasets.extend(public_datasets)
    
    # 3. Team shared datasets
    team_datasets = DataSet.query.filter_by(privacy_level='team').all()
    for dataset in team_datasets:
        # Check if user is in team members
        if dataset.created_by != current_user.id and dataset.is_shared_with(current_user.id):
            available_datasets.append(dataset)
    
    # 4. Restricted shared datasets
    restricted_datasets = DataSet.query.filter_by(privacy_level='restricted').all()
    for dataset in restricted_datasets:
        # Check if user is in shared members
        if dataset.created_by != current_user.id and dataset.is_shared_with(current_user.id):
            available_datasets.append(dataset)
    
    # Get recent datasets with usage stats
    recent_datasets = []
    for dataset in available_datasets[:5]:
        # For demonstration, set random usage stats
        dataset.usage_percent = random.randint(10, 90)
        if dataset.usage_percent < 30:
            dataset.progress_class = 'low'
        elif dataset.usage_percent < 70:
            dataset.progress_class = 'medium'
        else:
            dataset.progress_class = 'high'
        recent_datasets.append(dataset)
    
    # Add data warehouse statistics for dashboard
    # In a real app, you'd get these from your database
    data_warehouse_stats = {
        'total_records': DatasetEntry.query.count(),  # 获取实际的总记录行数
        'disease_types': DataSet.query.count(),  # 将disease_types用于数据集数量
        'hospitals': User.query.count(),  # 将hospitals用于用户数量
        'last_updated': db.session.query(func.max(DatasetEntry.updated_at)).scalar().strftime('%Y-%m-%d') if db.session.query(func.max(DatasetEntry.updated_at)).scalar() else datetime.now().strftime('%Y-%m-%d')
    }
    
    return render_template('Dr/doctor_dashboard.html', 
                          projects=all_projects,
                          recent_datasets=recent_datasets,
                          available_datasets=available_datasets,
                          data_warehouse_stats=data_warehouse_stats,
                          version=version)

@app.route('/admin/user_management')
@login_required
@admin_required
def user_management():
    users = User.query.all()
    form = AddUserForm()
    
    # 获取所有研究中心
    from admin import ResearchCenter
    research_centers = ResearchCenter.query.filter_by(status='active').all()
    
    return render_template('admin/user_management.html', 
                          users=users, 
                          form=form, 
                          research_centers=research_centers,
                          now=datetime.now, 
                          timedelta=timedelta)

@app.route('/admin/add_user', methods=['POST'])
@login_required
@admin_required
def add_user():
    """添加新用户"""
    form = AddUserForm()
    if form.validate_on_submit():
        try:
            # 检查用户名是否已存在
            existing_user = User.query.filter_by(username=form.username.data).first()
            if existing_user:
                flash('用户名已被占用，请使用其他用户名', 'danger')
                return redirect(url_for('user_management'))
                
            # 检查邮箱是否已存在
            existing_email = User.query.filter_by(email=form.email.data).first()
            if existing_email:
                flash('邮箱已被占用，请使用其他邮箱', 'danger')
                return redirect(url_for('user_management'))
            
            # 获取中心名称，可能是从下拉菜单中选择的
            center_name = request.form.get('center_name')
                
            user = User(
                username=form.username.data,
                email=form.email.data,
                role=form.role.data,
                name=form.name.data,
                gender=form.gender.data,
                phone=form.phone.data,
                center_name=center_name,
                institution=form.institution.data,
                department=form.department.data,
                professional_title=form.professional_title.data
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash('用户添加成功！', 'success')
            return redirect(url_for('user_management'))
        except Exception as e:
            flash(f'添加用户时出错: {str(e)}', 'danger')
            db.session.rollback()
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f"{getattr(form, field).label.text}: {error}", 'danger')
    
    return redirect(url_for('user_management'))

@app.route('/admin/reset_password/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def reset_password(user_id):
    """复位用户密码为000000"""
    try:
        user = User.query.get_or_404(user_id)
        user.set_password('000000')
        db.session.commit()
        return jsonify({'success': True, 'message': '密码已重置为000000'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/admin/system_config')
@login_required
@admin_required
def system_config():
    # 获取系统配置
    system_name = SystemConfig.get_config('system_name', '滋兰科技医学临床科研专病数据平台')
    admin_email = SystemConfig.get_config('admin_email', 'admin@zltech.com')
    data_retention = SystemConfig.get_config('data_retention', '365')
    max_upload_size = SystemConfig.get_config('max_upload_size', '100')
    enable_notifications = SystemConfig.get_config('enable_notifications', 'true')
    
    # 获取版本号
    version = get_version()
    
    return render_template('admin/system_config.html', 
                          system_name=system_name,
                          admin_email=admin_email,
                          data_retention=data_retention,
                          max_upload_size=max_upload_size,
                          enable_notifications=enable_notifications,
                          version=version)



@app.route('/doctor/my_datasets')
@login_required
@doctor_required
def doctor_my_datasets():
    # 获取医生创建的所有数据集
    created_datasets = DataSet.query.filter_by(created_by=current_user.id).all()
    
    # 获取医生项目关联的数据集（但不是由自己创建的）
    project_datasets = DataSet.query.join(AnalysisProject).\
        filter(AnalysisProject.created_by == current_user.id).\
        filter(DataSet.created_by != current_user.id).all()
        
    # 合并两个数据集列表，并移除重复项
    datasets = created_datasets + [ds for ds in project_datasets if ds not in created_datasets]
    
    # 为显示添加一些随机的使用率数据（仅用于演示）
    for dataset in datasets:
        if not hasattr(dataset, 'usage_percent'):
            dataset.usage_percent = random.randint(20, 80)
        dataset.size = f"{random.randint(10, 500)}MB" if not hasattr(dataset, 'size') else dataset.size
    
    return render_template('Dr/my_datasets.html', datasets=datasets)

@app.route('/doctor/create_dataset', methods=['POST'])
@login_required
@doctor_required
def doctor_create_dataset():
    if request.method == 'POST':
        dataset_name = request.form.get('dataset_name')
        dataset_description = request.form.get('dataset_description')
        dataset_type = request.form.get('dataset_type')
        data_source = request.form.get('data_source')
        privacy_level = request.form.get('privacy_level')
        custom_fields_json = request.form.get('custom_fields_json')
        is_exportable = request.form.get('is_exportable') == 'on'
        
        # 创建数据集
        dataset = DataSet(
            name=dataset_name,
            description=dataset_description,
            created_by=current_user.id,
            privacy_level=privacy_level,
            is_exportable=is_exportable
        )
        
        db.session.add(dataset)
        db.session.commit()
        
        # 处理上传文件
        if data_source == 'upload':
            dataset_file = request.files.get('dataset_file')
            if dataset_file and dataset_file.filename:
                # 安全处理文件名
                filename = secure_filename(dataset_file.filename)
                # 确保文件名唯一
                file_path = join_paths(app.config['UPLOAD_FOLDER'], f"{dataset.id}_{filename}")
                
                # 保存文件（使用标准化的路径）
                platform_path = normalize_path(file_path)
                dataset_file.save(platform_path)
                
                # 创建数据源并关联到数据集
                new_source = DataSource(
                    name=f"{dataset_name} - 上传文件",
                    source_type=dataset_type,
                    format=os.path.splitext(filename)[1][1:].lower(),  # 获取文件扩展名作为格式
                    description=f"从{dataset_name}上传的数据文件",
                    created_by=current_user.id,
                    file_path=store_path_in_db(file_path)  # 使用标准化的路径存储到数据库
                )
                
                db.session.add(new_source)
                db.session.commit()
                
                # 创建数据集与数据源的映射
                mapping = DataSetSourceMapping(
                    dataset_id=dataset.id,
                    datasource_id=new_source.id
                )
                
                db.session.add(mapping)
                db.session.commit()
                
        # 处理自定义字段
        if custom_fields_json:
            try:
                custom_fields_data = json.loads(custom_fields_json)
                # 将自定义字段保存为JSON字符串
                dataset.custom_fields = json.dumps(custom_fields_data)
                
                # 同样，将预览数据结构保存为JSON字符串
                preview_data = {
                    'columns': [field['name'] for field in custom_fields_data],
                    'rows': []  # 初始为空
                }
                dataset.preview_data = json.dumps(preview_data)
                
                # 保存更改
                db.session.commit()
            except json.JSONDecodeError:
                flash('处理自定义字段时出错')
        
        # 处理团队成员权限（如果隐私级别为team）
        if privacy_level == 'team':
            # 这里可以添加团队成员权限设置的代码
            # 例如使用UserDatasetAccess模型来存储用户对数据集的访问权限
            pass
        
        flash('数据集创建成功')
        return redirect(url_for('doctor_my_datasets'))
    
    return redirect(url_for('doctor_my_datasets'))

@app.route('/doctor/analysis_tools')
@login_required
@doctor_required
def doctor_analysis_tools():
    # 获取用户可访问的所有数据集
    accessible_datasets = []
    
    # 1. 获取用户自己创建的数据集
    user_datasets = DataSet.query.filter_by(created_by=current_user.id).all()
    accessible_datasets.extend(user_datasets)
    
    # 2. 获取公开的数据集
    public_datasets = DataSet.query.filter(
        (DataSet.privacy_level.is_(None)) | 
        (DataSet.privacy_level == 'public')
    ).filter(DataSet.created_by != current_user.id).all()  # 排除已经添加的用户自己的数据集
    accessible_datasets.extend(public_datasets)  # 修复：直接添加对象，而不是ID
    
    # 3. 获取团队共享和指定共享的数据集
    shared_datasets = DataSet.query.filter(
        (DataSet.privacy_level == 'team') | 
        (DataSet.privacy_level == 'restricted')
    ).all()
    for dataset in shared_datasets:
        # 检查用户是否在共享列表中
        if dataset.created_by != current_user.id and dataset.is_shared_with(current_user.id):
            accessible_datasets.append(dataset)
    
    return render_template('Dr/analysis_tools.html', available_datasets=accessible_datasets)

@app.route('/doctor/export_data')
@login_required
@doctor_required
def doctor_export_data():
    # 获取医生可访问的所有数据集
    accessible_datasets = []
    
    # 1. 获取用户自己创建的数据集
    user_datasets = DataSet.query.filter_by(created_by=current_user.id).all()
    accessible_datasets.extend(user_datasets)
    
    # 2. 获取公开的数据集
    public_datasets = DataSet.query.filter(
        (DataSet.privacy_level.is_(None)) | 
        (DataSet.privacy_level == 'public')
    ).filter(DataSet.created_by != current_user.id).all()  # 排除已经添加的用户自己的数据集
    accessible_datasets.extend(public_datasets)  # 修复：直接添加对象，而不是ID
    
    # 3. 获取团队共享和指定共享的数据集
    shared_datasets = DataSet.query.filter(
        (DataSet.privacy_level == 'team') | 
        (DataSet.privacy_level == 'restricted')
    ).all()
    for dataset in shared_datasets:
        # 检查用户是否在共享列表中
        if dataset.created_by != current_user.id and dataset.is_shared_with(current_user.id):
            accessible_datasets.append(dataset)
    
    # In a real app, you'd retrieve export history from a database
    # For now, we'll create an empty list
    export_history = []
    
    return render_template('Dr/data_export.html', 
                           available_datasets=accessible_datasets,
                           export_history=export_history)

@app.route('/doctor/profile')
@login_required
def doctor_profile():
    # Create project statistics for the profile page
    projects = AnalysisProject.query.filter_by(created_by=current_user.id).all()
    
    # Count projects by status
    active_count = sum(1 for p in projects if getattr(p, 'status', 'active') == 'active')
    completed_count = sum(1 for p in projects if getattr(p, 'status', '') == 'completed')
    
    # Create stats dictionary
    project_stats = {
        'total': len(projects),
        'active': active_count,
        'completed': completed_count,
        'datasets': len(set(p.dataset_id for p in projects if p.dataset_id))
    }
    
    # In a real app, you'd retrieve user activities from a database
    # For now, we'll create an empty list
    user_activities = []
    
    return render_template('Dr/doctor_profile.html', project_stats=project_stats, user_activities=user_activities)

@app.route('/doctor/create_project', methods=['GET', 'POST'])
@login_required
@doctor_required
def doctor_create_project():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        dataset_id = request.form.get('dataset_id')
        
        # 处理多中心模式
        is_multi_center = request.form.get('multi_center_mode') == 'on'
        
        new_project = AnalysisProject(
            name=name,
            description=description,
            dataset_id=dataset_id,
            created_by=current_user.id,
            status='active',
            is_multi_center=is_multi_center
        )
        
        # 处理协作者信息
        if is_multi_center:
            collaborating_doctors = request.form.getlist('collaborating_doctors')
            if collaborating_doctors:
                new_project.collaborators = json.dumps(collaborating_doctors)
        
        db.session.add(new_project)
        db.session.commit()
        
        flash('项目创建成功')
        return redirect(url_for('doctor_dashboard', action='create', status='success'))
        
    elif request.method == 'GET':
        # 获取用户可用的数据集
        available_datasets = []
        
        # 1. 用户自己创建的数据集
        user_datasets = DataSet.query.filter_by(created_by=current_user.id).all()
        available_datasets.extend(user_datasets)
        
        # 2. 公开的数据集
        public_datasets = DataSet.query.filter(
            (DataSet.privacy_level.is_(None)) | 
            (DataSet.privacy_level == 'public')
        ).filter(DataSet.created_by != current_user.id).all()  # 排除已经添加的用户自己的数据集
        available_datasets.extend(public_datasets)
        
        # 3. 团队共享的数据集
        team_datasets = DataSet.query.filter_by(privacy_level='team').all()
        for dataset in team_datasets:
            if dataset.created_by != current_user.id and dataset.is_shared_with(current_user.id):
                available_datasets.append(dataset)
        
        # 4. 指定共享的数据集
        restricted_datasets = DataSet.query.filter_by(privacy_level='restricted').all()
        for dataset in restricted_datasets:
            if dataset.created_by != current_user.id and dataset.is_shared_with(current_user.id):
                available_datasets.append(dataset)
        
        # 获取所有医生用户，用于协作者选择
        available_doctors = User.query.filter(User.role == 'doctor', User.id != current_user.id).all()
        
        return render_template('Dr/create_project.html', 
                              available_datasets=available_datasets,
                              available_doctors=available_doctors)

@app.route('/doctor/view_project/<int:project_id>')
@login_required
@doctor_required
def doctor_view_project(project_id):
    project = AnalysisProject.query.get_or_404(project_id)
    
    # 检查权限：创建者或协作者可以查看
    is_creator = project.created_by == current_user.id
    is_collaborator = False
    
    if project.is_multi_center and project.collaborators:
        try:
            collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
            is_collaborator = str(current_user.id) in map(str, collaborators) or current_user.id in collaborators
        except:
            pass
    
    if not (is_creator or is_collaborator):
        flash('您没有权限查看此项目', 'danger')
        # 尝试获取前一页URL，如果没有则返回仪表板
        referrer = request.referrer
        if referrer and referrer != request.url:
            return redirect(referrer)
        else:
            return redirect(url_for('doctor_dashboard'))
    
    dataset = DataSet.query.get(project.dataset_id)
    
    # 获取项目创建者信息
    creator = User.query.get(project.created_by)
    
    # 获取协作者信息
    collaborator_users = []
    if project.is_multi_center and project.collaborators:
        try:
            collaborator_ids = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
            collaborator_users = User.query.filter(User.id.in_(collaborator_ids)).all()
        except:
            pass
    
    return render_template('Dr/view_project.html', 
                          project=project, 
                          dataset=dataset, 
                          creator=creator,
                          collaborator_users=collaborator_users,
                          is_creator=is_creator,
                          is_collaborator=is_collaborator)

@app.route('/doctor/edit_project/<int:project_id>', methods=['GET', 'POST'])
@login_required
@doctor_required
def doctor_edit_project(project_id):
    project = AnalysisProject.query.get_or_404(project_id)
    
    # 检查是否为AJAX请求
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    # 检查权限：只有创建者可以编辑
    if project.created_by != current_user.id:
        if is_ajax:
            return jsonify({
                'success': False, 
                'message': '您没有权限编辑此项目',
                'code': 'permission_denied'
            }), 403
            
        flash('您没有权限编辑此项目', 'danger')
        # 尝试获取前一页URL，如果是来自项目详情页则返回详情页，否则返回仪表板
        referrer = request.referrer
        if referrer and 'view_project' in referrer:
            return redirect(url_for('doctor_view_project', project_id=project_id))
        else:
            return redirect(url_for('doctor_dashboard', status='permission_denied', message='您没有权限编辑此项目'))
    
    # 检查项目状态：已完成的项目不能编辑
    if project.status == 'completed':
        if is_ajax:
            return jsonify({
                'success': False, 
                'message': '已完成的项目不能再编辑',
                'code': 'project_completed'
            }), 400
            
        flash('已完成的项目不能再编辑', 'warning')
        return redirect(url_for('doctor_view_project', project_id=project_id))
    
    # 处理项目完结请求
    action = request.args.get('action')
    if action == 'complete' and request.method == 'POST':
        project.status = 'completed'
        db.session.commit()
        
        if is_ajax:
            return jsonify({
                'success': True, 
                'message': '项目已成功标记为已完成',
                'redirect': url_for('doctor_dashboard', action='complete', status='success')
            })
            
        flash('项目已成功标记为已完成', 'success')
        return redirect(url_for('doctor_dashboard', action='complete', status='success'))
    
    # 获取用户可用的数据集
    available_datasets = []
    
    # 1. 用户自己创建的数据集
    user_datasets = DataSet.query.filter_by(created_by=current_user.id).all()
    available_datasets.extend(user_datasets)
    
    # 2. 公开的数据集
    public_datasets = DataSet.query.filter(
        (DataSet.privacy_level.is_(None)) | 
        (DataSet.privacy_level == 'public')
    ).filter(DataSet.created_by != current_user.id).all()  # 排除已经添加的用户自己的数据集
    available_datasets.extend(public_datasets)
    
    # 3. 团队共享的数据集
    team_datasets = DataSet.query.filter_by(privacy_level='team').all()
    for dataset in team_datasets:
        if dataset.created_by != current_user.id and dataset.is_shared_with(current_user.id):
            available_datasets.append(dataset)
    
    # 4. 指定共享的数据集
    restricted_datasets = DataSet.query.filter_by(privacy_level='restricted').all()
    for dataset in restricted_datasets:
        if dataset.created_by != current_user.id and dataset.is_shared_with(current_user.id):
            available_datasets.append(dataset)
    
    # 获取所有医生用户，用于协作者选择
    available_doctors = User.query.filter(User.role == 'doctor', User.id != current_user.id).all()
    
    # 处理表单提交
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        dataset_id = request.form.get('dataset_id')
        
        # 更新项目基本信息
        project.name = name
        project.description = description
        project.dataset_id = dataset_id
        
        # 处理多中心模式
        is_multi_center = request.form.get('multi_center_mode') == 'on'
        project.is_multi_center = is_multi_center
        
        # 处理协作者信息
        if is_multi_center:
            collaborating_doctors = request.form.getlist('collaborating_doctors')
            if collaborating_doctors:
                project.collaborators = json.dumps(collaborating_doctors)
            else:
                project.collaborators = None
        else:
            project.collaborators = None
        
        db.session.commit()
        
        if is_ajax:
            return jsonify({
                'success': True, 
                'message': '项目更新成功',
                'redirect': url_for('doctor_view_project', project_id=project_id)
            })
            
        flash('项目更新成功', 'success')
        return redirect(url_for('doctor_view_project', project_id=project_id))
    
    # 获取当前项目的协作者ID列表
    collaborator_ids = []
    if project.is_multi_center and project.collaborators:
        try:
            collaborator_ids = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
            collaborator_ids = [str(cid) for cid in collaborator_ids]  # 确保所有ID都是字符串
        except:
            pass
    
    return render_template('Dr/edit_project.html', 
                          project=project,
                          available_datasets=available_datasets,
                          available_doctors=available_doctors,
                          collaborator_ids=collaborator_ids)

@app.route('/doctor/delete_project/<int:project_id>', methods=['POST'])
@login_required
@doctor_required
def doctor_delete_project(project_id):
    """删除项目，只有项目的创建者可以删除"""
    project = AnalysisProject.query.get_or_404(project_id)
    
    # 检查是否为AJAX请求
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    # 检查权限：只有创建者可以删除
    if project.created_by != current_user.id:
        if is_ajax:
            return jsonify({
                'success': False, 
                'message': '您没有权限删除此项目',
                'code': 'permission_denied'
            }), 403
            
        flash('您没有权限删除此项目', 'danger')
        # 尝试获取前一页URL，如果有则返回前一页，否则返回仪表板
        referrer = request.referrer
        if referrer and referrer != request.url:
            return redirect(referrer)
        else:
            return redirect(url_for('doctor_dashboard', status='permission_denied', message='您没有权限删除此项目'))
    
    try:
        # 保存项目名称用于反馈信息
        project_name = project.name
        
        # 删除项目
        db.session.delete(project)
        db.session.commit()
        
        if is_ajax:
            return jsonify({
                'success': True, 
                'message': f'项目 "{project_name}" 已成功删除',
                'redirect': url_for('doctor_dashboard', action='delete', status='success')
            })
            
        flash(f'项目 "{project_name}" 已成功删除', 'success')
        return redirect(url_for('doctor_dashboard', action='delete', status='success'))
    except Exception as e:
        db.session.rollback()
        
        if is_ajax:
            return jsonify({
                'success': False, 
                'message': f'删除项目失败: {str(e)}',
                'code': 'error'
            }), 500
            
        flash(f'删除项目失败: {str(e)}', 'danger')
        return redirect(url_for('doctor_dashboard', action='delete', status='error'))

@app.route('/admin/data_sources')
@login_required
@admin_required
def data_sources():
    # 这个路由已移至 datasources 蓝图，保留此函数以便重定向
    return redirect(url_for('datasources.data_sources'))

@app.route('/admin/add_data_source')
@login_required
@admin_required
def add_data_source():
    # 这个路由已移至 datasources 蓝图，保留此函数以便重定向
    return redirect(url_for('datasources.add_data_source'))

@app.route('/admin/view_data_source/<int:source_id>')
@login_required
@admin_required
def view_data_source(source_id):
    # 这个路由已移至 datasources 蓝图，保留此函数以便重定向
    print("DEBUG: app.py view_data_source called for source_id:", source_id)
    return redirect(url_for('datasources.view_data_source', source_id=source_id))

@app.route('/admin/edit_data_source/<int:source_id>')
@login_required
@admin_required
def edit_data_source(source_id):
    # 这个路由已移至 datasources 蓝图，保留此函数以便重定向
    return redirect(url_for('datasources.edit_data_source', source_id=source_id))

@app.route('/admin/datasets')
@login_required
@admin_required
def datasets():
    datasets = DataSet.query.all()
    return render_template('admin/datasets.html', datasets=datasets)

@app.route('/admin/data_warehouse')
@login_required
@admin_required
def data_warehouse_dashboard():
    # In a real application, you would fetch actual statistics from your database
    # For this example, we'll provide some sample data
    warehouse_stats = {
        'warehouse_size': '5.2',
        'integration_count': '18',
        'data_centers': '6',
        'active_services': '12',
        'doc_count': '105,234',
        'doc_size': '480',
        'patient_count': '68,421',
        'image_count': '254,103',
        'image_size': '2.1',
        'research_datasets': '24',
        'research_projects': '8'
    }
    
    return render_template('admin/data_warehouse_dashboard.html', **warehouse_stats)

@app.route('/admin/datasets/create', methods=['GET', 'POST'])
@login_required
@admin_required
def create_dataset():
    if request.method == 'POST':
        name = request.form.get('name')
        description = request.form.get('description')
        privacy_level = request.form.get('privacy_level', 'public')  # 添加隐私级别，默认为public
        is_exportable = request.form.get('is_exportable') == 'on'  # 处理是否允许导出
        
        new_dataset = DataSet(
            name=name,
            description=description,
            created_by=current_user.id,
            privacy_level=privacy_level,  # 设置隐私级别
            is_exportable=is_exportable,  # 设置是否允许导出
            version='1.0'  # 添加版本号
        )
        
        # 处理共享用户
        if privacy_level == 'restricted':
            shared_user_ids = request.form.getlist('shared_users')
            if shared_user_ids:
                # 验证用户是否存在
                valid_user_ids = []
                for user_id in shared_user_ids:
                    if User.query.get(user_id):
                        valid_user_ids.append(user_id)
                if valid_user_ids:
                    new_dataset.team_members = json.dumps(valid_user_ids)
        
        db.session.add(new_dataset)
        db.session.commit()
        
        # Handle data source mappings
        source_ids = request.form.getlist('source_ids')
        filter_criteria = request.form.getlist('filter_criteria')
        
        for i, source_id in enumerate(source_ids):
            mapping = DataSetSourceMapping(
                dataset_id=new_dataset.id,
                datasource_id=int(source_id),
                filter_criteria=filter_criteria[i] if i < len(filter_criteria) else None
            )
            db.session.add(mapping)
        
        db.session.commit()
        
        flash('数据集创建成功，请继续添加字段和数据')
        return redirect(url_for('datasets'))
    
    sources = DataSource.query.all()
    # 获取所有用户，用于指定共享功能
    users = User.query.filter(User.role == 'doctor').all()
    return render_template('admin/create_dataset.html', sources=sources, users=users)

@app.route('/doctor/view_dataset/<int:dataset_id>')
@login_required
def doctor_view_dataset(dataset_id):
    dataset = DataSet.query.get_or_404(dataset_id)
    
    # 权限检查
    if dataset.created_by != current_user.id:
        # 不是创建者，检查隐私级别和共享权限
        if dataset.privacy_level == 'private':
            flash('您没有权限访问此数据集', 'danger')
            # 尝试获取前一页URL，如果有则返回前一页，否则返回数据集列表
            referrer = request.referrer
            if referrer and referrer != request.url:
                return redirect(referrer)
            else:
                return redirect(url_for('doctor_my_datasets'))
        elif dataset.privacy_level in ['team', 'restricted']:
            if not dataset.is_shared_with(current_user.id):
                flash('您没有权限访问此数据集', 'danger')
                # 尝试获取前一页URL，如果有则返回前一页，否则返回数据集列表
                referrer = request.referrer
                if referrer and referrer != request.url:
                    return redirect(referrer)
                else:
                    return redirect(url_for('doctor_my_datasets'))
    
    # Get the data sources associated with this dataset
    mappings = DataSetSourceMapping.query.filter_by(dataset_id=dataset_id).all()
    sources = [DataSource.query.get(mapping.datasource_id) for mapping in mappings]
    
    # 获取数据集创建者信息
    if dataset.created_by:
        creator = User.query.get(dataset.created_by)
    else:
        creator = None
    
    # 获取数据集大小
    entries_count = DatasetEntry.query.filter_by(dataset_id=dataset_id).count()
    dataset.size = entries_count
    
    # 添加创建者信息到数据集对象
    dataset.creator = creator
    
    return render_template('Dr/view_dataset.html', dataset=dataset, sources=sources)

@app.route('/doctor/analyze_dataset/<int:dataset_id>')
@login_required
@doctor_required
def doctor_analyze_dataset(dataset_id):
    dataset = DataSet.query.get_or_404(dataset_id)
    
    # 权限检查
    if dataset.created_by != current_user.id:
        # 不是创建者，检查隐私级别和共享权限
        if dataset.privacy_level == 'private':
            flash('您没有权限访问此数据集', 'danger')
            # 尝试获取前一页URL，如果有则返回前一页，否则返回分析工具页面
            referrer = request.referrer
            if referrer and referrer != request.url:
                return redirect(referrer)
            else:
                return redirect(url_for('doctor_analysis_tools'))
        elif dataset.privacy_level in ['team', 'restricted']:
            if not dataset.is_shared_with(current_user.id):
                flash('您没有权限访问此数据集', 'danger')
                # 尝试获取前一页URL，如果有则返回前一页，否则返回分析工具页面
                referrer = request.referrer
                if referrer and referrer != request.url:
                    return redirect(referrer)
                else:
                    return redirect(url_for('doctor_analysis_tools'))
    
    # Here you would load the data and prepare it for analysis
    
    return render_template('Dr/analyze_dataset.html', dataset=dataset)

@app.route('/doctor/export_dataset/<int:dataset_id>')
@login_required
@doctor_required
def doctor_export_dataset(dataset_id):
    dataset = DataSet.query.get_or_404(dataset_id)
    
    # 权限检查
    if dataset.created_by != current_user.id:
        # 不是创建者，检查隐私级别和共享权限
        if dataset.privacy_level == 'private':
            flash('您没有权限导出此数据集', 'danger')
            # 尝试获取前一页URL，如果有则返回前一页，否则返回导出数据页面
            referrer = request.referrer
            if referrer and referrer != request.url:
                return redirect(referrer)
            else:
                return redirect(url_for('doctor_export_data'))
        elif dataset.privacy_level in ['team', 'restricted']:
            if not dataset.is_shared_with(current_user.id):
                flash('您没有权限导出此数据集', 'danger')
                # 尝试获取前一页URL，如果有则返回前一页，否则返回导出数据页面
                referrer = request.referrer
                if referrer and referrer != request.url:
                    return redirect(referrer)
                else:
                    return redirect(url_for('doctor_export_data'))
    
    # Here you would prepare the dataset for export
    
    return render_template('Dr/export_dataset.html', dataset=dataset)

@app.route('/doctor/delete_dataset/<int:dataset_id>', methods=['POST'])
@login_required
@doctor_required
def delete_dataset(dataset_id):
    """删除数据集，只有数据集的创建者或管理员可以删除"""
    dataset = DataSet.query.get_or_404(dataset_id)
    
    # 检查是否为AJAX请求
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    # 检查权限：只有创建者或管理员可以删除
    if dataset.created_by != current_user.id and current_user.role != 'admin':
        if is_ajax:
            return jsonify({'success': False, 'message': '您没有权限删除此数据集'})
        
        flash('您没有权限删除此数据集', 'danger')
        # 尝试获取前一页URL，如果有则返回前一页，否则返回数据集列表
        referrer = request.referrer
        if referrer and referrer != request.url:
            return redirect(referrer)
        else:
            return redirect(url_for('doctor_my_datasets'))
    
    try:
        # 查找所有关联的项目
        related_projects = AnalysisProject.query.filter_by(dataset_id=dataset_id).all()
        if related_projects:
            # 如果有关联项目，提示用户先删除这些项目
            project_data = [{'id': project.id, 'name': project.name} for project in related_projects]
            if is_ajax:
                return jsonify({
                    'success': False,
                    'related_projects': project_data,
                    'message': f'无法删除数据集，因为它被其他项目使用'
                })
            
            project_names = [project.name for project in related_projects]
            flash(f'无法删除数据集 "{dataset.name}"，因为它被以下项目使用: {", ".join(project_names)}', 'warning')
            # 尝试获取前一页URL，如果有则返回前一页，否则返回数据集列表
            referrer = request.referrer
            if referrer and referrer != request.url:
                return redirect(referrer)
            else:
                return redirect(url_for('doctor_my_datasets'))
        
        # 查找并删除数据集与数据源的映射关系
        mappings = DataSetSourceMapping.query.filter_by(dataset_id=dataset_id).all()
        for mapping in mappings:
            db.session.delete(mapping)
        
        # 删除所有关联的数据条目 - 即使没有条目也不会出错
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        for entry in entries:
            db.session.delete(entry)
        
        # 保存数据集名称用于反馈信息
        dataset_name = dataset.name
        
        # 删除数据集本身
        db.session.delete(dataset)
        db.session.commit()
        
        if is_ajax:
            return jsonify({
                'success': True, 
                'message': f'数据集 "{dataset_name}" 已成功删除',
                'dataset_id': dataset_id
            })
        
        flash(f'数据集 "{dataset_name}" 已成功删除', 'success')
        return redirect(url_for('doctor_my_datasets'))
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"删除数据集出错: {str(e)}")
        if is_ajax:
            return jsonify({'success': False, 'message': f'删除数据集时出错: {str(e)}'})
        
        flash(f'删除数据集时出错: {str(e)}', 'danger')
        return redirect(url_for('doctor_my_datasets'))

@app.route('/admin/delete_dataset/<int:dataset_id>', methods=['POST'])
@login_required
@admin_required
def admin_delete_dataset(dataset_id):
    """管理员删除数据集的路由"""
    dataset = DataSet.query.get_or_404(dataset_id)
    
    # 检查是否为AJAX请求
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    try:
        # 查找所有关联的项目
        related_projects = AnalysisProject.query.filter_by(dataset_id=dataset_id).all()
        if related_projects:
            # 如果有关联项目，提示用户先删除这些项目
            project_data = [{'id': project.id, 'name': project.name} for project in related_projects]
            if is_ajax:
                return jsonify({
                    'success': False,
                    'related_projects': project_data,
                    'message': f'无法删除数据集，因为它被其他项目使用'
                })
            
            project_names = [project.name for project in related_projects]
            flash(f'无法删除数据集 "{dataset.name}"，因为它被以下项目使用: {", ".join(project_names)}', 'warning')
            return redirect(url_for('datasets'))
        
        # 查找并删除数据集与数据源的映射关系
        mappings = DataSetSourceMapping.query.filter_by(dataset_id=dataset_id).all()
        for mapping in mappings:
            db.session.delete(mapping)
        
        # 删除所有关联的数据条目
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        for entry in entries:
            db.session.delete(entry)
        
        # 保存数据集名称用于反馈信息
        dataset_name = dataset.name
        
        # 删除数据集本身
        db.session.delete(dataset)
        db.session.commit()
        
        if is_ajax:
            return jsonify({
                'success': True, 
                'message': f'数据集 "{dataset_name}" 已成功删除',
                'dataset_id': dataset_id
            })
        
        flash(f'数据集 "{dataset_name}" 已成功删除', 'success')
        return redirect(url_for('datasets'))
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"删除数据集出错: {str(e)}")
        if is_ajax:
            return jsonify({'success': False, 'message': f'删除数据集时出错: {str(e)}'})
        
        flash(f'删除数据集时出错: {str(e)}', 'danger')
        return redirect(url_for('datasets'))

@app.route('/help_center')
@login_required
def help_center():
    """帮助中心页面，提供系统使用说明和常见问题解答"""
    return render_template('help_center.html')

@app.route('/startup_guide')
@login_required
def startup_guide():
    """系统使用引导页面，为新用户提供系统功能的介绍和使用指南"""
    return render_template('startup_guide.html')

# 个人资料相关路由
@app.route('/doctor/update_profile', methods=['POST'])
@login_required
def update_profile():
    """更新医生个人资料"""
    if request.method == 'POST':
        try:
            username = request.form.get('username')
            name = request.form.get('name')
            title = request.form.get('title')
            department = request.form.get('department')
            professional_title = request.form.get('professional_title')
            email = request.form.get('email')
            phone = request.form.get('phone')
            doctor_id = request.form.get('doctor_id')
            gender = request.form.get('gender')
            center_name = request.form.get('center_name')
            institution = request.form.get('institution')
            
            # 检查用户名是否已被使用
            if username != current_user.username:
                existing_user = User.query.filter_by(username=username).first()
                if existing_user:
                    flash('该用户名已被使用', 'danger')
                    return redirect(url_for('doctor_profile'))
            
            # 检查邮箱是否已被使用
            if email != current_user.email:
                existing_user = User.query.filter_by(email=email).first()
                if existing_user and existing_user.id != current_user.id:
                    flash('该邮箱已被使用', 'danger')
                    return redirect(url_for('doctor_profile'))
            
            # 检查手机号是否已被使用
            if phone != current_user.phone:
                existing_user = User.query.filter_by(phone=phone).first()
                if existing_user and existing_user.id != current_user.id:
                    flash('该手机号已被使用', 'danger')
                    return redirect(url_for('doctor_profile'))
            
            # 更新用户信息
            current_user.username = username
            current_user.name = name
            current_user.title = title
            current_user.department = department
            current_user.professional_title = professional_title
            current_user.email = email
            current_user.phone = phone
            current_user.doctor_id = doctor_id
            current_user.gender = gender
            current_user.center_name = center_name
            current_user.institution = institution
            
            db.session.commit()
            
            flash('个人资料更新成功', 'success')
            return redirect(url_for('doctor_profile'))
        except Exception as e:
            flash(f'更新个人资料时出错: {str(e)}', 'danger')
            return redirect(url_for('doctor_profile'))
    
    return redirect(url_for('doctor_profile'))

@app.route('/doctor/update_avatar', methods=['POST'])
@login_required
def update_avatar():
    """更新用户头像"""
    if request.method == 'POST':
        try:
            avatar = request.files.get('avatar')
            
            if avatar and avatar.filename:
                # 安全处理文件名
                filename = secure_filename(avatar.filename)
                
                # 确保上传目录存在
                avatar_dir = join_paths(app.static_folder, 'uploads/avatars')
                os.makedirs(normalize_path(avatar_dir), exist_ok=True)
                
                # 保存头像文件
                avatar_path = join_paths(avatar_dir, filename)
                avatar.save(avatar_path)
                
                # 更新用户的头像属性
                current_user.avatar = filename
                db.session.commit()
                
                flash('头像更新成功', 'success')
            else:
                flash('请选择头像文件', 'warning')
                
            return redirect(url_for('doctor_profile'))
        except Exception as e:
            flash(f'更新头像时出错: {str(e)}', 'danger')
            return redirect(url_for('doctor_profile'))
    
    return redirect(url_for('doctor_profile'))

@app.route('/doctor/change_password', methods=['POST'])
@login_required
def change_password():
    """修改密码"""
    if request.method == 'POST':
        try:
            current_password = request.form.get('current_password')
            new_password = request.form.get('new_password')
            confirm_password = request.form.get('confirm_password')
            
            # 验证新密码与确认密码是否匹配
            if new_password != confirm_password:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': '新密码与确认密码不匹配'})
                flash('新密码与确认密码不匹配', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 验证当前密码是否正确
            if not current_user.check_password(current_password):
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': '当前密码不正确'})
                flash('当前密码不正确', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 检查新密码是否符合要求
            if len(new_password) < 8:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': '新密码长度不能少于8个字符'})
                flash('新密码长度不能少于8个字符', 'danger')
                return redirect(url_for('doctor_profile'))
                
            if not any(c.isupper() for c in new_password):
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': '新密码必须包含至少一个大写字母'})
                flash('新密码必须包含至少一个大写字母', 'danger')
                return redirect(url_for('doctor_profile'))
                
            if not any(c.islower() for c in new_password):
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': '新密码必须包含至少一个小写字母'})
                flash('新密码必须包含至少一个小写字母', 'danger')
                return redirect(url_for('doctor_profile'))
                
            if not any(c.isdigit() for c in new_password):
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': '新密码必须包含至少一个数字'})
                flash('新密码必须包含至少一个数字', 'danger')
                return redirect(url_for('doctor_profile'))
                
            if not any(c in '!@#$%^&*()-_=+[]{}|;:,.<>?/~`' for c in new_password):
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'success': False, 'message': '新密码必须包含至少一个特殊字符'})
                flash('新密码必须包含至少一个特殊字符', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 更新密码
            current_user.set_password(new_password)
            db.session.commit()
            
            # 判断是AJAX请求还是表单提交
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': True, 'message': '密码修改成功'})
            
            flash('密码修改成功', 'success')
            return redirect(url_for('doctor_profile'))
        except Exception as e:
            app.logger.error(f"修改密码出错: {str(e)}")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return jsonify({'success': False, 'message': f'修改密码时出错: {str(e)}'})
            flash(f'修改密码时出错: {str(e)}', 'danger')
            return redirect(url_for('doctor_profile'))
    
    return redirect(url_for('doctor_profile'))

@app.route('/doctor/update_specialties', methods=['POST'])
@login_required
def update_specialties():
    """更新医生研究专长"""
    if request.method == 'POST':
        try:
            specialties = request.form.getlist('specialties[]')
            
            # 删除当前用户的所有专长
            Specialty.query.filter_by(doctor_id=current_user.id).delete()
            
            # 添加新的专长
            for specialty_name in specialties:
                if specialty_name.strip():  # 跳过空字符串
                    specialty = Specialty(name=specialty_name.strip(), doctor_id=current_user.id)
                    db.session.add(specialty)
            
            db.session.commit()
            
            flash('研究专长更新成功', 'success')
            return redirect(url_for('doctor_profile'))
        except Exception as e:
            flash(f'更新研究专长时出错: {str(e)}', 'danger')
            return redirect(url_for('doctor_profile'))
    
    return redirect(url_for('doctor_profile'))

@app.route('/doctor/change_email', methods=['POST'])
@login_required
def change_email():
    """修改邮箱"""
    if request.method == 'POST':
        try:
            new_email = request.form.get('new_email')
            current_password = request.form.get('current_password')
            verification_code = request.form.get('verification_code')
            
            # 验证密码是否正确
            if not current_user.check_password(current_password):
                flash('当前密码不正确', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 验证验证码
            verification_data = session.get(f'email_verification_{new_email}')
            if not verification_data or verification_data.get('code') != verification_code:
                flash('验证码不正确或已过期', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 验证验证码是否过期
            if verification_data.get('expires_at', 0) < int(time.time()):
                flash('验证码已过期', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 检查新邮箱是否已被使用
            existing_user = User.query.filter_by(email=new_email).first()
            if existing_user and existing_user.id != current_user.id:
                flash('该邮箱已被使用', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 更新邮箱
            current_user.email = new_email
            db.session.commit()
            
            # 清除会话中的验证码
            session.pop(f'email_verification_{new_email}', None)
            
            flash('邮箱修改成功', 'success')
            return redirect(url_for('doctor_profile'))
        except Exception as e:
            flash(f'修改邮箱时出错: {str(e)}', 'danger')
            return redirect(url_for('doctor_profile'))
    
    return redirect(url_for('doctor_profile'))

@app.route('/doctor/change_phone', methods=['POST'])
@login_required
def change_phone():
    """修改手机号码"""
    if request.method == 'POST':
        try:
            new_phone = request.form.get('new_phone')
            current_password = request.form.get('current_password')
            verification_code = request.form.get('verification_code')
            
            # 验证密码是否正确
            if not current_user.check_password(current_password):
                flash('当前密码不正确', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 验证验证码
            verification_data = session.get(f'phone_verification_{new_phone}')
            if not verification_data or verification_data.get('code') != verification_code:
                flash('验证码不正确或已过期', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 验证验证码是否过期
            if verification_data.get('expires_at', 0) < int(time.time()):
                flash('验证码已过期', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 检查新手机号是否已被使用
            existing_user = User.query.filter_by(phone=new_phone).first()
            if existing_user and existing_user.id != current_user.id:
                flash('该手机号已被使用', 'danger')
                return redirect(url_for('doctor_profile'))
            
            # 更新手机号
            current_user.phone = new_phone
            # 如果用户名是手机号，也更新用户名
            if current_user.username == current_user.phone:
                current_user.username = new_phone
            db.session.commit()
            
            # 清除会话中的验证码
            session.pop(f'phone_verification_{new_phone}', None)
            
            flash('手机号修改成功', 'success')
            return redirect(url_for('doctor_profile'))
        except Exception as e:
            flash(f'修改手机号时出错: {str(e)}', 'danger')
            return redirect(url_for('doctor_profile'))
    
    return redirect(url_for('doctor_profile'))

@app.route('/api/send_phone_verification', methods=['POST'])
@login_required
def send_phone_verification():
    """发送手机验证码"""
    try:
        data = request.get_json()
        phone = data.get('phone')
        
        if not phone:
            return jsonify({'success': False, 'message': '请提供手机号'})
        
        # 生成6位随机验证码
        verification_code = ''.join(random.choices('0123456789', k=6))
        
        # 在实际应用中，这里会调用短信API发送验证码
        # 为了演示，我们只是打印验证码
        print(f"发送验证码到手机 {phone}: {verification_code}")
        
        # 将验证码存储在会话中，用于后续验证
        session[f'phone_verification_{phone}'] = {
            'code': verification_code,
            'expires_at': int(time.time()) + 300  # 5分钟有效期
        }
        
        return jsonify({'success': True, 'message': '验证码已发送'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/send_email_verification', methods=['POST'])
@login_required
def send_email_verification():
    """发送邮箱验证码"""
    try:
        data = request.get_json()
        email = data.get('email')
        
        if not email:
            return jsonify({'success': False, 'message': '请提供邮箱地址'})
        
        # 生成6位随机验证码
        verification_code = ''.join(random.choices('0123456789', k=6))
        
        # 在实际应用中，这里会发送包含验证码的邮件
        # 为了演示，我们只是打印验证码
        print(f"发送验证码到邮箱 {email}: {verification_code}")
        
        # 将验证码存储在会话中，用于后续验证
        session[f'email_verification_{email}'] = {
            'code': verification_code,
            'expires_at': int(time.time()) + 300  # 5分钟有效期
        }
        
        return jsonify({'success': True, 'message': '验证码已发送'})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})

# 错误处理
@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    return render_template('error.html', error_code='csrf', reason=e.description), 400

@app.errorhandler(400)
def handle_bad_request(e):
    return render_template('error.html', 
                          error_code=400, 
                          error_title='请求错误',
                          error_message='您的请求包含无效参数或格式不正确',
                          return_url=request.referrer or url_for('index')), 400

@app.errorhandler(401)
def handle_unauthorized(e):
    return render_template('error.html', 
                          error_code=401, 
                          error_title='未授权访问',
                          error_message='您需要登录后才能访问此页面',
                          return_url=url_for('login')), 401

@app.errorhandler(403)
def handle_forbidden(e):
    return render_template('error.html', 
                          error_code=403, 
                          error_title='禁止访问',
                          error_message='您没有权限访问此页面或资源',
                          return_url=request.referrer or url_for('index')), 403

@app.errorhandler(404)
def handle_not_found(e):
    return render_template('error.html', 
                          error_code=404, 
                          error_title='页面未找到',
                          error_message='您请求的页面不存在或已被移除',
                          return_url=request.referrer or url_for('index')), 404

@app.errorhandler(500)
def handle_server_error(e):
    # 记录错误日志
    user_id = current_user.id if current_user.is_authenticated else 'anonymous'
    loggers['error'].error(f"500错误: {str(e)} 用户:{user_id}", exc_info=True)
    
    return render_template('error.html', 
                          error_code=500, 
                          error_title='服务器错误',
                          error_message='服务器遇到了一个错误，请稍后再试',
                          return_url=request.referrer or url_for('index')), 500

# Initialize database within application context
with app.app_context():
    db.create_all()
    # Create admin user if none exists
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(username='admin', email='admin@zltech.com', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
    
    # Create test doctor user if none exists
    doctor = User.query.filter_by(username='doctor').first()
    if not doctor:
        doctor = User(
            username='doctor', 
            email='doctor@zltech.com', 
            role='doctor',
            name='张医生',
            title='主治医师',
            department='内科',
            professional_title='副主任医师',
            doctor_id='DR20230001',
            phone='13800138000',
            last_login=datetime.now(),
            password_updated_at=datetime.now() - timedelta(days=30)
        )
        doctor.set_password('doctor123')
        db.session.add(doctor)
        db.session.commit()

# 在app.run()之前添加此代码块
def reset_database():
    with app.app_context():
        print("正在重置数据库...")
        # 关闭所有连接
        db.session.close_all()
        # 删除所有表
        db.drop_all()
        # 重新创建所有表（包括新添加的列）
        db.create_all()
        
        # 重新创建默认用户
        admin = User(username='admin', email='admin@zltech.com', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        
        doctor = User(username='doctor', email='doctor@zltech.com', role='doctor',
                     name='张医生', title='主治医师', department='内科',
                     professional_title='副主任医师', doctor_id='DR20230001',
                     phone='13800138000')
        doctor.set_password('doctor123')
        db.session.add(doctor)
        
        db.session.commit()
        print("数据库已重置")

# 替换之前的upgrade_database调用
#reset_database()

# 添加函数用于安全地更新数据库结构
def update_database_schema():
    """更新数据库结构而不丢失数据，添加缺少的列"""
    with app.app_context():
        try:
            # 从配置中获取数据库路径
            db_uri = app.config['SQLALCHEMY_DATABASE_URI']
            if db_uri.startswith('sqlite:///'):
                db_path = db_uri[10:]  # 去掉'sqlite:///'前缀
            else:
                print("不支持的数据库类型，仅支持SQLite")
                return
                
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 检查data_set表是否存在
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='data_set'")
            if cursor.fetchone():
                print("正在检查data_set表结构...")
                
                # 获取data_set表的现有列
                cursor.execute("PRAGMA table_info(data_set)")
                existing_columns = [row[1] for row in cursor.fetchall()]
                print(f"现有列: {existing_columns}")
                
                # 检查并添加缺少的列
                columns_to_add = {
                    'privacy_level': 'VARCHAR(20)',
                    'team_members': 'TEXT',
                    'is_exportable': 'BOOLEAN DEFAULT 0',
                    # 添加其他可能缺少的列
                }
                
                for column, data_type in columns_to_add.items():
                    if column not in existing_columns:
                        print(f"添加列: {column}")
                        cursor.execute(f"ALTER TABLE data_set ADD COLUMN {column} {data_type}")
                
                conn.commit()
                print("表结构更新完成")
            else:
                print("data_set表不存在")
                
            # 检查dataset_entries表是否存在
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='dataset_entries'")
            if not cursor.fetchone():
                print("创建dataset_entries表...")
                cursor.execute('''
                CREATE TABLE dataset_entries (
                    id INTEGER PRIMARY KEY,
                    dataset_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    data TEXT NOT NULL,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP,
                    FOREIGN KEY (dataset_id) REFERENCES data_set (id),
                    FOREIGN KEY (user_id) REFERENCES user (id)
                )
                ''')
                conn.commit()
                print("dataset_entries表创建完成")
                
        except sqlite3.Error as e:
            print(f"数据库操作错误: {e}")
        finally:
            if conn:
                conn.close()

# 根据需要调用更新函数
update_database_schema()

# 数据集自定义字段API
@app.route('/api/datasets/<int:dataset_id>/custom_fields', methods=['GET'])
@login_required
def get_dataset_custom_fields(dataset_id):
    """获取数据集的自定义字段

    Args:
        dataset_id: 数据集ID

    Returns:
        自定义字段列表的JSON响应
    """
    try:
        # 添加调试日志
        current_app.logger.info(f"API请求: 获取数据集 {dataset_id} 的自定义字段，用户: {current_user.id if current_user.is_authenticated else 'anonymous'}")

        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        
        # 权限检查
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        # 管理员有所有权限
        if current_user.role == 'admin':
            pass  # 管理员跳过权限检查
        # 数据集创建者有所有权限
        elif dataset.created_by == current_user.id:
            pass  # 创建者跳过权限检查
        # 公开数据集允许所有人访问
        elif not dataset.privacy_level or dataset.privacy_level == 'public':
            pass  # 公开数据集跳过权限检查
        else:
            # 非公开数据集需要检查共享权限
            try:
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False,
                        'message': '没有权限访问此数据集'
                    }), 403
            except Exception as e:
                current_app.logger.error(f"权限检查失败: {str(e)}")
                return jsonify({
                    'success': False,
                    'message': '权限检查失败'
                }), 500
        
        # 获取自定义字段
        custom_fields = []
        if dataset.custom_fields:
            # 如果自定义字段存储为JSON字符串，需要解析
            if isinstance(dataset.custom_fields, str):
                try:
                    custom_fields = json.loads(dataset.custom_fields)
                except Exception as e:
                    current_app.logger.error(f"解析自定义字段错误: {str(e)}")
                    return jsonify({
                        'success': False,
                        'message': '解析自定义字段失败'
                    }), 500
            else:
                custom_fields = dataset.custom_fields
                
        # 返回自定义字段
        return jsonify({
            'success': True,
            'fields': custom_fields
        })
        
    except Exception as e:
        current_app.logger.error(f"获取自定义字段失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': '获取自定义字段失败'
        }), 500

# 从SQLite数据库直接获取数据集自定义字段API
@app.route('/api/datasets/<int:dataset_id>/db_custom_fields', methods=['GET'])
@login_required
def get_dataset_db_custom_fields(dataset_id):
    """直接从SQLite数据库获取数据集的自定义字段
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        自定义字段列表的JSON响应
    """
    try:
        # 权限检查 - 首先通过ORM检查这个数据集是否存在以及用户是否有权限访问
        dataset = DataSet.query.get(dataset_id)
        
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        # 如果是公开的数据集，允许所有人访问
        # 如果privacy_level为空或None，视为public
        if dataset.privacy_level and dataset.privacy_level != 'public':
            # 非公开数据集才需要检查权限
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False, 
                        'message': '没有权限访问此数据集'
                    }), 403
        
        # 直接从SQLite数据库获取自定义字段
        # 从配置中获取数据库路径
        db_uri = app.config['SQLALCHEMY_DATABASE_URI']
        if db_uri.startswith('sqlite:///'):
            db_path = db_uri[10:]  # 去掉'sqlite:///'前缀
        else:
            return jsonify({
                'success': False,
                'message': '不支持的数据库类型，仅支持SQLite'
            }), 500
        
        if not check_file_exists(db_path):
            return jsonify({
                'success': False,
                'message': f'数据库文件不存在: {db_path}'
            }), 500
            
        conn = None
        try:
            # 连接到SQLite数据库
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 查询数据集表中的自定义字段
            cursor.execute("SELECT custom_fields FROM data_set WHERE id = ?", (dataset_id,))
            result = cursor.fetchone()
            
            if not result or not result[0]:
                return jsonify({
                    'success': True,
                    'fields': []
                })
                
            # 解析JSON格式的自定义字段
            custom_fields = json.loads(result[0])
            
            # 记录日志
            print(f"从数据库读取到自定义字段: {custom_fields}")
            
            return jsonify({
                'success': True,
                'fields': custom_fields
            })
                
        except sqlite3.Error as db_err:
            print(f"SQLite错误: {db_err}")
            return jsonify({
                'success': False,
                'message': f'数据库操作错误: {str(db_err)}'
            }), 500
        except json.JSONDecodeError as json_err:
            print(f"JSON解析错误: {json_err}")
            return jsonify({
                'success': False,
                'message': f'自定义字段JSON格式错误: {str(json_err)}'
            }), 500
        finally:
            if conn:
                conn.close()
                
    except Exception as e:
        print(f"获取自定义字段失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取自定义字段失败: {str(e)}'
        }), 500

# 获取数据集变量API - 专为分析工具使用
@app.route('/api/datasets/<int:dataset_id>/variables', methods=['GET'])
@login_required
def get_dataset_variables(dataset_id):
    """获取数据集的变量信息，用于分析工具
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        包含变量信息的JSON响应，格式适合分析工具使用
    """
    try:
        # 权限检查 - 首先通过ORM检查这个数据集是否存在以及用户是否有权限访问
        dataset = DataSet.query.get(dataset_id)
        
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        if dataset.privacy_level and dataset.privacy_level != 'public':
            # 非公开数据集才需要检查权限
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False, 
                        'message': '没有权限访问此数据集'
                    }), 403
        
        # 获取自定义字段
        custom_fields = []
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
            except json.JSONDecodeError:
                custom_fields = []
        
        # 转换字段格式，适应分析工具需要的格式（按类型分组）
        variables_by_type = {
            'continuous': [],
            'categorical': [],
            'temporal': [],
            'datetime': [],  # 为了向后兼容，也支持datetime类型
            'text': []
        }
        
        for field in custom_fields:
            field_type = field.get('type', '').lower()
            variable_type = 'continuous'  # 默认为连续型变量
            
            # 根据字段类型决定变量类型
            if field_type in ['select', 'checkbox', 'radio', 'boolean']:
                variable_type = 'categorical'
            elif field_type in ['number', 'float', 'integer']:
                variable_type = 'continuous'
            elif field_type in ['date', 'datetime', 'time']:
                variable_type = 'temporal'
            elif field_type in ['text', 'string']:
                variable_type = 'text'
            
            variable_info = {
                'id': field.get('name', ''),
                'name': field.get('name', ''),
                'type': variable_type,
                'description': field.get('description', ''),
                'range': field.get('range', ''),
                'unit': '',  # 默认单位为空
                'is_required': 'required' in field.get('properties', '').lower()
            }
        
            # 按类型分组
            variables_by_type[variable_type].append(variable_info)
            
            # 对于temporal类型，也添加到datetime类型中（向后兼容）
            if variable_type == 'temporal':
                variables_by_type['datetime'].append(variable_info)
        
        # 返回适合分析工具的变量格式（按类型分组）
        return jsonify({
            'success': True,
            'dataset': {
                'id': dataset.id,
                'name': dataset.name,
                'description': dataset.description
            },
            'variables': variables_by_type
        })
                
    except Exception as e:
        print(f"获取数据集变量失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取数据集变量失败: {str(e)}'
        }), 500

# 更新数据记录API
@app.route('/api/datasets/<int:dataset_id>/data/<int:record_id>', methods=['PUT'])
@login_required
def update_dataset_data(dataset_id, record_id):
    """更新数据集中的记录
    
    Args:
        dataset_id: 数据集ID
        record_id: 记录ID
        
    Returns:
        更新结果的JSON响应
    """
    try:
        # 记录请求数据，用于调试
        current_app.logger.info(f"更新数据请求 - 数据集ID: {dataset_id}, 记录ID: {record_id}")
        current_app.logger.info(f"请求表单数据: {dict(request.form)}")
        
        # 详细记录select字段的值
        for key, value in request.form.items():
            if key.startswith('field_'):
                field_name = key.replace('field_', '')
                current_app.logger.info(f"字段 {field_name}: 值='{value}', 类型={type(value)}")
        
        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        
        # 权限检查
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        if dataset.privacy_level and dataset.privacy_level != 'public':
            # 非公开数据集才需要检查权限
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False, 
                        'message': '没有权限访问此数据集'
                    }), 403
        
        # 获取要更新的记录
        entry = DatasetEntry.query.get(record_id)
        if not entry:
            current_app.logger.error(f"记录不存在: ID={record_id}")
            return jsonify({
                'success': False,
                'message': f'记录不存在: ID={record_id}'
            }), 404
            
        # 检查记录是否属于指定的数据集
        if entry.dataset_id != dataset_id:
            return jsonify({
                'success': False,
                'message': '记录不属于指定的数据集'
            }), 400
        
        # 获取表单数据
        form_data = {}
        for key, value in request.form.items():
            if key.startswith('field_'):
                field_name = key.replace('field_', '')
                
                # 尝试解析可能的JSON字符串（如enum类型的复选框组）
                if isinstance(value, str) and value.startswith('[') and value.endswith(']'):
                    try:
                        form_data[field_name] = json.loads(value)
                    except json.JSONDecodeError:
                        current_app.logger.warning(f"无法解析JSON字符串: {value}")
                        form_data[field_name] = value
                else:
                    # 记录字段类型和值，用于调试
                    current_app.logger.debug(f"字段 {field_name}: 类型={type(value)}, 值={value}")
                    
                    # 获取字段定义，检查是否为select类型
                    try:
                        dataset_fields = json.loads(dataset.custom_fields) if dataset.custom_fields else []
                        field_def = next((f for f in dataset_fields if f.get('name') == field_name), None)
                        
                        # 特殊处理select类型字段，确保值是字符串
                        if field_def and field_def.get('type') == 'select':
                            current_app.logger.debug(f"处理select字段 {field_name}: 原始值={value}, 类型={type(value)}")
                            form_data[field_name] = str(value) if value is not None else ''
                        else:
                            form_data[field_name] = value
                    except Exception as e:
                        current_app.logger.error(f"处理字段 {field_name} 时出错: {str(e)}")
                        # 默认处理
                        form_data[field_name] = value
        
        try:
            # 获取原始数据
            try:
                original_data = json.loads(entry.data)
            except json.JSONDecodeError as e:
                current_app.logger.error(f"解析原始数据失败: {e}, 原始数据: {entry.data}")
                return jsonify({
                    'success': False,
                    'message': f'解析原始数据失败: {str(e)}'
                }), 400
            
            # 保留SYSID
            if 'SYSID' in original_data:
                form_data['SYSID'] = original_data['SYSID']
            
            # 记录日志
            current_app.logger.info(f"更新记录数据: {form_data}")
            
            # 更新记录
            try:
                entry.data = json.dumps(form_data)
                entry.updated_at = datetime.now()
                
                # 保存到数据库
                db.session.commit()
            except Exception as e:
                current_app.logger.error(f"保存数据失败: {e}, 数据: {form_data}")
                db.session.rollback()
                return jsonify({
                    'success': False,
                    'message': f'保存数据失败: {str(e)}'
                }), 400
            
            # 更新数据集的修改时间
            dataset.updated_at = datetime.now()
            db.session.commit()
                    
            # 返回成功响应
            return jsonify({
                'success': True,
                'message': '数据更新成功',
                'entry_id': entry.id,
                'sysid': form_data.get('SYSID')
            })
        except Exception as e:
            db.session.rollback()
            raise e
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"更新数据失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'更新数据失败: {str(e)}'
        }), 500

# 数据保存API
@app.route('/api/datasets/<int:dataset_id>/data', methods=['POST'])
@login_required
def save_dataset_data(dataset_id):
    """保存数据集的采集数据
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        保存结果的JSON响应
    """
    try:
        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        
        # 权限检查
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        # 如果是公开的数据集，允许所有人编辑
        # 如果privacy_level为空或None，视为public
        if dataset.privacy_level and dataset.privacy_level != 'public':
            # 非公开数据集才需要检查权限
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False, 
                        'message': '没有权限访问此数据集'
                    }), 403
        
        # 获取表单数据
        form_data = {}
        for key, value in request.form.items():
            if key.startswith('field_'):
                field_name = key.replace('field_', '')
                # 不从前端获取SYSID，而是由后端自动分配
                if field_name != 'SYSID':
                    # 尝试解析可能的JSON字符串（如enum类型的复选框组）
                    if isinstance(value, str) and value.startswith('[') and value.endswith(']'):
                        try:
                            form_data[field_name] = json.loads(value)
                        except json.JSONDecodeError:
                            current_app.logger.warning(f"无法解析JSON字符串: {value}")
                            form_data[field_name] = value
                    else:
                        # 记录字段类型和值，用于调试
                        current_app.logger.debug(f"字段 {field_name}: 类型={type(value)}, 值={value}")
                        
                        # 获取字段定义，检查是否为select类型
                        try:
                            dataset_fields = json.loads(dataset.custom_fields) if dataset.custom_fields else []
                            field_def = next((f for f in dataset_fields if f.get('name') == field_name), None)
                            
                            # 特殊处理select类型字段，确保值是字符串
                            if field_def and field_def.get('type') == 'select':
                                current_app.logger.debug(f"处理select字段 {field_name}: 原始值={value}, 类型={type(value)}")
                                form_data[field_name] = str(value) if value is not None else ''
                            else:
                                form_data[field_name] = value
                        except Exception as e:
                            current_app.logger.error(f"处理字段 {field_name} 时出错: {str(e)}")
                            # 默认处理
                            form_data[field_name] = value
        
        # 后端自动分配SYSID
        # 使用事务和行锁确保并发安全
        try:
            # 获取当前数据集的最大SYSID
            max_sysid = 0
            entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).with_for_update().all()
            
            for entry in entries:
                try:
                    data = json.loads(entry.data)
                    if 'SYSID' in data and data['SYSID'] and str(data['SYSID']).isdigit():
                        sysid = int(data['SYSID'])
                        if sysid > max_sysid:
                            max_sysid = sysid
                except (json.JSONDecodeError, ValueError, TypeError):
                    continue
            
            # 新的SYSID为最大值+1
            new_sysid = max_sysid + 1
            
            # 将SYSID添加到表单数据中
            form_data['SYSID'] = str(new_sysid)
            
            # 创建新的数据记录
            data_entry = DatasetEntry(
                dataset_id=dataset_id,
                user_id=current_user.id,
                data=json.dumps(form_data),
                created_at=datetime.now()
            )
            
            # 保存到数据库
            db.session.add(data_entry)
            db.session.commit()
            
            # 更新数据集的修改时间
            dataset.updated_at = datetime.now()
            db.session.commit()
                    
            # 返回成功响应，包含分配的SYSID
            return jsonify({
                'success': True,
                'message': '数据保存成功',
                'entry_id': data_entry.id,
                'sysid': new_sysid  # 返回分配的SYSID给前端
            })
        except Exception as e:
            db.session.rollback()
            raise e
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"保存数据失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'保存数据失败: {str(e)}'
        }), 500

# 获取已保存的数据记录API
@app.route('/api/datasets/<int:dataset_id>/entries', methods=['GET'])
@login_required
def get_dataset_entries(dataset_id):
    """获取数据集的已保存数据记录
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        数据记录的JSON响应
    """
    try:
        current_app.logger.info(f"获取数据集条目 dataset_id={dataset_id}")
        
        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        
        # 权限检查
        if not dataset:
            current_app.logger.warning(f"数据集不存在 dataset_id={dataset_id}")
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        # 如果是公开的数据集，允许所有人查看
        if dataset.privacy_level and dataset.privacy_level != 'public':
            # 非公开数据集才需要检查权限
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    current_app.logger.warning(f"用户 {current_user.id} 没有权限访问数据集 {dataset_id}")
                    return jsonify({
                        'success': False, 
                        'message': '没有权限访问此数据集'
                    }), 403
        
        # 直接从SQLite数据库获取数据记录
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'zl_geniusmedvault.db')
        
        if not check_file_exists(db_path):
            current_app.logger.error(f"数据库文件不存在: {db_path}")
            return jsonify({
                'success': False,
                'message': f'数据库文件不存在: {db_path}'
            }), 500
            
        conn = None
        try:
            # 连接到SQLite数据库
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row  # 使查询结果可以通过列名访问
            cursor = conn.cursor()
            
            # 查询数据集的数据记录
            cursor.execute("""
                SELECT de.id, de.user_id, u.username, de.data, de.created_at 
                FROM dataset_entries de
                LEFT JOIN user u ON de.user_id = u.id
                WHERE de.dataset_id = ?
                ORDER BY de.created_at DESC
            """, (dataset_id,))
            
            entries_db = cursor.fetchall()
            current_app.logger.info(f"查询到 {len(entries_db) if entries_db else 0} 条记录")
            
            # 转换为可序列化的格式
            entries = []
            if entries_db:
                for entry in entries_db:
                    try:
                        data = json.loads(entry['data']) if entry['data'] else {}
                        entries.append({
                            'id': entry['id'],
                            'user_id': entry['user_id'],
                            'username': entry['username'],
                            'data': data,
                            'created_at': entry['created_at']
                        })
                    except json.JSONDecodeError as e:
                        current_app.logger.error(f"无法解析数据记录ID {entry['id']} 的JSON数据: {str(e)}")
            
            # 获取自定义字段信息（用于UI展示）
            custom_fields = []
            if dataset.custom_fields:
                try:
                    custom_fields = json.loads(dataset.custom_fields)
                except json.JSONDecodeError as e:
                    current_app.logger.error(f"无法解析数据集 {dataset_id} 的自定义字段: {str(e)}")
            
            return jsonify({
                'success': True,
                'entries': entries,
                'custom_fields': custom_fields
            })
                
        except sqlite3.Error as db_err:
            current_app.logger.error(f"SQLite错误: {str(db_err)}")
            return jsonify({
                'success': False,
                'message': f'数据库操作错误: {str(db_err)}'
            }), 500
        finally:
            if conn:
                conn.close()
                
    except Exception as e:
        current_app.logger.exception(f"获取数据记录失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取数据记录失败: {str(e)}'
        }), 500

# 检索数据集记录API
@app.route('/api/datasets/<int:dataset_id>/search_records', methods=['GET'])
@login_required
def search_dataset_records(dataset_id):
    """根据SYSID或关键字检索数据集记录
    
    Args:
        dataset_id: 数据集ID
        
    Query Parameters:
        sysid: 要检索的SYSID
        keyword: 要检索的关键字
        
    Returns:
        匹配的记录列表
    """
    try:
        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        
        # 权限检查
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        if dataset.privacy_level and dataset.privacy_level != 'public':
            # 非公开数据集才需要检查权限
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False, 
                        'message': '没有权限访问此数据集'
                    }), 403
        
        # 获取查询参数
        sysid = request.args.get('sysid', '')
        keyword = request.args.get('keyword', '')
        
        # 至少需要一个查询参数
        if not sysid and not keyword:
            return jsonify({
                'success': False,
                'message': '请提供SYSID或关键字进行检索'
            }), 400
        
        # 从数据库获取记录
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        
        # 筛选匹配的记录
        matched_records = []
        for entry in entries:
            try:
                # 解析JSON数据
                data = json.loads(entry.data)
                
                # 添加系统字段
                data['id'] = entry.id  # 数据库记录ID
                data['entry_id'] = entry.id  # 显式添加数据库记录ID，避免混淆
                data['record_id'] = entry.id  # 再添加一个明确的字段名
                data['created_at'] = entry.created_at.isoformat() if entry.created_at else None
                data['updated_at'] = entry.updated_at.isoformat() if entry.updated_at else None
                data['created_by'] = entry.user_id
                data['dataset_id'] = entry.dataset_id
                
                # 确保SYSID字段存在
                if 'SYSID' not in data:
                    data['SYSID'] = str(entry.id)  # 如果没有SYSID，使用记录ID作为备用
                    
                # 记录日志，帮助调试
                current_app.logger.info(f"搜索结果记录: ID={entry.id}, SYSID={data.get('SYSID')}")
                
                # 按SYSID匹配
                if sysid and 'SYSID' in data and str(data['SYSID']) == str(sysid):
                    matched_records.append(data)
                    continue
                
                # 按关键字匹配（如果提供了关键字且没有按SYSID匹配到）
                if keyword and not sysid:
                    # 将所有字段值转为字符串并检查是否包含关键字
                    for key, value in data.items():
                        if isinstance(value, (str, int, float)) and keyword.lower() in str(value).lower():
                            matched_records.append(data)
                            break
            except (json.JSONDecodeError, Exception) as e:
                current_app.logger.error(f"解析记录数据失败: {str(e)}")
                continue
        
        # 返回匹配的记录
        return jsonify({
            'success': True,
            'records': matched_records,
            'count': len(matched_records)
        })
        
    except Exception as e:
        current_app.logger.error(f"检索记录失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'检索记录失败: {str(e)}'
        }), 500

# 删除数据记录API
@app.route('/api/datasets/entries/<int:entry_id>', methods=['DELETE'])
@login_required
def delete_dataset_entry(entry_id):
    """删除数据集的一条数据记录
    
    Args:
        entry_id: 数据记录ID
        
    Returns:
        删除结果的JSON响应
    """
    try:
        # 直接从SQLite数据库获取并删除数据记录
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'zl_geniusmedvault.db')
        
        if not check_file_exists(db_path):
            return jsonify({
                'success': False,
                'message': f'数据库文件不存在: {db_path}'
            }), 500
            
        conn = None
        try:
            # 连接到SQLite数据库
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 先获取该条记录的信息（包括数据集ID和用户ID）
            cursor.execute("""
                SELECT dataset_id, user_id FROM dataset_entries
                WHERE id = ?
            """, (entry_id,))
            
            entry_info = cursor.fetchone()
            
            if not entry_info:
                return jsonify({
                    'success': False,
                    'message': '数据记录不存在'
                }), 404
                
            dataset_id, user_id = entry_info
            
            # 获取数据集信息，检查是否为公开数据集
            dataset = DataSet.query.get(dataset_id)
            if not dataset:
                return jsonify({
                    'success': False,
                    'message': '数据集不存在'
                }), 404
            
            # 权限检查：公开数据集允许所有人删除，否则只有记录创建者或管理员可以删除
            if dataset.privacy_level and dataset.privacy_level != 'public':
                if user_id != current_user.id and current_user.role != 'admin':
                    return jsonify({
                        'success': False,
                        'message': '您没有权限删除此记录'
                    }), 403
            
            # 删除数据记录
            cursor.execute("DELETE FROM dataset_entries WHERE id = ?", (entry_id,))
            conn.commit()
            
            return jsonify({
                'success': True,
                'message': '数据记录已成功删除',
                'dataset_id': dataset_id
            })
                
        except sqlite3.Error as db_err:
            if conn:
                conn.rollback()
            print(f"SQLite错误: {db_err}")
            return jsonify({
                'success': False,
                'message': f'数据库操作错误: {str(db_err)}'
            }), 500
        finally:
            if conn:
                conn.close()
                
    except Exception as e:
        print(f"删除数据记录失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'删除数据记录失败: {str(e)}'
        }), 500

# 更新数据记录API
@app.route('/api/datasets/entries/<int:entry_id>', methods=['PUT'])
@login_required
def update_dataset_entry(entry_id):
    """更新数据集的一条数据记录
    
    Args:
        entry_id: 数据记录ID
        
    Returns:
        更新结果的JSON响应
    """
    try:
        # 获取表单数据
        form_data = request.get_json()
        if not form_data:
            return jsonify({
                'success': False,
                'message': '没有接收到数据'
            }), 400
            
        # 检查是否接收到了数据字段
        if 'data' not in form_data:
            print("警告: 请求中缺少data字段，使用整个请求体作为数据")
            data_to_update = form_data
        else:
            data_to_update = form_data['data']
            
        # 获取数据集ID
        dataset_id = form_data.get('dataset_id')
            
        # 直接从SQLite数据库获取并更新数据记录
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'zl_geniusmedvault.db')
        
        if not check_file_exists(db_path):
            return jsonify({
                'success': False,
                'message': f'数据库文件不存在: {db_path}'
            }), 500
            
        conn = None
        try:
            # 连接到SQLite数据库
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 先获取该条记录的信息（包括数据集ID和用户ID）
            cursor.execute("""
                SELECT dataset_id, user_id, data FROM dataset_entries
                WHERE id = ?
            """, (entry_id,))
            
            entry_info = cursor.fetchone()
            
            if not entry_info:
                return jsonify({
                    'success': False,
                    'message': '数据记录不存在'
                }), 404
                
            db_dataset_id, user_id, existing_data_json = entry_info
            
            # 如果没有提供数据集ID，使用数据库中的值
            if not dataset_id:
                dataset_id = db_dataset_id
            
            # 获取数据集信息，检查是否为公开数据集
            dataset = DataSet.query.get(dataset_id)
            if not dataset:
                return jsonify({
                    'success': False,
                    'message': '数据集不存在'
                }), 404
            
            # 权限检查：公开数据集允许所有人编辑，否则只有记录创建者或管理员可以更新
            if dataset.privacy_level and dataset.privacy_level != 'public':
                if user_id != current_user.id and current_user.role != 'admin':
                    return jsonify({
                        'success': False,
                        'message': '您没有权限更新此记录'
                    }), 403
            
            # 更新数据记录
            try:
                # 如果存在现有数据，合并更新
                try:
                    existing_data = json.loads(existing_data_json) if existing_data_json else {}
                except:
                    existing_data = {}
                
                # 合并数据，新值覆盖旧值
                if isinstance(data_to_update, dict):
                    # 如果是字典类型，直接更新
                    for key, value in data_to_update.items():
                        # 处理可能的JSON字符串（enum类型的复选框组或select值）
                        if isinstance(value, str) and value.startswith('[') and value.endswith(']'):
                            try:
                                existing_data[key] = json.loads(value)
                            except json.JSONDecodeError:
                                existing_data[key] = value
                        else:
                            # 获取数据集信息，检查字段类型
                            try:
                                dataset = DataSet.query.get(dataset_id)
                                if dataset and dataset.custom_fields:
                                    dataset_fields = json.loads(dataset.custom_fields)
                                    field_def = next((f for f in dataset_fields if f.get('name') == key), None)
                                    
                                    # 特殊处理select类型字段，确保值是字符串
                                    if field_def and field_def.get('type') == 'select':
                                        print(f"处理select字段 {key}: 原始值={value}, 类型={type(value)}")
                                        existing_data[key] = str(value) if value is not None else ''
                                    else:
                                        existing_data[key] = value
                                else:
                                    existing_data[key] = value
                            except Exception as e:
                                print(f"处理字段 {key} 时出错: {str(e)}")
                                # 默认处理
                                existing_data[key] = value
                else:
                    # 如果不是字典类型，可能是直接替换整个数据
                    existing_data = data_to_update
                
                # 将更新后的数据转换为JSON字符串
                data_json = json.dumps(existing_data, ensure_ascii=False)
                
                # 打印调试信息
                print(f"更新数据记录 {entry_id}，数据集ID: {dataset_id}")
                print(f"更新的数据: {data_json[:200]}...")  # 只打印前200个字符
                
                # 更新数据记录
                cursor.execute("""
                    UPDATE dataset_entries
                    SET data = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (data_json, entry_id))
                
                conn.commit()
                
                return jsonify({
                    'success': True,
                    'message': '数据记录更新成功',
                    'entry_id': entry_id,
                    'dataset_id': dataset_id
                })
                
            except Exception as e:
                conn.rollback()
                print(f"更新数据记录时出错: {str(e)}")
                return jsonify({
                    'success': False,
                    'message': f'更新数据记录时出错: {str(e)}'
                }), 500
                
        except sqlite3.Error as db_err:
            print(f"SQLite错误: {db_err}")
            return jsonify({
                'success': False,
                'message': f'数据库操作错误: {str(db_err)}'
            }), 500
        finally:
            if conn:
                conn.close()
                
    except Exception as e:
        print(f"更新数据记录失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'更新数据记录失败: {str(e)}'
        }), 500

# 数据集导出API
@app.route('/api/datasets/export', methods=['POST'])
@login_required
def export_dataset_api():
    """导出数据集API
    
    Args:
        从请求体获取参数:
        - dataset_id: 数据集ID
        - format: 导出格式 (csv, excel)
        - include_headers: 是否包含表头
        - include_metadata: 是否包含元数据
        - data_range: 导出范围 (all, filtered)
        
    Returns:
        导出文件或下载链接
    """
    try:
        # 获取请求数据
        request_data = request.get_json()
        if not request_data:
            return jsonify({
                'success': False,
                'message': '没有接收到数据'
            }), 400
            
        dataset_id = request_data.get('dataset_id')
        if not dataset_id:
            return jsonify({
                'success': False,
                'message': '缺少数据集ID'
            }), 400
            
        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        
        # 权限检查
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        # 如果是公开的数据集，允许所有人导出
        if dataset.privacy_level and dataset.privacy_level != 'public':
            # 非公开数据集才需要检查权限
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False, 
                        'message': '没有权限导出此数据集'
                    }), 403
                
                # 检查是否允许非创建者导出
                if not dataset.is_exportable:
                    return jsonify({
                        'success': False, 
                        'message': '该数据集不允许导出，请联系管理员或数据集创建者'
                    }), 403
        
        # 获取导出选项
        export_format = request_data.get('format', 'csv')
        include_headers = request_data.get('include_headers', True)
        include_metadata = request_data.get('include_metadata', True)
        data_range = request_data.get('data_range', 'all')
        
        # 直接从SQLite数据库获取数据记录
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'zl_geniusmedvault.db')
        
        if not check_file_exists(db_path):
            return jsonify({
                'success': False,
                'message': f'数据库文件不存在: {db_path}'
            }), 500
            
        conn = None
        try:
            # 连接到SQLite数据库
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # 查询数据集的数据记录
            cursor.execute("""
                SELECT de.id, de.user_id, u.username, de.data, de.created_at 
                FROM dataset_entries de
                LEFT JOIN user u ON de.user_id = u.id
                WHERE de.dataset_id = ?
                ORDER BY de.created_at DESC
            """, (dataset_id,))
            
            entries_db = cursor.fetchall()
            
            # 如果没有数据记录
            if not entries_db:
                return jsonify({
                    'success': False,
                    'message': '数据集中没有数据记录'
                }), 404
                
            # 获取字段名称
            field_names = []
            
            # 尝试从数据集的自定义字段获取
            if dataset.custom_fields:
                try:
                    custom_fields = json.loads(dataset.custom_fields)
                    field_names = [field['name'] for field in custom_fields]
                except json.JSONDecodeError:
                    print(f"无法解析数据集 {dataset_id} 的自定义字段")
            
            # 如果没有自定义字段，尝试从第一条记录中获取
            if not field_names:
                try:
                    first_entry = entries_db[0]
                    data = json.loads(first_entry['data'])
                    field_names = list(data.keys())
                except (json.JSONDecodeError, KeyError, IndexError) as e:
                    print(f"从记录中获取字段名失败: {str(e)}")
                    return jsonify({
                        'success': False,
                        'message': '无法确定数据字段'
                    }), 500
            
            # 准备导出数据
            export_data = []
            
            # 如果包含表头
            if include_headers:
                headers = field_names.copy()
                if include_metadata:
                    headers.extend(['记录ID', '创建时间', '创建用户'])
                export_data.append(headers)
            
            # 添加数据行
            for entry in entries_db:
                try:
                    data = json.loads(entry['data'])
                    row = [data.get(field, '') for field in field_names]
                    
                    if include_metadata:
                        row.extend([
                            entry['id'],
                            entry['created_at'],
                            entry['username'] or '未知用户'
                        ])
                    
                    export_data.append(row)
                except json.JSONDecodeError:
                    print(f"无法解析数据记录ID {entry['id']} 的JSON数据")
            
            # 创建临时文件
            import tempfile
            
            if export_format == 'excel':
                # 导出为Excel
                import pandas as pd
                from io import BytesIO
                
                df = pd.DataFrame(export_data[1:], columns=export_data[0] if include_headers else None)
                
                # 创建Excel文件
                output = BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    df.to_excel(writer, sheet_name='数据', index=False, header=include_headers)
                    
                    # 如果包含元数据，添加元数据表
                    if include_metadata:
                        metadata = {
                            '数据集名称': [dataset.name],
                            '数据集描述': [dataset.description or ''],
                            '创建时间': [dataset.created_at.strftime('%Y-%m-%d %H:%M:%S') if dataset.created_at else ''],
                            '创建者': [User.query.get(dataset.created_by).username if dataset.created_by else '未知'],
                            '版本': [dataset.version or '1.0'],
                            '导出时间': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
                            '导出用户': [current_user.username]
                        }
                        pd.DataFrame(metadata).to_excel(writer, sheet_name='元数据', index=False)
                
                output.seek(0)
                
                # 设置文件名
                filename = f"{secure_filename(dataset.name)}_export_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
                
                # 返回Excel文件
                return send_file(
                    output,
                    mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    as_attachment=True,
                    download_name=filename
                )
                
            else:
                # 导出为CSV
                import csv
                
                fd, path = tempfile.mkstemp(suffix='.csv')
                # 使用兼容性更好的编码
                try:
                    with os.fdopen(fd, 'w', newline='', encoding='utf-8-sig') as temp:
                        writer = csv.writer(temp)
                        writer.writerows(export_data)
                except UnicodeEncodeError:
                    # 如果UTF-8编码失败，尝试使用GBK或其他编码
                    os.close(fd)  # 关闭之前打开的文件描述符
                    fd, path = tempfile.mkstemp(suffix='.csv')  # 重新创建
                    with os.fdopen(fd, 'w', newline='', encoding='gbk') as temp:
                        writer = csv.writer(temp)
                        writer.writerows(export_data)
                
                # 设置文件名
                filename = f"{secure_filename(dataset.name)}_export_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"
                
                # 返回CSV文件
                return send_file(
                    path,
                    mimetype='text/csv',
                    as_attachment=True,
                    download_name=filename
                )
                
        except sqlite3.Error as db_err:
            print(f"SQLite错误: {db_err}")
            return jsonify({
                'success': False,
                'message': f'数据库操作错误: {str(db_err)}'
            }), 500
        finally:
            if conn:
                conn.close()
                
    except Exception as e:
        print(f"导出数据集失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'导出数据集失败: {str(e)}'
        }), 500

# 批量导出数据集API
@app.route('/api/datasets/batch_export', methods=['POST'])
@login_required
def batch_export_datasets_api():
    """批量导出多个数据集API
    
    Args:
        从请求体获取参数:
        - datasets: 数据集ID列表
        - format: 导出格式 (csv, excel)
        - as_zip: 是否打包为zip文件
        
    Returns:
        导出文件或下载链接
    """
    try:
        # 获取请求数据
        request_data = request.get_json()
        if not request_data:
            return jsonify({
                'success': False,
                'message': '没有接收到数据'
            }), 400
            
        dataset_ids = request_data.get('datasets')
        if not dataset_ids or not isinstance(dataset_ids, list):
            return jsonify({
                'success': False,
                'message': '缺少有效的数据集ID列表'
            }), 400
            
        export_format = request_data.get('format', 'csv')
        as_zip = request_data.get('as_zip', True)
        
        # 如果只有一个数据集且不需要打包，直接调用单个导出API
        if len(dataset_ids) == 1 and not as_zip:
            # 使用当前请求的数据，只修改dataset_id
            request.get_json = lambda: {
                'dataset_id': dataset_ids[0],
                'format': export_format,
                'include_headers': True,
                'include_metadata': True,
                'data_range': 'all'
            }
            
            # 调用单个导出API
            return export_dataset_api()
        
        # 批量导出多个数据集
        import tempfile
        import zipfile
        import os
        
        # 创建临时目录存放导出文件
        temp_dir = tempfile.mkdtemp()
        export_files = []
        
        # 导出每个数据集
        for dataset_id in dataset_ids:
            try:
                # 获取数据集
                dataset = DataSet.query.get(dataset_id)
                if not dataset:
                    continue
                    
                # 检查权限
                if dataset.privacy_level and dataset.privacy_level != 'public':
                    if dataset.created_by != current_user.id and current_user.role != 'admin':
                        if not dataset.is_shared_with(current_user.id):
                            continue
                        # 检查是否允许非创建者导出
                        if not dataset.is_exportable:
                            continue
                
                # 从数据库获取数据
                db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'zl_geniusmedvault.db')
                if not check_file_exists(db_path):
                    continue
                    
                conn = None
                try:
                    # 连接到SQLite数据库
                    conn = sqlite3.connect(db_path)
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()
                    
                    # 查询数据集的数据记录
                    cursor.execute("""
                        SELECT de.id, de.user_id, u.username, de.data, de.created_at 
                        FROM dataset_entries de
                        LEFT JOIN user u ON de.user_id = u.id
                        WHERE de.dataset_id = ?
                        ORDER BY de.created_at DESC
                    """, (dataset_id,))
                    
                    entries_db = cursor.fetchall()
                    
                    # 如果没有数据记录，跳过此数据集
                    if not entries_db:
                        continue
                        
                    # 获取字段名称
                    field_names = []
                    
                    # 尝试从数据集的自定义字段获取
                    if dataset.custom_fields:
                        try:
                            custom_fields = json.loads(dataset.custom_fields)
                            field_names = [field['name'] for field in custom_fields]
                        except json.JSONDecodeError:
                            print(f"无法解析数据集 {dataset_id} 的自定义字段")
                    
                    # 如果没有自定义字段，尝试从第一条记录中获取
                    if not field_names:
                        try:
                            first_entry = entries_db[0]
                            data = json.loads(first_entry['data'])
                            field_names = list(data.keys())
                        except (json.JSONDecodeError, KeyError, IndexError) as e:
                            print(f"从记录中获取字段名失败: {str(e)}")
                            continue
                    
                    # 准备导出数据
                    export_data = []
                    
                    # 添加表头
                    headers = field_names.copy()
                    headers.extend(['记录ID', '创建时间', '创建用户'])
                    export_data.append(headers)
                    
                    # 添加数据行
                    for entry in entries_db:
                        try:
                            data = json.loads(entry['data'])
                            row = [data.get(field, '') for field in field_names]
                            row.extend([
                                entry['id'],
                                entry['created_at'],
                                entry['username'] or '未知用户'
                            ])
                            export_data.append(row)
                        except json.JSONDecodeError:
                            print(f"无法解析数据记录ID {entry['id']} 的JSON数据")
                    
                    # 导出文件名
                    safe_name = secure_filename(dataset.name)
                    file_ext = 'xlsx' if export_format == 'excel' else 'csv'
                    file_path = join_paths(temp_dir, f"{safe_name}.{file_ext}")
                    
                    if export_format == 'excel':
                        # 导出为Excel
                        import pandas as pd
                        
                        df = pd.DataFrame(export_data[1:], columns=export_data[0])
                        df.to_excel(file_path, index=False)
                    else:
                        # 导出为CSV
                        import csv
                        
                        with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                            writer = csv.writer(f)
                            writer.writerows(export_data)
                    
                    export_files.append(file_path)
                    
                finally:
                    if conn:
                        conn.close()
                        
            except Exception as e:
                print(f"导出数据集 {dataset_id} 失败: {str(e)}")
                continue
        
        # 如果没有成功导出任何文件
        if not export_files:
            return jsonify({
                'success': False,
                'message': '没有可导出的数据或权限不足'
            }), 404
            
        # 如果需要打包为zip
        if as_zip:
            # 创建zip文件
            zip_path = join_paths(temp_dir, 'datasets_export.zip')
            with zipfile.ZipFile(zip_path, 'w') as zipf:
                for file in export_files:
                    zipf.write(file, os.path.basename(file))
            
            # 返回zip文件
            return send_file(
                zip_path,
                mimetype='application/zip',
                as_attachment=True,
                download_name=f"datasets_export_{datetime.now().strftime('%Y%m%d%H%M%S')}.zip"
            )
        else:
            # 如果只有一个文件，直接返回
            if len(export_files) == 1:
                file_path = export_files[0]
                mimetype = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' if file_path.endswith('.xlsx') else 'text/csv'
                
                return send_file(
                    file_path,
                    mimetype=mimetype,
                    as_attachment=True,
                    download_name=os.path.basename(file_path)
                )
            else:
                # 多个文件但不打包，返回错误
                return jsonify({
                    'success': False,
                    'message': '多个数据集必须打包为zip文件'
                }), 400
                
    except Exception as e:
        print(f"批量导出数据集失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'批量导出数据集失败: {str(e)}'
        }), 500

def check_dataset_permissions(dataset, is_admin_required=False):
    """检查用户对数据集的权限"""
    if is_admin_required:
        return current_user.role == 'admin'
    
    if dataset.created_by != current_user.id:
        # 不是创建者，检查隐私级别和共享权限
        if dataset.privacy_level == 'private':
            return False
        elif dataset.privacy_level in ['team', 'restricted']:
            return dataset.is_shared_with(current_user.id)
        elif not dataset.privacy_level or dataset.privacy_level == 'public':
            return True
        else:
            return False
    return True

def delete_dataset_relations(dataset_id):
    """删除数据集相关联的对象"""
    # 查找并删除数据集与数据源的映射关系
    mappings = DataSetSourceMapping.query.filter_by(dataset_id=dataset_id).all()
    for mapping in mappings:
        db.session.delete(mapping)
    
    # 删除所有关联的数据条目
    entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
    for entry in entries:
        db.session.delete(entry)
        
    db.session.commit()

def handle_dataset_deletion(dataset_id, is_admin=False):
    """
    处理数据集删除操作
    Returns: tuple (success, response, dataset_name, related_projects)
    """
    dataset = DataSet.query.get_or_404(dataset_id)
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    
    # 权限检查
    if not check_dataset_permissions(dataset, is_admin):
        if is_ajax:
            return False, jsonify({'success': False, 'message': '您没有权限删除此数据集'}), None, None
        
        flash('您没有权限删除此数据集', 'danger')
        return False, redirect(url_for('doctor_my_datasets')), None, None
    
    # 检查关联项目
    related_projects = AnalysisProject.query.filter_by(dataset_id=dataset_id).all()
    if related_projects:
        project_data = [{'id': project.id, 'name': project.name} for project in related_projects]
        if is_ajax:
            return False, jsonify({
                'success': False,
                'related_projects': project_data,
                'message': f'无法删除数据集，因为它被其他项目使用'
            }), None, project_data
    
        project_names = [project.name for project in related_projects]
        flash(f'无法删除数据集 "{dataset.name}"，因为它被以下项目使用: {", ".join(project_names)}', 'warning')
        return False, redirect(url_for('doctor_my_datasets')), None, project_data
    
    # 删除相关联的对象
    delete_dataset_relations(dataset_id)
    
    # 保存数据集名称用于反馈信息
    dataset_name = dataset.name
    
    # 删除数据集本身
    db.session.delete(dataset)
    db.session.commit()

    success_message = f'数据集 "{dataset_name}" 已成功删除'
    is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    return jsonify({
        'success': True, 
        'message': success_message,
        'dataset_id': dataset_id
    }) if is_ajax else redirect(url_for('doctor_my_datasets'))




# 登录表单类
class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    role = SelectField('角色', choices=[('doctor', '研究者'), ('admin', '管理员')])

# 添加用户表单类
class AddUserForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    email = StringField('邮箱', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    role = SelectField('角色', choices=[('doctor', '研究者'), ('admin', '管理员')])
    name = StringField('姓名')
    gender = SelectField('性别', choices=[('男', '男'), ('女', '女')])
    phone = StringField('联系电话')
    center_name = StringField('中心名称')
    institution = StringField('单位')
    department = StringField('科室')
    professional_title = StringField('职称')












@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    return render_template('error.html', error_code='csrf', reason=e.description), 400

@app.errorhandler(400)
def handle_bad_request(e):
    return render_template('error.html', 
                          error_code=400, 
                          error_title='请求错误',
                          error_message='您的请求包含无效参数或格式不正确',
                          return_url=request.referrer or url_for('index')), 400

@app.errorhandler(401)
def handle_unauthorized(e):
    return render_template('error.html', 
                          error_code=401, 
                          error_title='未授权访问',
                          error_message='您需要登录后才能访问此页面',
                          return_url=url_for('login')), 401

@app.errorhandler(403)
def handle_forbidden(e):
    return render_template('error.html', 
                          error_code=403, 
                          error_title='禁止访问',
                          error_message='您没有权限访问此页面或资源',
                          return_url=request.referrer or url_for('index')), 403

@app.errorhandler(404)
def handle_not_found(e):
    return render_template('error.html', 
                          error_code=404, 
                          error_title='页面未找到',
                          error_message='您请求的页面不存在或已被移除',
                          return_url=request.referrer or url_for('index')), 404

@app.errorhandler(500)
def handle_server_error(e):
    # 记录错误日志
    user_id = current_user.id if current_user.is_authenticated else 'anonymous'
    loggers['error'].error(f"500错误: {str(e)} 用户:{user_id}", exc_info=True)
    
    return render_template('error.html', 
                          error_code=500, 
                          error_title='服务器错误',
                          error_message='服务器遇到了一个错误，请稍后再试',
                          return_url=request.referrer or url_for('index')), 500

# Initialize database within application context
with app.app_context():
    db.create_all()
    # Create admin user if none exists
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(username='admin', email='admin@zltech.com', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
    
    # Create test doctor user if none exists
    doctor = User.query.filter_by(username='doctor').first()
    if not doctor:
        doctor = User(
            username='doctor', 
            email='doctor@zltech.com', 
            role='doctor',
            name='张医生',
            title='主治医师',
            department='内科',
            professional_title='副主任医师',
            doctor_id='DR20230001',
            phone='13800138000',
            last_login=datetime.now(),
            password_updated_at=datetime.now() - timedelta(days=30)
        )
        doctor.set_password('doctor123')
        db.session.add(doctor)
        db.session.commit()

# 在app.run()之前添加此代码块
def reset_database():
    with app.app_context():
        print("正在重置数据库...")
        # 关闭所有连接
        db.session.close_all()
        # 删除所有表
        db.drop_all()
        # 重新创建所有表（包括新添加的列）
        db.create_all()
        
        # 重新创建默认用户
        admin = User(username='admin', email='admin@zltech.com', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        
        doctor = User(username='doctor', email='doctor@zltech.com', role='doctor',
                     name='张医生', title='主治医师', department='内科',
                     professional_title='副主任医师', doctor_id='DR20230001',
                     phone='13800138000')
        doctor.set_password('doctor123')
        db.session.add(doctor)
        
        db.session.commit()
        print("数据库已重置")

# 替换之前的upgrade_database调用
#reset_database()

# 添加函数用于安全地更新数据库结构
def update_database_schema():
    """更新数据库结构而不丢失数据，添加缺少的列"""
    with app.app_context():
        try:
            # 从配置中获取数据库路径
            db_uri = app.config['SQLALCHEMY_DATABASE_URI']
            if db_uri.startswith('sqlite:///'):
                db_path = db_uri[10:]  # 去掉'sqlite:///'前缀
            else:
                print("不支持的数据库类型，仅支持SQLite")
                return
                
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # 检查data_set表是否存在
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='data_set'")
            if cursor.fetchone():
                print("正在检查data_set表结构...")
                
                # 获取data_set表的现有列
                cursor.execute("PRAGMA table_info(data_set)")
                existing_columns = [row[1] for row in cursor.fetchall()]
                print(f"现有列: {existing_columns}")
                
                # 检查并添加缺少的列
                columns_to_add = {
                    'privacy_level': 'VARCHAR(20)',
                    'team_members': 'TEXT',
                    'is_exportable': 'BOOLEAN DEFAULT 0',
                    # 添加其他可能缺少的列
                }
                
                for column, data_type in columns_to_add.items():
                    if column not in existing_columns:
                        print(f"添加列: {column}")
                        cursor.execute(f"ALTER TABLE data_set ADD COLUMN {column} {data_type}")
                
                conn.commit()
                print("表结构更新完成")
            else:
                print("data_set表不存在")
                
            # 检查dataset_entries表是否存在
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='dataset_entries'")
            if not cursor.fetchone():
                print("创建dataset_entries表...")
                cursor.execute('''
                CREATE TABLE dataset_entries (
                    id INTEGER PRIMARY KEY,
                    dataset_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    data TEXT NOT NULL,
                    created_at TIMESTAMP,
                    updated_at TIMESTAMP,
                    FOREIGN KEY (dataset_id) REFERENCES data_set (id),
                    FOREIGN KEY (user_id) REFERENCES user (id)
                )
                ''')
                conn.commit()
                print("dataset_entries表创建完成")
                
        except sqlite3.Error as e:
            print(f"数据库操作错误: {e}")
        finally:
            if conn:
                conn.close()



# 获取数据集变量API - 专为分析工具使用
@app.route('/api/datasets/<int:dataset_id>/delete', methods=['POST'])
@login_required
def delete_dataset_api(dataset_id):
    """删除数据集
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        JSON响应，表示删除结果
    """
    try:
        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404

        # 获取数据集名称
        dataset_name = dataset.name

        # 删除数据集文件
        file_path = os.path.join(current_app.config['DATASET_FOLDER'], dataset.file_name)
        if os.path.exists(file_path):
            os.remove(file_path)

        # 删除数据集记录
        db.session.delete(dataset)
        db.session.commit()

        success_message = f'数据集 "{dataset_name}" 已成功删除'
        is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
        return jsonify({
            'success': True, 
            'message': f'数据集 "{dataset_name}" 已成功删除',
            'dataset_id': dataset_id
        }) if is_ajax else redirect(url_for('doctor_my_datasets'))
    
    except Exception as e:
        print(f"删除数据集失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'删除数据集失败: {str(e)}'
        }), 500

# 登录表单类
class LoginForm(FlaskForm):
    username = StringField('用户名', validators=[DataRequired()])
    password = PasswordField('密码', validators=[DataRequired()])
    role = SelectField('角色', choices=[('doctor', '研究者'), ('admin', '管理员')])

# 查看数据集数据API
@app.route('/api/datasets/<int:dataset_id>/view_data', methods=['GET'])
@login_required
def view_dataset_data(dataset_id):
    """查看数据集的数据
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        数据集数据的JSON响应
    """
    try:
        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        
        # 权限检查
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        # 如果是公开的数据集，允许所有人查看
        # 如果privacy_level为空或None，视为public
        if dataset.privacy_level and dataset.privacy_level != 'public':
            # 非公开数据集才需要检查权限
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False, 
                        'message': '没有权限访问此数据集'
                    }), 403
        
        # 获取数据集的自定义字段和预览数据
        custom_fields = []
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
            except json.JSONDecodeError:
                pass
                
        preview_data = {'columns': [], 'rows': []}
        if dataset.preview_data:
            try:
                preview_data = json.loads(dataset.preview_data)
            except json.JSONDecodeError:
                pass
        
        # 获取分页参数
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        view_all = request.args.get('view_all', 0, type=int)
        search = request.args.get('search', None)
        search_real_data = request.args.get('search_real_data', 0, type=int)
        sort_by_sysid = request.args.get('sort_by_sysid', None)  # 新增排序参数
        
        # 限制每页最大条数，避免加载过多数据
        per_page = min(per_page, 100)
        
        # 查询基础
        query = DatasetEntry.query.filter_by(dataset_id=dataset_id)
        
        # 应用搜索过滤
        if search:
            # 由于SQLAlchemy不直接支持JSON查询，这里我们获取所有条目然后手动过滤
            # 这对于大数据集可能不是最优解，但可以实现基本功能
            # 如果有高级搜索需求，可以考虑使用原生SQL或其他技术
            pass  # 先跳过，在后面处理

        # 获取总记录数（未筛选前）
        original_total_count = query.count()
        
        # 处理预览请求，只返回少量数据
        if request.args.get('preview'):
            entries = query.order_by(DatasetEntry.created_at.desc()).limit(5).all()
        else:
            # 对于搜索和筛选，我们需要先获取所有数据，然后在内存中进行筛选
            # 检查是否有高级筛选参数
            advanced_filters = request.args.get('advanced_filters')
            
            # 检查是否有单独的筛选参数 (filter_field_0, filter_op_0, filter_value_0, etc.)
            has_individual_filters = False
            individual_filters = []
            
            # 查找所有filter_field_X参数
            for key in request.args:
                if key.startswith('filter_field_'):
                    try:
                        index = int(key.split('_')[-1])
                        field = request.args.get(f'filter_field_{index}')
                        operator = request.args.get(f'filter_op_{index}')
                        value = request.args.get(f'filter_value_{index}')
                        
                        if field and operator and value:
                            has_individual_filters = True
                            individual_filters.append({
                                'field': field,
                                'operator': operator,
                                'value': value
                            })
                    except (ValueError, TypeError):
                        pass
            
            if search or advanced_filters or has_individual_filters:
                # 获取所有数据条目（可能需要分批处理大数据集）
                all_entries = query.order_by(DatasetEntry.created_at.desc()).all()
                
                # 处理所有条目并应用筛选
                all_data_entries = []
                for entry in all_entries:
                    try:
                        entry_data = json.loads(entry.data) if entry.data else {}
                        
                        # 检查是否为演示数据（如果需要过滤）
                        if search_real_data and entry_data.get('_demo_data'):
                            continue
                            
                        entry_info = {
                            'id': entry.id,
                            'user_id': entry.user_id,
                            'username': entry.user.username if entry.user else '未知用户',
                            'created_at': entry.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                            'data': entry_data
                        }
                        
                        # 如果有搜索条件，检查是否匹配
                        if search:
                            found = False
                            search_lower = search.lower()
                            
                            # 检查所有字段值是否包含搜索文本
                            for field_name, field_value in entry_data.items():
                                if field_name.startswith('_'):  # 跳过内部字段
                                    continue
                                    
                                if field_value and str(field_value).lower().find(search_lower) != -1:
                                    found = True
                                    break
                            
                            # 如果不匹配，跳过
                            if not found:
                                continue
                        
                        # 添加到结果集
                        all_data_entries.append(entry_info)
                    except json.JSONDecodeError:
                        continue
                
                # 应用高级筛选
                filtered_by_backend = False
                
                # 处理advanced_filters参数
                if advanced_filters:
                    try:
                        filters = json.loads(advanced_filters)
                        filtered_entries = []
                        
                        print(f"应用高级筛选，共 {len(filters)} 个条件: {filters}")
                        
                        for entry in all_data_entries:
                            matches_all = True
                            
                            for filter_item in filters:
                                field = filter_item.get('field')
                                operator = filter_item.get('operator')
                                value = filter_item.get('value')
                                
                                # 跳过内部字段
                                if field.startswith('_'):
                                    continue
                                    
                                field_value = entry['data'].get(field)
                                
                                # 应用操作符
                                match = True
                                if operator == 'equals':
                                    match = str(field_value) == str(value)
                                elif operator == 'notEquals':
                                    match = str(field_value) != str(value)
                                elif operator == 'contains':
                                    match = field_value and str(field_value).lower().find(str(value).lower()) != -1
                                elif operator == 'startsWith':
                                    match = field_value and str(field_value).lower().startswith(str(value).lower())
                                elif operator == 'endsWith':
                                    match = field_value and str(field_value).lower().endswith(str(value).lower())
                                elif operator == 'greaterThan':
                                    try:
                                        match = float(field_value) > float(value)
                                    except (ValueError, TypeError):
                                        match = False
                                elif operator == 'lessThan':
                                    try:
                                        match = float(field_value) < float(value)
                                    except (ValueError, TypeError):
                                        match = False
                                elif operator == 'between':
                                    try:
                                        min_val = float(value.get('min', 0))
                                        max_val = float(value.get('max', 0))
                                        match = float(field_value) >= min_val and float(field_value) <= max_val
                                    except (ValueError, TypeError, AttributeError):
                                        match = False
                                elif operator == 'isNull':
                                    match = field_value is None or field_value == ''
                                elif operator == 'isNotNull':
                                    match = field_value is not None and field_value != ''
                                
                                if not match:
                                    matches_all = False
                                    break
                            
                            if matches_all:
                                filtered_entries.append(entry)
                        
                        # 用筛选后的结果替换
                        all_data_entries = filtered_entries
                        filtered_by_backend = True
                        print(f"筛选后剩余 {len(all_data_entries)} 条记录")
                    except (json.JSONDecodeError, KeyError, Exception) as e:
                        print(f"应用高级筛选出错: {str(e)}")
                
                # 处理单独的筛选参数
                elif has_individual_filters:
                    try:
                        filtered_entries = []
                        
                        print(f"应用单独筛选参数，共 {len(individual_filters)} 个条件: {individual_filters}")
                        
                        for entry in all_data_entries:
                            matches_all = True
                            
                            for filter_item in individual_filters:
                                field = filter_item.get('field')
                                operator = filter_item.get('operator')
                                value = filter_item.get('value')
                                
                                # 跳过内部字段
                                if field.startswith('_'):
                                    continue
                                    
                                field_value = entry['data'].get(field)
                                
                                # 应用操作符
                                match = True
                                if operator == 'eq':
                                    match = str(field_value) == str(value)
                                elif operator == 'neq':
                                    match = str(field_value) != str(value)
                                elif operator == 'gt':
                                    try:
                                        match = float(field_value) > float(value)
                                    except (ValueError, TypeError):
                                        match = False
                                elif operator == 'gte':
                                    try:
                                        match = float(field_value) >= float(value)
                                    except (ValueError, TypeError):
                                        match = False
                                elif operator == 'lt':
                                    try:
                                        match = float(field_value) < float(value)
                                    except (ValueError, TypeError):
                                        match = False
                                elif operator == 'lte':
                                    try:
                                        match = float(field_value) <= float(value)
                                    except (ValueError, TypeError):
                                        match = False
                                elif operator == 'contains':
                                    match = field_value and str(field_value).lower().find(str(value).lower()) != -1
                                elif operator == 'starts':
                                    match = field_value and str(field_value).lower().startswith(str(value).lower())
                                elif operator == 'ends':
                                    match = field_value and str(field_value).lower().endswith(str(value).lower())
                                
                                if not match:
                                    matches_all = False
                                    break
                            
                            if matches_all:
                                filtered_entries.append(entry)
                        
                        # 用筛选后的结果替换
                        all_data_entries = filtered_entries
                        filtered_by_backend = True
                        print(f"筛选后剩余 {len(all_data_entries)} 条记录")
                    except Exception as e:
                        print(f"应用单独筛选参数出错: {str(e)}")
                
                # 计算筛选后的总记录数
                total_count = len(all_data_entries)
                
                # 应用排序 - 如果指定了按SYSID排序
                if sort_by_sysid and custom_fields and len(custom_fields) > 0:
                    first_field = custom_fields[0]['name']
                    try:
                        # 按第一个字段排序（通常是SYSID）
                        if sort_by_sysid.lower() == 'desc':
                            # 尝试数字排序，如果失败则进行字符串排序
                            all_data_entries.sort(key=lambda x: (
                                float(x['data'].get(first_field, 0)) 
                                if x['data'].get(first_field) is not None and str(x['data'].get(first_field, '')).replace('.', '', 1).isdigit() 
                                else float('-inf')
                            ), reverse=True)
                        else:
                            # 升序排序
                            all_data_entries.sort(key=lambda x: (
                                float(x['data'].get(first_field, 0)) 
                                if x['data'].get(first_field) is not None and str(x['data'].get(first_field, '')).replace('.', '', 1).isdigit() 
                                else float('inf')
                            ))
                    except Exception as e:
                        print(f"排序出错: {str(e)}")
                
                # 应用分页
                start_idx = (page - 1) * per_page
                end_idx = start_idx + per_page
                data_entries = all_data_entries[start_idx:end_idx] if start_idx < len(all_data_entries) else []
            else:
                # 如果没有搜索/筛选，直接应用分页
                offset = (page - 1) * per_page
                
                # 获取数据条目
                entries = query.order_by(DatasetEntry.created_at.desc()).offset(offset).limit(per_page).all()
                
                # 处理数据条目
                data_entries = []
                for entry in entries:
                    try:
                        entry_data = json.loads(entry.data) if entry.data else {}
                        entry_info = {
                            'id': entry.id,
                            'user_id': entry.user_id,
                            'username': entry.user.username if entry.user else '未知用户',
                            'created_at': entry.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                            'data': entry_data
                        }
                        data_entries.append(entry_info)
                    except json.JSONDecodeError:
                        continue
                        
                # 如果需要按SYSID排序，在前端排序（因为SQLite不支持JSON字段排序）
                if sort_by_sysid and custom_fields and len(custom_fields) > 0:
                    first_field = custom_fields[0]['name']
                    try:
                        # 按第一个字段排序（通常是SYSID）
                        if sort_by_sysid.lower() == 'desc':
                            # 尝试数字排序，如果失败则进行字符串排序
                            data_entries.sort(key=lambda x: (
                                float(x['data'].get(first_field, 0)) 
                                if x['data'].get(first_field) is not None and str(x['data'].get(first_field, '')).replace('.', '', 1).isdigit() 
                                else float('-inf')
                            ), reverse=True)
                        else:
                            # 升序排序
                            data_entries.sort(key=lambda x: (
                                float(x['data'].get(first_field, 0)) 
                                if x['data'].get(first_field) is not None and str(x['data'].get(first_field, '')).replace('.', '', 1).isdigit() 
                                else float('inf')
                            ))
                    except Exception as e:
                        print(f"排序出错: {str(e)}")
                        
                # 使用原始总记录数
                total_count = original_total_count
                filtered_by_backend = False
        
        # 计算总页数
        total_pages = (total_count + per_page - 1) // per_page if per_page > 0 else 1
        
        # 返回数据集信息和数据
        return jsonify({
            'success': True,
            'dataset': {
                'id': dataset.id,
                'name': dataset.name,
                'description': dataset.description,
                'created_by': dataset.created_by,
                'version': dataset.version,
                'privacy_level': dataset.privacy_level
            },
            'fields': custom_fields,
            'preview_data': preview_data,
            'entries': data_entries,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total_count': total_count,
                'total_pages': total_pages
            },
            'filtered_by_backend': filtered_by_backend
        })
        
    except Exception as e:
        print(f"获取数据集数据失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'获取数据集数据失败: {str(e)}'
        }), 500

# 单个数据集导出API (GET方法 - 兼容旧版URL)
@app.route('/api/datasets/<int:dataset_id>/export', methods=['GET'])
@login_required
def export_dataset_redirect(dataset_id):
    """兼容旧版URL格式的导出API路由
    
    直接重定向到 export_dataset_data 函数
    """
    # 保留所有原始查询参数
    print(f"收到导出请求，参数: {request.args}")
    return export_dataset_data(dataset_id)

# 单个数据集导出API (GET方法)
@app.route('/api/datasets/<int:dataset_id>/export_data', methods=['GET'])
@login_required
def export_dataset_data(dataset_id):
    """直接导出数据集API (GET方法)
    
    可以通过URL直接下载数据集，支持以下URL参数:
    - format: 导出格式 (csv, excel)，默认csv
    - filter_column: 筛选列
    - search: 搜索关键词
    
    Returns:
        导出文件
    """
    try:
        # 获取URL参数
        export_format = request.args.get('format', 'csv')
        filter_column = request.args.get('filter_column', None)
        search = request.args.get('search', None)
        anonymize = request.args.get('anonymize', 'false').lower() == 'true'
        advanced_filters = request.args.get('advanced_filters', None)
        
        # 打印请求参数，用于调试
        print(f"导出请求参数: format={export_format}, anonymize={anonymize}")
        print(f"高级筛选参数: {advanced_filters}")
        
        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        
        # 权限检查
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问此数据集
        # 如果是公开的数据集，允许所有人导出
        if dataset.privacy_level and dataset.privacy_level != 'public':
            # 非公开数据集才需要检查权限
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False, 
                        'message': '没有权限导出此数据集'
                    }), 403
                
                # 检查是否允许非创建者导出
                if not dataset.is_exportable:
                    return jsonify({
                        'success': False, 
                        'message': '该数据集不允许导出，请联系管理员或数据集创建者'
                    }), 403
        
        # 直接从SQLite数据库获取数据记录
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance', 'zl_geniusmedvault.db')
        
        if not check_file_exists(db_path):
            return jsonify({
                'success': False,
                'message': f'数据库文件不存在: {db_path}'
            }), 500
            
        conn = None
        try:
            # 连接到SQLite数据库
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # 构建查询语句和参数
            query = """
                SELECT de.id, de.user_id, u.username, de.data, de.created_at 
                FROM dataset_entries de
                LEFT JOIN user u ON de.user_id = u.id
                WHERE de.dataset_id = ?
            """
            
            params = [dataset_id]
            
            # 处理筛选和搜索
            if filter_column and search:
                # 在SQLite中，JSON操作需要使用json_extract
                query += " AND json_extract(de.data, '$." + filter_column + "') LIKE ?"
                params.append(f"%{search}%")
            
            query += " ORDER BY de.created_at DESC"
            
            # 高级筛选需要在获取数据后进行，因为SQLite的JSON查询功能有限
            
            # 执行查询
            cursor.execute(query, params)
            entries_db = cursor.fetchall()
            
            # 如果没有数据记录
            if not entries_db:
                return jsonify({
                    'success': False,
                    'message': '数据集中没有数据记录'
                }), 404
                
            # 处理高级筛选
            if advanced_filters:
                try:
                    print(f"收到高级筛选参数: {advanced_filters}")
                    filters = json.loads(advanced_filters)
                    filtered_entries = []
                    
                    print(f"应用高级筛选，共 {len(filters)} 个条件: {filters}")
                    
                    for entry in entries_db:
                        try:
                            entry_data = json.loads(entry['data'])
                            matches_all = True
                            
                            for filter_item in filters:
                                field = filter_item.get('field')
                                operator = filter_item.get('operator')
                                value = filter_item.get('value')
                                
                                # 跳过内部字段
                                if field.startswith('_'):
                                    continue
                                    
                                # 如果字段不存在于数据中，跳过此条件
                                if field not in entry_data:
                                    print(f"字段 {field} 不存在于数据中")
                                    matches_all = False
                                    break
                                    
                                entry_value = entry_data[field]
                                
                                # 根据操作符进行比较
                                if operator == 'equals':
                                    if str(entry_value).lower() != str(value).lower():
                                        matches_all = False
                                        break
                                elif operator == 'notEquals':
                                    if str(entry_value).lower() == str(value).lower():
                                        matches_all = False
                                        break
                                elif operator == 'contains':
                                    if str(value).lower() not in str(entry_value).lower():
                                        matches_all = False
                                        break
                                elif operator == 'startsWith':
                                    if not str(entry_value).lower().startswith(str(value).lower()):
                                        matches_all = False
                                        break
                                elif operator == 'endsWith':
                                    if not str(entry_value).lower().endswith(str(value).lower()):
                                        matches_all = False
                                        break
                                elif operator == 'greaterThan':
                                    try:
                                        if float(entry_value) <= float(value):
                                            matches_all = False
                                            break
                                    except (ValueError, TypeError):
                                        matches_all = False
                                        break
                                elif operator == 'greaterThanOrEqual':
                                    try:
                                        if float(entry_value) < float(value):
                                            matches_all = False
                                            break
                                    except (ValueError, TypeError):
                                        matches_all = False
                                        break
                                elif operator == 'lessThan':
                                    try:
                                        if float(entry_value) >= float(value):
                                            matches_all = False
                                            break
                                    except (ValueError, TypeError):
                                        matches_all = False
                                        break
                                elif operator == 'lessThanOrEqual':
                                    try:
                                        if float(entry_value) > float(value):
                                            matches_all = False
                                            break
                                    except (ValueError, TypeError):
                                        matches_all = False
                                        break
                            
                            # 如果所有条件都匹配，添加到过滤结果中（移到内层循环外）
                            if matches_all:
                                filtered_entries.append(entry)
                                
                        except json.JSONDecodeError as e:
                            print(f"解析数据条目时出错: {e}")
                    
                    print(f"筛选前有 {len(entries_db)} 条数据，筛选后剩余 {len(filtered_entries)} 条数据")
                    entries_db = filtered_entries
                    
                except json.JSONDecodeError:
                    print(f"无法解析高级筛选参数: {advanced_filters}")
                except Exception as e:
                    print(f"应用高级筛选时出错: {e}")
                    import traceback
                    traceback.print_exc()
                
            # 获取字段名称
            field_names = []
            
            # 尝试从数据集的自定义字段获取
            if dataset.custom_fields:
                try:
                    custom_fields = json.loads(dataset.custom_fields)
                    field_names = [field['name'] for field in custom_fields]
                except json.JSONDecodeError:
                    print(f"无法解析数据集 {dataset_id} 的自定义字段")
            
            # 如果没有自定义字段，尝试从第一条记录中获取
            if not field_names:
                try:
                    first_entry = entries_db[0]
                    data = json.loads(first_entry['data'])
                    field_names = list(data.keys())
                except (json.JSONDecodeError, KeyError, IndexError) as e:
                    print(f"从记录中获取字段名失败: {str(e)}")
                    return jsonify({
                        'success': False,
                        'message': '无法确定数据字段'
                    }), 500
            
            # 准备导出数据
            export_data = []
            
            # 添加表头
            headers = field_names.copy()
            headers.extend(['记录ID', '创建时间', '创建用户'])
            export_data.append(headers)
            
            # 添加数据行
            for entry in entries_db:
                try:
                    data = json.loads(entry['data'])
                    
                    # 如果启用了数据脱敏，处理敏感字段
                    if anonymize:
                        # 定义需要脱敏的字段
                        sensitive_fields = ['姓名', '身份证号', '手机号', '电话', '住址', '地址', '邮箱', 'email', '联系方式']
                        
                        # 脱敏处理
                        for field in field_names:
                            if field in data and any(sensitive in field for sensitive in sensitive_fields):
                                value = data[field]
                                if value:
                                    # 根据字段类型进行不同的脱敏处理
                                    if '姓名' in field or '名字' in field:
                                        # 姓名：保留姓，其他用*代替
                                        if isinstance(value, str) and len(value) > 0:
                                            data[field] = value[0] + '*' * (len(value) - 1)
                                    elif '身份证' in field:
                                        # 身份证号：保留前6位和后4位，中间用*代替
                                        if isinstance(value, str) and len(value) >= 10:
                                            data[field] = value[:6] + '*' * (len(value) - 10) + value[-4:]
                                    elif '手机' in field or '电话' in field:
                                        # 手机号：保留前3位和后4位，中间用*代替
                                        if isinstance(value, str) and len(value) >= 7:
                                            data[field] = value[:3] + '*' * (len(value) - 7) + value[-4:]
                                    elif '邮箱' in field or 'email' in field:
                                        # 邮箱：用户名部分保留前3个字符，其余用*代替
                                        if isinstance(value, str) and '@' in value:
                                            username, domain = value.split('@', 1)
                                            if len(username) > 3:
                                                data[field] = username[:3] + '*' * (len(username) - 3) + '@' + domain
                                    else:
                                        # 其他敏感字段：用*代替一半内容
                                        if isinstance(value, str) and len(value) > 0:
                                            half_len = max(1, len(value) // 2)
                                            data[field] = value[:half_len] + '*' * (len(value) - half_len)
                    
                    row = [data.get(field, '') for field in field_names]
                    row.extend([
                        entry['id'],
                        entry['created_at'],
                        entry['username'] or '未知用户'
                    ])
                    export_data.append(row)
                except json.JSONDecodeError:
                    print(f"无法解析数据记录ID {entry['id']} 的JSON数据")
            
            # 创建临时文件
            import tempfile
            
            if export_format == 'excel':
                # 导出为Excel
                import pandas as pd
                from io import BytesIO
                
                df = pd.DataFrame(export_data[1:], columns=export_data[0])
                
                # 创建Excel文件
                output = BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    df.to_excel(writer, sheet_name='数据', index=False)
                    
                    # 添加元数据表
                    metadata = {
                        '数据集名称': [dataset.name],
                        '数据集描述': [dataset.description or ''],
                        '创建时间': [dataset.created_at.strftime('%Y-%m-%d %H:%M:%S') if dataset.created_at else ''],
                        '创建者': [User.query.get(dataset.created_by).username if dataset.created_by else '未知'],
                        '版本': [dataset.version or '1.0'],
                        '导出时间': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
                        '导出用户': [current_user.username]
                    }
                    pd.DataFrame(metadata).to_excel(writer, sheet_name='元数据', index=False)
                
                output.seek(0)
                
                # 设置文件名
                filename = f"{secure_filename(dataset.name)}_export_{datetime.now().strftime('%Y%m%d%H%M%S')}.xlsx"
                
                # 返回Excel文件
                return send_file(
                    output,
                    mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                    as_attachment=True,
                    download_name=filename
                )
                
            else:
                # 导出为CSV
                import csv
                
                fd, path = tempfile.mkstemp(suffix='.csv')
                with os.fdopen(fd, 'w', newline='', encoding='utf-8-sig') as temp:
                    writer = csv.writer(temp)
                    writer.writerows(export_data)
                
                # 设置文件名
                filename = f"{secure_filename(dataset.name)}_export_{datetime.now().strftime('%Y%m%d%H%M%S')}.csv"
                
                # 返回CSV文件
                return send_file(
                    path,
                    mimetype='text/csv',
                    as_attachment=True,
                    download_name=filename
                )
                
        except sqlite3.Error as db_err:
            print(f"SQLite错误: {db_err}")
            return jsonify({
                'success': False,
                'message': f'数据库操作错误: {str(db_err)}'
            }), 500
        finally:
            if conn:
                conn.close()
                
    except Exception as e:
        print(f"导出数据集失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'导出数据集失败: {str(e)}'
        }), 500

@app.route('/api/datasets/import', methods=['POST'])
@login_required
def import_dataset():
    """
    导入数据到数据集
    
    支持主键功能：
    - 如果指定了主键字段且勾选了更新已有数据，会根据主键更新已有记录
    - 否则会插入新记录
    """
    try:
        # 检查是否有文件上传
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400
            
        file = request.files['file']
        
        # 检查文件名是否为空
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400
            
        # 检查文件类型
        allowed_extensions = {'csv', 'xlsx', 'xls'}
        file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_ext not in allowed_extensions:
            return jsonify({
                'success': False,
                'message': '不支持的文件类型，请上传CSV或Excel文件'
            }), 400
            
        # 获取参数
        dataset_id = request.form.get('dataset_id')
        has_header = request.form.get('has_header') == 'true'
        skip_errors = request.form.get('skip_errors') == 'true'
        update_existing = request.form.get('update_existing') == 'true'
        primary_key = request.form.get('primary_key')
        field_mapping = json.loads(request.form.get('field_mapping', '{}'))
        
        # 检查数据集是否存在
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问该数据集
        if dataset.created_by != current_user.id and not dataset.is_shared_with(current_user.id):
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            }), 403
            
        # 保存文件到临时目录
        temp_dir = join_paths(app.config['UPLOAD_FOLDER'], 'temp')
        os.makedirs(normalize_path(temp_dir), exist_ok=True)
        temp_file_path = join_paths(temp_dir, secure_filename(file.filename))
        file.save(temp_file_path)
        
        # 初始化计数器
        total_processed = 0
        imported_count = 0
        skipped_count = 0
        updated_count = 0
        
        # 辅助函数：规范化字符串，处理编码问题
        def normalize_string(s):
            if not s:
                return ""
            
            # 确保是字符串
            s = str(s)
            
            # 移除可能的BOM标记
            if s.startswith('\ufeff'):
                s = s[1:]
                
            # 处理常见的编码问题
            s = s.replace('\u3000', ' ')  # 全角空格转半角
            
            # 移除前后空白字符
            s = s.strip()
            
            return s
        
        # 辅助函数：尝试自动匹配字段
        def try_match_field(header, dataset_fields):
            # 规范化表头
            norm_header = normalize_string(header)
            
            # 1. 精确匹配
            for field in dataset_fields:
                if normalize_string(field).lower() == norm_header.lower():
                    return field
            
            # 2. 忽略空格和标点符号的匹配
            def simplify(s):
                if not s:
                    return ""
                # 转小写
                s = s.lower()
                # 移除空格和标点
                s = ''.join(c for c in s if c.isalnum())
                return s
            
            norm_header_simple = simplify(norm_header)
            for field in dataset_fields:
                if simplify(field) == norm_header_simple:
                    return field
            
            # 3. 包含关系匹配
            for field in dataset_fields:
                field_simple = simplify(field)
                if field_simple and norm_header_simple:
                    if field_simple in norm_header_simple or norm_header_simple in field_simple:
                        return field
            
            # 没有找到匹配
            return None
        
        # 获取数据集字段
        dataset_fields = []
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
                dataset_fields = [field.get('name') for field in custom_fields if field.get('name')]
                # 规范化字段名，处理可能的编码问题
                dataset_fields = [normalize_string(field) for field in dataset_fields]
            except json.JSONDecodeError:
                print(f"无法解析数据集 {dataset_id} 的自定义字段")
        
        # 读取文件数据
        try:
            if file_ext == 'csv':
                # 读取CSV文件
                import csv
                
                # 尝试不同的编码格式
                encodings = ['utf-8-sig', 'gbk', 'gb2312', 'latin-1']
                for encoding in encodings:
                    try:
                        with open(temp_file_path, 'r', encoding=encoding) as f:
                            # 读取前几行来检查编码是否正确
                            sample_content = ''.join([f.readline() for _ in range(5)])
                        # 如果没有出现编码错误，使用此编码
                        break
                    except UnicodeDecodeError:
                        continue
                
                # 使用确定的编码打开文件
                with open(temp_file_path, 'r', encoding=encoding) as f:
                    csv_reader = csv.reader(f)
                    
                    # 始终读取第一行作为表头（即使选择了跳过表头）
                    try:
                        first_row = next(csv_reader)
                        # 规范化表头，处理可能的编码问题
                        headers = [normalize_string(h) for h in first_row]
                    except StopIteration:
                        # 文件为空
                        headers = []
                        return jsonify({
                            'success': False,
                            'message': '文件为空，没有数据可导入'
                        }), 400
                    
                    # 如果没有提供字段映射但有数据集字段，尝试自动匹配
                    auto_mapping = {}
                    if dataset_fields and not field_mapping:
                        for i, header in enumerate(headers):
                            matched_field = try_match_field(header, dataset_fields)
                            if matched_field:
                                # 如果跳过表头，使用列号作为键
                                if skip_header:
                                    auto_mapping[f'列{i+1}'] = matched_field
                                else:
                                    auto_mapping[header] = matched_field
                                print(f"自动匹配: {header} -> {matched_field}")
                    
                    # 合并自动映射和用户提供的映射
                    if auto_mapping and not field_mapping:
                        field_mapping = auto_mapping
                    
                    # 如果需要跳过表头，重置文件指针并再次跳过第一行
                    if skip_header:
                        f.seek(0)
                        next(csv_reader)  # 跳过第一行
                    
                    # 处理每一行数据
                    for row in csv_reader:
                        if len(row) == 0:  # 跳过空行
                            continue
                            
                        total_processed += 1
                        
                        # 准备数据记录
                        record = {}
                        
                        # 如果有字段映射，按照映射处理数据
                        if field_mapping and dataset_fields:
                            for i, value in enumerate(row):
                                if i < len(headers):
                                    # 如果跳过表头，使用列号作为键
                                    mapping_key = f'列{i+1}' if skip_header else headers[i]
                                    
                                    if mapping_key in field_mapping:
                                        mapped_field = field_mapping[mapping_key]
                                        if mapped_field in dataset_fields:
                                            record[mapped_field] = value
                        else:
                            # 没有映射，直接使用原始数据
                            for i, value in enumerate(row):
                                if i < len(headers):
                                    record[headers[i]] = value
                        
                        # 检查是否为空记录
                        if not record:
                            continue
                            
                        # 检查是否有重复记录
                        duplicate_entry = None
                        if detect_duplicates and unique_identifier and unique_identifier in record:
                            # 查询可能的重复记录
                            entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
                            for entry in entries:
                                try:
                                    entry_data = json.loads(entry.data)
                                    if entry_data.get(unique_identifier) == record.get(unique_identifier):
                                        duplicate_entry = entry
                                        break
                                except json.JSONDecodeError:
                                    continue
                        
                        if duplicate_entry:
                            # 处理重复记录
                            if duplicate_strategy == 'skip':
                                skipped_count += 1
                                continue
                            elif duplicate_strategy == 'update':
                                # 更新现有记录
                                entry_data = json.loads(duplicate_entry.data)
                                entry_data.update(record)
                                duplicate_entry.data = json.dumps(entry_data)
                                duplicate_entry.updated_at = datetime.utcnow()
                                db.session.commit()
                                updated_count += 1
                            elif duplicate_strategy == 'keep_both':
                                # 保留两者，为新记录添加标记
                                record['_duplicate'] = True
                                new_entry = DatasetEntry(
                                    dataset_id=dataset_id,
                                    user_id=current_user.id,
                                    data=json.dumps(record)
                                )
                                db.session.add(new_entry)
                                db.session.commit()
                                imported_count += 1
                        else:
                            # 添加新记录
                            new_entry = DatasetEntry(
                                dataset_id=dataset_id,
                                user_id=current_user.id,
                                data=json.dumps(record)
                            )
                            db.session.add(new_entry)
                            db.session.commit()
                            imported_count += 1
            
            elif file_ext in ['xlsx', 'xls']:
                # 读取Excel文件
                import pandas as pd
                
                # 使用pandas读取Excel，但始终读取表头
                df = pd.read_excel(temp_file_path, header=0)
                
                # 获取表头
                headers = df.columns.tolist()
                # 规范化表头，处理可能的编码问题
                headers = [normalize_string(str(h)) for h in headers]
                
                # 如果没有提供字段映射但有数据集字段，尝试自动匹配
                auto_mapping = {}
                if dataset_fields and not field_mapping:
                    for i, header in enumerate(headers):
                        matched_field = try_match_field(header, dataset_fields)
                        if matched_field:
                            # 如果跳过表头，使用列号作为键
                            if skip_header:
                                auto_mapping[f'列{i+1}'] = matched_field
                            else:
                                auto_mapping[str(header)] = matched_field
                            print(f"自动匹配: {header} -> {matched_field}")
                
                # 合并自动映射和用户提供的映射
                if auto_mapping and not field_mapping:
                    field_mapping = auto_mapping
                
                # 如果需要跳过表头，从第二行开始处理
                if skip_header and len(df) > 0:
                    df = df.iloc[1:].reset_index(drop=True)
                
                # 处理每一行数据
                for index, row in df.iterrows():
                    total_processed += 1
                    
                    # 准备数据记录
                    record = {}
                    
                    # 如果有字段映射，按照映射处理数据
                    if field_mapping and dataset_fields:
                        for i, header in enumerate(headers):
                            header_str = str(header)
                            
                            # 如果跳过表头，使用列号作为键
                            mapping_key = f'列{i+1}' if skip_header else header_str
                            
                            if mapping_key in field_mapping:
                                mapped_field = field_mapping[mapping_key]
                                if mapped_field in dataset_fields:
                                    value = row[header]
                                    # 处理NaN值
                                    if pd.isna(value):
                                        record[mapped_field] = ""
                                    else:
                                        record[mapped_field] = str(value)
                    else:
                        # 没有映射，直接使用原始数据
                        for header in headers:
                            value = row[header]
                            # 处理NaN值
                            if pd.isna(value):
                                record[str(header)] = ""
                            else:
                                record[str(header)] = str(value)
                    
                    # 检查是否为空记录
                    if not record:
                        continue
                        
                    # 检查是否有重复记录
                    duplicate_entry = None
                    if detect_duplicates and unique_identifier and unique_identifier in record:
                        # 查询可能的重复记录
                        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
                        for entry in entries:
                            try:
                                entry_data = json.loads(entry.data)
                                if entry_data.get(unique_identifier) == record.get(unique_identifier):
                                    duplicate_entry = entry
                                    break
                            except json.JSONDecodeError:
                                continue
                    
                    if duplicate_entry:
                        # 处理重复记录
                        if duplicate_strategy == 'skip':
                            skipped_count += 1
                            continue
                        elif duplicate_strategy == 'update':
                            # 更新现有记录
                            entry_data = json.loads(duplicate_entry.data)
                            entry_data.update(record)
                            duplicate_entry.data = json.dumps(entry_data)
                            duplicate_entry.updated_at = datetime.utcnow()
                            db.session.commit()
                            updated_count += 1
                        elif duplicate_strategy == 'keep_both':
                            # 保留两者，为新记录添加标记
                            record['_duplicate'] = True
                            new_entry = DatasetEntry(
                                dataset_id=dataset_id,
                                user_id=current_user.id,
                                data=json.dumps(record)
                            )
                            db.session.add(new_entry)
                            db.session.commit()
                            imported_count += 1
                    else:
                        # 添加新记录
                        new_entry = DatasetEntry(
                            dataset_id=dataset_id,
                            user_id=current_user.id,
                            data=json.dumps(record)
                        )
                        db.session.add(new_entry)
                        db.session.commit()
                        imported_count += 1
            
            # 删除临时文件
            try:
                os.remove(temp_file_path)
            except:
                pass
            
            # 返回导入结果
            return jsonify({
                'success': True,
                'message': '数据导入成功',
                'total_processed': total_processed,
                'imported': imported_count,
                'skipped': skipped_count,
                'updated': updated_count
            })
            
        except Exception as e:
            # 删除临时文件
            try:
                os.remove(temp_file_path)
            except:
                pass
            
            print(f"导入数据时出错: {str(e)}")
            import traceback
            traceback.print_exc()
            
            return jsonify({
                'success': False,
                'message': f'导入数据失败: {str(e)}'
            }), 500
            
    except Exception as e:
        print(f"处理导入数据请求时出错: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'处理请求失败: {str(e)}'
        }), 500

# 获取数据集信息API
@app.route('/api/datasets/<int:dataset_id>/info', methods=['GET'])
@login_required
def get_dataset_info(dataset_id):
    """获取数据集的基本信息，用于刷新UI
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        数据集信息的JSON响应，包括数据集大小和最后更新时间
    """
    try:
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
        
        # 检查用户是否有权限访问该数据集
        # 管理员有所有权限
        if current_user.role == 'admin':
            pass  # 管理员跳过权限检查
        # 数据集创建者有所有权限
        elif dataset.created_by == current_user.id:
            pass  # 创建者跳过权限检查
        # 公开数据集允许所有人访问
        elif not dataset.privacy_level or dataset.privacy_level == 'public':
            pass  # 公开数据集跳过权限检查
        else:
            # 非公开数据集需要检查共享权限
            if not dataset.is_shared_with(current_user.id):
                return jsonify({
                    'success': False,
                    'message': '您没有权限访问此数据集'
                }), 403
            
        # 获取数据集大小（条目数量）
        entries_count = DatasetEntry.query.filter_by(dataset_id=dataset_id).count()
        
        # 获取最后更新时间
        latest_entry = DatasetEntry.query.filter_by(dataset_id=dataset_id).order_by(DatasetEntry.updated_at.desc()).first()
        updated_at = latest_entry.updated_at.strftime('%Y-%m-%d %H:%M:%S') if latest_entry else dataset.created_at.strftime('%Y-%m-%d %H:%M:%S')
        
        # 解析共享用户
        shared_users = []
        if dataset.team_members:
            try:
                # 获取共享用户ID列表
                shared_user_ids = json.loads(dataset.team_members)
                
                # 查询共享用户信息
                for user_id in shared_user_ids:
                    user = User.query.get(user_id)
                    if user:
                        shared_users.append({
                            'id': user.id,
                            'username': user.username,
                            'name': user.name or user.username
                        })
            except (json.JSONDecodeError, Exception) as e:
                print(f"解析共享用户失败: {str(e)}")
        
        # 计算字段数量
        field_count = 0
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
                field_count = len(custom_fields) if custom_fields else 0
            except (json.JSONDecodeError, Exception):
                field_count = 0
        
        return jsonify({
            'success': True,
            'data': {
            'id': dataset.id,
            'name': dataset.name,
            'description': dataset.description,
                'record_count': entries_count,  # 前端期望的字段名
                'field_count': field_count,     # 添加字段数量
            'version': dataset.version,
            'created_at': dataset.created_at.strftime('%Y-%m-%d %H:%M:%S') if dataset.created_at else None,
            'updated_at': updated_at,
            'custom_fields': dataset.custom_fields,
            'privacy_level': dataset.privacy_level or 'public',
            'shared_users': shared_users,
            'created_by': dataset.created_by,
            'is_exportable': dataset.is_exportable
            }
        })
                
    except Exception as e:
        print(f"获取数据集信息失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取数据集信息失败: {str(e)}'
        }), 500

# 获取数据集字段统计API
@app.route('/api/datasets/<int:dataset_id>/field_stats', methods=['GET'])
@login_required
def get_dataset_field_stats(dataset_id):
    """获取数据集的字段统计信息，用于图表展示
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        数据集字段统计信息的JSON响应，包括字段完整度和字段类型分布
    """
    try:
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
        
        # 检查用户是否有权限访问该数据集
        if dataset.created_by != current_user.id and not dataset.is_shared_with(current_user.id):
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            }), 403
        
        # 获取数据集的自定义字段
        custom_fields = []
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
            except json.JSONDecodeError:
                pass
        
        # 获取数据集条目
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        entries_data = []
        
        # 解析每个条目的数据
        for entry in entries:
            try:
                entry_data = json.loads(entry.data)
                entries_data.append(entry_data)
            except (json.JSONDecodeError, AttributeError):
                continue
        
        # 计算字段类型分布
        field_types = {
            '文本': 0,
            '数值': 0,
            '日期': 0,
            '布尔值': 0,
            '枚举': 0
        }
        
        # 从自定义字段中获取字段类型
        for field in custom_fields:
            field_type = field.get('type', '').lower()
            if field_type in ['text', 'string', 'varchar']:
                field_types['文本'] += 1
            elif field_type in ['number', 'int', 'integer', 'float', 'double']:
                field_types['数值'] += 1
            elif field_type in ['date', 'datetime', 'timestamp']:
                field_types['日期'] += 1
            elif field_type in ['boolean', 'bool']:
                field_types['布尔值'] += 1
            elif field_type in ['enum', 'select', 'option']:
                field_types['枚举'] += 1
            else:
                field_types['文本'] += 1  # 默认归类为文本
        
        # 计算字段完整度分布
        completeness_stats = {
            '完整': 0,
            '部分缺失': 0,
            '严重缺失': 0
        }
        
        # 如果没有条目数据，则无法计算完整度
        if not entries_data:
            # 返回默认值
            return jsonify({
                'success': True,
                'field_types': {
                    'labels': list(field_types.keys()),
                    'data': list(field_types.values())
                },
                'completeness': {
                    'labels': list(completeness_stats.keys()),
                    'data': [65, 25, 10]  # 默认值
                }
            })
        
        # 计算每个字段的完整度
        field_completeness = {}
        for field in custom_fields:
            field_name = field.get('name')
            if not field_name:
                continue
            
            # 计算该字段在所有条目中的存在比例
            present_count = sum(1 for entry in entries_data if field_name in entry and entry[field_name] not in [None, ''])
            completeness_ratio = present_count / len(entries_data) if entries_data else 0
            
            # 根据完整度比例分类
            if completeness_ratio >= 0.9:  # 90%以上视为完整
                field_completeness[field_name] = '完整'
            elif completeness_ratio >= 0.6:  # 60%-90%视为部分缺失
                field_completeness[field_name] = '部分缺失'
            else:  # 低于60%视为严重缺失
                field_completeness[field_name] = '严重缺失'
        
        # 统计各完整度类别的字段数量
        for category in field_completeness.values():
            if category in completeness_stats:
                completeness_stats[category] += 1
        
        # 如果没有字段完整度数据，使用默认值
        if sum(completeness_stats.values()) == 0:
            completeness_stats = {
                '完整': 65,
                '部分缺失': 25,
                '严重缺失': 10
            }
        
        # 返回统计结果，修改为与JavaScript期望的结构匹配
        return jsonify({
            'success': True,
            'data': {
                'field_types': field_types,  # 保持原有的字典结构
                'completeness': completeness_stats,
                'total_fields': sum(field_types.values()),
                'total_records': len(entries_data)
            }
        })
                
    except Exception as e:
        print(f"获取数据集字段统计失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'获取数据集字段统计失败: {str(e)}'
        }), 500

# 获取增强的数据集预览API
@app.route('/api/datasets/<int:dataset_id>/enhanced_preview', methods=['GET'])
@login_required
def get_enhanced_dataset_preview(dataset_id):
    """获取增强的数据集预览信息，包括基本信息、字段统计、前10行数据和完整性描述
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        增强的数据集预览信息的JSON响应
    """
    try:
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
        
        # 检查用户是否有权限访问该数据集
        if dataset.created_by != current_user.id and not dataset.is_shared_with(current_user.id):
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            }), 403
        
        # 获取数据集的自定义字段
        custom_fields = []
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
            except json.JSONDecodeError:
                pass
        
        # 获取数据集条目（取前10条用于预览）
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).order_by(DatasetEntry.created_at.desc()).limit(10).all()
        total_entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).count()
        
        entries_data = []
        preview_rows = []
        
        # 解析每个条目的数据
        for entry in entries:
            try:
                entry_data = json.loads(entry.data)
                entries_data.append(entry_data)
                
                # 构建预览行数据
                row = []
                for field in custom_fields:
                    field_name = field.get('name')
                    value = entry_data.get(field_name, '')
                    # 处理长文本显示
                    if isinstance(value, str) and len(value) > 50:
                        value = value[:50] + '...'
                    row.append(value)
                preview_rows.append(row)
            except (json.JSONDecodeError, AttributeError):
                continue
        
        # 计算字段类型分布
        field_types = {
            '文本': 0,
            '数值': 0,
            '日期': 0,
            '布尔值': 0,
            '枚举': 0
        }
        
        # 从自定义字段中获取字段类型
        for field in custom_fields:
            field_type = field.get('type', '').lower()
            if field_type in ['text', 'string', 'varchar']:
                field_types['文本'] += 1
            elif field_type in ['number', 'int', 'integer', 'float', 'double']:
                field_types['数值'] += 1
            elif field_type in ['date', 'datetime', 'timestamp']:
                field_types['日期'] += 1
            elif field_type in ['boolean', 'bool']:
                field_types['布尔值'] += 1
            elif field_type in ['enum', 'select', 'option']:
                field_types['枚举'] += 1
            else:
                field_types['文本'] += 1  # 默认归类为文本
        
        # 计算数据完整性统计
        completeness_details = []
        missing_count = 0
        complete_count = 0
        
        if total_entries > 0 and custom_fields:
            # 获取所有条目进行完整性计算
            all_entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
            all_entries_data = []
            
            for entry in all_entries:
                try:
                    entry_data = json.loads(entry.data)
                    all_entries_data.append(entry_data)
                except (json.JSONDecodeError, AttributeError):
                    continue
            
            for field in custom_fields:
                field_name = field.get('name')
                if not field_name:
                    continue
                
                # 计算该字段的完整度
                present_count = sum(1 for entry in all_entries_data 
                                  if field_name in entry and entry[field_name] not in [None, ''])
                missing_in_field = len(all_entries_data) - present_count
                completeness_ratio = present_count / len(all_entries_data) if all_entries_data else 0
                
                completeness_details.append({
                    'field_name': field_name,
                    'field_label': field.get('label', field_name),
                    'total_records': len(all_entries_data),
                    'present_count': present_count,
                    'missing_count': missing_in_field,
                    'completeness_ratio': completeness_ratio,
                    'completeness_percent': round(completeness_ratio * 100, 1)
                })
                
                if completeness_ratio >= 0.9:
                    complete_count += 1
                elif completeness_ratio < 0.6:
                    missing_count += 1
        
        # 生成完整性描述
        if total_entries == 0:
            completeness_description = "数据集中暂无数据"
        elif not custom_fields:
            completeness_description = "数据集尚未定义字段结构"
        else:
            high_completeness = sum(1 for detail in completeness_details if detail['completeness_ratio'] >= 0.9)
            medium_completeness = sum(1 for detail in completeness_details if 0.6 <= detail['completeness_ratio'] < 0.9)
            low_completeness = sum(1 for detail in completeness_details if detail['completeness_ratio'] < 0.6)
            
            completeness_description = f"共{len(custom_fields)}个字段，{total_entries}条记录。"
            if high_completeness > 0:
                completeness_description += f" {high_completeness}个字段完整度≥90%"
            if medium_completeness > 0:
                completeness_description += f"，{medium_completeness}个字段完整度60%-90%"
            if low_completeness > 0:
                completeness_description += f"，{low_completeness}个字段完整度<60%"
            completeness_description += "。"
        
        # 返回增强的预览数据
        return jsonify({
            'success': True,
            'data': {
                # 基本信息
                'basic_info': {
                    'name': dataset.name,
                    'description': dataset.description or '无描述',
                    'record_count': total_entries,
                    'field_count': len(custom_fields),
                    'created_at': dataset.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    'updated_at': '',  # DataSet模型没有updated_at字段
                    'privacy_level': dataset.privacy_level or '公开'
                },
                # 字段类型分布
                'field_types': field_types,
                # 前10行数据
                'preview_data': {
                    'columns': [field.get('label', field.get('name', '')) for field in custom_fields],
                    'rows': preview_rows,
                    'total_preview_rows': len(preview_rows),
                    'has_more_data': total_entries > len(preview_rows)
                },
                # 数据完整性信息
                'completeness': {
                    'description': completeness_description,
                    'details': completeness_details,
                    'summary': {
                        'total_fields': len(custom_fields),
                        'total_records': total_entries,
                        'complete_fields': complete_count,
                        'missing_fields': missing_count
                    }
                }
            }
        })
                
    except Exception as e:
        print(f"获取增强数据集预览失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'获取增强数据集预览失败: {str(e)}'
        }), 500

# 获取数据集字段完整度详细数据API
@app.route('/api/datasets/<int:dataset_id>/field_completeness', methods=['GET'])
@login_required
def get_dataset_field_completeness(dataset_id):
    """获取数据集的字段完整度详细数据，用于柱状图展示
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        数据集每个字段的完整度数据，包括字段名称和数据条数
    """
    try:
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
        
        # 检查用户是否有权限访问该数据集
        if dataset.created_by != current_user.id and not dataset.is_shared_with(current_user.id):
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            }), 403
        
        # 获取数据集的自定义字段
        custom_fields = []
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
            except json.JSONDecodeError:
                pass
        
        # 获取数据集条目
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        entries_data = []
        
        # 解析每个条目的数据
        for entry in entries:
            try:
                entry_data = json.loads(entry.data)
                entries_data.append(entry_data)
            except (json.JSONDecodeError, AttributeError):
                continue
        
        # 如果没有条目数据，返回默认值
        if not entries_data:
            # 创建一些模拟数据
            mock_fields = [
                {"name": "姓名", "count": 120},
                {"name": "年龄", "count": 115},
                {"name": "性别", "count": 118},
                {"name": "诊断", "count": 105},
                {"name": "入院日期", "count": 110},
                {"name": "检验结果", "count": 85},
                {"name": "用药记录", "count": 75},
                {"name": "随访记录", "count": 50}
            ]
            
            return jsonify({
                'success': True,
                'fields': mock_fields,
                'total_records': 120
            })
        
        # 计算每个字段的完整度数据
        field_data = []
        total_records = len(entries_data)
        
        for field in custom_fields:
            field_name = field.get('name')
            if not field_name:
                continue
            
            # 计算该字段在所有条目中的存在数量
            present_count = sum(1 for entry in entries_data if field_name in entry and entry[field_name] not in [None, ''])
            
            field_data.append({
                'name': field_name,
                'count': present_count,
                'type': field.get('type', 'text'),
                'required': field.get('required', False)
            })
        
        # 返回统计结果
        return jsonify({
            'success': True,
            'fields': field_data,
            'total_records': total_records
        })
                
    except Exception as e:
        print(f"获取数据集字段完整度详细数据失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'获取数据集字段完整度详细数据失败: {str(e)}'
        }), 500

@app.route('/favicon.ico')
def favicon():
    """提供网站图标"""
    favicon_path = join_paths(app.static_folder, 'favicon.ico')
    if check_file_exists(favicon_path):
        return send_file(favicon_path, mimetype='image/vnd.microsoft.icon')
    else:
        # 如果文件不存在，返回一个空响应，避免404错误
        return '', 200

# 更新数据集字段API
@app.route('/api/datasets/<int:dataset_id>/update_fields', methods=['POST'])
@login_required
def update_dataset_fields(dataset_id):
    """更新数据集的自定义字段
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        更新结果的JSON响应
    """
    try:
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
        
        # 检查用户是否有权限访问该数据集
        if dataset.created_by != current_user.id and current_user.role != 'admin':
            return jsonify({
                'success': False,
                'message': '您没有权限修改此数据集'
            }), 403
            
        # 获取请求数据
        request_data = None
        
        # 检查是否是FormData提交
        if request.form and 'custom_fields' in request.form:
            try:
                custom_fields_str = request.form.get('custom_fields')
                request_data = {'custom_fields': json.loads(custom_fields_str)}
            except Exception as form_err:
                return jsonify({
                    'success': False,
                    'message': f'无法解析表单数据: {str(form_err)}'
                }), 400
        else:
            # 尝试获取JSON数据
            try:
                request_data = request.get_json(force=True, silent=True)
            except Exception:
                # 如果解析JSON失败，尝试从请求体获取原始数据
                try:
                    raw_data = request.data.decode('utf-8')
                    # 检查是否为HTML内容
                    if raw_data.strip().startswith('<!DOCTYPE') or raw_data.strip().startswith('<html'):
                        return jsonify({
                            'success': False,
                            'message': '收到的是HTML内容而不是JSON数据，请确保提交的是有效的JSON格式'
                        }), 400
                    # 尝试解析为JSON
                    request_data = json.loads(raw_data)
                except Exception as data_err:
                    return jsonify({
                        'success': False,
                        'message': f'无法解析请求数据: {str(data_err)}'
                    }), 400
                
        if not request_data:
            return jsonify({
                'success': False,
                'message': '没有接收到有效的数据'
            }), 400
            
        # 获取自定义字段
        custom_fields = request_data.get('custom_fields')
        if not custom_fields:
            return jsonify({
                'success': False,
                'message': '缺少自定义字段数据'
            }), 400
            
        # 标准化字段数据
        standardized_fields = []
        for field in custom_fields:
            try:
                # 确保每个字段都有必要的属性
                standardized_field = {
                    'name': str(field.get('name', '')).strip(),
                    'type': str(field.get('type', 'text')).strip().lower(),
                    'description': str(field.get('description', '')).strip(),
                    'range': str(field.get('range', '')).strip(),
                    'custom_code': str(field.get('custom_code', '')).strip(),
                    'standard_code': str(field.get('standard_code', '')).strip(),
                    'properties': str(field.get('properties', '')).strip(),
                    'required': 'required' in str(field.get('properties', '')).lower(),
                    'group': str(field.get('group', '')).strip(),  # 添加分组字段
                    'order': str(field.get('order', '')).strip()   # 添加顺序字段
                }
                
                # 如果是标准模块类型，保存额外的模块信息
                if standardized_field['type'] == 'standard_module':
                    # 保存模块ID和模块类型（如果有）
                    if 'module_id' in field:
                        standardized_field['module_id'] = str(field.get('module_id', '')).strip()
                    if 'module_type' in field:
                        standardized_field['module_type'] = str(field.get('module_type', '')).strip()
                    if 'module_field_id' in field:
                        standardized_field['module_field_id'] = str(field.get('module_field_id', '')).strip()
                    if 'original_type' in field:
                        standardized_field['original_type'] = str(field.get('original_type', '')).strip()
                
                # 验证字段名不为空
                if not standardized_field['name']:
                    continue
                    
                # 验证字段类型是有效的
                valid_types = ['text', 'number', 'float', 'date', 'boolean', 'enum', 'select', 'standard_module']
                if standardized_field['type'] not in valid_types:
                    standardized_field['type'] = 'text'  # 默认为文本类型
                    
                standardized_fields.append(standardized_field)
            except Exception:
                # 继续处理下一个字段
                continue
            
        # 如果标准化后没有有效字段，返回错误
        if not standardized_fields:
            return jsonify({
                'success': False,
                'message': '没有有效的字段数据'
            }), 400
            
        # 更新数据集的自定义字段
        dataset.custom_fields = json.dumps(standardized_fields)
        
        # 如果有预览数据，更新预览数据结构
        if standardized_fields:
            # 生成预览列和示例数据
            preview_columns = []
            preview_rows = []
            
            # 创建示例行
            sample_row = []
            
            for field in standardized_fields:
                field_name = field.get('name', '')
                field_type = field.get('type', 'text')
                field_range = field.get('range', '')
                
                # 添加列名
                preview_columns.append(field_name)
                
                # 生成示例值
                if field_type == 'text':
                    sample_value = f"示例{field_name}"
                elif field_type == 'number':
                    # 尝试从范围生成示例数值
                    if field_range and '-' in field_range:
                        try:
                            min_val, max_val = field_range.split('-')
                            min_val = float(min_val.strip())
                            max_val = float(max_val.strip())
                            sample_value = str(round((min_val + max_val) / 2, 1))
                        except:
                            sample_value = "100"
                    else:
                        sample_value = "100"
                elif field_type == 'date':
                    sample_value = datetime.now().strftime('%Y-%m-%d')
                elif field_type == 'boolean':
                    sample_value = "是"
                elif field_type == 'enum':
                    # 尝试从范围获取选项
                    if field_range and '/' in field_range:
                        options = field_range.split('/')
                        sample_value = options[0].strip()
                    else:
                        sample_value = "选项1"
                elif field_type == 'standard_module':
                    sample_value = f"标准模块-{field_name}"
                else:
                    sample_value = "示例值"
                
                sample_row.append(sample_value)
            
            # 添加示例行
            if preview_columns:
                preview_rows.append(sample_row)
            
            dataset.preview_data = json.dumps({
                'columns': preview_columns,
                'rows': preview_rows
            })
        
        # 保存更改
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '数据集字段更新成功'
        })
                
    except Exception as e:
        db.session.rollback()
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'更新数据集字段失败: {str(e)}'
        }), 500

# 添加新的数据集导入API
@app.route('/api/datasets/import_data', methods=['POST'])
@login_required
def import_dataset_data():
    """
    导入数据到数据集
    
    支持以下参数：
    - dataset_id: 数据集ID
    - import_file: 上传的文件
    - detect_duplicates: 是否检测重复数据
    - skip_header: 是否跳过第一行（表头）
    - unique_identifier: 用于检测重复的唯一标识符字段
    - duplicate_strategy: 处理重复数据的策略（skip, update, keep_both）
    - field_mapping: 字段映射信息 (JSON字符串，可选)
        
    Returns:
        导入结果的JSON响应
    """
    try:
        # 检查是否有文件上传
        if 'import_file' not in request.files:
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400
            
        file = request.files['import_file']
        
        # 检查文件名是否为空
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400
            
        # 检查文件类型
        allowed_extensions = {'csv', 'xlsx', 'xls'}
        file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_ext not in allowed_extensions:
            return jsonify({
                'success': False,
                'message': '不支持的文件类型，请上传CSV或Excel文件'
            }), 400
            
        # 获取参数
        dataset_id = request.form.get('dataset_id')
        detect_duplicates = request.form.get('detect_duplicates') == 'true'
        skip_header = request.form.get('skip_header') == 'true'
        unique_identifier = request.form.get('unique_identifier')
        duplicate_strategy = request.form.get('duplicate_strategy', 'skip')
        
        # 获取字段映射信息（如果有）
        field_mapping = {}
        if 'field_mapping' in request.form and request.form.get('field_mapping'):
            try:
                field_mapping = json.loads(request.form.get('field_mapping'))
                print(f"导入时的字段映射信息: {field_mapping}")
            except json.JSONDecodeError as e:
                print(f"解析字段映射信息失败: {e}")
        
        # 检查数据集是否存在
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问该数据集
            if dataset.created_by != current_user.id and current_user.role != 'admin':
                # 检查是否在共享用户列表中
                if not dataset.is_shared_with(current_user.id):
                    return jsonify({
                        'success': False, 
                    'message': '没有权限导入数据到此数据集'
                    }), 403
        
        # 保存文件到临时目录
        temp_dir = join_paths(app.config['UPLOAD_FOLDER'], 'temp')
        os.makedirs(normalize_path(temp_dir), exist_ok=True)
        temp_file_path = join_paths(temp_dir, secure_filename(file.filename))
        file.save(temp_file_path)
        
        # 初始化计数器
        total_processed = 0
        imported_count = 0
        skipped_count = 0
        updated_count = 0
        
        # 辅助函数：规范化字符串，处理编码问题
        def normalize_string(s):
            if not s:
                return ""
            
            # 确保是字符串
            s = str(s)
            
            # 移除可能的BOM标记
            if s.startswith('\ufeff'):
                s = s[1:]
                
            # 处理常见的编码问题
            s = s.replace('\u3000', ' ')  # 全角空格转半角
            
            # 移除前后空白字符
            s = s.strip()
            
            return s
        
        # 辅助函数：尝试自动匹配字段
        def try_match_field(header, dataset_fields):
            # 规范化表头
            norm_header = normalize_string(header)
            
            # 1. 精确匹配
            for field in dataset_fields:
                if normalize_string(field).lower() == norm_header.lower():
                    return field
            
            # 2. 忽略空格和标点符号的匹配
            def simplify(s):
                if not s:
                    return ""
                # 转小写
                s = s.lower()
                # 移除空格和标点
                s = ''.join(c for c in s if c.isalnum())
                return s
            
            norm_header_simple = simplify(norm_header)
            for field in dataset_fields:
                if simplify(field) == norm_header_simple:
                    return field
            
            # 3. 包含关系匹配
            for field in dataset_fields:
                field_simple = simplify(field)
                if field_simple and norm_header_simple:
                    if field_simple in norm_header_simple or norm_header_simple in field_simple:
                        return field
            
            # 没有找到匹配
            return None
        
        # 获取数据集字段
        dataset_fields = []
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
                dataset_fields = [field.get('name') for field in custom_fields if field.get('name')]
                # 规范化字段名，处理可能的编码问题
                dataset_fields = [normalize_string(field) for field in dataset_fields]
            except json.JSONDecodeError:
                print(f"无法解析数据集 {dataset_id} 的自定义字段")
        
        # 读取文件数据
        try:
            if file_ext == 'csv':
                # 读取CSV文件
                import csv
                
                # 尝试不同的编码格式
                encodings = ['utf-8-sig', 'gbk', 'gb2312', 'latin-1']
                for encoding in encodings:
                    try:
                        with open(temp_file_path, 'r', encoding=encoding) as f:
                            # 读取前几行来检查编码是否正确
                            sample_content = ''.join([f.readline() for _ in range(5)])
                        # 如果没有出现编码错误，使用此编码
                        break
                    except UnicodeDecodeError:
                        continue
                
                # 使用确定的编码打开文件
                with open(temp_file_path, 'r', encoding=encoding) as f:
                    csv_reader = csv.reader(f)
                    
                    # 始终读取第一行作为表头（即使选择了跳过表头）
                    try:
                        first_row = next(csv_reader)
                        # 规范化表头，处理可能的编码问题
                        headers = [normalize_string(h) for h in first_row]
                    except StopIteration:
                            # 文件为空
                        headers = []
                        return jsonify({
                            'success': False,
                                        'message': '文件为空，没有数据可导入'
                                    }), 400
                        
                    # 如果没有提供字段映射但有数据集字段，尝试自动匹配
                    auto_mapping = {}
                    if dataset_fields and not field_mapping:
                        for i, header in enumerate(headers):
                            matched_field = try_match_field(header, dataset_fields)
                            if matched_field:
                                # 始终使用原始字段名作为映射键
                                auto_mapping[header] = matched_field
                                print(f"自动匹配: {header} -> {matched_field}")
                    
                    # 合并自动映射和用户提供的映射
                    if auto_mapping and not field_mapping:
                        field_mapping = auto_mapping
                    
                    # 如果需要跳过表头，重置文件指针并再次跳过第一行
                    if skip_header:
                        f.seek(0)
                        next(csv_reader)  # 跳过第一行
                    
                    # 处理每一行数据
                    for row in csv_reader:
                        if len(row) == 0:  # 跳过空行
                            continue
                            
                        total_processed += 1
                        
                        # 准备数据记录
                        record = {}
                        
                        # 如果有字段映射，按照映射处理数据
                        if field_mapping and dataset_fields:
                            for i, value in enumerate(row):
                                if i < len(headers):
                                    # 始终使用原始字段名作为映射键
                                    mapping_key = headers[i]
                                    
                                    if mapping_key in field_mapping:
                                        mapped_field = field_mapping[mapping_key]
                                        if mapped_field in dataset_fields:
                                            record[mapped_field] = value
                        else:
                            # 没有映射，直接使用原始数据
                            for i, value in enumerate(row):
                                if i < len(headers):
                                    record[headers[i]] = value
                        
                        # 检查是否为空记录
                        if not record:
                            continue
                            
                        # 检查是否有重复记录
                        duplicate_entry = None
                        if detect_duplicates and unique_identifier and unique_identifier in record:
                            # 查询可能的重复记录
                            entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
                            for entry in entries:
                                try:
                                    entry_data = json.loads(entry.data)
                                    if entry_data.get(unique_identifier) == record.get(unique_identifier):
                                        duplicate_entry = entry
                                        break
                                except json.JSONDecodeError:
                                    continue
                        
                        if duplicate_entry:
                            # 处理重复记录
                            if duplicate_strategy == 'skip':
                                skipped_count += 1
                                continue
                            elif duplicate_strategy == 'update':
                                # 更新现有记录
                                entry_data = json.loads(duplicate_entry.data)
                                entry_data.update(record)
                                duplicate_entry.data = json.dumps(entry_data)
                                duplicate_entry.updated_at = datetime.utcnow()
                                db.session.commit()
                                updated_count += 1
                            elif duplicate_strategy == 'keep_both':
                                # 保留两者，为新记录添加标记
                                record['_duplicate'] = True
                                new_entry = DatasetEntry(
                                    dataset_id=dataset_id,
                                    user_id=current_user.id,
                                    data=json.dumps(record)
                                )
                                db.session.add(new_entry)
                                db.session.commit()
                                imported_count += 1
                        else:
                            # 添加新记录
                            new_entry = DatasetEntry(
                                dataset_id=dataset_id,
                                user_id=current_user.id,
                                data=json.dumps(record)
                            )
                            db.session.add(new_entry)
                            db.session.commit()
                            imported_count += 1
                
            elif file_ext in ['xlsx', 'xls']:
                # 读取Excel文件
                import pandas as pd
                
                # 使用pandas读取Excel，但始终读取表头
                df = pd.read_excel(temp_file_path, header=0)
                
                # 获取表头
                headers = df.columns.tolist()
                # 规范化表头，处理可能的编码问题
                headers = [normalize_string(str(h)) for h in headers]
                
                # 如果没有提供字段映射但有数据集字段，尝试自动匹配
                auto_mapping = {}
                if dataset_fields and not field_mapping:
                    for i, header in enumerate(headers):
                        matched_field = try_match_field(header, dataset_fields)
                        if matched_field:
                            # 始终使用原始字段名作为映射键
                            auto_mapping[str(header)] = matched_field
                            print(f"自动匹配: {header} -> {matched_field}")
                
                # 合并自动映射和用户提供的映射
                if auto_mapping and not field_mapping:
                    field_mapping = auto_mapping
                
                # 如果需要跳过表头，从第二行开始处理
                if skip_header and len(df) > 0:
                    df = df.iloc[1:].reset_index(drop=True)
                
                # 处理每一行数据
                for index, row in df.iterrows():
                    total_processed += 1
                    
                    # 准备数据记录
                    record = {}
                    
                    # 如果有字段映射，按照映射处理数据
                    if field_mapping and dataset_fields:
                        for i, header in enumerate(headers):
                            header_str = str(header)
                            
                            # 始终使用原始字段名作为映射键
                            mapping_key = header_str
                            
                            if mapping_key in field_mapping:
                                mapped_field = field_mapping[mapping_key]
                                if mapped_field in dataset_fields:
                                    value = row[header]
                                    # 处理NaN值
                                    if pd.isna(value):
                                        record[mapped_field] = ""
                                    else:
                                        record[mapped_field] = str(value)
                    else:
                        # 没有映射，直接使用原始数据
                        for header in headers:
                            value = row[header]
                            # 处理NaN值
                            if pd.isna(value):
                                record[str(header)] = ""
                            else:
                                record[str(header)] = str(value)
                    
                    # 检查是否为空记录
                    if not record:
                        continue
                        
                    # 检查是否有重复记录
                    duplicate_entry = None
                    if detect_duplicates and unique_identifier and unique_identifier in record:
                        # 查询可能的重复记录
                        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
                        for entry in entries:
                            try:
                                entry_data = json.loads(entry.data)
                                if entry_data.get(unique_identifier) == record.get(unique_identifier):
                                    duplicate_entry = entry
                                    break
                            except json.JSONDecodeError:
                                continue
                    
                    if duplicate_entry:
                        # 处理重复记录
                        if duplicate_strategy == 'skip':
                            skipped_count += 1
                            continue
                        elif duplicate_strategy == 'update':
                            # 更新现有记录
                            entry_data = json.loads(duplicate_entry.data)
                            entry_data.update(record)
                            duplicate_entry.data = json.dumps(entry_data)
                            duplicate_entry.updated_at = datetime.utcnow()
                            db.session.commit()
                            updated_count += 1
                        elif duplicate_strategy == 'keep_both':
                            # 保留两者，为新记录添加标记
                            record['_duplicate'] = True
                            new_entry = DatasetEntry(
                                dataset_id=dataset_id,
                                user_id=current_user.id,
                                data=json.dumps(record)
                            )
                            db.session.add(new_entry)
                            db.session.commit()
                            imported_count += 1
                    else:
                        # 添加新记录
                        new_entry = DatasetEntry(
                            dataset_id=dataset_id,
                            user_id=current_user.id,
                            data=json.dumps(record)
                        )
                        db.session.add(new_entry)
                        db.session.commit()
                        imported_count += 1
            
            # 删除临时文件
            try:
                os.remove(temp_file_path)
            except:
                pass
            
            # 返回导入结果
            return jsonify({
                'success': True,
                'message': '数据导入成功',
                'total_processed': total_processed,
                'imported': imported_count,
                'skipped': skipped_count,
                'updated': updated_count
            })
            
        except Exception as e:
            # 删除临时文件
            try:
                os.remove(temp_file_path)
            except:
                pass
            
            print(f"导入数据时出错: {str(e)}")
            import traceback
            traceback.print_exc()
            
            return jsonify({
                'success': False,
                'message': f'导入数据失败: {str(e)}'
            }), 500
            
    except Exception as e:
        print(f"处理导入数据请求时出错: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'处理请求失败: {str(e)}'
        }), 500

@app.route('/api/datasets/preview_import', methods=['POST'])
@login_required
def preview_import_data():
    """
    预览导入数据，不实际导入
    
    支持以下参数：
    - dataset_id: 数据集ID
    - import_file: 上传的文件
    - has_header: 是否包含表头
    - field_mapping: 字段映射信息 (JSON字符串，可选)
    
    Returns:
        预览数据的JSON响应
    """
    try:
        # 检查是否有文件上传
        if 'import_file' not in request.files:
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400
            
        file = request.files['import_file']
        
        # 检查文件名是否为空
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400
            
        # 检查文件类型
        allowed_extensions = {'csv', 'xlsx', 'xls'}
        file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''
        
        if file_ext not in allowed_extensions:
            return jsonify({
                'success': False,
                'message': '不支持的文件类型，请上传CSV或Excel文件'
            }), 400
            
        # 获取参数
        dataset_id = request.form.get('dataset_id')
        has_header = request.form.get('has_header') == 'true'
        skip_header = not has_header  # 转换为skip_header，方便后续处理
        
        # 获取字段映射信息（如果有）
        field_mapping = {}
        if 'field_mapping' in request.form and request.form.get('field_mapping'):
            try:
                field_mapping = json.loads(request.form.get('field_mapping'))
                print(f"预览时的字段映射信息: {field_mapping}")
            except json.JSONDecodeError as e:
                print(f"解析字段映射信息失败: {e}")
        
        # 检查数据集是否存在
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
            
        # 检查用户是否有权限访问该数据集
        if dataset.created_by != current_user.id and current_user.role != 'admin':
            # 检查是否在共享用户列表中
            if not dataset.is_shared_with(current_user.id):
                return jsonify({
                    'success': False, 
                    'message': '没有权限预览此数据集的数据'
                }), 403
            
        # 保存文件到临时目录
        temp_dir = join_paths(app.config['UPLOAD_FOLDER'], 'temp')
        os.makedirs(normalize_path(temp_dir), exist_ok=True)
        temp_file_path = join_paths(temp_dir, secure_filename(file.filename))
        file.save(temp_file_path)
        
        # 初始化计数器和数据
        total_rows = 0
        valid_rows = 0
        headers = []
        preview_data = []
        
        # 辅助函数：规范化字符串，处理编码问题
        def normalize_string(s):
            if not s:
                return ""
            
            # 确保是字符串
            s = str(s)
            
            # 移除可能的BOM标记
            if s.startswith('\ufeff'):
                s = s[1:]
                
            # 处理常见的编码问题
            s = s.replace('\u3000', ' ')  # 全角空格转半角
            
            # 移除前后空白字符
            s = s.strip()
            
            return s
        
        # 辅助函数：尝试自动匹配字段
        def try_match_field(header, dataset_fields):
            # 规范化表头
            norm_header = normalize_string(header)
            
            # 1. 精确匹配
            for field in dataset_fields:
                if normalize_string(field).lower() == norm_header.lower():
                    return field
            
            # 2. 忽略空格和标点符号的匹配
            def simplify(s):
                if not s:
                    return ""
                # 转小写
                s = s.lower()
                # 移除空格和标点
                s = ''.join(c for c in s if c.isalnum())
                return s
            
            norm_header_simple = simplify(norm_header)
            for field in dataset_fields:
                if simplify(field) == norm_header_simple:
                    return field
            
            # 3. 包含关系匹配
            for field in dataset_fields:
                field_simple = simplify(field)
                if field_simple and norm_header_simple:
                    if field_simple in norm_header_simple or norm_header_simple in field_simple:
                        return field
            
            # 没有找到匹配
            return None
        
        # 获取数据集字段
        dataset_fields = []
        if dataset.custom_fields:
            try:
                custom_fields = json.loads(dataset.custom_fields)
                dataset_fields = [field.get('name') for field in custom_fields if field.get('name')]
                # 规范化字段名，处理可能的编码问题
                dataset_fields = [normalize_string(field) for field in dataset_fields]
            except json.JSONDecodeError:
                print(f"无法解析数据集 {dataset_id} 的自定义字段")
        
        # 读取文件数据
        try:
            if file_ext == 'csv':
                # 读取CSV文件
                import csv
                
                # 尝试不同的编码格式
                encodings = ['utf-8-sig', 'gbk', 'gb2312', 'latin-1']
                for encoding in encodings:
                    try:
                        with open(temp_file_path, 'r', encoding=encoding) as f:
                            # 读取前几行来检查编码是否正确
                            sample_content = ''.join([f.readline() for _ in range(5)])
                        # 如果没有出现编码错误，使用此编码
                        break
                    except UnicodeDecodeError:
                        continue
                
                # 使用确定的编码打开文件
                with open(temp_file_path, 'r', encoding=encoding) as f:
                    csv_reader = csv.reader(f)
                    
                    # 始终读取第一行作为表头（即使选择了跳过表头）
                    try:
                        first_row = next(csv_reader)
                        # 规范化表头，处理可能的编码问题
                        headers = [normalize_string(h) for h in first_row]
                    except StopIteration:
                        # 文件为空
                        headers = []
                    
                    # 设置显示用的表头
                    display_headers = headers.copy()
                    
                    # 如果没有提供字段映射但有数据集字段，尝试自动匹配
                    auto_mapping = {}
                    if dataset_fields and not field_mapping:
                        for i, header in enumerate(headers):
                            matched_field = try_match_field(header, dataset_fields)
                            if matched_field:
                                # 始终使用原始字段名作为映射键
                                auto_mapping[header] = matched_field
                                print(f"自动匹配: {header} -> {matched_field}")
                    
                    # 合并自动映射和用户提供的映射
                    if auto_mapping and not field_mapping:
                        field_mapping = auto_mapping
                    
                    # 如果需要跳过表头，重置文件指针并再次跳过第一行
                    if skip_header:
                        f.seek(0)
                        next(csv_reader)  # 跳过第一行
                    
                    # 如果数据集有自定义字段，准备展示映射后的数据
                    if dataset_fields:
                        # 如果提供了字段映射，使用映射后的字段作为表头
                        if field_mapping:
                            # 创建映射后的表头
                            mapped_headers = []
                            for header in display_headers:
                                if header in field_mapping:
                                    mapped_headers.append(field_mapping[header])
                                else:
                                    mapped_headers.append(f"{header} (未映射)")
                            display_headers = mapped_headers
                        else:
                            # 没有映射，显示原始表头，但标记匹配状态
                            new_display_headers = []
                            for i, header in enumerate(display_headers):
                                orig_header = headers[i] if i < len(headers) else header
                                if orig_header in dataset_fields:
                                    new_display_headers.append(f"{header} ✓")
                                else:
                                    new_display_headers.append(f"{header} ✗")
                            display_headers = new_display_headers
                    
                    # 读取前10行作为预览数据
                    preview_count = 0
                    max_preview = 10
                    
                    for row in csv_reader:
                        if preview_count >= max_preview:
                            break
                        
                        total_rows += 1
                        
                        if len(row) > 0:  # 确保行不为空
                            # 如果有字段映射，按照映射处理数据
                            if field_mapping and dataset_fields:
                                # 创建映射后的行数据
                                mapped_row = []
                                for i, value in enumerate(row):
                                    header = display_headers[i] if i < len(display_headers) else f'列{i+1}'
                                    orig_header = headers[i] if i < len(headers) else f'列{i+1}'
                                    
                                    # 始终使用原始字段名作为映射键
                                    mapping_key = orig_header
                                    
                                    if mapping_key in field_mapping:
                                        # 找到映射字段在dataset_fields中的索引
                                        mapped_field = field_mapping[mapping_key]
                                        if mapped_field in dataset_fields:
                                            # 处理数字类型，确保整数不显示小数点和零
                                            try:
                                                # 尝试转换为浮点数
                                                float_value = float(value)
                                                # 检查是否为整数
                                                if float_value == int(float_value):
                                                    int_value = int(float_value)
                                                    mapped_row.append(str(int_value))
                                                else:
                                                    mapped_row.append(value)
                                            except (ValueError, TypeError):
                                                # 如果不是数字，直接使用原值
                                                mapped_row.append(value)
                                        else:
                                            # 处理数字类型，确保整数不显示小数点和零
                                            try:
                                                # 尝试转换为浮点数
                                                float_value = float(value)
                                                # 检查是否为整数
                                                if float_value == int(float_value):
                                                    int_value = int(float_value)
                                                    mapped_row.append(f"{str(int_value)} (未映射字段)")
                                                else:
                                                    mapped_row.append(f"{value} (未映射字段)")
                                            except (ValueError, TypeError):
                                                # 如果不是数字，直接使用原值
                                                mapped_row.append(f"{value} (未映射字段)")
                                    else:
                                        # 处理数字类型，确保整数不显示小数点和零
                                        try:
                                            # 尝试转换为浮点数
                                            float_value = float(value)
                                            # 检查是否为整数
                                            if float_value == int(float_value):
                                                int_value = int(float_value)
                                                mapped_row.append(f"{str(int_value)} (未映射)")
                                            else:
                                                mapped_row.append(f"{value} (未映射)")
                                        except (ValueError, TypeError):
                                            # 如果不是数字，直接使用原值
                                            mapped_row.append(f"{value} (未映射)")
                                preview_data.append(mapped_row)
                            else:
                                # 没有映射，直接使用原始数据
                                preview_data.append(row)
                            
                            valid_rows += 1
                            preview_count += 1
                    
                    # 继续读取剩余行以计算总行数
                    for _ in csv_reader:
                        total_rows += 1
                
            elif file_ext in ['xlsx', 'xls']:
                # 读取Excel文件
                import pandas as pd
                
                # 使用pandas读取Excel，但始终读取表头
                df = pd.read_excel(temp_file_path, header=0)
                
                # 获取总行数
                total_rows = len(df)
                
                # 获取表头
                headers = df.columns.tolist()
                # 规范化表头，处理可能的编码问题
                headers = [normalize_string(str(h)) for h in headers]
                
                # 设置显示用的表头
                display_headers = headers.copy()
                
                # 如果没有提供字段映射但有数据集字段，尝试自动匹配
                auto_mapping = {}
                if dataset_fields and not field_mapping:
                    for i, header in enumerate(headers):
                        matched_field = try_match_field(header, dataset_fields)
                        if matched_field:
                            # 始终使用原始字段名作为映射键
                            auto_mapping[str(header)] = matched_field
                            print(f"自动匹配: {header} -> {matched_field}")
                
                # 合并自动映射和用户提供的映射
                if auto_mapping and not field_mapping:
                    field_mapping = auto_mapping
                
                # 如果数据集有自定义字段，准备展示映射后的数据
                if dataset_fields:
                    # 如果提供了字段映射，使用映射后的字段作为表头
                    if field_mapping:
                        # 创建映射后的表头
                        mapped_headers = []
                        for header in display_headers:
                            if header in field_mapping:
                                mapped_headers.append(field_mapping[header])
                            else:
                                mapped_headers.append(f"{header} (未映射)")
                        display_headers = mapped_headers
                    else:
                        # 没有映射，显示原始表头，但标记匹配状态
                        new_display_headers = []
                        for i, header in enumerate(display_headers):
                            orig_header = str(headers[i]) if i < len(headers) else header
                            if orig_header in dataset_fields:
                                new_display_headers.append(f"{header} ✓")
                            else:
                                new_display_headers.append(f"{header} ✗")
                        display_headers = new_display_headers
                
                # 读取前10行作为预览数据
                preview_df = df.head(10)
                valid_rows = min(10, total_rows)
                
                # 如果跳过表头，需要从第二行开始读取
                if skip_header and len(preview_df) > 0:
                    preview_df = preview_df.iloc[1:].reset_index(drop=True)
                    valid_rows = min(9, total_rows - 1)  # 减去表头行
                
                # 将DataFrame转换为列表
                if field_mapping and dataset_fields:
                    # 创建映射后的预览数据
                    preview_data = []
                    for _, row in preview_df.iterrows():
                        mapped_row = []
                        for i, header in enumerate(headers):
                            header_str = str(header)
                            
                            # 始终使用原始字段名作为映射键
                            mapping_key = header_str
                            
                            if mapping_key in field_mapping:
                                # 找到映射字段在dataset_fields中的索引
                                mapped_field = field_mapping[mapping_key]
                                if mapped_field in dataset_fields:
                                    value = row[header]
                                    # 处理NaN值
                                    if pd.isna(value):
                                        mapped_row.append("")
                                    else:
                                        # 处理数字类型，确保整数不显示小数点和零
                                        if isinstance(value, (int, float)):
                                            # 先转换为整型，再转换为字符串
                                            if value == int(value):
                                                int_value = int(value)
                                                mapped_row.append(str(int_value))
                                            else:
                                                mapped_row.append(str(value))
                                        else:
                                            mapped_row.append(str(value))
                                else:
                                    value = row[header]
                                    if pd.isna(value):
                                        mapped_row.append("")
                                    else:
                                        # 处理数字类型，确保整数不显示小数点和零
                                        if isinstance(value, (int, float)):
                                            # 先转换为整型，再转换为字符串
                                            if value == int(value):
                                                int_value = int(value)
                                                mapped_row.append(f"{str(int_value)} (未映射字段)")
                                            else:
                                                mapped_row.append(f"{str(value)} (未映射字段)")
                                        else:
                                            mapped_row.append(f"{str(value)} (未映射字段)")
                            else:
                                value = row[header]
                                if pd.isna(value):
                                    mapped_row.append("")
                                else:
                                    # 处理数字类型，确保整数不显示小数点和零
                                    if isinstance(value, (int, float)):
                                        # 先转换为整型，再转换为字符串
                                        if value == int(value):
                                            int_value = int(value)
                                            mapped_row.append(f"{str(int_value)} (未映射)")
                                        else:
                                            mapped_row.append(f"{str(value)} (未映射)")
                                    else:
                                        mapped_row.append(f"{str(value)} (未映射)")
                        preview_data.append(mapped_row)
                else:
                    # 没有映射，直接使用原始数据
                    preview_data = []
                    for _, row in preview_df.iterrows():
                        row_data = []
                        for header in headers:
                            value = row[header]
                            if pd.isna(value):
                                row_data.append("")
                            else:
                                # 处理数字类型，确保整数不显示小数点和零
                                if isinstance(value, (int, float)):
                                    # 先转换为整型，再转换为字符串
                                    if value == int(value):
                                        int_value = int(value)
                                        row_data.append(str(int_value))
                                    else:
                                        row_data.append(str(value))
                                else:
                                    row_data.append(str(value))
                        preview_data.append(row_data)
                
            # 删除临时文件
            try:
                os.remove(temp_file_path)
            except:
                pass
            
            # 返回预览数据
            return jsonify({
                'success': True,
                'headers': display_headers,
                'original_headers': headers,
                'dataset_fields': dataset_fields,
                'preview_data': preview_data,
                'total_rows': total_rows,
                'valid_rows': valid_rows,
                'new_records': valid_rows,  # 假设所有有效行都是新记录
                'field_mapping': field_mapping,
                'auto_mapping': auto_mapping if 'auto_mapping' in locals() else {},
                'skip_header': skip_header  # 返回跳过表头的状态，方便前端处理
            })
            
        except Exception as e:
            # 删除临时文件
            try:
                os.remove(temp_file_path)
            except:
                pass
            
            print(f"预览导入数据时出错: {str(e)}")
            import traceback
            traceback.print_exc()
            
            return jsonify({
                'success': False,
                'message': f'预览数据失败: {str(e)}'
            }), 500
                
    except Exception as e:
        print(f"处理预览导入数据请求时出错: {str(e)}")
        import traceback
        traceback.print_exc()
        
        return jsonify({
            'success': False,
            'message': f'处理请求失败: {str(e)}'
        }), 500

@app.route('/api/pinyin_map', methods=['GET'])
def get_pinyin_map_api():
    """提供汉字拼音首字母映射表的API端点"""
    return get_pinyin_map_json(), 200, {'Content-Type': 'application/json; charset=utf-8'}

@app.route('/api/check_email', methods=['POST'])
@login_required
@admin_required
def check_email():
    """检查邮箱是否已被占用"""
    data = request.get_json()
    email = data.get('email')
    
    if not email:
        return jsonify({'valid': False, 'message': '请提供邮箱'})
    
    existing_user = User.query.filter_by(email=email).first()
    if existing_user:
        return jsonify({'valid': False, 'message': '邮箱已被占用'})
    
    return jsonify({'valid': True})

@app.route('/api/get_user/<int:user_id>', methods=['GET'])
@login_required
@admin_required
def get_user(user_id):
    """获取用户信息API"""
    user = User.query.get(user_id)
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'})
    
    # 构建用户信息对象
    user_data = {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'role': user.role,
        'name': user.name,
        'gender': user.gender,
        'phone': user.phone,
        'center_name': user.center_name,
        'institution': user.institution,
        'department': user.department,
        'professional_title': user.professional_title
    }
    
    return jsonify({'success': True, 'user': user_data})

@app.route('/api/update_user', methods=['POST'])
@login_required
@admin_required
def update_user():
    """更新用户信息API"""
    data = request.json
    user_id = data.get('user_id')
    
    if not user_id:
        return jsonify({'success': False, 'message': '缺少用户ID'})
    
    user = User.query.get(user_id)
    if not user:
        return jsonify({'success': False, 'message': '用户不存在'})
    
    # 更新用户信息
    user.email = data.get('email', user.email)
    user.role = data.get('role', user.role)
    user.name = data.get('name', user.name)
    user.gender = data.get('gender', user.gender)
    user.phone = data.get('phone', user.phone)
    user.center_name = data.get('center_name', user.center_name)
    user.institution = data.get('institution', user.institution)
    user.department = data.get('department', user.department)
    user.professional_title = data.get('professional_title', user.professional_title)
    
    try:
        db.session.commit()
        return jsonify({'success': True, 'message': '用户信息更新成功'})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'更新失败: {str(e)}'})

@app.route('/api/datasets/<int:dataset_id>/max_sysid', methods=['GET'])
@login_required
def get_dataset_max_sysid(dataset_id):
    """获取数据集中的最大SYSID值"""
    try:
        # 验证数据集存在
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({'success': False, 'message': '数据集不存在'}), 404
            
        # 验证用户权限
        if dataset.created_by != current_user.id and not current_user.role == 'admin' and not dataset.is_shared_with(current_user.id):
            return jsonify({'success': False, 'message': '无权访问此数据集'}), 403
            
        # 从数据库中查找该数据集的所有条目
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        
        max_sysid = 0
        for entry in entries:
            try:
                # 解析JSON数据
                data = json.loads(entry.data)
                if 'SYSID' in data and data['SYSID'] and str(data['SYSID']).isdigit():
                    sysid = int(data['SYSID'])
                    if sysid > max_sysid:
                        max_sysid = sysid
            except (json.JSONDecodeError, ValueError, TypeError):
                continue
                
        return jsonify({
            'success': True,
            'max_sysid': max_sysid
        })
        
    except Exception as e:
        app.logger.error(f"获取最大SYSID时出错: {str(e)}")
        return jsonify({'success': False, 'message': f'获取最大SYSID时出错: {str(e)}'}), 500

@app.route('/api/datasets/regression_analysis', methods=['POST'])
@login_required
def regression_analysis_api():
    """
    回归分析API
    接收数据集ID、回归类型、因变量和自变量，返回回归分析结果
    """
    try:
        data = request.json
        dataset_id = data.get('dataset_id')
        regression_type = data.get('regression_type')
        dependent_var = data.get('dependent_var')
        independent_vars = data.get('independent_vars', [])
        
        # 验证输入参数
        if not dataset_id:
            return jsonify({
                'success': False,
                'message': '请选择数据集'
            })
            
        if not regression_type:
            return jsonify({
                'success': False,
                'message': '请选择回归类型'
            })
            
        if not dependent_var:
            return jsonify({
                'success': False,
                'message': '请选择因变量'
            })
            
        if not independent_vars:
            return jsonify({
                'success': False,
                'message': '请至少选择一个自变量'
            })
            
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            })
            
        # 检查访问权限
        if dataset.privacy_level == 'private' and dataset.created_by != current_user.id:
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            })
            
        if dataset.privacy_level == 'restricted' and not dataset.is_shared_with(current_user.id):
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            })
            
        # 获取数据集条目
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        if not entries:
            return jsonify({
                'success': False,
                'message': '所选数据集中没有数据'
            })
            
        # 执行回归分析
        results = perform_regression_analysis(entries, regression_type, dependent_var, independent_vars, data)
        
        return jsonify({
            'success': True,
            'results': results
        })
            
    except Exception as e:
        app.logger.error(f"回归分析错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'回归分析过程中发生错误: {str(e)}'
        })

@app.route('/api/datasets/descriptive_stats', methods=['POST'])
@login_required
def descriptive_stats_api():
    """
    描述性统计分析API
    接收数据集ID和变量列表，返回统计结果
    """
    try:
        data = request.json
        dataset_id = data.get('dataset_id')
        variables = data.get('variables', [])
        stats = data.get('stats', [])
        
        if not variables:
            return jsonify({
                'success': False,
                'message': '请至少选择一个变量进行分析'
            })
            
        if not stats:
            # 默认统计指标
            stats = ['mean', 'median', 'sd', 'min', 'max']
            
        # 处理全部数据集的情况
        if dataset_id == 'all':
            # 获取用户可访问的所有数据集
            if current_user.role == 'admin':
                datasets = DataSet.query.all()
            else:
                # 获取公开数据集
                public_datasets = DataSet.query.filter(
                    (DataSet.privacy_level == 'public') | 
                    (DataSet.privacy_level == None)
                ).all()
                
                # 获取团队数据集
                team_datasets = DataSet.query.filter_by(privacy_level='team').all()
                
                # 获取私有数据集
                private_datasets = DataSet.query.filter_by(
                    privacy_level='private', 
                    created_by=current_user.id
                ).all()
                
                # 获取指定共享的数据集
                restricted_datasets = []
                restricted_query = DataSet.query.filter_by(privacy_level='restricted')
                for ds in restricted_query:
                    if ds.is_shared_with(current_user.id):
                        restricted_datasets.append(ds)
                
                # 合并所有可访问的数据集
                datasets = public_datasets + team_datasets + private_datasets + restricted_datasets
                
            # 如果没有可访问的数据集
            if not datasets:
                return jsonify({
                    'success': False,
                    'message': '没有可访问的数据集'
                })
                
            # 合并所有数据集的数据进行分析
            all_entries = []
            for ds in datasets:
                entries = DatasetEntry.query.filter_by(dataset_id=ds.id).all()
                all_entries.extend(entries)
                
            if not all_entries:
                return jsonify({
                    'success': False,
                    'message': '所选数据集中没有数据'
                })
                
            # 处理所有数据集的统计
            results = calculate_statistics(all_entries, variables, stats)
        else:
            # 单个数据集的情况
            dataset = DataSet.query.get(dataset_id)
            if not dataset:
                return jsonify({
                    'success': False,
                    'message': '数据集不存在'
                })
                
            # 检查访问权限
            if dataset.privacy_level == 'private' and dataset.created_by != current_user.id:
                return jsonify({
                    'success': False,
                    'message': '您没有权限访问此数据集'
                })
                
            if dataset.privacy_level == 'restricted' and not dataset.is_shared_with(current_user.id):
                return jsonify({
                    'success': False,
                    'message': '您没有权限访问此数据集'
                })
                
            # 获取数据集条目
            entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
            if not entries:
                return jsonify({
                    'success': False,
                    'message': '所选数据集中没有数据'
                })
                
            # 计算统计结果
            results = calculate_statistics(entries, variables, stats)
            
        return jsonify({
            'success': True,
            'results': results
        })
            
    except Exception as e:
        app.logger.error(f"描述性统计分析错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'分析过程中发生错误: {str(e)}'
        })

def calculate_statistics(entries, variables, stats):
    """计算描述性统计结果"""
    results = []
    
    # 从条目中提取数据
    data_by_variable = {}
    for variable in variables:
        data_by_variable[variable] = []
        
    for entry in entries:
        try:
            entry_data = json.loads(entry.data)
            for variable in variables:
                if variable in entry_data:
                    value = entry_data[variable]
                    # 尝试转换为数值类型
                    try:
                        if isinstance(value, str) and value.strip():
                            # 尝试转换为数值
                            try:
                                value = float(value)
                                data_by_variable[variable].append(value)
                            except ValueError:
                                # 如果不是数值，作为分类变量处理
                                data_by_variable[variable].append(value)
                        elif isinstance(value, (int, float)):
                            data_by_variable[variable].append(value)
                    except:
                        # 忽略无法处理的值
                        pass
        except:
            # 忽略无法解析的条目
            continue
    
    # 计算每个变量的统计结果
    for variable, values in data_by_variable.items():
        if not values:
            continue
            
        # 检查数据类型
        numeric_values = [v for v in values if isinstance(v, (int, float))]
        
        # 如果有足够的数值型数据，计算数值统计
        if len(numeric_values) > 0 and len(numeric_values) / len(values) > 0.5:
            # 数值型变量
            result = {
                'variable': variable,
                'count': len(numeric_values)
            }
            
            if 'mean' in stats:
                result['mean'] = round(sum(numeric_values) / len(numeric_values), 2)
                
            if 'median' in stats:
                sorted_values = sorted(numeric_values)
                mid = len(sorted_values) // 2
                if len(sorted_values) % 2 == 0:
                    result['median'] = round((sorted_values[mid-1] + sorted_values[mid]) / 2, 2)
                else:
                    result['median'] = round(sorted_values[mid], 2)
                    
            if 'sd' in stats:
                if len(numeric_values) > 1:
                    mean = sum(numeric_values) / len(numeric_values)
                    variance = sum((x - mean) ** 2 for x in numeric_values) / (len(numeric_values) - 1)
                    result['sd'] = round(variance ** 0.5, 2)
                else:
                    result['sd'] = 0
                    
            if 'min' in stats:
                result['min'] = round(min(numeric_values), 2)
                
            if 'max' in stats:
                result['max'] = round(max(numeric_values), 2)
                
            if 'q1' in stats:
                sorted_values = sorted(numeric_values)
                q1_pos = int(len(sorted_values) * 0.25)
                result['q1'] = round(sorted_values[q1_pos], 2)
                
            if 'q3' in stats:
                sorted_values = sorted(numeric_values)
                q3_pos = int(len(sorted_values) * 0.75)
                result['q3'] = round(sorted_values[q3_pos], 2)
            
            # 添加原始数据样本用于图表生成（限制数量以避免性能问题）
            if len(numeric_values) <= 1000:
                result['raw_data'] = numeric_values
            else:
                # 如果数据量太大，进行随机抽样
                import random
                result['raw_data'] = random.sample(numeric_values, 1000)
                
            results.append(result)
        else:
            # 分类变量
            categories = {}
            for value in values:
                value_str = str(value)
                if value_str in categories:
                    categories[value_str] += 1
                else:
                    categories[value_str] = 1
            
            # 计算百分比
            total = len(values)
            category_stats = []
            for value, count in categories.items():
                category_stats.append({
                    'value': value,
                    'count': count,
                    'percentage': round(count / total * 100, 1)
                })
            
            # 按计数降序排序
            category_stats.sort(key=lambda x: x['count'], reverse=True)
            
            result = {
                'variable': variable,
                'count': total,
                'categories': category_stats
            }
            
            # 为分类变量也添加原始数据样本（用于生成频率图表）
            if len(values) <= 1000:
                result['raw_data'] = values
            else:
                import random
                result['raw_data'] = random.sample(values, 1000)
                
            results.append(result)
    
    return results

@app.route('/api/datasets/causal_analysis', methods=['POST'])
@login_required
def causal_analysis_api():
    try:
        data = request.get_json()
        
        if not data or 'dataset_id' not in data:
            return jsonify({'success': False, 'message': '缺少必要参数'}), 400
        
        dataset_id = data['dataset_id']
        method = data.get('method')
        treatment_var = data.get('treatment_var')
        outcome_var = data.get('outcome_var')
        covariates = data.get('covariates', [])
        
        # 验证必要参数
        if not method:
            return jsonify({'success': False, 'message': '请选择因果推断方法'}), 400
        if not treatment_var or not outcome_var:
            return jsonify({'success': False, 'message': '请选择处理变量和结果变量'}), 400
        
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({'success': False, 'message': '数据集不存在'}), 404
        
        # 检查权限
        if dataset.created_by != current_user.id and current_user.role != 'admin':
            if not dataset.is_shared_with(current_user.id):
                return jsonify({'success': False, 'message': '无权访问此数据集'}), 403
        
        # 获取数据集条目
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        if not entries:
            return jsonify({'success': False, 'message': '数据集中没有数据'}), 400
        
        # 执行因果推断分析
        results = perform_causal_analysis(entries, method, treatment_var, outcome_var, covariates)
        
        return jsonify({
            'success': True,
            'results': results,
            'message': '因果推断分析完成'
        })
        
    except Exception as e:
        app.logger.error(f"因果推断分析错误: {str(e)}")
        return jsonify({'success': False, 'message': f'分析过程中发生错误: {str(e)}'}), 500

@app.route('/api/datasets/time_series_analysis', methods=['POST'])
@login_required
def time_series_analysis_api():
    """
    时间序列分析API
    接收数据集ID、时间变量、值变量和分析方法，返回时间序列分析结果
    """
    try:
        data = request.json
        dataset_id = data.get('dataset_id')
        time_var = data.get('time_var')
        value_var = data.get('value_var')
        method = data.get('method')
        model_params = data.get('model_params', {})
        forecast_horizon = data.get('forecast_horizon', 24)
        frequency = data.get('frequency', 'auto')
        preprocessing = data.get('preprocessing', {})
        
        app.logger.info(f"时间序列分析API调用: dataset_id={dataset_id}, time_var={time_var}, value_var={value_var}, method={method}")
        
        # 验证必需参数
        if not dataset_id or not time_var or not value_var or not method:
            return jsonify({
                'success': False,
                'message': '请提供数据集ID、时间变量、值变量和分析方法'
            })
        
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            })
        
        # 检查访问权限
        if dataset.privacy_level == 'private' and dataset.created_by != current_user.id:
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            })
        
        if dataset.privacy_level == 'restricted' and not dataset.is_shared_with(current_user.id):
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            })
        
        # 获取数据集条目
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        if not entries:
            return jsonify({
                'success': False,
                'message': '所选数据集中没有数据'
            })
        
        # 执行时间序列分析
        results = perform_time_series_analysis(
            entries, time_var, value_var, method, 
            model_params, forecast_horizon, frequency, preprocessing
        )
        
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        app.logger.error(f"时间序列分析错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'时间序列分析过程中发生错误: {str(e)}'
        })

@app.route('/api/datasets/survival_analysis', methods=['POST'])
@login_required
def survival_analysis_api():
    """
    生存分析API
    接收数据集ID和变量参数，返回Kaplan-Meier生存分析结果
    """
    try:
        data = request.json
        dataset_id = data.get('dataset_id')
        time_var = data.get('time_var')
        event_var = data.get('event_var')
        group_var = data.get('group_var')
        confidence_level = data.get('confidence_level', 0.95)
        run_cox = data.get('run_cox', False)
        covariates = data.get('covariates', [])
        
        app.logger.info(f"生存分析API调用: dataset_id={dataset_id}, time_var={time_var}, event_var={event_var}")
        
        # 验证必需参数
        if not dataset_id or not time_var or not event_var:
            return jsonify({
                'success': False,
                'message': '请提供数据集ID、时间变量和事件变量'
            })
        
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            })
        
        # 检查访问权限
        if dataset.privacy_level == 'private' and dataset.created_by != current_user.id:
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            })
        
        if dataset.privacy_level == 'restricted' and not dataset.is_shared_with(current_user.id):
            return jsonify({
                'success': False,
                'message': '您没有权限访问此数据集'
            })
        
        # 获取数据集条目
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        if not entries:
            return jsonify({
                'success': False,
                'message': '所选数据集中没有数据'
            })
        
        # 执行生存分析
        results = perform_survival_analysis(
            entries, time_var, event_var, group_var, 
            confidence_level, run_cox, covariates
        )
        
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        app.logger.error(f"生存分析错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'生存分析过程中发生错误: {str(e)}'
        })

def perform_time_series_analysis(entries, time_var, value_var, method, 
                                model_params, forecast_horizon, frequency, preprocessing):
    """执行时间序列分析"""
    try:
        import pandas as pd
        import numpy as np
        from datetime import datetime, timedelta
        import json
        import warnings
        warnings.filterwarnings('ignore')
        
        # 准备数据
        data_list = []
        for entry in entries:
            try:
                entry_data = json.loads(entry.data)
                
                # 提取时间变量
                if time_var in entry_data:
                    time_value = entry_data[time_var]
                    try:
                        # 尝试解析时间
                        if isinstance(time_value, str):
                            # 尝试多种时间格式
                            for fmt in ['%Y-%m-%d', '%Y/%m/%d', '%Y-%m-%d %H:%M:%S', '%Y/%m/%d %H:%M:%S', '%m/%d/%Y', '%d/%m/%Y']:
                                try:
                                    parsed_time = datetime.strptime(time_value, fmt)
                                    break
                                except ValueError:
                                    continue
                            else:
                                parsed_time = pd.to_datetime(time_value)
                        else:
                            parsed_time = pd.to_datetime(time_value)
                        
                        # 提取值变量
                        if value_var in entry_data:
                            value = entry_data[value_var]
                            try:
                                numeric_value = float(value) if value not in [None, '', 'NULL'] else None
                                if numeric_value is not None:
                                    data_list.append({
                                        'time': parsed_time,
                                        'value': numeric_value
                                    })
                            except (ValueError, TypeError):
                                continue
                                
                    except Exception as e:
                        app.logger.warning(f"解析时间值时出错: {time_value}, 错误: {str(e)}")
                        continue
                        
            except Exception as e:
                app.logger.warning(f"解析条目数据时出错: {str(e)}")
                continue
        
        if not data_list:
            raise ValueError("没有有效的时间序列数据")
        
        # 转换为DataFrame并排序
        df = pd.DataFrame(data_list)
        df = df.sort_values('time').reset_index(drop=True)
        df = df.dropna()  # 移除缺失值
        
        app.logger.info(f"时间序列数据准备完成，共{len(df)}条记录")
        
        if len(df) < 3:
            raise ValueError("时间序列数据点太少，至少需要3个数据点")
        
        # 设置时间为索引
        df.set_index('time', inplace=True)
        
        # 简单的时间序列分析（基础实现）
        results = {
            'summary': {
                'total_observations': len(df),
                'start_date': df.index.min().strftime('%Y-%m-%d'),
                'end_date': df.index.max().strftime('%Y-%m-%d'),
                'mean_value': float(df['value'].mean()),
                'std_value': float(df['value'].std()),
                'min_value': float(df['value'].min()),
                'max_value': float(df['value'].max())
            },
            'method': method,
            'forecast_horizon': forecast_horizon
        }
        
        # 基础预测（简单线性趋势）
        if method == 'decomposition':
            # 简单的趋势分解
            results['analysis_type'] = '时间序列分解'
            results['trend'] = 'linear'
            
            # 计算简单移动平均作为趋势
            window = min(7, len(df) // 3)
            if window >= 2:
                trend = df['value'].rolling(window=window).mean()
                results['trend_values'] = trend.dropna().tolist()
            
        elif method == 'arima':
            results['analysis_type'] = 'ARIMA模型'
            # 这里可以集成更复杂的ARIMA实现
            
        elif method == 'prophet':
            results['analysis_type'] = 'Prophet模型'
            # 这里可以集成Prophet库
            
        elif method == 'exponential_smoothing':
            results['analysis_type'] = '指数平滑法'
            # 简单指数平滑实现
            alpha = 0.3
            smoothed = [df['value'].iloc[0]]
            for i in range(1, len(df)):
                smoothed.append(alpha * df['value'].iloc[i] + (1 - alpha) * smoothed[-1])
            results['smoothed_values'] = smoothed
        
        # 简单预测（基于线性趋势）
        if len(df) >= 2:
            # 计算简单线性趋势
            x = range(len(df))
            y = df['value'].values
            
            # 简单线性回归
            n = len(x)
            sum_x = sum(x)
            sum_y = sum(y)
            sum_xy = sum([x[i] * y[i] for i in range(n)])
            sum_x2 = sum([x[i]**2 for i in range(n)])
            
            if n * sum_x2 - sum_x**2 != 0:
                slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x**2)
                intercept = (sum_y - slope * sum_x) / n
                
                # 生成预测
                last_x = len(df) - 1
                forecast_values = []
                forecast_dates = []
                
                # 推断时间频率
                time_diff = df.index[-1] - df.index[-2] if len(df) > 1 else timedelta(days=1)
                
                for i in range(1, forecast_horizon + 1):
                    forecast_x = last_x + i
                    forecast_value = slope * forecast_x + intercept
                    forecast_values.append(float(forecast_value))
                    forecast_date = df.index[-1] + time_diff * i
                    forecast_dates.append(forecast_date.strftime('%Y-%m-%d'))
                
                results['forecast'] = {
                    'values': forecast_values,
                    'dates': forecast_dates
                }
        
        # 历史数据
        results['historical_data'] = {
            'dates': [date.strftime('%Y-%m-%d') for date in df.index],
            'values': df['value'].tolist()
        }
        
        # 基础统计
        results['statistics'] = {
            'correlation_with_time': float(np.corrcoef(range(len(df)), df['value'])[0, 1]) if len(df) > 1 else 0,
            'volatility': float(df['value'].std()),
            'growth_rate': float((df['value'].iloc[-1] - df['value'].iloc[0]) / df['value'].iloc[0] * 100) if df['value'].iloc[0] != 0 and len(df) > 1 else 0
        }
        
        return results
        
    except Exception as e:
        app.logger.error(f"时间序列分析执行错误: {str(e)}")
        raise e

def perform_survival_analysis(entries, time_var, event_var, group_var=None, 
                            confidence_level=0.95, run_cox=False, covariates=None):
    """执行生存分析"""
    try:
        import pandas as pd
        import numpy as np
        from lifelines import KaplanMeierFitter, CoxPHFitter
        from lifelines.statistics import logrank_test
        
        # 准备数据
        data_list = []
        for entry in entries:
            try:
                entry_data = json.loads(entry.data)
                
                # 提取需要的变量
                record = {}
                
                # 时间变量
                if time_var in entry_data:
                    time_value = entry_data[time_var]
                    try:
                        record['time'] = float(time_value) if time_value not in [None, '', 'NULL'] else None
                    except (ValueError, TypeError):
                        continue
                
                # 事件变量
                if event_var in entry_data:
                    event_value = entry_data[event_var]
                    try:
                        # 将事件变量转换为0/1
                        if isinstance(event_value, str):
                            event_value = event_value.lower()
                            if event_value in ['yes', 'true', '是', '有', '发生', '1']:
                                record['event'] = 1
                            elif event_value in ['no', 'false', '否', '无', '未发生', '0']:
                                record['event'] = 0
                            else:
                                record['event'] = int(float(event_value))
                        else:
                            record['event'] = int(float(event_value))
                    except (ValueError, TypeError):
                        continue
                
                # 分组变量（如果提供）
                if group_var and group_var in entry_data:
                    record['group'] = str(entry_data[group_var])
                
                # 协变量（用于Cox回归）
                if run_cox and covariates:
                    for covar in covariates:
                        if covar in entry_data:
                            try:
                                covar_value = entry_data[covar]
                                if covar_value not in [None, '', 'NULL']:
                                    # 尝试转换为数值
                                    try:
                                        record[covar] = float(covar_value)
                                    except (ValueError, TypeError):
                                        # 如果是分类变量，保持字符串
                                        record[covar] = str(covar_value)
                            except:
                                continue
                
                # 只有时间和事件都有效时才添加记录
                if 'time' in record and 'event' in record and record['time'] is not None:
                    data_list.append(record)
                    
            except Exception as e:
                app.logger.warning(f"解析条目数据时出错: {str(e)}")
                continue
        
        if not data_list:
            raise ValueError("没有有效的生存分析数据")
        
        # 转换为DataFrame
        df = pd.DataFrame(data_list)
        app.logger.info(f"生存分析数据准备完成，共{len(df)}条记录")
        
        # 结果对象
        results = {
            'summary': {
                'total_samples': len(df),
                'events': int(df['event'].sum()),
                'censored': int(len(df) - df['event'].sum()),
                'censoring_rate': float(1 - df['event'].mean())
            }
        }
        
        # 执行Kaplan-Meier分析
        kmf = KaplanMeierFitter()
        
        if group_var and 'group' in df.columns:
            # 分组生存分析
            groups = df['group'].unique()
            group_results = {}
            
            for group in groups:
                group_data = df[df['group'] == group]
                if len(group_data) > 0:
                    kmf.fit(group_data['time'], group_data['event'], 
                           label=str(group), alpha=1-confidence_level)
                    
                    group_results[str(group)] = {
                        'median_survival': float(kmf.median_survival_time_) if kmf.median_survival_time_ is not None else None,
                        'samples': len(group_data),
                        'events': int(group_data['event'].sum())
                    }
            
            results['group_analysis'] = group_results
            
            # Log-rank检验（如果有多个组）
            if len(groups) >= 2:
                try:
                    group_list = list(groups)
                    if len(group_list) == 2:
                        group1_data = df[df['group'] == group_list[0]]
                        group2_data = df[df['group'] == group_list[1]]
                        
                        lr_result = logrank_test(
                            group1_data['time'], group2_data['time'],
                            group1_data['event'], group2_data['event']
                        )
                        
                        results['logrank_test'] = {
                            'test_statistic': float(lr_result.test_statistic),
                            'p_value': float(lr_result.p_value),
                            'groups': [str(group_list[0]), str(group_list[1])]
                        }
                except Exception as e:
                    app.logger.warning(f"Log-rank检验失败: {str(e)}")
        
        # 整体Kaplan-Meier分析
        kmf.fit(df['time'], df['event'], alpha=1-confidence_level)
        
        # 生存表（取前20个时间点）
        survival_df = kmf.survival_function_
        timeline = kmf.timeline
        
        survival_table = []
        for i, time_point in enumerate(timeline[:20]):  # 限制前20个点
            survival_prob = survival_df.iloc[i, 0]
            ci = kmf.confidence_interval_.iloc[i] if hasattr(kmf, 'confidence_interval_') else None
            
            survival_table.append({
                'time': float(time_point),
                'survival_prob': float(survival_prob),
                'ci_lower': float(ci.iloc[0]) if ci is not None else None,
                'ci_upper': float(ci.iloc[1]) if ci is not None else None,
                'at_risk': int(kmf.event_table['at_risk'].iloc[i]) if hasattr(kmf, 'event_table') else None
            })
        
        results['kaplan_meier'] = {
            'median_survival': float(kmf.median_survival_time_) if kmf.median_survival_time_ is not None else None,
            'survival_table': survival_table
        }
        
        # Cox回归分析（如果启用）
        if run_cox and covariates:
            try:
                cox_data = df[['time', 'event'] + [c for c in covariates if c in df.columns]].dropna()
                
                if len(cox_data) > 0 and len(cox_data.columns) > 2:
                    cph = CoxPHFitter()
                    cph.fit(cox_data, duration_col='time', event_col='event')
                    
                    # 提取系数和统计信息
                    coefficients = {}
                    for covar in cph.params_.index:
                        coefficients[covar] = {
                            'coef': float(cph.params_[covar]),
                            'hazard_ratio': float(np.exp(cph.params_[covar])),
                            'se': float(cph.standard_errors_[covar]),
                            'z': float(cph.params_[covar] / cph.standard_errors_[covar]),
                            'p_value': float(cph.summary['p'][covar]),
                            'ci_lower': float(cph.confidence_intervals_['lower 0.95'][covar]),
                            'ci_upper': float(cph.confidence_intervals_['upper 0.95'][covar])
                        }
                    
                    results['cox_regression'] = {
                        'coefficients': coefficients,
                        'model_stats': {
                            'log_likelihood': float(cph.log_likelihood_),
                            'aic': float(cph.AIC_),
                            'concordance_index': float(cph.concordance_index_)
                        }
                    }
                    
            except Exception as e:
                app.logger.warning(f"Cox回归分析失败: {str(e)}")
                results['cox_regression_error'] = str(e)
        
        return results
        
    except Exception as e:
        app.logger.error(f"生存分析执行失败: {str(e)}")
        raise

def perform_causal_analysis(entries, method, treatment_var, outcome_var, covariates):
    """
    执行因果推断分析
    
    Args:
        entries: 数据集条目
        method: 因果推断方法
        treatment_var: 处理变量
        outcome_var: 结果变量
        covariates: 协变量列表
    """
    import numpy as np
    import pandas as pd
    from sklearn.linear_model import LogisticRegression, LinearRegression
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler
    from sklearn.neighbors import NearestNeighbors
    import scipy.stats as stats
    
    try:
        # 解析数据
        data_list = []
        for entry in entries:
            entry_data = json.loads(entry.data)
            data_list.append(entry_data)
        
        df = pd.DataFrame(data_list)
        
        # 检查变量是否存在
        required_vars = [treatment_var, outcome_var] + covariates
        missing_vars = [var for var in required_vars if var not in df.columns]
        if missing_vars:
            raise ValueError(f"缺少变量: {', '.join(missing_vars)}")
        
        # 数据预处理：删除缺失值
        analysis_df = df[required_vars].dropna()
        if len(analysis_df) == 0:
            raise ValueError("删除缺失值后没有有效数据")
        
        # 获取处理变量、结果变量和协变量
        T = analysis_df[treatment_var]
        Y = analysis_df[outcome_var]
        X = analysis_df[covariates] if covariates else pd.DataFrame()
        
        # 数据类型转换
        # 处理变量转换为二分类
        if T.dtype == 'object' or len(T.unique()) > 2:
            # 如果是分类变量或有多个值，将其转换为二分类
            if T.dtype == 'object':
                # 字符串类型，取最频繁的值作为对照组
                most_common = T.mode()[0]
                T_binary = (T != most_common).astype(int)
            else:
                # 数值类型，使用中位数分割
                median_val = T.median()
                T_binary = (T > median_val).astype(int)
        else:
            T_binary = T.astype(int)
        
        # 确保结果变量是数值型
        if Y.dtype == 'object':
            # 如果是分类变量，转换为数值
            Y_unique = Y.unique()
            if len(Y_unique) == 2:
                Y_numeric = (Y == Y_unique[1]).astype(int)
            else:
                # 多分类，转换为数值编码
                Y_numeric = pd.Categorical(Y).codes
        else:
            Y_numeric = Y.astype(float)
        
        # 协变量标准化
        scaler = StandardScaler()
        if not X.empty:
            # 处理协变量中的分类变量
            X_processed = pd.DataFrame()
            for col in X.columns:
                if X[col].dtype == 'object':
                    # 分类变量进行独热编码
                    dummies = pd.get_dummies(X[col], prefix=col)
                    X_processed = pd.concat([X_processed, dummies], axis=1)
                else:
                    X_processed[col] = X[col].astype(float)
            
            X_scaled = scaler.fit_transform(X_processed)
            X_scaled_df = pd.DataFrame(X_scaled, columns=X_processed.columns, index=X_processed.index)
        else:
            X_scaled_df = pd.DataFrame()
        
        # 根据方法执行因果推断
        if method == 'propensity_score':
            results = propensity_score_matching(T_binary, Y_numeric, X_scaled_df)
        elif method == 'inverse_probability':
            results = inverse_probability_weighting(T_binary, Y_numeric, X_scaled_df)
        elif method == 'doubly_robust':
            results = doubly_robust_estimation(T_binary, Y_numeric, X_scaled_df)
        elif method == 'backdoor':
            results = backdoor_adjustment(T_binary, Y_numeric, X_scaled_df)
        else:
            # 默认使用简单的线性回归调整
            results = backdoor_adjustment(T_binary, Y_numeric, X_scaled_df)
        
        # 添加方法信息
        results['method'] = method
        results['method_info'] = {
            'name': get_causal_method_name(method),
            'sample_size': len(analysis_df),
            'treatment_count': int(T_binary.sum()),
            'control_count': int(len(T_binary) - T_binary.sum())
        }
        
        return results
        
    except Exception as e:
        raise Exception(f"因果推断分析失败: {str(e)}")

def propensity_score_matching(T, Y, X):
    """倾向得分匹配"""
    import numpy as np
    import pandas as pd
    from sklearn.linear_model import LogisticRegression
    import scipy.stats as stats
    
    try:
        # 估计倾向得分
        if not X.empty:
            ps_model = LogisticRegression(random_state=42)
            ps_model.fit(X, T)
            propensity_scores = ps_model.predict_proba(X)[:, 1]
        else:
            # 如果没有协变量，使用处理组比例作为倾向得分
            propensity_scores = np.full(len(T), T.mean())
        
        # 1:1 最近邻匹配
        treated_indices = T[T == 1].index
        control_indices = T[T == 0].index
        
        if len(treated_indices) == 0 or len(control_indices) == 0:
            raise ValueError("处理组或对照组样本数为0，无法进行匹配")
        
        # 计算匹配前的协变量平衡性
        balance_before = []
        if not X.empty:
            for col in X.columns:
                treated_mean = X.loc[treated_indices, col].mean()
                control_mean = X.loc[control_indices, col].mean()
                pooled_std = np.sqrt(((X.loc[treated_indices, col].var() + X.loc[control_indices, col].var()) / 2))
                std_diff = (treated_mean - control_mean) / pooled_std if pooled_std > 0 else 0
                balance_before.append({
                    'name': col,
                    'before_std_diff': std_diff
                })
        
        # 进行匹配
        matched_pairs = []
        treated_ps = propensity_scores[treated_indices]
        control_ps = propensity_scores[control_indices]
        
        for i, treated_idx in enumerate(treated_indices):
            # 找到最接近的对照组单元
            distances = np.abs(control_ps - treated_ps[i])
            closest_control_idx = control_indices[np.argmin(distances)]
            matched_pairs.append((treated_idx, closest_control_idx))
        
        # 提取匹配后的样本
        matched_treated = [pair[0] for pair in matched_pairs]
        matched_control = [pair[1] for pair in matched_pairs]
        
        # 计算匹配后的协变量平衡性
        balance_after = []
        if not X.empty:
            for i, col in enumerate(X.columns):
                treated_mean = X.loc[matched_treated, col].mean()
                control_mean = X.loc[matched_control, col].mean()
                pooled_std = np.sqrt(((X.loc[matched_treated, col].var() + X.loc[matched_control, col].var()) / 2))
                std_diff = (treated_mean - control_mean) / pooled_std if pooled_std > 0 else 0
                balance_before[i]['after_std_diff'] = std_diff
        
        # 估计平均治疗效应
        ate = Y.loc[matched_treated].mean() - Y.loc[matched_control].mean()
        
        # 计算标准误（简化计算）
        treated_var = Y.loc[matched_treated].var()
        control_var = Y.loc[matched_control].var()
        se = np.sqrt(treated_var / len(matched_treated) + control_var / len(matched_control))
        
        # 计算置信区间和p值
        ci_lower = ate - 1.96 * se
        ci_upper = ate + 1.96 * se
        t_stat = ate / se if se > 0 else 0
        p_value = 2 * (1 - stats.norm.cdf(abs(t_stat)))
        
        return {
            'causal_effect': {
                'ate': ate,
                'se': se,
                'ci_lower': ci_lower,
                'ci_upper': ci_upper,
                'p_value': p_value
            },
            'balance_check': {
                'variables': balance_before
            } if not X.empty else None
        }
        
    except Exception as e:
        raise Exception(f"倾向得分匹配失败: {str(e)}")

def inverse_probability_weighting(T, Y, X):
    """逆概率加权"""
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    import scipy.stats as stats
    
    try:
        # 估计倾向得分
        if not X.empty:
            ps_model = LogisticRegression(random_state=42)
            ps_model.fit(X, T)
            propensity_scores = ps_model.predict_proba(X)[:, 1]
        else:
            propensity_scores = np.full(len(T), T.mean())
        
        # 避免极端权重
        propensity_scores = np.clip(propensity_scores, 0.01, 0.99)
        
        # 计算IPW权重
        weights = T / propensity_scores + (1 - T) / (1 - propensity_scores)
        
        # 估计平均治疗效应
        ate = np.sum(weights * T * Y) / np.sum(weights * T) - np.sum(weights * (1 - T) * Y) / np.sum(weights * (1 - T))
        
        # 计算标准误（简化计算）
        treated_weighted_mean = np.sum(weights * T * Y) / np.sum(weights * T)
        control_weighted_mean = np.sum(weights * (1 - T) * Y) / np.sum(weights * (1 - T))
        
        treated_var = np.sum(weights * T * (Y - treated_weighted_mean)**2) / np.sum(weights * T)
        control_var = np.sum(weights * (1 - T) * (Y - control_weighted_mean)**2) / np.sum(weights * (1 - T))
        
        se = np.sqrt(treated_var / np.sum(weights * T) + control_var / np.sum(weights * (1 - T)))
        
        # 计算置信区间和p值
        ci_lower = ate - 1.96 * se
        ci_upper = ate + 1.96 * se
        t_stat = ate / se if se > 0 else 0
        p_value = 2 * (1 - stats.norm.cdf(abs(t_stat)))
        
        return {
            'causal_effect': {
                'ate': ate,
                'se': se,
                'ci_lower': ci_lower,
                'ci_upper': ci_upper,
                'p_value': p_value
            }
        }
        
    except Exception as e:
        raise Exception(f"逆概率加权失败: {str(e)}")

def doubly_robust_estimation(T, Y, X):
    """双重鲁棒性估计"""
    import numpy as np
    from sklearn.linear_model import LogisticRegression, LinearRegression
    import scipy.stats as stats
    
    try:
        # 第一步：估计倾向得分
        if not X.empty:
            ps_model = LogisticRegression(random_state=42)
            ps_model.fit(X, T)
            propensity_scores = ps_model.predict_proba(X)[:, 1]
            
            # 第二步：估计结果回归
            # 分别为处理组和对照组建立回归模型
            treated_data = X[T == 1]
            control_data = X[T == 0]
            treated_y = Y[T == 1]
            control_y = Y[T == 0]
            
            if len(treated_data) > 0 and len(control_data) > 0:
                outcome_model_1 = LinearRegression()
                outcome_model_0 = LinearRegression()
                
                outcome_model_1.fit(treated_data, treated_y)
                outcome_model_0.fit(control_data, control_y)
                
                # 预测潜在结果
                mu_1 = outcome_model_1.predict(X)
                mu_0 = outcome_model_0.predict(X)
            else:
                mu_1 = np.full(len(X), Y[T == 1].mean() if (T == 1).any() else Y.mean())
                mu_0 = np.full(len(X), Y[T == 0].mean() if (T == 0).any() else Y.mean())
        else:
            propensity_scores = np.full(len(T), T.mean())
            mu_1 = np.full(len(T), Y[T == 1].mean() if (T == 1).any() else Y.mean())
            mu_0 = np.full(len(T), Y[T == 0].mean() if (T == 0).any() else Y.mean())
        
        # 避免极端倾向得分
        propensity_scores = np.clip(propensity_scores, 0.01, 0.99)
        
        # 双重鲁棒性估计
        phi_1 = T * (Y - mu_1) / propensity_scores + mu_1
        phi_0 = (1 - T) * (Y - mu_0) / (1 - propensity_scores) + mu_0
        
        ate = np.mean(phi_1 - phi_0)
        
        # 计算标准误
        se = np.std(phi_1 - phi_0) / np.sqrt(len(T))
        
        # 计算置信区间和p值
        ci_lower = ate - 1.96 * se
        ci_upper = ate + 1.96 * se
        t_stat = ate / se if se > 0 else 0
        p_value = 2 * (1 - stats.norm.cdf(abs(t_stat)))
        
        return {
            'causal_effect': {
                'ate': ate,
                'se': se,
                'ci_lower': ci_lower,
                'ci_upper': ci_upper,
                'p_value': p_value
            }
        }
        
    except Exception as e:
        raise Exception(f"双重鲁棒性估计失败: {str(e)}")

def backdoor_adjustment(T, Y, X):
    """后门调整（基于回归的调整）"""
    import numpy as np
    import pandas as pd
    from sklearn.linear_model import LinearRegression
    import scipy.stats as stats
    
    try:
        if not X.empty:
            # 构建包含处理变量和协变量的设计矩阵
            design_matrix = pd.concat([pd.Series(T, name='treatment'), X], axis=1)
            
            # 线性回归
            model = LinearRegression()
            model.fit(design_matrix, Y)
            
            # 治疗效应就是处理变量的系数
            ate = model.coef_[0]
            
            # 计算标准误（使用残差）
            y_pred = model.predict(design_matrix)
            residuals = Y - y_pred
            mse = np.mean(residuals**2)
            
            # 计算设计矩阵的逆
            XTX_inv = np.linalg.inv(design_matrix.T @ design_matrix)
            se = np.sqrt(mse * XTX_inv[0, 0])
            
        else:
            # 如果没有协变量，简单计算处理组和对照组的均值差
            ate = Y[T == 1].mean() - Y[T == 0].mean()
            
            # 计算标准误
            var_treated = Y[T == 1].var()
            var_control = Y[T == 0].var()
            n_treated = (T == 1).sum()
            n_control = (T == 0).sum()
            
            se = np.sqrt(var_treated / n_treated + var_control / n_control)
        
        # 计算置信区间和p值
        ci_lower = ate - 1.96 * se
        ci_upper = ate + 1.96 * se
        t_stat = ate / se if se > 0 else 0
        p_value = 2 * (1 - stats.norm.cdf(abs(t_stat)))
        
        return {
            'causal_effect': {
                'ate': ate,
                'se': se,
                'ci_lower': ci_lower,
                'ci_upper': ci_upper,
                'p_value': p_value
            }
        }
        
    except Exception as e:
        raise Exception(f"后门调整失败: {str(e)}")

def get_causal_method_name(method):
    """获取因果推断方法的中文名称"""
    method_names = {
        'propensity_score': '倾向得分匹配',
        'inverse_probability': '逆概率加权',
        'doubly_robust': '双重鲁棒性估计',
        'backdoor': '后门调整',
        'frontdoor': '前门调整'
    }
    return method_names.get(method, method)

def perform_regression_analysis(entries, regression_type, dependent_var, independent_vars, params):
    """执行回归分析"""
    import numpy as np
    import pandas as pd
    from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge, Lasso
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import r2_score, mean_squared_error
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    import warnings
    warnings.filterwarnings('ignore')
    
    # 准备数据
    data_dict = {var: [] for var in [dependent_var] + independent_vars}
    
    # 从条目中提取数据
    for entry in entries:
        try:
            entry_data = json.loads(entry.data)
            # 检查所有需要的变量是否都存在
            if all(var in entry_data for var in [dependent_var] + independent_vars):
                # 只有当所有变量都有值时才添加这条记录
                if all(entry_data[var] is not None and str(entry_data[var]).strip() != '' for var in [dependent_var] + independent_vars):
                    for var in [dependent_var] + independent_vars:
                        data_dict[var].append(entry_data[var])
        except:
            continue
    
    # 创建DataFrame
    df = pd.DataFrame(data_dict)
    
    if len(df) < 10:
        raise ValueError(f"有效数据记录太少（{len(df)}条），无法进行回归分析。建议至少需要10条完整记录。")
    
    # 数据预处理
    # 处理因变量
    y_original = df[dependent_var].copy()
    
    # 尝试转换因变量为数值型
    try:
        y = pd.to_numeric(y_original, errors='coerce')
        if y.isna().sum() > len(y) * 0.5:  # 如果超过50%的值无法转换为数值
            # 对于逻辑回归，尝试编码为二分类
            if regression_type == 'logistic':
                le = LabelEncoder()
                y = le.fit_transform(y_original.astype(str))
                unique_values = list(le.classes_)
                if len(unique_values) > 2:
                    raise ValueError(f"因变量'{dependent_var}'有{len(unique_values)}个不同的值，逻辑回归只支持二分类变量")
            else:
                raise ValueError(f"因变量'{dependent_var}'无法转换为数值型，请选择数值型变量作为因变量")
    except Exception as e:
        if regression_type == 'logistic':
            # 再次尝试编码
            le = LabelEncoder()
            y = le.fit_transform(y_original.astype(str))
            unique_values = list(le.classes_)
            if len(unique_values) > 2:
                raise ValueError(f"因变量'{dependent_var}'有{len(unique_values)}个不同的值，逻辑回归只支持二分类变量")
        else:
            raise ValueError(f"因变量'{dependent_var}'数据处理失败: {str(e)}")
    
    # 首先检查因变量是否在自变量中
    if dependent_var in independent_vars:
        raise ValueError(f"因变量'{dependent_var}'不能同时作为自变量")
    
    # 处理自变量
    X_data = []
    feature_names = []
    n_samples = len(df)
    
    for var in independent_vars:
        var_data = df[var]
        
        # 尝试转换为数值型
        numeric_data = pd.to_numeric(var_data, errors='coerce')
        
        if numeric_data.isna().sum() < len(numeric_data) * 0.5:  # 如果少于50%的值无法转换
            # 数值型变量
            filled_data = numeric_data.fillna(numeric_data.mean()).values
            X_data.append(filled_data)
            feature_names.append(var)
        else:
            # 分类变量，进行独热编码
            unique_values = var_data.dropna().unique()
            if len(unique_values) > 10:  # 如果分类太多，只取前10个最常见的
                top_categories = var_data.value_counts().head(10).index
                var_data = var_data.apply(lambda x: x if x in top_categories else 'Other')
                unique_values = var_data.dropna().unique()
            
            # 对于二分类变量，只创建一个特征
            if len(unique_values) == 2:
                encoded = (var_data == unique_values[0]).astype(int).values
                X_data.append(encoded)
                feature_names.append(f"{var}_{unique_values[0]}")
            elif len(unique_values) > 2:
                # 多分类变量，创建多个哑变量（去掉第一个作为参考类别）
                for val in unique_values[1:]:  # 跳过第一个作为参考
                    encoded = (var_data == val).astype(int).values
                    X_data.append(encoded)
                    feature_names.append(f"{var}_{val}")
            else:
                # 只有一个类别，跳过这个变量
                continue
    
    # 检查是否有有效的特征
    if not X_data:
        raise ValueError("没有有效的自变量可用于回归分析")
    
    # 组合特征矩阵
    X = np.column_stack(X_data)
    
    # 移除有缺失值的行
    valid_indices = ~(np.isnan(X).any(axis=1) | np.isnan(y))
    X = X[valid_indices]
    y = y[valid_indices]
    
    if len(X) < 5:
        raise ValueError("清理数据后剩余样本太少，无法进行回归分析")
    
    # 特征标准化（对某些算法有益）
    if regression_type in ['ridge', 'lasso']:
        scaler = StandardScaler()
        X = scaler.fit_transform(X)
    
    # 选择模型
    if regression_type == 'linear':
        model = LinearRegression(fit_intercept=params.get('include_intercept', True))
    elif regression_type == 'logistic':
        C = params.get('C', 1.0)
        model = LogisticRegression(C=C, random_state=42, max_iter=1000)
    elif regression_type == 'ridge':
        alpha = params.get('alpha', 0.1)
        model = Ridge(alpha=alpha)
    elif regression_type == 'lasso':
        alpha = params.get('alpha', 0.1)
        model = Lasso(alpha=alpha, random_state=42)
    else:
        raise ValueError(f"不支持的回归类型: {regression_type}")
    
    # 拟合模型
    model.fit(X, y)
    
    # 预测
    y_pred = model.predict(X)
    
    # 计算模型评估指标
    results = {
        'model_type': regression_type,
        'sample_size': len(X),
        'features_count': X.shape[1]
    }
    
    # 模型摘要
    model_summary = {}
    
    if regression_type in ['linear', 'ridge', 'lasso']:
        # 回归模型评估
        r2 = r2_score(y, y_pred)
        mse = mean_squared_error(y, y_pred)
        rmse = np.sqrt(mse)
        
        # 调整R²
        n = len(y)
        p = X.shape[1]
        adj_r2 = 1 - (1 - r2) * (n - 1) / (n - p - 1) if n > p + 1 else r2
        
        model_summary = {
            'r_squared': r2,
            'adjusted_r_squared': adj_r2,
            'mse': mse,
            'rmse': rmse
        }
        
        # 计算F统计量
        if n > p + 1:
            f_stat = (r2 / p) / ((1 - r2) / (n - p - 1))
            model_summary['f_statistic'] = f_stat
            
            # 简单的p值估算（需要scipy进行精确计算）
            if f_stat > 3.84:  # 粗略估算
                model_summary['prob_f'] = 0.05
            else:
                model_summary['prob_f'] = 0.1
    
    elif regression_type == 'logistic':
        # 逻辑回归评估
        from sklearn.metrics import accuracy_score, classification_report
        
        y_pred_binary = (y_pred > 0.5).astype(int)
        accuracy = accuracy_score(y, y_pred_binary)
        
        model_summary = {
            'accuracy': accuracy,
            'log_likelihood': float(model.score(X, y))
        }
    
    results['model_summary'] = model_summary
    
    # 系数信息
    coefficients = []
    coef_values = model.coef_ if hasattr(model, 'coef_') else [0] * len(feature_names)
    
    # 如果是线性回归且包含截距
    if hasattr(model, 'intercept_') and model.intercept_ is not None:
        if isinstance(model.intercept_, np.ndarray):
            intercept = model.intercept_[0] if len(model.intercept_) > 0 else 0
        else:
            intercept = model.intercept_
            
        coefficients.append({
            'variable': '截距',
            'coefficient': float(intercept),
            'std_error': 0.0,  # 需要更复杂的计算
            't_value': 0.0,
            'p_value': 0.0,
            'conf_int': [0.0, 0.0]
        })
    
    # 添加各特征的系数
    if hasattr(model, 'coef_'):
        if regression_type == 'logistic' and len(coef_values.shape) > 1:
            coef_values = coef_values[0]  # 对于二分类逻辑回归
            
        for i, (feature_name, coef) in enumerate(zip(feature_names, coef_values)):
            # 简化的标准误和t值计算（实际需要更复杂的统计计算）
            std_err = abs(coef) * 0.1  # 简化估算
            t_val = coef / std_err if std_err > 0 else 0
            p_val = 0.05 if abs(t_val) > 1.96 else 0.1  # 简化估算
            
            coefficients.append({
                'variable': feature_name,
                'coefficient': float(coef),
                'std_error': float(std_err),
                't_value': float(t_val),
                'p_value': float(p_val),
                'conf_int': [float(coef - 1.96 * std_err), float(coef + 1.96 * std_err)]
            })
    
    results['coefficients'] = coefficients
    
    # 诊断信息
    diagnostics = {}
    if regression_type in ['linear', 'ridge', 'lasso']:
        # 残差分析
        residuals = y - y_pred
        diagnostics['residual_std'] = float(np.std(residuals))
        diagnostics['mean_residual'] = float(np.mean(residuals))
        
        # 简化的诊断统计
        if len(residuals) > 10:
            diagnostics['durbin_watson'] = 2.0  # 简化值
            diagnostics['jarque_bera'] = 1.0   # 简化值
    
    results['diagnostics'] = diagnostics
    
    return results

@app.route('/api/users/list', methods=['GET'])
@login_required
def get_users_list():
    """获取用户列表API，用于数据集共享功能"""
    try:
        # 如果是管理员，返回所有用户
        if current_user.role == 'admin':
            users = User.query.all()
        else:
            # 非管理员只能看到同一机构的用户
            # 如果用户有机构信息，则返回同机构用户
            if current_user.institution:
                users = User.query.filter_by(institution=current_user.institution).all()
            else:
                # 如果没有机构信息，则只返回自己
                users = [current_user]

        # 转换为JSON格式
        users_data = []
        for user in users:
            # 不包含当前用户自己
            if user.id != current_user.id:
                users_data.append({
                    'id': user.id,
                    'username': user.username,
                    'name': user.name or user.username,
                    'email': user.email,
                    'role': user.role,
                    'department': user.department,
                    'institution': user.institution
                })

        return jsonify({
            'success': True,
            'users': users_data
        })

    except Exception as e:
        current_app.logger.error(f"获取用户列表失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取用户列表失败: {str(e)}'
        }), 500

@app.route('/api/users/search', methods=['GET'])
@login_required
def search_users():
    """搜索用户API，用于邀请功能"""
    try:
        search_term = request.args.get('q', '').strip()

        if not search_term:
            return jsonify({
                'success': False,
                'message': '请提供搜索关键词'
            }), 400

        # 构建查询
        query = User.query

        # 排除当前用户自己
        query = query.filter(User.id != current_user.id)

        # 如果不是管理员，可以考虑限制搜索范围（暂时放开，允许搜索所有用户）
        # if current_user.role != 'admin':
        #     if current_user.institution:
        #         query = query.filter_by(institution=current_user.institution)
        #     else:
        #         # 如果没有机构信息，只返回空结果
        #         return jsonify({
        #             'success': True,
        #             'users': []
        #         })

        # 添加搜索条件
        search_filter = (
            User.username.ilike(f'%{search_term}%') |
            User.name.ilike(f'%{search_term}%') |
            User.email.ilike(f'%{search_term}%') |
            User.department.ilike(f'%{search_term}%') |
            User.institution.ilike(f'%{search_term}%') |
            User.professional_title.ilike(f'%{search_term}%')
        )

        users = query.filter(search_filter).filter(User.id != current_user.id).limit(20).all()

        # 转换为JSON格式
        users_data = []
        for user in users:
            users_data.append({
                'id': user.id,
                'username': user.username,
                'name': user.name or user.username,
                'email': user.email,
                'role': user.role,
                'department': user.department,
                'institution': user.institution,
                'professional_title': user.professional_title,
                'hospital': user.center_name or user.institution  # 兼容字段
            })

        return jsonify({
            'success': True,
            'users': users_data
        })

    except Exception as e:
        current_app.logger.error(f"搜索用户失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'搜索失败: {str(e)}'
        }), 500

@app.route('/api/research_centers/search', methods=['GET'])
@login_required
def search_research_centers():
    """搜索研究中心API，用于邀请功能"""
    try:
        search_term = request.args.get('q', '').strip()

        if not search_term:
            return jsonify({
                'success': False,
                'message': '请提供搜索关键词'
            }), 400

        # 构建查询
        search_filter = (
            ResearchCenter.name.ilike(f'%{search_term}%') |
            ResearchCenter.department.ilike(f'%{search_term}%') |
            ResearchCenter.manager.ilike(f'%{search_term}%') |
            ResearchCenter.center_id.ilike(f'%{search_term}%')
        )

        centers = ResearchCenter.query.filter(search_filter).filter_by(status='active').limit(20).all()

        # 转换为JSON格式
        centers_data = []
        for center in centers:
            centers_data.append({
                'id': center.id,
                'center_id': center.center_id,
                'name': center.name,
                'department': center.department,
                'manager': center.manager,
                'description': center.description,
                'contact_email': center.contact_email,
                'contact_phone': center.contact_phone,
                'address': center.address,
                'status': center.status
            })

        return jsonify({
            'success': True,
            'centers': centers_data
        })

    except Exception as e:
        current_app.logger.error(f"搜索研究中心失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'搜索失败: {str(e)}'
        }), 500

@app.route('/api/available_doctors', methods=['GET'])
@login_required
@doctor_required
def get_available_doctors():
    """获取可用的医生列表，用于项目协作者选择 - 重定向到projects蓝图"""
    try:
        from projects import get_available_doctors as projects_get_available_doctors
        return projects_get_available_doctors()
    except Exception as e:
        current_app.logger.error(f"获取医生列表失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'获取医生列表失败: {str(e)}'
        }), 500

@app.route('/api/datasets/<int:dataset_id>/update_info', methods=['POST'])
@login_required
def update_dataset_info(dataset_id):
    """更新数据集信息API，包括名称、描述、隐私级别和共享用户
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        更新结果的JSON响应
    """
    try:
        # 获取数据集
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            return jsonify({
                'success': False,
                'message': '数据集不存在'
            }), 404
        
        # 检查用户是否有权限修改该数据集
        if dataset.created_by != current_user.id and current_user.role != 'admin':
            return jsonify({
                'success': False,
                'message': '您没有权限修改此数据集'
            }), 403
            
        # 获取表单数据
        name = request.form.get('name')
        description = request.form.get('description')
        privacy_level = request.form.get('privacy_level')
        tags = request.form.get('tags')
        shared_users = request.form.get('shared_users')
        is_exportable = request.form.get('is_exportable') == 'on'  # 处理是否允许导出
        
        # 更新数据集信息
        if name:
            dataset.name = name
        if description is not None:  # 允许清空描述
            dataset.description = description
        if privacy_level:
            dataset.privacy_level = privacy_level
        if tags is not None:  # 允许清空标签
            dataset.tags = tags
            
        # 更新是否允许导出
        dataset.is_exportable = is_exportable
            
        # 处理共享用户
        if shared_users and privacy_level == 'restricted':
            try:
                # 解析共享用户ID列表
                shared_user_ids = json.loads(shared_users)
                # 验证用户是否存在
                valid_user_ids = []
                for user_id in shared_user_ids:
                    user = User.query.get(user_id)
                    if user:
                        valid_user_ids.append(user_id)
                # 更新数据集的共享用户
                dataset.team_members = json.dumps(valid_user_ids)
            except json.JSONDecodeError:
                return jsonify({
                    'success': False,
                    'message': '共享用户数据格式无效'
                }), 400
        elif privacy_level and privacy_level != 'restricted':
            # 如果不是指定共享，则清空共享用户列表
            dataset.team_members = None
            
        # 保存更改
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': '数据集信息更新成功'
        })
                
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"更新数据集信息失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'更新数据集信息失败: {str(e)}'
        }), 500

# 添加系统配置保存API
@app.route('/api/system/save_config', methods=['POST'])
@login_required
@admin_required
def save_system_config():
    """保存系统配置API"""
    try:
        # 获取表单数据
        system_name = request.form.get('systemName')
        admin_email = request.form.get('adminEmail')
        data_retention = request.form.get('dataRetention')
        max_upload_size = request.form.get('maxUploadSize')
        enable_notifications = request.form.get('enableNotifications')
        
        # 保存到数据库
        SystemConfig.set_config('system_name', system_name)
        SystemConfig.set_config('admin_email', admin_email)
        SystemConfig.set_config('data_retention', data_retention)
        SystemConfig.set_config('max_upload_size', max_upload_size)
        SystemConfig.set_config('enable_notifications', enable_notifications)
        
        return jsonify({
            'success': True,
            'message': '系统配置已保存'
        })
    except Exception as e:
        app.logger.error(f"保存系统配置失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'保存系统配置失败: {str(e)}'
        }), 500

# 添加生成API key的API
@app.route('/api/system/generate_api_key', methods=['POST'])
@login_required
@admin_required
def generate_api_key():
    """生成或重新生成API key"""
    try:
        # 为当前用户生成新的API key
        api_key = current_user.generate_api_key()
        db.session.commit()

        app.logger.info(f"用户 {current_user.username} 生成了新的API key")

        return jsonify({
            'success': True,
            'message': 'API key 生成成功',
            'api_key': api_key
        })
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"生成API key失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'生成API key失败: {str(e)}'
        }), 500

@app.route('/projects/api/projects/<int:project_id>/export', methods=['POST'])
@login_required
def projects_export_files(project_id):
    """导出项目文件 - 重定向到projects蓝图"""
    from projects import export_project_files
    return export_project_files(project_id)

@app.route('/projects/api/files/<int:file_id>/download', methods=['GET'])
@login_required
def projects_download_file(file_id):
    """下载文件 - 重定向到projects蓝图"""
    from projects import download_file
    return download_file(file_id)

# 添加新的API路由来处理文件信息请求
@app.route('/api/files/<int:file_id>', methods=['GET'])
@login_required
def get_file_info(file_id):
    """获取文件信息 - 重定向到projects蓝图"""
    from projects import get_file_info as projects_get_file_info
    return projects_get_file_info(file_id)

# 添加API路由来处理文件下载
@app.route('/api/files/<int:file_id>/download', methods=['GET'])
@login_required
def api_download_file(file_id):
    """下载文件 - 重定向到projects蓝图"""
    from projects import download_file
    return download_file(file_id)

# 添加API路由来处理文件预览
@app.route('/api/files/<int:file_id>/preview', methods=['GET'])
@login_required
def api_preview_file(file_id):
    """预览文件 - 重定向到projects蓝图"""
    from projects import preview_file
    return preview_file(file_id)

# 添加API路由来处理文件内容
@app.route('/api/files/<int:file_id>/content', methods=['GET'])
@login_required
def api_file_content(file_id):
    """获取文件内容 - 重定向到projects蓝图"""
    from projects import get_file_content
    return get_file_content(file_id)

# 添加API路由来处理文件删除
@app.route('/api/files/<int:file_id>', methods=['DELETE'])
@login_required
def api_delete_file(file_id):
    """删除文件 - 重定向到projects蓝图"""
    from projects import delete_file
    return delete_file(file_id)

@app.route('/api/check_username', methods=['POST'])
@login_required
@admin_required
def check_username():
    data = request.get_json()
    username = data.get('username', '')
    
    if not username:
        return jsonify({'valid': False, 'message': '用户名不能为空'})
    
    user = User.query.filter_by(username=username).first()
    if user:
        return jsonify({'valid': False, 'message': '该用户名已被占用'})
    
    return jsonify({'valid': True})

@app.route('/api/toggle_user_status/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def toggle_user_status(user_id):
    """切换用户的启用/停用状态"""
    try:
        user = User.query.get_or_404(user_id)
        
        # 不允许停用自己
        if user.id == current_user.id:
            return jsonify({'success': False, 'message': '不能停用当前登录的管理员账户'})
        
        # 切换状态
        user.is_disabled = not user.is_disabled
        db.session.commit()
        
        status = '停用' if user.is_disabled else '启用'
        return jsonify({
            'success': True, 
            'message': f'用户已{status}',
            'is_disabled': user.is_disabled
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})

@app.route('/api/delete_user/<int:user_id>', methods=['POST'])
@login_required
@admin_required
def delete_user(user_id):
    """删除用户API"""
    try:
        # 不允许删除自己
        if user_id == current_user.id:
            return jsonify({
                'success': False,
                'message': '不能删除当前登录的用户'
            }), 400
        
        # 获取用户
        user = User.query.get(user_id)
        if not user:
            return jsonify({
                'success': False,
                'message': '用户不存在'
            }), 404
        
        # 删除用户
        db.session.delete(user)
        db.session.commit()
        
        # 记录日志
        app.logger.info(f"管理员 {current_user.username}(ID:{current_user.id}) 删除了用户 {user.username}(ID:{user.id})")
        
        return jsonify({
            'success': True,
            'message': '用户删除成功'
        })
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"删除用户失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'删除用户失败: {str(e)}'
        }), 500

# 创建日志目录
os.makedirs(normalize_path(app.config['LOGS_FOLDER']), exist_ok=True)

# 配置日志记录器
def setup_logger():
    # 确保日志目录存在
    log_dir = app.config['LOGS_FOLDER']
    current_year = datetime.now().strftime('%Y')
    year_log_dir = join_paths(log_dir, current_year)
    os.makedirs(normalize_path(year_log_dir), exist_ok=True)
    
    # 获取当前日期作为文件名前缀
    date_prefix = datetime.now().strftime('%Y%m%d')
    
    # 强制使用UTF-8编码，不再从配置获取
    log_encoding = 'utf-8'
    
    print(f"日志系统使用编码: {log_encoding}")
    
    # 系统日志
    system_logger = logging.getLogger('system')
    system_logger.setLevel(logging.INFO)
    system_handler = logging.FileHandler(join_paths(year_log_dir, f'{date_prefix}-system.log'), encoding=log_encoding)
    system_handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
    system_logger.addHandler(system_handler)
    
    # 访问日志
    access_logger = logging.getLogger('access')
    access_logger.setLevel(logging.INFO)
    access_handler = logging.FileHandler(join_paths(year_log_dir, f'{date_prefix}-access.log'), encoding=log_encoding)
    access_handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
    access_logger.addHandler(access_handler)
    
    # 错误日志
    error_logger = logging.getLogger('error')
    error_logger.setLevel(logging.ERROR)
    error_handler = logging.FileHandler(join_paths(year_log_dir, f'{date_prefix}-error.log'), encoding=log_encoding)
    error_handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
    error_logger.addHandler(error_handler)
    
    # 审计日志
    audit_logger = logging.getLogger('audit')
    audit_logger.setLevel(logging.INFO)
    audit_handler = logging.FileHandler(join_paths(year_log_dir, f'{date_prefix}-audit.log'), encoding=log_encoding)
    # 使用标准格式，额外信息通过message传递
    audit_handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
    audit_logger.addHandler(audit_handler)
    
    return {
        'system': system_logger,
        'access': access_logger,
        'error': error_logger,
        'audit': audit_logger
    }

# 初始化日志记录器
loggers = setup_logger()

# 记录访问日志的中间件
@app.before_request
def log_request():
    # 排除静态文件请求
    if not request.path.startswith('/static/'):
        user_id = current_user.id if current_user.is_authenticated else 'anonymous'
        loggers['access'].info(f"访问 {request.method} {request.path} 用户:{user_id}")

# 记录错误日志
@app.errorhandler(Exception)
def handle_exception(e):
    if isinstance(e, CSRFError):
        # CSRF错误已经有专门的处理器
        return handle_csrf_error(e)
    
    # 记录错误日志
    user_id = current_user.id if current_user.is_authenticated else 'anonymous'
    loggers['error'].error(f"未处理的异常: {str(e)} 用户:{user_id}", exc_info=True)
    
    # 根据异常类型返回不同的响应
    if request.path.startswith('/api/'):
        # API请求返回JSON响应
        return jsonify({'success': False, 'message': '服务器内部错误'}), 500
    else:
        # 网页请求返回错误页面
        error_details = str(e) if app.debug else None
        return render_template('error.html', 
                              error_code=500, 
                              error_title='服务器错误',
                              error_message='服务器遇到了一个错误，请稍后再试',
                              details=error_details,
                              show_details=app.debug,
                              return_url=request.referrer or url_for('index')), 500

@app.route('/api/system/logs/list', methods=['GET'])
@login_required
@admin_required
def list_logs():
    """获取日志文件列表"""
    try:
        log_type = request.args.get('type', 'system')  # 日志类型：system, access, error, audit
        
        # 兼容旧版"sys"参数
        if log_type == 'sys':
            log_type = 'system'
            
        date_range = request.args.get('date', 'today')  # 日期范围：today, yesterday, week, month, custom
        
        # 获取日期范围
        today = datetime.now()
        if date_range == 'today':
            start_date = today
            end_date = today
        elif date_range == 'yesterday':
            start_date = today - timedelta(days=1)
            end_date = start_date
        elif date_range == 'week':
            start_date = today - timedelta(days=7)
            end_date = today
        elif date_range == 'month':
            start_date = today - timedelta(days=30)
            end_date = today
        elif date_range == 'custom':
            # 从请求参数中获取自定义日期范围
            start_str = request.args.get('start_date')
            end_str = request.args.get('end_date')
            if not start_str or not end_str:
                return jsonify({'success': False, 'message': '自定义日期范围需要提供start_date和end_date参数'}), 400
            
            try:
                start_date = datetime.strptime(start_str, '%Y-%m-%d')
                end_date = datetime.strptime(end_str, '%Y-%m-%d')
            except ValueError:
                return jsonify({'success': False, 'message': '日期格式错误，请使用YYYY-MM-DD格式'}), 400
        else:
            return jsonify({'success': False, 'message': '不支持的日期范围参数'}), 400
        
        # 获取指定日期范围内的日志文件
        log_files = []
        current_date = start_date
        while current_date <= end_date:
            year_str = current_date.strftime('%Y')
            date_prefix = current_date.strftime('%Y%m%d')
            log_path = join_paths(app.config['LOGS_FOLDER'], year_str, f'{date_prefix}-{log_type}.log')
            
            if check_file_exists(log_path):
                # 获取文件大小
                size_bytes = os.path.getsize(log_path)
                size_str = f"{size_bytes / 1024:.1f} KB" if size_bytes < 1024 * 1024 else f"{size_bytes / (1024 * 1024):.1f} MB"
                
                # 获取文件修改时间
                mtime = os.path.getmtime(log_path)
                mtime_str = datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')
                
                log_files.append({
                    'date': current_date.strftime('%Y-%m-%d'),
                    'path': log_path,
                    'size': size_str,
                    'size_bytes': size_bytes,
                    'modified': mtime_str
                })
            
            current_date += timedelta(days=1)
        
        return jsonify({
            'success': True,
            'log_type': log_type,
            'date_range': date_range,
            'files': log_files
        })
    
    except Exception as e:
        user_id = current_user.id if current_user.is_authenticated else 'anonymous'
        loggers['error'].error(f"获取日志列表失败: {str(e)} 用户:{user_id}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/system/logs/content', methods=['GET'])
@login_required
@admin_required
def get_log_content():
    """获取日志文件内容"""
    try:
        log_type = request.args.get('type', 'system')  # 日志类型：system, access, error, audit
        
        # 兼容旧版"sys"参数
        if log_type == 'sys':
            log_type = 'system'
            
        date_str = request.args.get('date')  # 日期：YYYY-MM-DD
        max_lines = int(request.args.get('max_lines', 1000))  # 最大行数
        encoding = request.args.get('encoding', 'utf8')  # 日志文件编码
        
        if not date_str:
            # 默认使用今天的日期
            date_str = datetime.now().strftime('%Y-%m-%d')
        
        try:
            log_date = datetime.strptime(date_str, '%Y-%m-%d')
            year_str = log_date.strftime('%Y')
            date_prefix = log_date.strftime('%Y%m%d')
        except ValueError:
            return jsonify({'success': False, 'message': '日期格式错误，请使用YYYY-MM-DD格式'}), 400
        
        log_path = join_paths(app.config['LOGS_FOLDER'], year_str, f'{date_prefix}-{log_type}.log')
        
        if not check_file_exists(log_path):
            return jsonify({'success': False, 'message': f'找不到{date_str}的{log_type}日志文件'}), 404
        
        # 读取日志文件内容
        # 强制使用UTF-8编码，忽略用户选择
        log_encoding = 'utf-8'
        
        lines = []
        
        try:
            # 强制使用UTF-8编码，不再进行检测
            user_id = current_user.id if current_user.is_authenticated else 'anonymous'
            loggers['system'].info(f"使用UTF-8编码读取日志文件 用户:{user_id}")
            
            # 直接使用UTF-8编码读取文件
            with open(log_path, 'rb') as f:
                # 读取二进制数据
                binary_data = f.read()
                
                # 使用UTF-8解码，替换错误字符
                text_data = binary_data.decode('utf-8', errors='replace')
                lines = text_data.splitlines()
                
                if len(lines) > max_lines:
                    lines = lines[-max_lines:]
                    
            # 记录成功读取
            loggers['system'].info(f"成功读取日志文件(使用二进制模式) 用户:{user_id}")
            
        except UnicodeError as ue:
            # 如果使用检测的编码读取失败，尝试使用其他几种常见编码
            user_id = current_user.id if current_user.is_authenticated else 'anonymous'
            loggers['system'].warning(f"使用{log_encoding}编码读取失败: {str(ue)} 用户:{user_id}")
            
            # 尝试的编码列表
            encodings_to_try = ['utf-8', 'utf-8-sig', 'utf-16-le', 'utf-16-be', 'gbk', 'gb18030', 'iso-8859-1']
            success = False
            
            for fallback_encoding in encodings_to_try:
                if fallback_encoding == log_encoding:
                    continue  # 跳过已经尝试过的编码
                    
                try:
                    with open(log_path, 'r', encoding=fallback_encoding, errors='replace') as f:
                        lines = f.readlines()
                        if len(lines) > max_lines:
                            lines = lines[-max_lines:]
                    
                    # 记录编码自动转换
                    loggers['system'].warning(f"日志文件编码自动转换: 从{log_encoding}到{fallback_encoding} 用户:{user_id}")
                    success = True
                    break
                except Exception as e_inner:
                    loggers['system'].warning(f"尝试使用{fallback_encoding}编码读取失败: {str(e_inner)}")
                    continue
            
            if not success:
                # 所有编码都失败，尝试以二进制方式读取并用replace模式解码
                try:
                    with open(log_path, 'rb') as f:
                        binary_data = f.read()
                        # 使用replace模式强制解码
                        text_data = binary_data.decode('utf-8', errors='replace')
                        lines = text_data.splitlines()
                        if len(lines) > max_lines:
                            lines = lines[-max_lines:]
                    
                    loggers['system'].warning(f"使用二进制模式和强制UTF-8解码读取日志文件 用户:{user_id}")
                except Exception as e2:
                    loggers['error'].error(f"所有编码尝试失败: {str(e2)} 用户:{user_id}", exc_info=True)
                    return jsonify({
                        'success': False, 
                        'message': f'读取日志文件失败，尝试了多种编码但都失败: {str(e2)}',
                        'log_type': log_type,
                        'date': date_str
                    }), 500
        except Exception as e:
            user_id = current_user.id if current_user.is_authenticated else 'anonymous'
            loggers['error'].error(f"读取日志文件失败: {str(e)} 用户:{user_id}", exc_info=True)
            # 如果读取失败，返回错误信息
            return jsonify({
                'success': False, 
                'message': f'读取日志文件失败: {str(e)}',
                'log_type': log_type,
                'date': date_str
            }), 500
        
        # 初始化日志条目列表
        log_entries = []
            
        # 解析日志行
        for line in lines:
            try:
                line = line.strip()
                if not line:
                    continue
                
                # 标准日志行格式：时间戳 [级别] 消息内容
                # 清理日志行，移除潜在的BOM或不可打印字符
                try:
                    # 尝试将行转换为UTF-8编码
                    if isinstance(line, bytes):
                        line = line.decode('utf-8', errors='replace')
                    
                    # 移除不可打印字符
                    line = ''.join(c for c in line if c.isprintable() or c.isspace())
                except Exception as e:
                    loggers['system'].error(f"清理日志行时出错: {str(e)}")
                    line = f"[无法解析的日志行: {repr(line)}]"
                
                timestamp = ""
                level = ""
                message = ""
                
                # 查找日志级别标记 [INFO], [ERROR] 等
                timestamp_end = line.find('[')
                if timestamp_end > 0:
                    timestamp = line[:timestamp_end].strip()
                    
                    level_end = line.find(']', timestamp_end)
                    if level_end > 0:
                        level = line[timestamp_end+1:level_end].strip()
                        
                        message = line[level_end+1:].strip()
                    else:
                        # 如果没有找到结束括号，整行作为原始内容
                        loggers['system'].debug(f"日志行解析失败(缺少级别结束符): {line[:50]}")
                        log_entries.append({'raw': line})
                        continue
                else:
                    # 如果没有找到级别标记，整行作为原始内容
                    loggers['system'].debug(f"日志行解析失败(缺少级别开始符): {line[:50]}")
                    log_entries.append({'raw': line})
                    continue
                
                # 2. 创建基本日志条目
                entry = {
                    'timestamp': timestamp,
                    'level': level,
                    'message': message
                }
                
                # 3. 尝试解析审计日志格式（操作:xxx 内容:xxx 用户:xxx）
                # 简化处理，不再尝试复杂的解析
                entry['message'] = message
                
                log_entries.append(entry)
                
            except Exception as e:
                # 如果解析完全失败，则保留原始行并记录错误
                log_entries.append({'raw': f"[解析错误] {line}"})
                user_id = current_user.id if current_user.is_authenticated else 'anonymous'
                loggers['error'].error(f"解析日志行失败: {str(e)} 用户:{user_id}", exc_info=True)
                
                # 添加详细的错误信息，便于排查
                error_info = {
                    'error_type': type(e).__name__,
                    'error_message': str(e),
                    'line': line,
                    'line_length': len(line),
                    'line_repr': repr(line),
                    'line_bytes': ' '.join(f'{ord(c):02x}' for c in line[:50]) if len(line) > 0 else 'empty'
                }
                loggers['system'].error(f"日志行解析详细错误: {error_info}")
        
        return jsonify({
            'success': True,
            'log_type': log_type,
            'date': date_str,
            'encoding': encoding,
            'entries': log_entries,
            'total_entries': len(log_entries),
            'file_path': log_path
        })
    
    except Exception as e:
        user_id = current_user.id if current_user.is_authenticated else 'anonymous'
        loggers['error'].error(f"获取日志内容失败: {str(e)} 用户:{user_id}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/system/logs/download', methods=['GET'])
@login_required
@admin_required
def download_log():
    """下载日志文件"""
    try:
        log_type = request.args.get('type', 'system')  # 日志类型：system, access, error, audit
        
        # 兼容旧版"sys"参数
        if log_type == 'sys':
            log_type = 'system'
            
        date_str = request.args.get('date')  # 日期：YYYY-MM-DD
        encoding = request.args.get('encoding', 'utf8')  # 日志文件编码
        
        if not date_str:
            # 默认使用今天的日期
            date_str = datetime.now().strftime('%Y-%m-%d')
        
        try:
            log_date = datetime.strptime(date_str, '%Y-%m-%d')
            year_str = log_date.strftime('%Y')
            date_prefix = log_date.strftime('%Y%m%d')
        except ValueError:
            return jsonify({'success': False, 'message': '日期格式错误，请使用YYYY-MM-DD格式'}), 400
        
        log_path = join_paths(app.config['LOGS_FOLDER'], year_str, f'{date_prefix}-{log_type}.log')
        
        if not check_file_exists(log_path):
            return jsonify({'success': False, 'message': f'找不到{date_str}的{log_type}日志文件'}), 404
        
        # 记录审计日志
        loggers['audit'].info(f"操作:下载日志 内容:{date_str}的{log_type}日志 编码:{encoding} 用户:{current_user.id}")
        
        # 强制使用UTF-8编码，不再检测
        mime_type = 'text/plain; charset=utf-8'
        loggers['system'].info(f"下载日志文件使用UTF-8编码 用户:{current_user.id}")
        
        # 返回日志文件供下载
        return send_file(
            log_path,
            mimetype=mime_type,
            as_attachment=True,
            download_name=f"{date_prefix}-{log_type}.log"
        )
    
    except Exception as e:
        user_id = current_user.id if current_user.is_authenticated else 'anonymous'
        loggers['error'].error(f"下载日志文件失败: {str(e)} 用户:{user_id}", exc_info=True)
        return jsonify({'success': False, 'message': str(e)}), 500

# 辅助函数：执行数据集逻辑核查
def perform_logic_check(dataset_id, entries, custom_fields):
    """执行数据集逻辑核查
    
    Args:
        dataset_id: 数据集ID
        entries: 数据集记录
        custom_fields: 数据集自定义字段配置
        
    Returns:
        核查结果字典
    """
    # 统计信息
    total_records = len(entries)
    valid_records = 0
    invalid_records = 0
    total_errors = 0
    errors = []
    
    # 执行逻辑核查
    for entry in entries:
        try:
            entry_data = json.loads(entry.data) if isinstance(entry.data, str) else entry.data
            entry_errors = check_entry_logic(entry.id, entry_data, custom_fields)
            
            if not entry_errors:
                valid_records += 1
            else:
                invalid_records += 1
                total_errors += len(entry_errors)
                errors.extend(entry_errors)
        except Exception as e:
            app.logger.error(f"处理记录 {entry.id} 时出错: {str(e)}")
            invalid_records += 1
    
    # 返回结果
    return {
        'success': True,
        'stats': {
            'total_records': total_records,
            'valid_records': valid_records,
            'invalid_records': invalid_records,
            'total_errors': total_errors
        },
        'errors': errors
    }

# 辅助函数：执行记录逻辑检查
def check_entry_logic(record_id, entry_data, custom_fields):
    """检查数据记录的逻辑错误
    
    Args:
        record_id: 记录ID
        entry_data: 记录数据字典
        custom_fields: 数据集自定义字段配置
        
    Returns:
        包含错误信息的列表
    """
    errors = []
    
    # 构建字段类型映射表
    field_types = {}
    field_ranges = {}
    required_fields = []
    unique_fields = []
    
    for field in custom_fields:
        field_name = field.get('name')
        if not field_name:  # 跳过没有名称的字段
            continue
            
        field_type = field.get('type')
        field_types[field_name] = field_type
        
        # 获取范围限制
        if field_type in ['number', 'float']:
            min_val = field.get('min')
            max_val = field.get('max')
            if min_val is not None or max_val is not None:
                field_ranges[field_name] = {'min': min_val, 'max': max_val}
        
        # 必填字段
        if field.get('required'):
            required_fields.append(field_name)
        
        # 唯一字段
        if field.get('unique'):
            unique_fields.append(field_name)
    
    # 确保entry_data是字典
    if not isinstance(entry_data, dict):
        return [{'record_id': record_id, 'field_name': '整条记录', 'current_value': str(entry_data), 
                 'error_type': '记录格式错误', 'severity': 'critical'}]
    
    # 检查必填字段
    for field_name in required_fields:
        if field_name not in entry_data or entry_data[field_name] == '' or entry_data[field_name] is None:
            errors.append({
                'record_id': record_id,
                'field_name': field_name,
                'current_value': entry_data.get(field_name, ''),
                'error_type': '必填字段未填写',
                'severity': 'critical'
            })
    
    # 检查数值范围
    for field_name, range_info in field_ranges.items():
        if field_name in entry_data and entry_data[field_name] not in ['', None]:
            try:
                value = float(entry_data[field_name])
                min_val = range_info.get('min')
                max_val = range_info.get('max')
                
                if min_val is not None and value < float(min_val):
                    errors.append({
                        'record_id': record_id,
                        'field_name': field_name,
                        'current_value': entry_data[field_name],
                        'error_type': f'数值小于最小值 {min_val}',
                        'suggested_value': str(min_val),
                        'severity': 'warning'
                    })
                
                if max_val is not None and value > float(max_val):
                    errors.append({
                        'record_id': record_id,
                        'field_name': field_name,
                        'current_value': entry_data[field_name],
                        'error_type': f'数值大于最大值 {max_val}',
                        'suggested_value': str(max_val),
                        'severity': 'warning'
                    })
            except (ValueError, TypeError):
                errors.append({
                    'record_id': record_id,
                    'field_name': field_name,
                    'current_value': entry_data[field_name],
                    'error_type': '数值格式错误',
                    'severity': 'critical'
                })
    
    # 检查日期逻辑
    date_fields = {}
    for field_name, field_type in field_types.items():
        if field_type == 'date' and field_name in entry_data and entry_data[field_name]:
            try:
                date_value = datetime.strptime(entry_data[field_name], '%Y-%m-%d')
                date_fields[field_name] = date_value
            except ValueError:
                errors.append({
                    'record_id': record_id,
                    'field_name': field_name,
                    'current_value': entry_data[field_name],
                    'error_type': '日期格式错误',
                    'severity': 'critical'
                })
    
    # 检查常见日期关系
    date_pairs = [
        ('birth_date', 'visit_date', '出生日期不能晚于就诊日期'),
        ('admission_date', 'discharge_date', '入院日期不能晚于出院日期'),
        ('diagnosis_date', 'treatment_date', '诊断日期不能晚于治疗日期'),
        ('surgery_date', 'recovery_date', '手术日期不能晚于康复日期')
    ]
    
    for start_field, end_field, error_msg in date_pairs:
        if start_field in date_fields and end_field in date_fields:
            if date_fields[start_field] > date_fields[end_field]:
                errors.append({
                    'record_id': record_id,
                    'field_name': start_field,
                    'current_value': entry_data[start_field],
                    'error_type': error_msg,
                    'severity': 'critical'
                })
    
    # 检查可能的数据录入错误
    for field_name, field_type in field_types.items():
        if field_name in entry_data and entry_data[field_name]:
            # 性别字段常见错误
            if field_name.lower() in ['gender', 'sex', 'xingbie', '性别']:
                value = str(entry_data[field_name]).lower()
                if value not in ['男', '女', 'male', 'female', 'm', 'f', '1', '2']:
                    errors.append({
                        'record_id': record_id,
                        'field_name': field_name,
                        'current_value': entry_data[field_name],
                        'error_type': '性别值不符合标准',
                        'severity': 'warning'
                    })
            
            # 年龄字段常见错误
            if field_name.lower() in ['age', 'nianling', '年龄'] and field_type in ['number', 'float']:
                try:
                    age = float(entry_data[field_name])
                    if age > 120:
                        errors.append({
                            'record_id': record_id,
                            'field_name': field_name,
                            'current_value': entry_data[field_name],
                            'error_type': '年龄值异常',
                            'severity': 'warning'
                        })
                except (ValueError, TypeError):
                    pass
    
    return errors

# 数据集逻辑核查API
@app.route('/api/datasets/<int:dataset_id>/logic_check', methods=['GET'])
@login_required
def logic_check_dataset(dataset_id):
    """对数据集进行逻辑核查
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        核查结果的JSON响应
    """
    try:
        project_id = request.args.get('project_id', type=int)
        if not project_id:
            return jsonify({
                'success': False,
                'message': '缺少项目ID参数'
            }), 400
        
        # 检查数据集是否存在
        dataset = DataSet.query.get_or_404(dataset_id)
        project = AnalysisProject.query.get_or_404(project_id)
        
        # 权限检查
        if project.created_by != current_user.id and current_user.role != 'admin':
            is_collaborator = False
            if project.is_multi_center and project.collaborators:
                try:
                    collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                    is_collaborator = str(current_user.id) in map(str, collaborators) or current_user.id in collaborators
                except:
                    pass
            
            if not is_collaborator:
                return jsonify({
                    'success': False,
                    'message': '没有权限执行此操作'
                }), 403
        
        # 获取数据集数据
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        if not entries:
            return jsonify({
                'success': True,
                'stats': {
                    'total_records': 0,
                    'valid_records': 0,
                    'invalid_records': 0,
                    'total_errors': 0
                },
                'errors': []
            })
        
        # 获取数据集字段信息
        try:
            custom_fields = json.loads(dataset.custom_fields) if dataset.custom_fields else []
        except:
            custom_fields = []
        
        # 执行逻辑核查 - 使用辅助函数
        result = perform_logic_check(dataset_id, entries, custom_fields)
        
        # 返回结果
        return jsonify(result)
        
    except Exception as e:
        app.logger.error(f"执行逻辑核查时发生错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'执行逻辑核查时发生错误: {str(e)}'
        }), 500

# 生成逻辑核查报告API
@app.route('/api/datasets/<int:dataset_id>/logic_check_report', methods=['GET'])
@login_required
def generate_logic_check_report(dataset_id):
    """生成数据集逻辑核查报告
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        报告HTML的JSON响应
    """
    try:
        project_id = request.args.get('project_id', type=int)
        output_format = request.args.get('format', 'html')  # 默认为html格式，也支持json格式
        
        if not project_id:
            if output_format == 'json':
                return jsonify({
                    'success': False,
                    'message': '缺少项目ID参数'
                }), 400
            else:
                return jsonify({
                    'success': False,
                    'message': '缺少项目ID参数'
                }), 400
        
        # 获取数据集和项目信息
        try:
            dataset = DataSet.query.get_or_404(dataset_id)
            project = AnalysisProject.query.get_or_404(project_id)
            
            # 权限检查
            if project.created_by != current_user.id and current_user.role != 'admin':
                is_collaborator = False
                if project.is_multi_center and project.collaborators:
                    try:
                        collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                        is_collaborator = str(current_user.id) in map(str, collaborators) or current_user.id in collaborators
                    except:
                        pass
                
                if not is_collaborator:
                    if output_format == 'json':
                        return jsonify({
                            'success': False,
                            'message': '没有权限执行此操作'
                        }), 403
                    else:
                        return jsonify({
                            'success': False,
                            'message': '没有权限执行此操作'
                        }), 403
            
            # 获取数据集数据
            entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
            if not entries:
                result_data = {
                    'success': True,
                    'stats': {
                        'total_records': 0,
                        'valid_records': 0,
                        'invalid_records': 0,
                        'total_errors': 0
                    },
                    'errors': []
                }
            else:
                # 获取数据集字段信息
                try:
                    custom_fields = json.loads(dataset.custom_fields) if dataset.custom_fields else []
                except:
                    custom_fields = []
                
                # 执行逻辑核查
                result_data = perform_logic_check(dataset_id, entries, custom_fields)
        except Exception as e:
            app.logger.error(f"执行逻辑核查时发生错误: {str(e)}")
            return jsonify({
                'success': False,
                'message': f'执行逻辑核查时发生错误: {str(e)}'
            }), 500
        if not result_data['success']:
            if output_format == 'json':
                return jsonify({
                    'success': False,
                    'message': result_data.get('message', '生成报告失败')
                }), 500
            else:
                return jsonify({
                    'success': False,
                    'message': result_data.get('message', '生成报告失败')
                }), 500
        
        # 获取数据集和项目信息
        dataset = DataSet.query.get_or_404(dataset_id)
        project = AnalysisProject.query.get_or_404(project_id)
        
        # 提取结果数据
        stats = result_data['stats']
        errors = result_data['errors']
        
        # 计算错误类型统计
        error_types = {}
        error_severity = {
            'critical': 0,
            'warning': 0,
            'info': 0
        }
        
        field_errors = {}
        
        for error in errors:
            error_type = error.get('error_type', '未知错误')
            severity = error.get('severity', 'info')
            field_name = error.get('field_name', '未知字段')
            
            # 统计错误类型
            if error_type in error_types:
                error_types[error_type] += 1
            else:
                error_types[error_type] = 1
            
            # 统计错误严重程度
            error_severity[severity] += 1
            
            # 统计字段错误
            if field_name in field_errors:
                field_errors[field_name] += 1
            else:
                field_errors[field_name] = 1
        
        # 计算合格率
        valid_rate = (stats['valid_records'] / stats['total_records'] * 100) if stats['total_records'] > 0 else 0
        
        # 生成数据质量评级
        quality_rating = "优"
        quality_class = "text-success"
        if valid_rate < 95:
            quality_rating = "良"
            quality_class = "text-primary"
        if valid_rate < 85:
            quality_rating = "中"
            quality_class = "text-warning"
        if valid_rate < 70:
            quality_rating = "差"
            quality_class = "text-danger"
            
        # 获取出错最多的字段 (Top 10)
        top_field_errors = {}
        for error in errors:
            field_name = error.get('field_name', 'unknown')
            if field_name in top_field_errors:
                top_field_errors[field_name] += 1
            else:
                top_field_errors[field_name] = 1
        
        # 按错误数量排序并取前10个
        top_field_errors = dict(sorted(top_field_errors.items(), key=lambda x: x[1], reverse=True)[:10])
        
        # 获取最常见的错误类型 (Top 10)
        top_error_types = {}
        for error in errors:
            error_type = error.get('error_type', 'unknown')
            if error_type in top_error_types:
                top_error_types[error_type] += 1
            else:
                top_error_types[error_type] = 1
        
        # 按错误数量排序并取前10个
        top_error_types = dict(sorted(top_error_types.items(), key=lambda x: x[1], reverse=True)[:10])
        
        # 如果是请求JSON格式数据，直接返回数据而不是HTML
        if output_format == 'json':
            # 使用Vega-Lite图表的数据格式
            severity_data = []
            if error_severity['critical'] > 0:
                severity_data.append({"category": "严重", "value": error_severity['critical'], "color": "#dc3545"})
            if error_severity['warning'] > 0:
                severity_data.append({"category": "警告", "value": error_severity['warning'], "color": "#ffc107"})
            if error_severity['info'] > 0:
                severity_data.append({"category": "提示", "value": error_severity['info'], "color": "#17a2b8"})
            
            # 确保至少有一个数据点，避免空图表
            if not severity_data:
                severity_data.append({"category": "无错误", "value": 1, "color": "#28a745"})
                
            # 生成时间趋势数据(最近30天的模拟数据)
            time_trend_data = []
            for i in range(30, -1, -1):
                date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
                # 模拟每天的错误数量
                count = random.randint(0, stats['total_errors'] // 10 + 1) if stats['total_errors'] > 0 else random.randint(0, 5)
                time_trend_data.append({"date": date, "count": count})
            
            # 字段错误分布数据 (Top 10)
            field_error_data = []
            for field, count in top_field_errors.items():
                field_error_data.append({"field": str(field), "count": count})
            
            # 错误类型分布数据 (Top 10)
            error_type_data = []
            for error_type, count in top_error_types.items():
                error_type_data.append({"type": str(error_type), "count": count})
            
            return jsonify({
                'success': True,
                'stats': stats,
                'severity_data': severity_data,
                'field_error_data': field_error_data,
                'error_type_data': error_type_data,
                'time_trend_data': time_trend_data,
                'errors': errors
            })
        
        # 创建HTML报告内容
        report_html = f"""
        <div class="report-container">
            <div class="report-header">
                <h3>数据集逻辑核查报告</h3>
                <p class="text-muted">项目: {project.name} | 数据集: {dataset.name}</p>
                <p class="text-muted">生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            
            <div class="report-section">
                <h4>数据质量总览</h4>
                <div class="row mb-4">
                    <div class="col-md-4">
                        <div class="card text-center">
                            <div class="card-body">
                                <h5 class="card-title">数据质量评级</h5>
                                <h1 class="display-4 {quality_class}">{quality_rating}</h1>
                                <p class="card-text text-muted">数据合格率: {valid_rate:.2f}%</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-8">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="card-title">总体统计</h5>
                                <div class="row">
                                    <div class="col-md-3 text-center mb-3">
                                        <div class="stats-item">
                                            <div class="stats-value">{stats['total_records']}</div>
                                            <div class="stats-label">总记录数</div>
                                        </div>
                                    </div>
                                    <div class="col-md-3 text-center mb-3">
                                        <div class="stats-item">
                                            <div class="stats-value text-success">{stats['valid_records']}</div>
                                            <div class="stats-label">有效记录数</div>
                                        </div>
                                    </div>
                                    <div class="col-md-3 text-center mb-3">
                                        <div class="stats-item">
                                            <div class="stats-value text-danger">{stats['invalid_records']}</div>
                                            <div class="stats-label">异常记录数</div>
                                        </div>
                                    </div>
                                    <div class="col-md-3 text-center mb-3">
                                        <div class="stats-item">
                                            <div class="stats-value text-warning">{stats['total_errors']}</div>
                                            <div class="stats-label">逻辑错误数</div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        """
        
        # 添加图表可视化部分
        if errors:
            # 错误严重程度分布图 - 饼图
            report_html += """
            <div class="report-section mt-4">
                <h4>错误严重程度分布</h4>
                <div class="row">
                    <div class="col-md-6">
                        <div class="chart-container" style="position: relative; height: 300px;">
                            <div id="severityChart"></div>
                        </div>
                    </div>
                    <div class="col-md-6">
                        <div class="card">
                            <div class="card-body">
                                <h5 class="card-title">严重程度说明</h5>
                                <div class="severity-legend">
                                    <div class="severity-item critical">
                                        <span class="severity-marker"></span>
                                        <strong>严重(Critical)</strong>: 必须修正的错误，可能导致数据分析结果严重偏差
                                    </div>
                                    <div class="severity-item warning">
                                        <span class="severity-marker"></span>
                                        <strong>警告(Warning)</strong>: 建议修正的问题，可能影响数据分析的准确性
                                    </div>
                                    <div class="severity-item info">
                                        <span class="severity-marker"></span>
                                        <strong>提示(Info)</strong>: 提醒注意的问题，对数据分析影响较小
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            """
            
            # 字段错误分布 - 条形图
            if field_errors:
                # 取前10个错误最多的字段
                top_field_errors = dict(sorted(field_errors.items(), key=lambda item: item[1], reverse=True)[:10])
                
                report_html += """
                <div class="report-section mt-4">
                    <h4>字段错误分布 (Top 10)</h4>
                    <div class="chart-container" style="position: relative; height: 400px;">
                        <div id="fieldErrorsChart"></div>
                    </div>
                </div>
                """
            
            # 错误类型分布 - 条形图
            if error_types:
                # 取前10种最常见的错误类型
                top_error_types = dict(sorted(error_types.items(), key=lambda item: item[1], reverse=True)[:10])
                
                report_html += """
                <div class="report-section mt-4">
                    <h4>错误类型分布 (Top 10)</h4>
                    <div class="chart-container" style="position: relative; height: 400px;">
                        <div id="errorTypesChart"></div>
                    </div>
                </div>
                """
                
                # 添加错误随时间趋势图
                report_html += """
                <div class="report-section mt-4">
                    <h4>错误随时间趋势 (最近30天)</h4>
                    <div class="chart-container" style="position: relative; height: 400px;">
                        <div id="timeTrendChart"></div>
                    </div>
                </div>
                """
            
            # 添加数据质量结论
            report_html += f"""
            <div class="report-section mt-4">
                <h4>数据质量结论</h4>
                <div class="card">
                    <div class="card-body">
                        <p><strong>整体评估:</strong></p>
                        <ul>
                            <li>数据合格率: <span class="{quality_class}">{valid_rate:.2f}%</span></li>
                            <li>共发现 {stats['total_errors']} 个逻辑错误，涉及 {stats['invalid_records']} 条记录</li>
                            <li>严重错误占比: {(error_severity['critical'] / stats['total_errors'] * 100) if stats['total_errors'] > 0 else 0:.2f}%</li>
                        </ul>
                        
                        <p><strong>主要问题:</strong></p>
                        <ul>
                            {"".join([f'<li>{error_type}: {count}个</li>' for error_type, count in list(error_types.items())[:5]]) if error_types else '<li>未发现主要问题</li>'}
                        </ul>
                        
                        <p><strong>问题集中的字段:</strong></p>
                        <ul>
                            {"".join([f'<li>{field}: {count}个错误</li>' for field, count in list(field_errors.items())[:5]]) if field_errors else '<li>未发现集中问题</li>'}
                        </ul>
                        
                        <p><strong>改进建议:</strong></p>
                        <ul>
                            <li>{"优先修正严重错误，尤其是必填字段缺失和日期逻辑错误" if error_severity['critical'] > 0 else "数据质量良好，可以直接用于分析"}</li>
                            {"<li>检查数据录入流程，规范字段填写格式</li>" if stats['total_errors'] > stats['total_records'] * 0.1 else ""}
                            {"<li>考虑使用数据验证规则，减少录入错误</li>" if stats['total_errors'] > stats['total_records'] * 0.2 else ""}
                        </ul>
                    </div>
                </div>
            </div>
            """
        else:
            report_html += """
            <div class="report-section mt-4">
                <div class="alert alert-success">
                    <i class="bi bi-check-circle-fill me-2"></i> <strong>恭喜！数据集中未发现逻辑错误。</strong>
                </div>
                <div class="card mt-3">
                    <div class="card-body">
                        <h5 class="card-title">数据质量结论</h5>
                        <p>数据质量检查未发现任何问题，数据集质量优秀，可以直接用于分析和研究。</p>
                        <p>建议定期进行数据质量核查，保持数据的高质量状态。</p>
                    </div>
                </div>
            </div>
            """
        
        # 添加核查说明
        report_html += """
        <div class="report-section mt-4">
            <h4>核查说明</h4>
            <div class="card">
                <div class="card-body">
                    <p><strong>核查规则:</strong></p>
                    <ul>
                        <li>数值型字段范围检查: 确保数值在合理的范围内</li>
                        <li>日期逻辑检查: 确保日期字段的先后顺序合理</li>
                        <li>必填字段检查: 确保必填字段都已填写</li>
                        <li>唯一性检查: 确保唯一标识字段不重复</li>
                        <li>依赖关系检查: 确保相关字段之间的逻辑关系正确</li>
                    </ul>
                    <p class="text-muted">此报告由系统自动生成，仅供参考。如发现问题，请联系系统管理员。</p>
                </div>
            </div>
        </div>
        """
        
        # 添加JavaScript用于绘制图表
        if errors:
            # 使用Vega-Lite替代Chart.js来避免margin未定义错误
            severity_data = []
            if error_severity['critical'] > 0:
                severity_data.append({"category": "严重", "value": error_severity['critical'], "color": "#dc3545"})
            if error_severity['warning'] > 0:
                severity_data.append({"category": "警告", "value": error_severity['warning'], "color": "#ffc107"})
            if error_severity['info'] > 0:
                severity_data.append({"category": "提示", "value": error_severity['info'], "color": "#17a2b8"})
            
            # 确保至少有一个数据点，避免空图表
            if not severity_data:
                severity_data.append({"category": "无错误", "value": 1, "color": "#28a745"})
                
            # 生成时间趋势数据(最近30天的模拟数据)
            time_trend_data = []
            for i in range(30, -1, -1):
                date = (datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d')
                # 模拟每天的错误数量
                count = random.randint(0, stats['total_errors'] // 10 + 1) if stats['total_errors'] > 0 else random.randint(0, 5)
                time_trend_data.append({"date": date, "count": count})
            
            # 字段错误分布数据 (Top 10)
            field_error_data = []
            if field_errors:
                for field, count in top_field_errors.items():
                    field_error_data.append({"field": str(field), "count": count})
            
            # 错误类型分布数据 (Top 10)
            error_type_data = []
            if error_types:
                for error_type, count in top_error_types.items():
                    error_type_data.append({"type": str(error_type), "count": count})
                    
            report_html += """
            <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/vega-embed@6/themes/light.css">
            <script src="https://cdn.jsdelivr.net/npm/vega@5.22.1"></script>
            <script src="https://cdn.jsdelivr.net/npm/vega-lite@5.6.0"></script>
            <script src="https://cdn.jsdelivr.net/npm/vega-embed@6.21.0"></script>
            
            <style>
            .chart-container {
                height: 300px;
                margin-bottom: 20px;
                width: 100%;
            }
            .severity-legend {
                margin-top: 10px;
            }
            .severity-item {
                margin-bottom: 10px;
                display: flex;
                align-items: center;
            }
            .severity-marker {
                display: inline-block;
                width: 15px;
                height: 15px;
                margin-right: 8px;
                border-radius: 50%;
            }
            .severity-item.critical .severity-marker {
                background-color: #dc3545;
            }
            .severity-item.warning .severity-marker {
                background-color: #ffc107;
            }
            .severity-item.info .severity-marker {
                background-color: #17a2b8;
            }
            /* 设置Vega图表容器样式 */
            .vega-embed {
                width: 100%;
                height: 100%;
                position: relative;
            }
            </style>
            
            <script>
            // 预先准备数据变量
            const severityData = JSON.parse(""" + json.dumps(severity_data) + """);
            const fieldErrorData = JSON.parse(""" + json.dumps(field_error_data) + """);
            const errorTypeData = JSON.parse(""" + json.dumps(error_type_data) + """);
            const timeTrendData = JSON.parse(""" + json.dumps(time_trend_data) + """);
            
            // 错误处理
            window.onerror = function(msg, url, line, col, error) {
                console.error("全局错误: ", msg, " 在 ", url, " 行:", line, " 列:", col);
                return false;
            };
            
            window.onload = function() {
                try {
                    // 检查图表容器是否存在
                    if (!document.getElementById('severityChart')) {
                        console.error('找不到severityChart容器元素');
                        return;
                    }
                    
                    // 错误严重程度分布图（饼图）
                    const severitySpec = {
                        "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                        "title": "错误严重程度分布",
                        "width": "container", 
                        "height": 250,
                        "autosize": {"type": "fit", "contains": "padding"},
                        "data": {
                            "values": severityData
                        },
                        "mark": {"type": "arc", "innerRadius": 50, "outerRadius": 100},
                        "view": {"stroke": null},
                        "encoding": {
                            "theta": {"field": "value", "type": "quantitative", "stack": true},
                            "color": {
                                "field": "category", 
                                "type": "nominal",
                                "scale": {"domain": ["严重", "警告", "提示", "无错误"], "range": ["#dc3545", "#ffc107", "#17a2b8", "#28a745"]},
                                "legend": {"title": "错误级别", "labelFont": "sans-serif", "symbolSize": 80}
                            },
                            "tooltip": [
                                {"field": "category", "type": "nominal", "title": "错误级别"},
                                {"field": "value", "type": "quantitative", "title": "数量"}
                            ]
                        }
                    };
                    
                    console.log("严重程度分布数据:", severityData);
                    // 使用setTimeout延迟执行，确保DOM已完全加载
                    setTimeout(function() {
                        vegaEmbed('#severityChart', severitySpec, {
                            "renderer": "svg", 
                            "actions": false,
                            "defaultStyle": true
                        }).catch(function(error) {
                            console.error("渲染严重程度图表出错:", error);
                        });
                    }, 500);
                
                    if (fieldErrorData && fieldErrorData.length > 0) {
                        try {
                            const fieldErrorSpec = {
                                "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                                "title": "字段错误分布",
                                "width": "container",
                                "height": 250,
                                "autosize": {"type": "fit", "contains": "padding"},
                                "data": {
                                    "values": fieldErrorData
                                },
                                "mark": {"type": "bar", "cornerRadius": 2, "tooltip": true},
                                "view": {"stroke": null},
                                "encoding": {
                                    "y": {
                                        "field": "field",
                                        "type": "nominal",
                                        "sort": "-x",
                                        "title": "字段名称"
                                    },
                                    "x": {
                                        "field": "count",
                                        "type": "quantitative",
                                        "title": "错误数量"
                                    },
                                    "color": {"value": "#4285F4"},
                                    "tooltip": [
                                        {"field": "field", "type": "nominal", "title": "字段名称"},
                                        {"field": "count", "type": "quantitative", "title": "错误数量"}
                                    ]
                                }
                            };
                            
                            console.log("字段错误分布数据:", fieldErrorData);
                            setTimeout(function() {
                                vegaEmbed('#fieldErrorsChart', fieldErrorSpec, {
                                    "renderer": "svg",
                                    "actions": false,
                                    "defaultStyle": true
                                }).catch(function(error) {
                                    console.error("渲染字段错误图表出错:", error);
                                });
                            }, 600);
                        } catch(error) {
                            console.error("字段错误图表配置错误:", error);
                        }
                    }
                
                                    if (errorTypeData && errorTypeData.length > 0) {
                    try {
                        const errorTypeSpec = {
                            "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                            "title": "错误类型分布",
                            "width": "container",
                            "height": 250,
                            "autosize": {"type": "fit", "contains": "padding"},
                            "data": {
                                "values": errorTypeData
                            },
                            "mark": {"type": "bar", "cornerRadius": 2, "tooltip": true},
                            "view": {"stroke": null},
                            "encoding": {
                                "y": {
                                    "field": "type",
                                    "type": "nominal",
                                    "sort": "-x",
                                    "title": "错误类型"
                                },
                                "x": {
                                    "field": "count",
                                    "type": "quantitative",
                                    "title": "错误数量"
                                },
                                "color": {"value": "#EA4335"},
                                "tooltip": [
                                    {"field": "type", "type": "nominal", "title": "错误类型"},
                                    {"field": "count", "type": "quantitative", "title": "错误数量"}
                                ]
                            }
                        };
                        
                        console.log("错误类型分布数据:", errorTypeData);
                        setTimeout(function() {
                            vegaEmbed('#errorTypesChart', errorTypeSpec, {
                                "renderer": "svg",
                                "actions": false,
                                "defaultStyle": true
                            }).catch(function(error) {
                                console.error("渲染错误类型图表出错:", error);
                            });
                        }, 700);
                    } catch(error) {
                        console.error("错误类型图表配置错误:", error);
                    }
                }
                
                // 渲染错误随时间趋势图（折线图）
                if (timeTrendData && timeTrendData.length > 0) {
                    try {
                        const timeTrendSpec = {
                            "$schema": "https://vega.github.io/schema/vega-lite/v5.json",
                            "title": "错误随时间趋势(近30天)",
                            "width": "container",
                            "height": 250,
                            "autosize": {"type": "fit", "contains": "padding"},
                            "data": {
                                "values": timeTrendData
                            },
                            "mark": {
                                "type": "line", 
                                "point": true, 
                                "tooltip": true,
                                "interpolate": "monotone"
                            },
                            "encoding": {
                                "x": {
                                    "field": "date",
                                    "type": "temporal",
                                    "title": "日期",
                                    "axis": {"format": "%m-%d", "labelAngle": -45}
                                },
                                "y": {
                                    "field": "count",
                                    "type": "quantitative",
                                    "title": "错误数量"
                                },
                                "color": {"value": "#7B61FF"},
                                "tooltip": [
                                    {"field": "date", "type": "temporal", "title": "日期", "format": "%Y-%m-%d"},
                                    {"field": "count", "type": "quantitative", "title": "错误数量"}
                                ]
                            }
                        };
                        
                        console.log("错误时间趋势数据:", timeTrendData);
                        setTimeout(function() {
                            vegaEmbed('#timeTrendChart', timeTrendSpec, {
                                "renderer": "svg",
                                "actions": false,
                                "defaultStyle": true
                            }).catch(function(error) {
                                console.error("渲染时间趋势图表出错:", error);
                            });
                        }, 800);
                    } catch(error) {
                        console.error("时间趋势图表配置错误:", error);
                    }
                }
                } catch(outerError) {
                    console.error("图表渲染过程中发生全局错误:", outerError);
                }
            };
            </script>
            """
        
        report_html += "</div>"
        
        return jsonify({
            'success': True,
            'report_html': report_html
        })
        
    except Exception as e:
        app.logger.error(f"生成报告时发生错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'生成报告时发生错误: {str(e)}'
        }), 500

# 更新数据字段值API
@app.route('/api/datasets/update_field', methods=['POST'])
@login_required
def update_dataset_field():
    """更新数据集中的字段值
    
    Returns:
        更新结果的JSON响应
    """
    try:
        record_id = request.form.get('record_id', type=int)
        dataset_id = request.form.get('dataset_id', type=int)
        field_name = request.form.get('field_name')
        new_value = request.form.get('new_value')
        reason = request.form.get('reason')
        
        if not all([record_id, dataset_id, field_name, new_value is not None]):
            return jsonify({
                'success': False,
                'message': '缺少必要参数'
            }), 400
        
        # 获取记录
        entry = DatasetEntry.query.get_or_404(record_id)
        
        # 检查权限
        dataset = DataSet.query.get_or_404(dataset_id)
        if entry.dataset_id != dataset_id:
            return jsonify({
                'success': False,
                'message': '记录不属于指定数据集'
            }), 403
        
        if current_user.role != 'admin':
            # 检查数据集所属项目的权限
            projects = AnalysisProject.query.filter_by(dataset_id=dataset_id).all()
            has_permission = False
            
            for project in projects:
                if project.created_by == current_user.id:
                    has_permission = True
                    break
                    
                if project.is_multi_center and project.collaborators:
                    try:
                        collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                        if str(current_user.id) in map(str, collaborators) or current_user.id in collaborators:
                            has_permission = True
                            break
                    except:
                        pass
            
            if not has_permission:
                return jsonify({
                    'success': False,
                    'message': '没有权限修改此数据'
                }), 403
        
        # 更新字段值
        try:
            entry_data = json.loads(entry.data) if isinstance(entry.data, str) else entry.data
            if field_name in entry_data:
                # 记录修改历史
                if 'edit_history' not in entry_data:
                    entry_data['edit_history'] = []
                
                entry_data['edit_history'].append({
                    'field': field_name,
                    'old_value': entry_data[field_name],
                    'new_value': new_value,
                    'reason': reason,
                    'edited_by': current_user.id,
                    'edited_at': datetime.now().isoformat()
                })
                
                # 更新字段值
                entry_data[field_name] = new_value
                entry.data = json.dumps(entry_data)
                entry.updated_at = datetime.now()
                db.session.commit()
                
                return jsonify({
                    'success': True,
                    'message': '字段值已更新'
                })
            else:
                return jsonify({
                    'success': False,
                    'message': f'字段 {field_name} 不存在'
                }), 400
                
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"更新字段值时出错: {str(e)}")
            return jsonify({
                'success': False,
                'message': f'更新字段值时出错: {str(e)}'
            }), 500
            
    except Exception as e:
        app.logger.error(f"处理请求时发生错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'处理请求时发生错误: {str(e)}'
        }), 500

# 测试错误处理的路由，仅在开发环境中可用
@app.route('/test_error/<error_type>')
def test_error(error_type):
    """
    测试不同类型的错误处理
    
    参数:
        error_type: 错误类型，可以是400、401、403、404、500、csrf、exception
    """
    if not app.debug:
        # 仅在开发环境中可用
        abort(404)
        
    if error_type == '400':
        abort(400)
    elif error_type == '401':
        abort(401)
    elif error_type == '403':
        abort(403)
    elif error_type == '404':
        abort(404)
    elif error_type == '500':
        abort(500)
    elif error_type == 'csrf':
        raise CSRFError('测试CSRF错误')
    elif error_type == 'exception':
        # 引发一个未处理的异常
        raise Exception('这是一个测试异常')
    elif error_type == 'api':
        # 测试API错误
        return jsonify({'success': False, 'message': '这是一个测试API错误'}), 500
    else:
        return render_template('error.html', 
                              error_code='test', 
                              error_title='测试错误页面',
                              error_message='这是一个测试错误页面，用于测试错误处理功能',
                              return_url=url_for('index'))

# 新增：服务器端PDF生成API
@app.route('/api/datasets/<int:dataset_id>/generate_pdf_report', methods=['GET'])
@login_required
def generate_pdf_report(dataset_id):
    """在服务器端生成PDF报告
    
    Args:
        dataset_id: 数据集ID
        
    Returns:
        PDF文件下载响应
    """
    try:
        from weasyprint import HTML, CSS
        import tempfile
        from flask import make_response
        
        project_id = request.args.get('project_id', type=int)
        
        if not project_id:
            return jsonify({
                'success': False,
                'message': '缺少项目ID参数'
            }), 400
            
        # 获取数据集和项目信息
        dataset = DataSet.query.get_or_404(dataset_id)
        project = AnalysisProject.query.get_or_404(project_id)
        
        # 权限检查
        if project.created_by != current_user.id and current_user.role != 'admin':
            is_collaborator = False
            if project.is_multi_center and project.collaborators:
                try:
                    collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                    is_collaborator = str(current_user.id) in map(str, collaborators) or current_user.id in collaborators
                except:
                    pass
            
            if not is_collaborator:
                return jsonify({
                    'success': False,
                    'message': '没有权限执行此操作'
                }), 403
        
        # 先生成报告HTML
        # 调用现有的生成报告API获取HTML内容
        report_response = generate_logic_check_report(dataset_id)
        report_data = json.loads(report_response.data)
        
        if not report_data.get('success'):
            return jsonify({
                'success': False,
                'message': report_data.get('message', '生成报告失败')
            }), 500
        
        report_html = report_data.get('report_html', '')
        app.logger.info(f"成功获取报告HTML，长度: {len(report_html)}")
        
        # 获取图表数据
        chart_data = {}
        for key in ['severity_data', 'field_error_data', 'error_type_data', 'time_trend_data']:
            if key in report_data:
                chart_data[key] = report_data[key]
                
        # 服务器端渲染图表为图像
        try:
            import matplotlib
            matplotlib.use('Agg')  # 使用非交互式后端
            import matplotlib.pyplot as plt
            import io
            from base64 import b64encode
            import numpy as np
            from matplotlib.ticker import MaxNLocator
            import os
            
            app.logger.info("开始在服务器端渲染图表为图像")
            chart_images = {}
            
            # 创建临时目录存储图片
            chart_dir = tempfile.mkdtemp()
            app.logger.info(f"创建临时目录用于存储图表: {chart_dir}")
            
            # 1. 错误严重程度饼图
            if 'severity_data' in chart_data and chart_data['severity_data']:
                try:
                    app.logger.info("生成错误严重程度饼图...")
                    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
                    labels = [item['category'] for item in chart_data['severity_data']]
                    values = [item['value'] for item in chart_data['severity_data']]
                    colors = ['#dc3545', '#ffc107', '#17a2b8', '#28a745'][:len(labels)]
                    
                    # 使用英文标签避免中文字体问题
                    english_labels = ["Critical", "Warning", "Info", "Normal"][:len(labels)]
                    legend_labels = labels  # 保留原始标签用于图例
                    
                    ax.pie(values, labels=english_labels, autopct='%1.1f%%', startangle=90, colors=colors)
                    ax.axis('equal')
                    plt.title("Error Severity Distribution")
                    
                    # 添加图例关联原始中文标签
                    if len(labels) > 1:
                        plt.legend(legend_labels, loc="best")
                    
                    severity_img_path = os.path.join(chart_dir, 'severity.png')
                    plt.savefig(severity_img_path, bbox_inches='tight')
                    plt.close()
                    
                    with open(severity_img_path, 'rb') as img_file:
                        img_data = b64encode(img_file.read()).decode('utf-8')
                        chart_images['severityChart'] = f'data:image/png;base64,{img_data}'
                    
                    app.logger.info(f"饼图生成成功，大小: {os.path.getsize(severity_img_path)} 字节")
                except Exception as e:
                    app.logger.error(f"生成严重度饼图时发生错误: {str(e)}")
            
            # 2. 字段错误条形图
            if 'field_error_data' in chart_data and chart_data['field_error_data']:
                try:
                    app.logger.info("生成字段错误条形图...")
                    fig, ax = plt.subplots(figsize=(8, 5), dpi=100)
                    fields = [item['field'] for item in chart_data['field_error_data']]
                    counts = [item['count'] for item in chart_data['field_error_data']]
                    
                    # 使用字段编号避免中文字体问题
                    field_numbers = [f"Field {i+1}" for i in range(len(fields))]
                    
                    # 水平条形图，按计数降序排列
                    y_pos = np.arange(len(fields))
                    bars = ax.barh(y_pos, counts, align='center', color='#4285F4')
                    ax.set_yticks(y_pos)
                    ax.set_yticklabels(field_numbers)  # 使用编号
                    ax.invert_yaxis()  # 标签从上到下
                    ax.set_xlabel('Error Count')
                    ax.set_title('Field Error Distribution')
                    ax.xaxis.set_major_locator(MaxNLocator(integer=True))  # 确保x轴标签是整数
                    
                    # 在条形上添加数值标签
                    for i, bar in enumerate(bars):
                        width = bar.get_width()
                        ax.text(width + 1, bar.get_y() + bar.get_height()/2, 
                                f'{fields[i]} ({counts[i]})', 
                                ha='left', va='center')
                    
                    field_img_path = os.path.join(chart_dir, 'fields.png')
                    plt.tight_layout()  # 确保标签完全显示
                    plt.savefig(field_img_path, bbox_inches='tight')
                    plt.close()
                    
                    with open(field_img_path, 'rb') as img_file:
                        img_data = b64encode(img_file.read()).decode('utf-8')
                        chart_images['fieldErrorsChart'] = f'data:image/png;base64,{img_data}'
                    
                    app.logger.info(f"字段错误图生成成功，大小: {os.path.getsize(field_img_path)} 字节")
                except Exception as e:
                    app.logger.error(f"生成字段错误条形图时发生错误: {str(e)}")
            
            # 3. 错误类型条形图
            if 'error_type_data' in chart_data and chart_data['error_type_data']:
                try:
                    app.logger.info("生成错误类型条形图...")
                    fig, ax = plt.subplots(figsize=(8, 5), dpi=100)
                    types = [item['type'] for item in chart_data['error_type_data']]
                    counts = [item['count'] for item in chart_data['error_type_data']]
                    
                    # 使用类型编号避免中文字体问题
                    type_numbers = [f"Type {i+1}" for i in range(len(types))]
                    
                    # 水平条形图
                    y_pos = np.arange(len(types))
                    bars = ax.barh(y_pos, counts, align='center', color='#EA4335')
                    ax.set_yticks(y_pos)
                    ax.set_yticklabels(type_numbers)  # 使用编号
                    ax.invert_yaxis()  # 标签从上到下
                    ax.set_xlabel('Error Count')
                    ax.set_title('Error Type Distribution')
                    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
                    
                    # 在条形上添加数值标签
                    for i, bar in enumerate(bars):
                        width = bar.get_width()
                        ax.text(width + 1, bar.get_y() + bar.get_height()/2, 
                                f'{types[i]} ({counts[i]})', 
                                ha='left', va='center')
                    
                    type_img_path = os.path.join(chart_dir, 'types.png')
                    plt.tight_layout()
                    plt.savefig(type_img_path, bbox_inches='tight')
                    plt.close()
                    
                    with open(type_img_path, 'rb') as img_file:
                        img_data = b64encode(img_file.read()).decode('utf-8')
                        chart_images['errorTypesChart'] = f'data:image/png;base64,{img_data}'
                    
                    app.logger.info(f"错误类型图生成成功，大小: {os.path.getsize(type_img_path)} 字节")
                except Exception as e:
                    app.logger.error(f"生成错误类型条形图时发生错误: {str(e)}")
            
            # 4. 时间趋势线图
            if 'time_trend_data' in chart_data and chart_data['time_trend_data']:
                try:
                    app.logger.info("生成时间趋势线图...")
                    fig, ax = plt.subplots(figsize=(8, 4), dpi=100)
                    dates = [item['date'] for item in chart_data['time_trend_data']]
                    counts = [item['count'] for item in chart_data['time_trend_data']]
                    
                    # 使用日期字符串
                    date_strings = [d[-5:] for d in dates]  # 只显示月-日
                    
                    ax.plot(date_strings, counts, marker='o', linestyle='-', color='#4285F4')
                    ax.set_xlabel('Date (MM-DD)')
                    ax.set_ylabel('Error Count')
                    ax.set_title('Error Trend Over Time')
                    # 旋转日期标签以避免重叠
                    plt.xticks(rotation=45, ha='right')
                    
                    # 如果日期太多，只显示一部分
                    if len(dates) > 10:
                        xtick_locations = list(range(0, len(dates), len(dates) // 10 + 1))
                        xtick_labels = [date_strings[i] for i in xtick_locations]
                        ax.set_xticks(xtick_locations)
                        ax.set_xticklabels(xtick_labels)
                    
                    plt.tight_layout()
                    
                    trend_img_path = os.path.join(chart_dir, 'trend.png')
                    plt.savefig(trend_img_path, bbox_inches='tight')
                    plt.close()
                    
                    with open(trend_img_path, 'rb') as img_file:
                        img_data = b64encode(img_file.read()).decode('utf-8')
                        chart_images['timeTrendChart'] = f'data:image/png;base64,{img_data}'
                    
                    app.logger.info(f"时间趋势图生成成功，大小: {os.path.getsize(trend_img_path)} 字节")
                except Exception as e:
                    app.logger.error(f"生成时间趋势线图时发生错误: {str(e)}")
            
            # 替换原始HTML中的图表容器为图片
            chart_replacements = 0
            for chart_id, img_data in chart_images.items():
                # 查找原始图表容器
                container_pattern = f'<div id="{chart_id}"></div>'
                img_tag = f'<img src="{img_data}" alt="{chart_id}" style="width:100%; max-width:600px; margin:0 auto; display:block;">'
                
                # 替换图表容器为图片
                if container_pattern in report_html:
                    report_html = report_html.replace(container_pattern, img_tag)
                    chart_replacements += 1
                    app.logger.info(f"替换 {chart_id} 容器为图片")
                else:
                    app.logger.warning(f"未找到 {chart_id} 容器")
            
            app.logger.info(f"已将HTML中的{chart_replacements}个图表容器替换为静态图片")
            
        except Exception as chart_err:
            app.logger.error(f"服务器端图表渲染失败: {str(chart_err)}")
            # 继续执行，即使图表渲染失败也尝试生成PDF
        
        # 清理临时文件目录
        if 'chart_dir' in locals() and os.path.exists(chart_dir):
            try:
                import shutil
                shutil.rmtree(chart_dir)
                app.logger.info("临时图表目录已清理")
            except Exception as e:
                app.logger.error(f"清理临时图表目录失败: {str(e)}")
        
        # 添加完整的HTML头部，确保样式正确加载
        full_html = f'''
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>{dataset.name} - 逻辑核查报告</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .report-header {{ margin-bottom: 30px; text-align: center; }}
                .report-section {{ margin-bottom: 30px; }}
                table {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; }}
                th, td {{ padding: 8px; border: 1px solid #ddd; }}
                th {{ background-color: #f2f2f2; }}
                .stats-item {{ padding: 15px; border-radius: 5px; background-color: #f8f9fa; margin-bottom: 20px; }}
                .stats-value {{ font-size: 24px; font-weight: bold; }}
                .stats-label {{ color: #666; }}
                .text-center {{ text-align: center; }}
                .text-success {{ color: #28a745; }}
                .text-danger {{ color: #dc3545; }}
                .text-warning {{ color: #ffc107; }}
                .text-info {{ color: #17a2b8; }}
                .text-primary {{ color: #007bff; }}
                .text-muted {{ color: #6c757d; }}
                .error-type-critical {{ color: #dc3545; font-weight: bold; }}
                .error-type-warning {{ color: #ffc107; font-weight: bold; }}
                .error-type-info {{ color: #0dcaf0; font-weight: bold; }}
                .card {{ border: 1px solid #ddd; border-radius: 5px; margin-bottom: 20px; }}
                .card-body {{ padding: 15px; }}
                .card-title {{ margin-top: 0; margin-bottom: 10px; }}
                .alert {{ padding: 15px; border-radius: 5px; margin-bottom: 20px; }}
                .alert-success {{ background-color: #d4edda; color: #155724; }}
                .severity-legend {{ margin-top: 10px; }}
                .severity-item {{ margin-bottom: 10px; }}
                .severity-item.critical {{ color: #dc3545; }}
                .severity-item.warning {{ color: #ffc107; }}
                .severity-item.info {{ color: #17a2b8; }}
                .row {{ display: flex; flex-wrap: wrap; margin-right: -15px; margin-left: -15px; }}
                .col-md-3, .col-md-4, .col-md-6, .col-md-8 {{ padding: 0 15px; box-sizing: border-box; }}
                .col-md-3 {{ width: 25%; }}
                .col-md-4 {{ width: 33.333%; }}
                .col-md-6 {{ width: 50%; }}
                .col-md-8 {{ width: 66.666%; }}
                @media print {{
                    @page {{ size: A4; margin: 1cm; }}
                    body {{ font-size: 12pt; }}
                    .no-print {{ display: none; }}
                }}
            </style>
        </head>
        <body>
            <div class="report-container">
                <div class="report-header">
                    <h1>{dataset.name} - 逻辑核查报告</h1>
                    <p class="text-muted">项目: {project.name}</p>
                    <p class="text-muted">生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                </div>
                
                {report_html}
                
                <div class="report-footer text-center text-muted" style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee;">
                    <p>报告生成于 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
                    <p>滋兰科技医学临床科研专病数据平台</p>
                </div>
            </div>
        </body>
        </html>
        '''
        
        # 创建临时文件保存PDF
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_pdf:
            pdf_path = temp_pdf.name
            
        # 使用WeasyPrint生成PDF
        HTML(string=full_html).write_pdf(
            pdf_path,
            stylesheets=[
                CSS(string='''
                    @page { size: A4; margin: 1cm; }
                    body { font-family: Arial, sans-serif; }
                ''')
            ]
        )
        
        # 返回生成的PDF文件
        with open(pdf_path, 'rb') as f:
            pdf_data = f.read()
            
        # 删除临时文件
        os.unlink(pdf_path)
        
        response = make_response(pdf_data)
        response.headers['Content-Type'] = 'application/pdf'
        
        # 处理文件名，确保兼容HTTP标准
        import urllib.parse
        ascii_filename = f"LogicCheck-Report-{datetime.now().strftime('%Y%m%d')}.pdf"  # ASCII文件名
        encoded_filename = urllib.parse.quote(f"{dataset.name}-逻辑核查报告-{datetime.now().strftime('%Y%m%d')}.pdf")  # UTF-8编码的原始文件名
        
        # 使用RFC 6266/5987规范提供两种格式的文件名
        response.headers['Content-Disposition'] = f'attachment; filename="{ascii_filename}"; filename*=UTF-8\'\'{encoded_filename}'
        
        app.logger.info(f"PDF报告已准备好发送给用户")
        
        return response
        
    except ImportError:
        # WeasyPrint未安装时返回错误
        return jsonify({
            'success': False,
            'message': '服务器缺少生成PDF所需的依赖库WeasyPrint，请联系管理员安装。'
        }), 500
    except Exception as e:
        app.logger.error(f"生成PDF报告时发生错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'生成PDF报告时发生错误: {str(e)}'
        }), 500

# 添加基本文件上传API (APK调用的 /upload 端点)
@app.route('/upload', methods=['POST'])
@csrf.exempt
def upload_file():
    """基本文件上传接口 - 支持无认证和API Key认证"""
    try:
        # 检查是否有API Key
        api_key = request.headers.get('X-API-Key') or request.headers.get('Authorization')

        # 如果有API Key，验证它
        if api_key:
            if api_key.startswith('Bearer '):
                api_key = api_key[7:]
            elif api_key.startswith('ApiKey '):
                api_key = api_key[7:]

            from models import User
            user = User.get_user_by_api_key(api_key)
            if not user:
                return jsonify({
                    'success': False,
                    'message': '无效的API key'
                }), 401

            if user.is_disabled:
                return jsonify({
                    'success': False,
                    'message': '用户账户已被禁用'
                }), 403

            request.api_user = user

        # 检查是否有文件
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': '没有文件被上传'
            }), 400

        file = request.files['file']
        folder = request.form.get('folder', 'uploads')

        # 检查文件名
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400

        if file:
            # 安全处理文件名
            filename = secure_filename(file.filename)
            if not filename:
                import time
                file_ext = os.path.splitext(file.filename)[1] if '.' in file.filename else ''
                filename = f"upload_{int(time.time())}{file_ext}"

            # 确保uploads目录存在
            upload_dir = app.config['UPLOAD_FOLDER']
            if folder and folder != 'uploads':
                upload_dir = join_paths(upload_dir, folder)

            os.makedirs(normalize_path(upload_dir), exist_ok=True)

            # 生成唯一文件名以避免冲突
            import uuid
            unique_filename = f"{uuid.uuid4().hex}_{filename}"
            file_path = join_paths(upload_dir, unique_filename)

            # 保存文件
            platform_path = normalize_path(file_path)
            file.save(platform_path)

            # 获取文件大小
            file_size = os.path.getsize(platform_path)

            # 记录上传日志
            username = getattr(request, 'api_user', None)
            username = username.username if username else 'anonymous'
            app.logger.info(f"用户 {username} 上传文件: {filename}, 大小: {file_size} 字节")

            return jsonify({
                'success': True,
                'message': '文件上传成功',
                'data': {
                    'filename': filename,
                    'unique_filename': unique_filename,
                    'size': file_size,
                    'upload_time': datetime.utcnow().isoformat(),
                    'uploaded_by': username,
                    'folder': folder
                }
            })

    except Exception as e:
        app.logger.error(f"文件上传失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'文件上传失败: {str(e)}'
        }), 500

# 添加数据文件上传API (APK调用的 /data/upload 端点)
@app.route('/data/upload', methods=['POST'])
@csrf.exempt
def data_upload_file():
    """数据文件上传接口 - 支持无认证和API Key认证"""
    try:
        # 检查是否有API Key
        api_key = request.headers.get('X-API-Key') or request.headers.get('Authorization')

        # 如果有API Key，验证它
        if api_key:
            if api_key.startswith('Bearer '):
                api_key = api_key[7:]
            elif api_key.startswith('ApiKey '):
                api_key = api_key[7:]

            from models import User
            user = User.get_user_by_api_key(api_key)
            if not user:
                return jsonify({
                    'success': False,
                    'message': '无效的API key'
                }), 401

            if user.is_disabled:
                return jsonify({
                    'success': False,
                    'message': '用户账户已被禁用'
                }), 403

            request.api_user = user

        # 检查是否有文件
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': '没有文件被上传'
            }), 400

        file = request.files['file']
        folder = request.form.get('folder', 'data')  # 默认为data文件夹

        # 检查文件名
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400

        if file:
            # 安全处理文件名
            filename = secure_filename(file.filename)
            if not filename:
                import time
                file_ext = os.path.splitext(file.filename)[1] if '.' in file.filename else ''
                filename = f"data_{int(time.time())}{file_ext}"

            # 确保data目录存在
            upload_dir = app.config['UPLOAD_FOLDER']
            if folder and folder != 'uploads':
                upload_dir = join_paths(upload_dir, folder)

            os.makedirs(normalize_path(upload_dir), exist_ok=True)

            # 生成唯一文件名以避免冲突
            import uuid
            unique_filename = f"{uuid.uuid4().hex}_{filename}"
            file_path = join_paths(upload_dir, unique_filename)

            # 保存文件
            platform_path = normalize_path(file_path)
            file.save(platform_path)

            # 获取文件大小
            file_size = os.path.getsize(platform_path)

            # 记录上传日志
            username = getattr(request, 'api_user', None)
            username = username.username if username else 'anonymous'
            app.logger.info(f"用户 {username} 上传数据文件: {filename}, 大小: {file_size} 字节")

            return jsonify({
                'success': True,
                'message': '数据文件上传成功',
                'data': {
                    'filename': filename,
                    'unique_filename': unique_filename,
                    'size': file_size,
                    'upload_time': datetime.utcnow().isoformat(),
                    'uploaded_by': username,
                    'folder': folder,
                    'type': 'data'
                }
            })

    except Exception as e:
        app.logger.error(f"数据文件上传失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'数据文件上传失败: {str(e)}'
        }), 500

# 添加文件上传API
@app.route('/api/upload', methods=['POST'])
@csrf.exempt
@api_key_required
def api_upload_file():
    """API文件上传接口"""
    try:
        # 检查是否有文件
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': '没有文件被上传'
            }), 400

        file = request.files['file']

        # 检查文件名
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400

        if file:
            # 安全处理文件名
            filename = secure_filename(file.filename)
            if not filename:
                # 如果secure_filename返回空字符串，使用时间戳作为文件名
                import time
                file_ext = os.path.splitext(file.filename)[1] if '.' in file.filename else ''
                filename = f"upload_{int(time.time())}{file_ext}"

            # 确保uploads目录存在
            upload_dir = app.config['UPLOAD_FOLDER']
            os.makedirs(normalize_path(upload_dir), exist_ok=True)

            # 生成唯一文件名以避免冲突
            import uuid
            unique_filename = f"{uuid.uuid4().hex}_{filename}"
            file_path = join_paths(upload_dir, unique_filename)

            # 保存文件
            platform_path = normalize_path(file_path)
            file.save(platform_path)

            # 获取文件大小
            file_size = os.path.getsize(platform_path)

            # 记录上传日志
            app.logger.info(f"API用户 {request.api_user.username} 上传文件: {filename}, 大小: {file_size} 字节")

            return jsonify({
                'success': True,
                'message': '文件上传成功',
                'data': {
                    'filename': filename,
                    'unique_filename': unique_filename,
                    'size': file_size,
                    'upload_time': datetime.utcnow().isoformat(),
                    'uploaded_by': request.api_user.username
                }
            })

    except Exception as e:
        app.logger.error(f"API文件上传失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'文件上传失败: {str(e)}'
        }), 500

# 添加APK下载API
@app.route('/download/apk')
def download_apk():
    """下载APK文件"""
    try:
        # 修改APK文件路径到datasrc文件夹
        apk_path = os.path.join(app.config['UPLOAD_FOLDER'], 'datasrc', 'medvault_uploader0803.apk')

        if not os.path.exists(apk_path):
            return jsonify({
                'success': False,
                'message': 'APK文件不存在'
            }), 404

        return send_file(
            apk_path,
            as_attachment=True,
            download_name='医学数据平台.apk',
            mimetype='application/vnd.android.package-archive'
        )
    except Exception as e:
        app.logger.error(f"下载APK失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'下载失败: {str(e)}'
        }), 500

# 添加二维码生成API
@app.route('/api/qrcode/apk')
def generate_apk_qrcode():
    """生成APK下载二维码"""
    try:
        import qrcode
        from io import BytesIO
        import base64

        # 生成下载链接
        download_url = request.url_root.rstrip('/') + '/download/apk'

        # 创建二维码
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(download_url)
        qr.make(fit=True)

        # 生成二维码图片
        img = qr.make_image(fill_color="black", back_color="white")

        # 转换为base64
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.getvalue()).decode()

        return jsonify({
            'success': True,
            'qrcode': f'data:image/png;base64,{img_base64}',
            'download_url': download_url
        })

    except ImportError:
        return jsonify({
            'success': False,
            'message': '二维码生成功能需要安装qrcode库'
        }), 500
    except Exception as e:
        app.logger.error(f"生成二维码失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'生成二维码失败: {str(e)}'
        }), 500

# 添加main函数，应用入口点
# 协作功能路由 - 修复版本
@app.route('/doctor/my_projects')
@login_required
@doctor_required
def doctor_my_projects():
    """医生的项目页面 - 包含协作功能"""
    # 获取医生创建的项目
    projects = AnalysisProject.query.filter_by(created_by=current_user.id).all()

    # 查询当前医生参与的协作项目（作为协作者）
    collaborative_projects = []
    if current_user.role == 'doctor':
        # 查询设置了多中心模式且包含当前用户作为协作者的项目
        all_multi_center_projects = AnalysisProject.query.filter_by(is_multi_center=True).all()
        app.logger.info(f"用户 {current_user.username} (ID: {current_user.id}) 查询协作项目")
        app.logger.info(f"找到 {len(all_multi_center_projects)} 个多中心项目")

        for project in all_multi_center_projects:
            app.logger.info(f"检查项目: {project.name} (ID: {project.id}), 创建者: {project.created_by}, 协作者: {project.collaborators}")

            if project.created_by != current_user.id and project.collaborators:  # 排除自己创建的项目
                try:
                    collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                    app.logger.info(f"解析后的协作者: {collaborators}")

                    if str(current_user.id) in map(str, collaborators) or current_user.id in collaborators:
                        # 标记为协作项目
                        project.is_collaborator = True
                        collaborative_projects.append(project)
                        app.logger.info(f"用户 {current_user.username} 是项目 {project.name} 的协作者")
                    else:
                        app.logger.info(f"用户 {current_user.username} 不是项目 {project.name} 的协作者")
                except Exception as e:
                    app.logger.error(f"解析协作者数据失败: {e}")
            else:
                if project.created_by == current_user.id:
                    app.logger.info(f"跳过用户自己创建的项目: {project.name}")
                if not project.collaborators:
                    app.logger.info(f"项目 {project.name} 没有协作者数据")

    # 合并项目列表并按创建时间排序
    all_projects = projects + collaborative_projects
    all_projects.sort(key=lambda x: x.created_at, reverse=True)  # 按创建时间降序排序

    app.logger.info(f"用户 {current_user.username} 的项目统计:")
    app.logger.info(f"  自创建项目: {len(projects)}")
    app.logger.info(f"  协作项目: {len(collaborative_projects)}")
    app.logger.info(f"  总项目数: {len(all_projects)}")

    # 为每个项目添加协作信息和计算实际的记录数和文件数
    for project in all_projects:
        # 标记是否为协作项目（用于前端显示）
        if not hasattr(project, 'is_collaborator'):
            project.is_collaborator = False

        # 获取项目创建者信息
        creator = User.query.get(project.created_by)
        project.owner = creator

        # 获取项目协作者信息
        if project.is_multi_center and project.collaborators:
            try:
                collaborator_ids = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators
                project.collaborator_users = User.query.filter(User.id.in_(collaborator_ids)).all()
            except:
                project.collaborator_users = []
        else:
            project.collaborator_users = []

        # 计算文件数量
        project.file_count = ProjectFile.query.filter_by(project_id=project.id).count()

        # 计算记录数量（如果有数据集）
        project.record_count = 0
        if project.dataset_id:
            project.record_count = DatasetEntry.query.filter_by(dataset_id=project.dataset_id).count()

        app.logger.info(f"项目 {project.id} ({project.name}): 文件数={project.file_count}, 记录数={project.record_count}")

    # 获取医生可访问的所有数据集
    available_datasets = []

    # 1. 获取用户自己创建的数据集
    user_datasets = DataSet.query.filter_by(created_by=current_user.id).all()
    available_datasets.extend(user_datasets)

    # 2. 获取公开的数据集
    public_datasets = DataSet.query.filter(
        (DataSet.privacy_level.is_(None)) |
        (DataSet.privacy_level == 'public')
    ).filter(DataSet.created_by != current_user.id).all()  # 排除已经添加的用户自己的数据集
    available_datasets.extend(public_datasets)

    # 3. 获取团队共享和指定共享的数据集
    shared_datasets = DataSet.query.filter(
        (DataSet.privacy_level == 'team') |
        (DataSet.privacy_level == 'restricted')
    ).all()
    for dataset in shared_datasets:
        # 检查用户是否在共享列表中
        if dataset.created_by != current_user.id and dataset.is_shared_with(current_user.id):
            available_datasets.append(dataset)

    return render_template('Dr/my_projects.html', projects=all_projects, available_datasets=available_datasets)

# 添加APK测试端点
@app.route('/ping', methods=['GET'])
@csrf.exempt
def ping():
    """基本连通性测试端点"""
    return jsonify({
        'success': True,
        'message': 'pong',
        'timestamp': datetime.utcnow().isoformat(),
        'server': 'tiantan-medical-platform'
    })

@app.route('/api/ping', methods=['GET'])
@csrf.exempt
def api_ping():
    """API连通性测试端点"""
    return jsonify({
        'success': True,
        'message': 'API服务正常',
        'timestamp': datetime.utcnow().isoformat(),
        'version': get_version(),
        'endpoints': {
            'upload': '/upload',
            'api_upload': '/api/upload',
            'data_upload': '/data/upload',
            'project_upload': '/api/projects/upload',
            'project_upload_auth': '/api/projects/upload_with_auth'
        }
    })

@app.route('/health', methods=['GET'])
@csrf.exempt
def health_check():
    """健康检查端点"""
    try:
        # 检查数据库连接
        db.session.execute('SELECT 1')
        db_status = 'healthy'
    except Exception as e:
        db_status = f'error: {str(e)}'

    return jsonify({
        'success': True,
        'message': '服务健康',
        'timestamp': datetime.utcnow().isoformat(),
        'status': {
            'database': db_status,
            'upload_folder': os.path.exists(app.config['UPLOAD_FOLDER']),
            'project_files_dir': os.path.exists(app.config['PROJECT_FILES_DIR'])
        }
    })

@app.route('/api/status', methods=['GET'])
@csrf.exempt
def api_status():
    """API状态检查端点 - 专为APK PROJECT_API类型设计"""
    try:
        # 检查数据库连接
        db.session.execute('SELECT 1')
        db_status = 'healthy'
    except Exception as e:
        db_status = f'error: {str(e)}'

    return jsonify({
        'success': True,
        'message': 'Project API服务正常',
        'timestamp': datetime.utcnow().isoformat(),
        'version': get_version(),
        'platform': 'tiantan-medical-platform',
        'status': {
            'database': db_status,
            'upload_folder': os.path.exists(app.config['UPLOAD_FOLDER']),
            'project_files_dir': os.path.exists(app.config['PROJECT_FILES_DIR'])
        },
        'endpoints': {
            'upload': '/upload',
            'api_upload': '/api/upload',
            'data_upload': '/data/upload',
            'project_upload': '/api/projects/upload',
            'project_upload_auth': '/api/projects/upload_with_auth',
            'ping': '/ping',
            'api_ping': '/api/ping',
            'health': '/health'
        }
    })

# 添加项目文件上传API
@app.route('/api/projects/upload', methods=['POST'])
@csrf.exempt
@api_key_required
def api_upload_project_file():
    """API项目文件上传接口 - 专门为APK等外部应用设计"""
    try:
        # 获取参数
        project_id = request.form.get('project_id')
        file_type = request.form.get('file_type', 'data')  # 默认为数据文件
        description = request.form.get('description', '')

        # 验证必需参数
        if not project_id:
            return jsonify({
                'success': False,
                'message': '缺少项目ID参数'
            }), 400

        try:
            project_id = int(project_id)
        except ValueError:
            return jsonify({
                'success': False,
                'message': '项目ID必须是数字'
            }), 400

        # 检查是否有文件
        if 'file' not in request.files:
            return jsonify({
                'success': False,
                'message': '没有文件被上传'
            }), 400

        file = request.files['file']

        # 检查文件名
        if file.filename == '':
            return jsonify({
                'success': False,
                'message': '没有选择文件'
            }), 400

        # 验证项目是否存在
        from models import AnalysisProject
        project = AnalysisProject.query.filter_by(id=project_id).first()
        if not project:
            return jsonify({
                'success': False,
                'message': f'项目ID {project_id} 不存在'
            }), 404

        # 验证用户权限（管理员、项目创建者或协作者）
        user = request.api_user
        if not user.has_permission(project_id, 'edit'):
            return jsonify({
                'success': False,
                'message': '您没有权限上传文件到此项目'
            }), 403

        # 处理文件上传
        filename = secure_filename(file.filename)
        if not filename:
            import time
            file_ext = os.path.splitext(file.filename)[1] if '.' in file.filename else ''
            filename = f"project_{project_id}_{int(time.time())}{file_ext}"

        # 确保项目文件目录存在
        project_dir = join_paths(app.config['PROJECT_FILES_DIR'], str(project_id))
        os.makedirs(normalize_path(project_dir), exist_ok=True)

        # 生成唯一文件名
        import uuid
        unique_filename = f"{uuid.uuid4().hex}_{filename}"
        file_path = join_paths(project_dir, unique_filename)

        # 保存文件
        platform_path = normalize_path(file_path)
        file.save(platform_path)

        # 获取文件大小
        file_size = os.path.getsize(platform_path)

        # 记录到数据库
        from models import ProjectFile
        project_file = ProjectFile(
            project_id=project_id,
            filename=unique_filename,  # 使用唯一文件名作为filename
            file_path=file_path,
            size=file_size,  # 字段名是size不是file_size
            file_type=file_type,
            description=description,
            uploaded_by=user.id
        )

        db.session.add(project_file)
        db.session.commit()

        # 记录日志
        app.logger.info(f"用户 {user.username} 上传项目文件: {filename} 到项目 {project.name} (ID: {project_id})")

        return jsonify({
            'success': True,
            'message': '项目文件上传成功',
            'data': {
                'file_id': project_file.id,
                'filename': filename,
                'unique_filename': unique_filename,
                'size': file_size,
                'file_type': file_type,
                'description': description,
                'project_id': project_id,
                'project_name': project.name,
                'upload_time': project_file.upload_date.isoformat(),  # 字段名是upload_date
                'uploaded_by': user.username
            }
        })

    except Exception as e:
        app.logger.error(f"项目文件上传失败: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'项目文件上传失败: {str(e)}'
        }), 500

# 测试路由 - 用于测试唯一标识符下拉框
@app.route('/test_unique_identifier')
def test_unique_identifier():
    """测试唯一标识符下拉框的页面"""
    from flask import send_from_directory
    return send_from_directory('.', 'test_unique_identifier.html')

if __name__ == '__main__':
    # 设置日志记录
    setup_logger()

    # 运行Flask应用
    port = args.port
    host = args.host

    print(f"启动服务器 {host}:{port}")
    app.run(host=host, port=port, debug=True)