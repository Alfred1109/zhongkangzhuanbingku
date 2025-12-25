from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import json
import os
import sys
import secrets
import hashlib
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from path_utils import normalize_path, store_path_in_db, check_file_exists

# Initialize database instance (to be set by app.py)
db = SQLAlchemy()

# Application version model
class AppVersion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.String(20), nullable=False)
    release_date = db.Column(db.DateTime, default=datetime.utcnow)
    description = db.Column(db.Text)
    
    @classmethod
    def get_current_version(cls):
        """Return the current application version"""
        latest_version = cls.query.order_by(cls.release_date.desc()).first()
        return latest_version.version if latest_version else "V1.0.0"

# User model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='doctor')  # 'admin' or 'doctor'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_disabled = db.Column(db.Boolean, default=False)  # 用户是否被停用
    
    # Additional fields for doctor profile
    name = db.Column(db.String(100))
    gender = db.Column(db.String(10))  # 性别：男/女
    title = db.Column(db.String(100))
    department = db.Column(db.String(100))
    professional_title = db.Column(db.String(50))
    doctor_id = db.Column(db.String(50))
    phone = db.Column(db.String(20))
    center_name = db.Column(db.String(100))
    institution = db.Column(db.String(100))
    avatar = db.Column(db.String(200))
    
    # For security display
    password_updated_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, default=datetime.utcnow)
    login_count = db.Column(db.Integer, default=0)  # 记录用户登录次数

    # API key for external access
    api_key = db.Column(db.String(64), unique=True, nullable=True)
    api_key_created_at = db.Column(db.DateTime, nullable=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        self.password_updated_at = datetime.utcnow()
        
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def generate_api_key(self):
        """生成新的API key"""
        # 生成32字节的随机数据，转换为64字符的十六进制字符串
        raw_key = secrets.token_bytes(32)
        self.api_key = raw_key.hex()
        self.api_key_created_at = datetime.utcnow()
        return self.api_key

    def verify_api_key(self, api_key):
        """验证API key"""
        if not self.api_key or not api_key:
            return False
        return self.api_key == api_key

    @classmethod
    def get_user_by_api_key(cls, api_key):
        """通过API key获取用户"""
        if not api_key:
            return None
        return cls.query.filter_by(api_key=api_key).first()
    
    @property
    def specialties(self):
        # 返回医生的研究专长列表
        return Specialty.query.filter_by(doctor_id=self.id).all()

    @property
    def is_admin(self):
        """检查用户是否为管理员"""
        return self.role == 'admin'

    def has_permission(self, project_id, permission_type):
        """检查用户是否对项目有特定权限

        Args:
            project_id: 项目ID
            permission_type: 权限类型 ('invite', 'edit', 'delete', 'view')

        Returns:
            bool: 是否有权限
        """
        # 管理员有所有权限
        if self.is_admin:
            return True

        # 导入AnalysisProject模型（避免循环导入）
        from models import AnalysisProject
        project = AnalysisProject.query.get(project_id)

        if not project:
            return False

        # 项目创建者有所有权限
        if project.created_by == self.id:
            return True

        # 协作者权限检查
        if project.is_multi_center and project.collaborators:
            try:
                import json
                collaborators = json.loads(project.collaborators) if isinstance(project.collaborators, str) else project.collaborators

                # 检查是否为协作者
                if str(self.id) in map(str, collaborators) or self.id in collaborators:
                    # 协作者的权限
                    if permission_type in ['view', 'invite']:
                        return True
                    # 协作者不能编辑或删除项目
                    elif permission_type in ['edit', 'delete']:
                        return False
            except:
                pass

        return False

# 医生研究专长模型
class Specialty(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关联关系
    doctor = db.relationship('User', backref=db.backref('doctor_specialties', lazy=True))
    
    def __repr__(self):
        return f'<Specialty {self.name} for Doctor {self.doctor_id}>'

# 系统配置模型
class SystemConfig(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False)
    value = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    @classmethod
    def get_config(cls, key, default=None):
        """获取配置值，如果不存在则返回默认值"""
        config = cls.query.filter_by(key=key).first()
        return config.value if config else default
    
    @classmethod
    def set_config(cls, key, value):
        """设置或更新配置值"""
        config = cls.query.filter_by(key=key).first()
        if config:
            config.value = value
        else:
            config = cls(key=key, value=value)
            db.session.add(config)
        db.session.commit()
        return config

# DataSource model
class DataSource(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    source_type = db.Column(db.String(50), nullable=False)  # structured, semi-structured, unstructured
    format = db.Column(db.String(50), nullable=False)  # HL7, DICOM, JSON, etc.
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    file_path = db.Column(db.String(500))  # 保留此字段以兼容旧数据，新数据通过DataSourceFile关联
    
    # 关联关系
    files = db.relationship('DataSourceFile', backref='datasource', lazy=True, cascade='all, delete-orphan')
    
    @property
    def main_file(self):
        """获取主文件（如果有多个文件，返回第一个）"""
        if self.files:
            return self.files[0]
        return None
    
    @property
    def main_file_path(self):
        """获取主文件路径（兼容旧数据）"""
        if self.files:
            return self.files[0].file_path
        return self.file_path
        
    @property
    def normalized_file_path(self):
        """获取标准化后的文件路径，适用于当前操作系统"""
        if self.files:
            return normalize_path(self.files[0].file_path)
        return normalize_path(self.file_path)
        
    def file_exists(self):
        """检查文件是否存在"""
        if self.files:
            return check_file_exists(self.files[0].file_path)
        return check_file_exists(self.file_path)

# DataSourceFile model
class DataSourceFile(db.Model):
    """数据源文件模型，用于存储一个数据源的多个文件"""
    __tablename__ = 'datasource_files'
    
    id = db.Column(db.Integer, primary_key=True)
    datasource_id = db.Column(db.Integer, db.ForeignKey('data_source.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)  # 原始文件名
    file_path = db.Column(db.String(500), nullable=False)  # 文件存储路径
    file_type = db.Column(db.String(50))  # 文件类型，自动识别
    file_format = db.Column(db.String(50))  # 文件格式
    size = db.Column(db.Integer)  # 文件大小（字节）
    is_main = db.Column(db.Boolean, default=False)  # 是否为主文件
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)  # 上传时间
    
    def __repr__(self):
        return f'<DataSourceFile {self.id}: {self.filename} for DataSource {self.datasource_id}>'
    
    @property
    def extension(self):
        """获取文件扩展名"""
        if '.' in self.filename:
            return os.path.splitext(self.filename)[1].lower()
        return ''
        
    @property
    def normalized_file_path(self):
        """获取标准化后的文件路径，适用于当前操作系统"""
        return normalize_path(self.file_path)
        
    def file_exists(self):
        """检查文件是否存在"""
        return check_file_exists(self.file_path)
        
    def save_path(self, path):
        """保存文件路径到数据库，统一格式"""
        self.file_path = store_path_in_db(path)

# DataSet model
class DataSet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    version = db.Column(db.String(20), default='1.0')
    custom_fields = db.Column(db.Text)  # 存储JSON格式的自定义字段
    preview_data = db.Column(db.Text)   # 存储JSON格式的预览数据
    privacy_level = db.Column(db.String(20))  # 'public', 'team', or 'private'
    team_members = db.Column(db.Text)  # JSON string of team member IDs
    is_exportable = db.Column(db.Boolean, default=False)  # 是否允许非创建者导出
    
    @property
    def custom_fields_obj(self):
        if self.custom_fields:
            return json.loads(self.custom_fields)
        return None
        
    @property
    def preview_data_obj(self):
        if self.preview_data:
            return json.loads(self.preview_data)
        return None
    
    def is_shared_with(self, user_id):
        """Check if this dataset is shared with the specified user"""
        if self.created_by == user_id:
            return True
        
        if self.privacy_level == 'public':
            return True
        
        if self.privacy_level in ['team', 'restricted'] and self.team_members:
            try:
                members = json.loads(self.team_members)
                if str(user_id) in members or user_id in members:
                    return True
            except:
                pass
        
        return False

# DataSetSourceMapping model
class DataSetSourceMapping(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.Integer, db.ForeignKey('data_set.id'))
    datasource_id = db.Column(db.Integer, db.ForeignKey('data_source.id'))
    filter_criteria = db.Column(db.Text)  # JSON stored filter criteria

# AnalysisProject model
class AnalysisProject(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    dataset_id = db.Column(db.Integer, db.ForeignKey('data_set.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    dataset = db.relationship('DataSet', backref='projects')
    status = db.Column(db.String(20), default='active')  # 'active', 'completed', 'draft'
    is_multi_center = db.Column(db.Boolean, default=False)  # 是否为多中心模式
    collaborators = db.Column(db.Text)  # 存储JSON格式的协作医生ID列表

# ProjectFile model
class ProjectFile(db.Model):
    """项目文件模型，用于存储项目相关的文件信息"""
    __tablename__ = 'project_files'
    
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('analysis_project.id'), nullable=False)
    filename = db.Column(db.String(255), nullable=False)  # 文件名
    file_path = db.Column(db.String(500), nullable=False)  # 文件存储路径
    file_type = db.Column(db.String(50), nullable=False)  # 文件类型：data, report, attachment, other
    description = db.Column(db.Text)  # 文件描述
    size = db.Column(db.Integer)  # 文件大小（字节）
    uploaded_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # 上传用户ID
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)  # 上传时间
    
    # 关联关系
    project = db.relationship('AnalysisProject', backref=db.backref('files', lazy=True))
    user = db.relationship('User', backref=db.backref('uploaded_files', lazy=True))
    
    def __repr__(self):
        return f'<ProjectFile {self.id}: {self.filename} for Project {self.project_id}>'
    
    @property
    def uploaded_by_name(self):
        """获取上传用户的名称"""
        user = User.query.get(self.uploaded_by)
        return user.name if user and user.name else user.username if user else "未知用户"
        
    @property
    def normalized_file_path(self):
        """获取标准化后的文件路径，适用于当前操作系统"""
        return normalize_path(self.file_path)
        
    def file_exists(self):
        """检查文件是否存在"""
        return check_file_exists(self.file_path)
        
    def save_path(self, path):
        """保存文件路径到数据库，统一格式"""
        self.file_path = store_path_in_db(path)

# DatasetEntry model
class DatasetEntry(db.Model):
    """数据集录入数据记录模型"""
    __tablename__ = 'dataset_entries'
    
    id = db.Column(db.Integer, primary_key=True)
    dataset_id = db.Column(db.Integer, db.ForeignKey('data_set.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    data = db.Column(db.Text, nullable=False)  # 存储JSON格式的表单数据
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关联关系
    dataset = db.relationship('DataSet', backref=db.backref('entries', lazy=True))
    user = db.relationship('User', backref=db.backref('dataset_entries', lazy=True))
    
    def __repr__(self):
        return f'<DatasetEntry {self.id} for DataSet {self.dataset_id}>'

# CenterProjectMapping model
class CenterProjectMapping(db.Model):
    """研究中心与项目关联模型"""
    __tablename__ = 'center_project_mappings'
    
    id = db.Column(db.Integer, primary_key=True)
    center_id = db.Column(db.Integer, db.ForeignKey('research_center.id'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('analysis_project.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 可以添加其他字段，如关联角色、权限等
    role = db.Column(db.String(50), default='participant')  # 'lead', 'participant', etc.
    status = db.Column(db.String(50), default='active')     # 'active', 'inactive', etc.
    
    # 关联关系
    center = db.relationship('ResearchCenter', backref=db.backref('project_mappings', lazy=True))
    project = db.relationship('AnalysisProject', backref=db.backref('center_mappings', lazy=True))
    
    def __repr__(self):
        return f'<CenterProjectMapping: Center {self.center_id} - Project {self.project_id}>'

# DataSourceWatermark model - 数据源水印配置
class DataSourceWatermark(db.Model):
    """数据源水印配置模型"""
    id = db.Column(db.Integer, primary_key=True)
    datasource_id = db.Column(db.Integer, db.ForeignKey('data_source.id'), nullable=False)
    watermark_text = db.Column(db.Text, nullable=False)  # 水印内容
    password = db.Column(db.String(255))  # 水印密码（明文存储，因为watermark模块需要）
    algorithm = db.Column(db.String(10), default='DCT')  # 水印算法：DCT或DWT
    strength = db.Column(db.Float, default=0.1)  # 水印强度 0.01-1.0
    quality = db.Column(db.Integer, default=95)  # 输出质量 60-100
    watermark_type = db.Column(db.String(20), default='invisible')  # 水印类型：invisible/visible/both
    visible_position = db.Column(db.String(20), default='bottom_right')  # 显式水印位置
    visible_opacity = db.Column(db.Float, default=0.6)  # 显式水印透明度 0.1-1.0
    visible_font_size = db.Column(db.Integer, default=24)  # 显式水印字体大小
    is_enabled = db.Column(db.Boolean, default=True)  # 是否启用水印
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    # 关联关系
    datasource = db.relationship('DataSource', backref='watermark_config')
    creator = db.relationship('User', backref='created_watermarks')
    
    def __repr__(self):
        return f'<DataSourceWatermark {self.datasource_id}: {self.watermark_text[:20]}...>' 