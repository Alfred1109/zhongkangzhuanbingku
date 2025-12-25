# 备份的重复路由代码 - 从app.py第6046-6210行删除
# 备份时间: 2025-01-03
# 原因: 解决Flask路由冲突导致的"录入数据"功能卡住问题

# 重复的路由1: /api/datasets/<int:dataset_id>/custom_fields (第6046-6108行)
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
        # 从数据库获取数据集
        dataset = DataSet.query.get(dataset_id)
        
        # 权限检查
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

# 重复的路由2: /api/datasets/<int:dataset_id>/db_custom_fields (第6111-6210行)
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
