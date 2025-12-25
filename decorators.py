from functools import wraps
from flask import redirect, url_for, flash, request, jsonify
from flask_login import current_user

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            # 检查是否为AJAX请求
            if request.is_json or request.headers.get('Content-Type') == 'application/json' or 'application/json' in request.headers.get('Accept', ''):
                return jsonify({
                    'success': False,
                    'message': '您没有访问该页面的权限',
                    'redirect': url_for('login')
                }), 403
            flash('您没有访问该页面的权限')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def doctor_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            # 检查是否为AJAX请求
            if request.is_json or request.headers.get('Content-Type') == 'application/json' or 'application/json' in request.headers.get('Accept', ''):
                return jsonify({
                    'success': False,
                    'message': '请先登录',
                    'redirect': url_for('login')
                }), 401
            flash('请先登录')
            return redirect(url_for('login'))

        if current_user.role != 'doctor':
            # 检查是否为AJAX请求
            if request.is_json or request.headers.get('Content-Type') == 'application/json' or 'application/json' in request.headers.get('Accept', ''):
                return jsonify({
                    'success': False,
                    'message': '您没有访问该页面的权限',
                    'redirect': url_for('admin_dashboard') if current_user.role == 'admin' else url_for('login')
                }), 403

            flash('您没有访问该页面的权限')

            # 如果是管理员，重定向到管理员首页
            if current_user.role == 'admin':
                return redirect(url_for('admin_dashboard'))

            # 其他情况返回登录页面
            return redirect(url_for('login'))

        return f(*args, **kwargs)
    return decorated_function

def api_key_required(f):
    """API key验证装饰器"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # 从请求头中获取API key
        api_key = request.headers.get('X-API-Key') or request.headers.get('Authorization')

        # 如果Authorization头存在，尝试提取不同格式的token
        if api_key and isinstance(api_key, str):
            if api_key.startswith('Bearer '):
                api_key = api_key[7:]  # 移除 'Bearer ' 前缀
            elif api_key.startswith('ApiKey '):
                api_key = api_key[7:]  # 移除 'ApiKey ' 前缀

        if not api_key:
            return jsonify({
                'success': False,
                'message': '缺少API key，请在请求头中提供X-API-Key或Authorization'
            }), 401

        # 验证API key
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

        # 将用户信息添加到请求上下文中
        request.api_user = user

        return f(*args, **kwargs)
    return decorated_function