print("tiantan/admin.py loaded successfully")

from flask import render_template, request, redirect, url_for, flash, jsonify, Blueprint
from datetime import datetime, timedelta
from flask_login import login_required, current_user
from functools import wraps
from flask_wtf import FlaskForm
from wtforms import StringField, TextAreaField, SelectField
from wtforms.validators import DataRequired, Email
import json
# 先导入db，避免循环引用
from models import db

# 创建admin Blueprint
admin_bp = Blueprint('admin', __name__)

# 定义admin_required装饰器
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('您没有访问该页面的权限', 'danger')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# 研究中心表单类
class AddResearchCenterForm(FlaskForm):
    name = StringField('中心名称', validators=[DataRequired()])
    department = StringField('科室')
    manager = StringField('负责人', validators=[DataRequired()])
    description = TextAreaField('描述')
    contact_email = StringField('联系邮箱')
    contact_phone = StringField('联系电话')
    address = StringField('地址')
    status = SelectField('状态', choices=[('active', '活跃'), ('inactive', '停用')], default='active')

# 研究中心模型
class ResearchCenter(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    center_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(100))
    manager = db.Column(db.String(50))
    description = db.Column(db.Text)
    contact_email = db.Column(db.String(100))
    contact_phone = db.Column(db.String(50))
    address = db.Column(db.String(200))
    status = db.Column(db.String(20), default='active')  # 'active' or 'inactive'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# 标准模块模型
class StandardModule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    module_type = db.Column(db.String(50))  # 'form', 'dictionary', 'assessment', 'questionnaire'
    created_by = db.Column(db.Integer)  # 暂时去掉外键约束
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    fields = db.relationship('StandardModuleField', backref='module', lazy=True, cascade='all, delete-orphan')
    
    @property
    def field_count(self):
        return len(self.fields)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'module_type': self.module_type,
            'field_count': self.field_count,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'updated_at': self.updated_at.strftime('%Y-%m-%d %H:%M:%S')
        }

# 标准模块字段模型
class StandardModuleField(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    module_id = db.Column(db.Integer, db.ForeignKey('standard_module.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    field_type = db.Column(db.String(50), nullable=False)  # 'text', 'number', 'date', 'select', 'radio', 'checkbox', 'dictionary_item'
    description = db.Column(db.Text)
    options = db.Column(db.Text)  # JSON string for select/radio/checkbox options
    required = db.Column(db.Boolean, default=False)
    order = db.Column(db.Integer, default=0)
    group = db.Column(db.String(100))  # For grouping fields
    score = db.Column(db.Integer)  # For assessment fields with scoring
    
    def to_dict(self):
        options_data = []
        if self.options:
            try:
                options_data = json.loads(self.options)
            except:
                pass
                
        return {
            'id': self.id,
            'name': self.name,
            'field_type': self.field_type,
            'description': self.description,
            'options': options_data,
            'required': self.required,
            'order': self.order,
            'group': self.group,
            'score': self.score
        }

@admin_bp.route('/research_centers')
@login_required
@admin_required
def admin_research_centers():
    centers = ResearchCenter.query.all()
    form = AddResearchCenterForm()
    
    # 生成下一个中心编号
    next_center_id = generate_next_center_id()
    
    return render_template('admin/research_centers.html',
                          centers=centers,
                          form=form,
                          next_center_id=next_center_id,
                          now=datetime.now,
                          timedelta=timedelta)

def generate_next_center_id():
    """生成下一个中心编号，格式为CEN-001, CEN-002等"""
    last_center = ResearchCenter.query.order_by(ResearchCenter.id.desc()).first()
    if not last_center or not last_center.center_id.startswith('CEN-'):
        return 'CEN-001'
    
    try:
        last_num = int(last_center.center_id.split('-')[1])
        return f'CEN-{last_num+1:03d}'
    except (IndexError, ValueError):
        return 'CEN-001'

@admin_bp.route('/add_research_center', methods=['POST'])
@login_required
@admin_required
def add_research_center():
    form = AddResearchCenterForm()
    if form.validate_on_submit():
        # 生成中心编号
        center_id = request.form.get('center_id') or generate_next_center_id()
        
        # 检查中心编号是否已存在
        existing_center = ResearchCenter.query.filter_by(center_id=center_id).first()
        if existing_center:
            flash('中心编号已存在，请使用其他编号', 'danger')
            return redirect(url_for('admin.admin_research_centers'))
            
        new_center = ResearchCenter(
            center_id=center_id,
            name=form.name.data,
            department=form.department.data,
            manager=form.manager.data,
            description=form.description.data,
            contact_email=form.contact_email.data,
            contact_phone=form.contact_phone.data,
            address=form.address.data,
            status=form.status.data
        )
        db.session.add(new_center)
        db.session.commit()
        flash('研究中心添加成功', 'success')
    else:
        for field, errors in form.errors.items():
            for error in errors:
                flash(f'{getattr(form, field).label.text}: {error}', 'danger')
    
    return redirect(url_for('admin.admin_research_centers'))

@admin_bp.route('/edit_research_center', methods=['POST'])
@login_required
@admin_required
def edit_research_center():
    center_id = request.form.get('id')
    center = ResearchCenter.query.get_or_404(center_id)
    
    # 更新中心信息
    center.name = request.form.get('name')
    center.department = request.form.get('department')
    center.manager = request.form.get('manager')
    center.description = request.form.get('description')
    center.contact_email = request.form.get('contact_email')
    center.contact_phone = request.form.get('contact_phone')
    center.address = request.form.get('address')
    center.status = request.form.get('status')
    
    db.session.commit()
    flash('研究中心已更新', 'success')
    return redirect(url_for('admin.admin_research_centers'))

@admin_bp.route('/delete_research_center/<int:center_id>', methods=['POST'])
@login_required
@admin_required
def delete_research_center(center_id):
    center = ResearchCenter.query.get_or_404(center_id)
    db.session.delete(center)
    db.session.commit()
    flash('研究中心已删除', 'success')
    return redirect(url_for('admin.admin_research_centers'))

@admin_bp.route('/get_research_center')
@login_required
@admin_required
def get_research_center():
    """获取研究中心信息的API"""
    center_id = request.args.get('id')
    center = ResearchCenter.query.get_or_404(center_id)
    
    return {
        'id': center.id,
        'center_id': center.center_id,
        'name': center.name,
        'department': center.department or '',
        'manager': center.manager or '',
        'description': center.description or '',
        'contact_email': center.contact_email or '',
        'contact_phone': center.contact_phone or '',
        'address': center.address or '',
        'status': center.status or 'active',
        'created_at': center.created_at.strftime('%Y-%m-%d %H:%M:%S')
    }

@admin_bp.route('/research_center_detail/<int:center_id>')
@login_required
@admin_required
def admin_research_center_detail(center_id):
    """查看研究中心详情"""
    from models import AnalysisProject, CenterProjectMapping  # 应该在文件顶部导入
    
    center = ResearchCenter.query.get_or_404(center_id)
    
    # 获取与该中心关联的项目
    center_projects = []
    try:
        # 获取所有关联映射
        mappings = CenterProjectMapping.query.filter_by(center_id=center_id).all()
        
        # 获取关联的项目详情
        for mapping in mappings:
            project = AnalysisProject.query.get(mapping.project_id)
            if project:
                # 为项目添加关联信息
                project.mapping_role = mapping.role
                project.mapping_status = mapping.status
                center_projects.append(project)
    except Exception as e:
        print(f"获取中心关联项目失败: {str(e)}")
    
    # 获取可用于关联的项目列表
    available_projects = []
    try:
        # 获取已关联的项目ID列表
        related_project_ids = [mapping.project_id for mapping in mappings]
        
        # 获取所有未与该中心关联的项目
        available_projects = AnalysisProject.query.filter(~AnalysisProject.id.in_(related_project_ids) if related_project_ids else True).all()
    except Exception as e:
        print(f"获取可用项目失败: {str(e)}")
    
    # 统计信息
    stats = {
        'projects_count': len(center_projects),  # 关联项目数量
        'cases_count': 0,     # 病例数量
        'researchers_count': 0  # 研究人员数量
    }
    
    # 尝试计算其他统计信息
    try:
        # 获取所有项目相关的数据集条目数
        dataset_ids = [project.dataset_id for project in center_projects if project.dataset_id]
        if dataset_ids:
            from models import DatasetEntry
            cases_count = DatasetEntry.query.filter(DatasetEntry.dataset_id.in_(dataset_ids)).count()
            stats['cases_count'] = cases_count
            
        # 获取不重复的创建者和协作者数量
        creators = set([project.created_by for project in center_projects if project.created_by])
        collaborators = set()
        for project in center_projects:
            if project.collaborators:
                try:
                    collab_list = json.loads(project.collaborators)
                    collaborators.update(collab_list)
                except:
                    pass
        
        researchers_count = len(creators.union(collaborators))
        stats['researchers_count'] = researchers_count
    except Exception as e:
        print(f"计算统计信息失败: {str(e)}")
    
    return render_template('admin/research_center_detail.html', 
                          center=center,
                          center_projects=center_projects,
                          available_projects=available_projects,
                          stats=stats)

@admin_bp.route('/add_center_project/<int:center_id>', methods=['POST'])
@login_required
@admin_required
def add_center_project(center_id):
    """将项目关联到研究中心"""
    from models import CenterProjectMapping  # 应该在文件顶部导入
    
    center = ResearchCenter.query.get_or_404(center_id)
    project_id = request.form.get('project_id')
    
    if not project_id:
        flash('请选择要关联的项目', 'danger')
        return redirect(url_for('admin.admin_research_center_detail', center_id=center_id))
    
    # 检查是否已经存在关联
    existing_mapping = CenterProjectMapping.query.filter_by(center_id=center_id, project_id=project_id).first()
    if existing_mapping:
        flash('该项目已经关联到此研究中心', 'warning')
        return redirect(url_for('admin.admin_research_center_detail', center_id=center_id))
    
    # 创建新的关联关系
    mapping = CenterProjectMapping(
        center_id=center_id,
        project_id=project_id
    )
    
    try:
        db.session.add(mapping)
        db.session.commit()
        flash('项目已成功关联到研究中心', 'success')
    except Exception as e:
        db.session.rollback()
        print(f"关联项目失败: {str(e)}")
        flash(f'关联项目失败: {str(e)}', 'danger')
    
    return redirect(url_for('admin.admin_research_center_detail', center_id=center_id))

@admin_bp.route('/standard_modules')
@login_required
@admin_required
def standard_modules():
    """标准模块管理页面"""
    # 从数据库获取标准模块列表
    modules = StandardModule.query.all()
    
    # 如果数据库中没有数据，则使用示例数据
    if not modules:
        # 示例数据
        sample_modules = [
            {
                'name': '基础信息模块',
                'description': '患者基本信息标准字段集',
                'module_type': 'form',
                'created_by': current_user.id
            },
            {
                'name': '心血管疾病模块',
                'description': '心血管疾病专科数据标准字段集',
                'module_type': 'form',
                'created_by': current_user.id
            },
            {
                'name': '糖尿病模块',
                'description': '糖尿病专科数据标准字段集',
                'module_type': 'form',
                'created_by': current_user.id
            },
            {
                'name': '意识障碍评分表',
                'description': '格拉斯哥昏迷量表(GCS)评分标准',
                'module_type': 'assessment',
                'created_by': current_user.id
            },
            {
                'name': '意识恢复量表修改版(CRS-R)',
                'description': '评估植物状态和微意识状态患者的行为表现',
                'module_type': 'assessment',
                'created_by': current_user.id
            },
            {
                'name': '性别字典',
                'description': '标准性别代码字典',
                'module_type': 'dictionary',
                'created_by': current_user.id
            }
        ]
        
        # 添加示例数据到数据库
        for module_data in sample_modules:
            module = StandardModule(**module_data)
            db.session.add(module)
        
        # 添加GCS评分表字段
        gcs_module = StandardModule.query.filter_by(name='意识障碍评分表').first()
        if gcs_module:
            gcs_fields = [
                {
                    'module_id': gcs_module.id,
                    'name': '睁眼反应(E)',
                    'field_type': 'radio',
                    'description': '评估患者睁眼反应',
                    'options': json.dumps([
                        {'label': '自主睁眼', 'value': '4', 'score': 4},
                        {'label': '呼唤睁眼', 'value': '3', 'score': 3},
                        {'label': '疼痛刺激睁眼', 'value': '2', 'score': 2},
                        {'label': '无睁眼反应', 'value': '1', 'score': 1}
                    ]),
                    'required': True,
                    'order': 1,
                    'group': '意识评估'
                },
                {
                    'module_id': gcs_module.id,
                    'name': '语言反应(V)',
                    'field_type': 'radio',
                    'description': '评估患者语言反应',
                    'options': json.dumps([
                        {'label': '定向力正常', 'value': '5', 'score': 5},
                        {'label': '言语混乱', 'value': '4', 'score': 4},
                        {'label': '词不达意', 'value': '3', 'score': 3},
                        {'label': '发出含糊不清的声音', 'value': '2', 'score': 2},
                        {'label': '无语言反应', 'value': '1', 'score': 1}
                    ]),
                    'required': True,
                    'order': 2,
                    'group': '意识评估'
                },
                {
                    'module_id': gcs_module.id,
                    'name': '运动反应(M)',
                    'field_type': 'radio',
                    'description': '评估患者运动反应',
                    'options': json.dumps([
                        {'label': '遵嘱运动', 'value': '6', 'score': 6},
                        {'label': '能定位疼痛刺激', 'value': '5', 'score': 5},
                        {'label': '对疼痛刺激有退缩反应', 'value': '4', 'score': 4},
                        {'label': '对疼痛刺激有屈曲反应', 'value': '3', 'score': 3},
                        {'label': '对疼痛刺激有伸性反应', 'value': '2', 'score': 2},
                        {'label': '对疼痛刺激无反应', 'value': '1', 'score': 1}
                    ]),
                    'required': True,
                    'order': 3,
                    'group': '意识评估'
                }
            ]
            
            for field_data in gcs_fields:
                field = StandardModuleField(**field_data)
                db.session.add(field)
        
        # 添加CRS-R评分表字段
        crsr_module = StandardModule.query.filter_by(name='意识恢复量表修改版(CRS-R)').first()
        if crsr_module:
            crsr_fields = [
                {
                    'module_id': crsr_module.id,
                    'name': '听觉',
                    'field_type': 'radio',
                    'description': '听觉功能评估',
                    'options': json.dumps([
                        {'label': '对指令有稳定的反应★', 'value': '4', 'score': 4, 'is_mcs': True},
                        {'label': '可重复执行指令★', 'value': '3', 'score': 3, 'is_mcs': True},
                        {'label': '声音定位:转头/注视', 'value': '2', 'score': 2},
                        {'label': '对声音有瞬眼反应(惊吓反应)', 'value': '1', 'score': 1},
                        {'label': '无', 'value': '0', 'score': 0}
                    ]),
                    'required': True,
                    'order': 1,
                    'group': '听觉'
                },
                {
                    'module_id': crsr_module.id,
                    'name': '视觉',
                    'field_type': 'radio',
                    'description': '视觉功能评估',
                    'options': json.dumps([
                        {'label': '识别物体★', 'value': '5', 'score': 5, 'is_mcs': True},
                        {'label': '物体定位:伸手寻物★', 'value': '4', 'score': 4, 'is_mcs': True},
                        {'label': '眼球追踪★', 'value': '3', 'score': 3, 'is_mcs': True},
                        {'label': '视觉对象定位:注视(>2秒) ★', 'value': '2', 'score': 2, 'is_mcs': True},
                        {'label': '对威胁有瞬眼反应(惊吓反应)', 'value': '1', 'score': 1},
                        {'label': '无', 'value': '0', 'score': 0}
                    ]),
                    'required': True,
                    'order': 2,
                    'group': '视觉'
                },
                {
                    'module_id': crsr_module.id,
                    'name': '运动',
                    'field_type': 'radio',
                    'description': '运动功能评估',
                    'options': json.dumps([
                        {'label': '功能性物体运用●', 'value': '6', 'score': 6, 'is_emcs': True},
                        {'label': '自主性运动反应★', 'value': '5', 'score': 5, 'is_mcs': True},
                        {'label': '能操弄物体★', 'value': '4', 'score': 4, 'is_mcs': True},
                        {'label': '疼痛定位★', 'value': '3', 'score': 3, 'is_mcs': True},
                        {'label': '疼痛致肢体回缩', 'value': '2', 'score': 2},
                        {'label': '疼痛致异常姿势(过屈/过伸)', 'value': '1', 'score': 1},
                        {'label': '疼痛刺激无反应', 'value': '0', 'score': 0}
                    ]),
                    'required': True,
                    'order': 3,
                    'group': '运动'
                },
                {
                    'module_id': crsr_module.id,
                    'name': '言语',
                    'field_type': 'radio',
                    'description': '言语功能评估',
                    'options': json.dumps([
                        {'label': '可理解的言语表达★', 'value': '3', 'score': 3, 'is_mcs': True},
                        {'label': '发声/发声动作', 'value': '2', 'score': 2},
                        {'label': '反射性发声运动', 'value': '1', 'score': 1},
                        {'label': '无', 'value': '0', 'score': 0}
                    ]),
                    'required': True,
                    'order': 4,
                    'group': '言语'
                },
                {
                    'module_id': crsr_module.id,
                    'name': '交流',
                    'field_type': 'radio',
                    'description': '交流能力评估',
                    'options': json.dumps([
                        {'label': '交流完全准确 ●', 'value': '2', 'score': 2, 'is_emcs': True},
                        {'label': '交流不完全准确 ★', 'value': '1', 'score': 1, 'is_mcs': True},
                        {'label': '无', 'value': '0', 'score': 0}
                    ]),
                    'required': True,
                    'order': 5,
                    'group': '交流'
                },
                {
                    'module_id': crsr_module.id,
                    'name': '唤醒度',
                    'field_type': 'radio',
                    'description': '唤醒度评估',
                    'options': json.dumps([
                        {'label': '能注意', 'value': '3', 'score': 3},
                        {'label': '能睁眼', 'value': '2', 'score': 2},
                        {'label': '刺激下睁眼', 'value': '1', 'score': 1},
                        {'label': '无', 'value': '0', 'score': 0}
                    ]),
                    'required': True,
                    'order': 6,
                    'group': '唤醒度'
                }
            ]
            
            for field_data in crsr_fields:
                field = StandardModuleField(**field_data)
                db.session.add(field)
        
        # 添加性别字典字段
        gender_module = StandardModule.query.filter_by(name='性别字典').first()
        if gender_module:
            gender_fields = [
                {
                    'module_id': gender_module.id,
                    'name': '男',
                    'field_type': 'dictionary_item',
                    'description': '男性',
                    'options': json.dumps([{'key': '1', 'value': '男', 'category': '基础信息'}]),
                    'required': False,
                    'order': 1,
                    'group': '基础信息'
                },
                {
                    'module_id': gender_module.id,
                    'name': '女',
                    'field_type': 'dictionary_item',
                    'description': '女性',
                    'options': json.dumps([{'key': '2', 'value': '女', 'category': '基础信息'}]),
                    'required': False,
                    'order': 2,
                    'group': '基础信息'
                },
                {
                    'module_id': gender_module.id,
                    'name': '未知',
                    'field_type': 'dictionary_item',
                    'description': '性别未知',
                    'options': json.dumps([{'key': '0', 'value': '未知', 'category': '基础信息'}]),
                    'required': False,
                    'order': 3,
                    'group': '基础信息'
                }
            ]
            
            for field_data in gender_fields:
                field = StandardModuleField(**field_data)
                db.session.add(field)
        
        db.session.commit()
        
        # 重新获取模块列表
        modules = StandardModule.query.all()
    
    return render_template('admin/standard_modules.html', 
                          modules=modules,
                          now=datetime.now)

@admin_bp.route('/standard_module/<int:module_id>')
@login_required
@admin_required
def get_standard_module(module_id):
    """获取标准模块详情"""
    module = StandardModule.query.get_or_404(module_id)
    fields = StandardModuleField.query.filter_by(module_id=module_id).order_by(StandardModuleField.order).all()
    
    module_data = module.to_dict()
    module_data['fields'] = [field.to_dict() for field in fields]
    
    return jsonify(module_data)

@admin_bp.route('/standard_module/create', methods=['POST'])
@login_required
@admin_required
def create_standard_module():
    """创建标准模块"""
    data = request.json
    
    if not data or not data.get('name'):
        return jsonify({'success': False, 'message': '模块名称不能为空'}), 400
    
    # 创建新模块
    module = StandardModule(
        name=data.get('name'),
        description=data.get('description', ''),
        module_type=data.get('module_type', 'form'),
        created_by=current_user.id
    )
    
    db.session.add(module)
    db.session.flush()  # 获取新创建的模块ID
    
    # 添加字段
    fields_data = data.get('fields', [])
    for idx, field_data in enumerate(fields_data):
        if not field_data.get('name'):
            continue
            
        field = StandardModuleField(
            module_id=module.id,
            name=field_data.get('name'),
            field_type=field_data.get('field_type', 'text'),
            description=field_data.get('description', ''),
            options=json.dumps(field_data.get('options', [])) if field_data.get('options') else None,
            required=field_data.get('required', False),
            order=idx + 1,
            group=field_data.get('group', ''),
            score=field_data.get('score')
        )
        db.session.add(field)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': '标准模块创建成功',
        'module_id': module.id
    })

@admin_bp.route('/standard_module/update/<int:module_id>', methods=['PUT'])
@login_required
@admin_required
def update_standard_module(module_id):
    """更新标准模块"""
    module = StandardModule.query.get_or_404(module_id)
    data = request.json
    
    if not data:
        return jsonify({'success': False, 'message': '数据不能为空'}), 400
    
    # 更新模块基本信息
    module.name = data.get('name', module.name)
    module.description = data.get('description', module.description)
    module.module_type = data.get('module_type', module.module_type)
    module.updated_at = datetime.utcnow()
    
    # 更新字段
    fields_data = data.get('fields', [])
    
    # 删除原有字段
    if data.get('replace_fields', False):
        StandardModuleField.query.filter_by(module_id=module_id).delete()
    
    # 添加新字段
    for idx, field_data in enumerate(fields_data):
        if not field_data.get('name'):
            continue
            
        # 如果字段已存在则更新，否则创建新字段
        field_id = field_data.get('id')
        if field_id:
            field = StandardModuleField.query.get(field_id)
            if field and field.module_id == module_id:
                field.name = field_data.get('name')
                field.field_type = field_data.get('field_type', field.field_type)
                field.description = field_data.get('description', field.description)
                field.options = json.dumps(field_data.get('options', [])) if field_data.get('options') else field.options
                field.required = field_data.get('required', field.required)
                field.order = idx + 1
                field.group = field_data.get('group', field.group)
                field.score = field_data.get('score', field.score)
        else:
            field = StandardModuleField(
                module_id=module_id,
                name=field_data.get('name'),
                field_type=field_data.get('field_type', 'text'),
                description=field_data.get('description', ''),
                options=json.dumps(field_data.get('options', [])) if field_data.get('options') else None,
                required=field_data.get('required', False),
                order=idx + 1,
                group=field_data.get('group', ''),
                score=field_data.get('score')
            )
            db.session.add(field)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': '标准模块更新成功',
        'module_id': module.id
    })

@admin_bp.route('/standard_module/delete/<int:module_id>', methods=['DELETE'])
@login_required
@admin_required
def delete_standard_module(module_id):
    """删除标准模块"""
    module = StandardModule.query.get_or_404(module_id)
    
    # 删除模块及其关联字段
    db.session.delete(module)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': '标准模块删除成功'
    })

@admin_bp.route('/standard_modules/list')
@login_required
@admin_required
def list_standard_modules():
    """API endpoint to list all standard modules for use in other parts of the application"""
    try:
        modules = StandardModule.query.all()
        modules_list = [module.to_dict() for module in modules]
        return jsonify({
            'success': True,
            'modules': modules_list
        })
    except Exception as e:
        app.logger.error(f"Error fetching standard modules list: {str(e)}")
        return jsonify({
            'success': False,
            'message': f"获取标准模块列表失败: {str(e)}"
        }), 500

@admin_bp.route('/standard_module/<int:module_id>/fields')
@login_required
@admin_required
def get_standard_module_fields(module_id):
    """API endpoint to get fields for a specific standard module"""
    try:
        module = StandardModule.query.get_or_404(module_id)
        fields = [field.to_dict() for field in module.fields]
        return jsonify({
            'success': True,
            'module_name': module.name,
            'module_type': module.module_type,
            'fields': fields
        })
    except Exception as e:
        app.logger.error(f"Error fetching fields for module {module_id}: {str(e)}")
        return jsonify({
            'success': False,
            'message': f"获取模块字段失败: {str(e)}"
        }), 500
        
@admin_bp.route('/api/scale_types/<string:scale_type>')
@login_required
def get_scale_type(scale_type):
    """获取量表类型的选项数据"""
    try:
        # 目前支持的量表类型
        scale_data = {
            'likert5': [
                {'value': '1', 'label': '非常不符合/完全不同意', 'score': 1},
                {'value': '2', 'label': '不符合/不同意', 'score': 2},
                {'value': '3', 'label': '中立/一般', 'score': 3},
                {'value': '4', 'label': '符合/同意', 'score': 4},
                {'value': '5', 'label': '非常符合/完全同意', 'score': 5},
            ],
            'likert7': [
                {'value': '1', 'label': '非常不符合', 'score': 1},
                {'value': '2', 'label': '不符合', 'score': 2},
                {'value': '3', 'label': '有点不符合', 'score': 3},
                {'value': '4', 'label': '中立', 'score': 4},
                {'value': '5', 'label': '有点符合', 'score': 5},
                {'value': '6', 'label': '符合', 'score': 6},
                {'value': '7', 'label': '非常符合', 'score': 7},
            ],
            'severity5': [
                {'value': '0', 'label': '无', 'score': 0},
                {'value': '1', 'label': '轻度', 'score': 1},
                {'value': '2', 'label': '中度', 'score': 2},
                {'value': '3', 'label': '重度', 'score': 3},
                {'value': '4', 'label': '极重度', 'score': 4},
            ],
            'frequency5': [
                {'value': '0', 'label': '从不', 'score': 0},
                {'value': '1', 'label': '很少', 'score': 1},
                {'value': '2', 'label': '有时', 'score': 2},
                {'value': '3', 'label': '经常', 'score': 3},
                {'value': '4', 'label': '总是', 'score': 4},
            ],
            'yes_no': [
                {'value': '0', 'label': '否', 'score': 0},
                {'value': '1', 'label': '是', 'score': 1},
            ],
            'true_false': [
                {'value': '0', 'label': '错误', 'score': 0},
                {'value': '1', 'label': '正确', 'score': 1},
            ],
        }
        
        if scale_type in scale_data:
            return jsonify(scale_data[scale_type])
        else:
            return jsonify({'error': f'未知的量表类型: {scale_type}'}), 400
    except Exception as e:
        app.logger.error(f"获取量表类型数据时出错: {str(e)}")
        return jsonify({
            'error': '获取量表类型数据时发生错误',
            'details': str(e)
        }), 500

