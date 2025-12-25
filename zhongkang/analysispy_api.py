#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
analysispy API接口
负责连接analysispy分析功能与web应用
"""

import os
import json
import pandas as pd
import numpy as np
from flask import Blueprint, request, jsonify, current_app, send_file
import traceback
import tempfile
from datetime import datetime
import uuid
import io
import sys
import time

# Add the project root to the path so we can import from it
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入analysispy模块
from analysispy.utils import db as analysis_db
from analysispy.modules.descriptive import app as descriptive_app
from analysispy.modules.hypothesis import app as hypothesis_app
from analysispy.modules.regression import app as regression_app
from analysispy.modules.survival import app as survival_app
from analysispy.modules.causal import app as causal_app
from analysispy.modules.network import app as network_app
from analysispy.modules.time_series import app as time_series_app
from analysispy.modules.clustering import app as clustering_app

# 导入数据转换层
from analysispy.utils.data_layer import DataLayer
from analysispy.utils.temp_file_manager import TempFileManager
from analysispy.utils.data_conversion import ResultCache

# 创建分析API蓝图
analysis_api = Blueprint('analysis_api', __name__, url_prefix='/api/analysis')

# 创建临时目录保存结果
TEMP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tmp', 'analysis')
os.makedirs(TEMP_DIR, exist_ok=True)

# 工具和模块映射
ANALYSIS_MODULES = {
    'descriptive': descriptive_app,
    'hypothesis': hypothesis_app,
    'regression': regression_app,
    'survival': survival_app,
    'causal': causal_app,
    'network': network_app,
    'time_series': time_series_app,
    'clustering': clustering_app
}

# 结果缓存
analysis_results_cache = {}

# 工具函数 - 数据集转换
def convert_to_dataframe(dataset_data, metadata=None):
    """将项目数据转换为pandas DataFrame格式"""
    try:
        # 使用数据转换层的转换功能
        from analysispy.utils.data_conversion import DataConversion
        return DataConversion.convert_to_dataframe(dataset_data)
    except Exception as e:
        current_app.logger.error(f"数据转换错误: {str(e)}")
        return None

# 工具函数 - 创建临时数据库
def create_temp_db(df, table_name='dataset'):
    """创建临时SQLite数据库供analysispy使用"""
    try:
        # 使用数据转换层创建临时数据库
        db_path, table = DataLayer.create_temp_db(df, table_name)
        if not db_path:
            raise ValueError("创建临时数据库失败")
        
        return db_path, table
    except Exception as e:
        current_app.logger.error(f"创建临时数据库错误: {str(e)}")
        return None, None

# 工具函数 - 清理临时文件
def cleanup_temp_files(older_than_hours=24):
    """清理超过指定时间的临时文件"""
    try:
        # 使用数据转换层清理临时文件
        files_count = TempFileManager.cleanup_old_files(hours=older_than_hours)
        current_app.logger.info(f"清理了{files_count}个临时文件")
        return True
    except Exception as e:
        current_app.logger.error(f"清理临时文件错误: {str(e)}")
        return False

# 工具函数 - 获取数据集
def get_dataset(dataset_id):
    """获取指定ID的数据集并转换为DataFrame格式
    
    参数:
    dataset_id (str): 数据集ID
    
    返回:
    DataFrame: 数据集的DataFrame表示
    """
    try:
        # 直接使用我们的数据获取函数
        df = get_dataset_data(dataset_id)
        if df is None:
            current_app.logger.error(f"获取数据集失败: {dataset_id}")
            return None
            
        return df
        
    except Exception as e:
        current_app.logger.error(f"获取数据集错误: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return None

def get_dataset_data(dataset_id):
    """
    从DatasetEntry中获取数据集数据并转换为DataFrame
    
    参数:
    dataset_id: 数据集ID
    
    返回:
    DataFrame: 数据集DataFrame
    """
    try:
        from models import DataSet, DatasetEntry
        import json
        
        # 获取数据集基本信息
        dataset = DataSet.query.get(dataset_id)
        if not dataset:
            current_app.logger.error(f"数据集不存在: {dataset_id}")
            return None
        
        # 获取数据集的所有条目
        entries = DatasetEntry.query.filter_by(dataset_id=dataset_id).all()
        if not entries:
            current_app.logger.error(f"数据集 {dataset_id} 没有数据条目")
            return None
        
        # 解析JSON数据并转换为DataFrame
        data_list = []
        for entry in entries:
            try:
                entry_data = json.loads(entry.data)
                data_list.append(entry_data)
            except json.JSONDecodeError as e:
                current_app.logger.warning(f"跳过无效的JSON数据条目 {entry.id}: {str(e)}")
                continue
        
        if not data_list:
            current_app.logger.error(f"数据集 {dataset_id} 没有有效的数据条目")
            return None
        
        # 转换为DataFrame
        df = pd.DataFrame(data_list)
        current_app.logger.info(f"成功加载数据集 {dataset_id}，包含 {len(df)} 行, {len(df.columns)} 列")
        
        return df
        
    except Exception as e:
        current_app.logger.error(f"获取数据集数据失败: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return None

# API路由 - 获取分析模块列表
@analysis_api.route('/modules', methods=['GET'])
def get_modules():
    """获取可用的分析模块列表"""
    try:
        modules = list(ANALYSIS_MODULES.keys())
        return jsonify({
            'success': True,
            'modules': modules
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f"获取模块列表失败: {str(e)}"
        }), 500

# API路由 - 描述统计分析
@analysis_api.route('/descriptive', methods=['POST'])
def descriptive_analysis():
    """执行描述统计分析"""
    try:
        # 获取请求数据
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': "请求数据无效"
            }), 400
        
        # 获取必要参数
        dataset_id = data.get('dataset_id')
        variables = data.get('variables', [])
        stats = data.get('stats', [])
        
        if not dataset_id or not variables:
            return jsonify({
                'success': False,
                'message': "缺少必要参数: dataset_id 或 variables"
            }), 400
        
        # 从数据库获取数据集
        # 注意：这里需要根据实际项目数据库结构获取数据
        # 这只是示例代码，需要根据实际情况调整
        from models import DataSet, DatasetField
        
        # 获取数据集
        if dataset_id == 'all':
            # 处理多数据集合并的情况
            pass
        else:
            # 获取单个数据集
            dataset = DataSet.query.get(dataset_id)
            if not dataset:
                return jsonify({
                    'success': False,
                    'message': f"数据集不存在: {dataset_id}"
                }), 404
            
            # 获取数据集数据（已经是DataFrame格式）
            df = get_dataset_data(dataset_id)
            if df is None:
                return jsonify({
                    'success': False,
                    'message': f"获取数据集数据失败: {dataset_id}"
                }), 500
            
            # 过滤变量
            if variables and variables[0] != 'all':
                # 确保所有请求的变量都存在
                available_cols = set(df.columns)
                requested_cols = set(variables)
                missing_cols = requested_cols - available_cols
                
                if missing_cols:
                    return jsonify({
                        'success': False,
                        'message': f"请求的变量不存在: {', '.join(missing_cols)}"
                    }), 400
                
                df = df[variables]
            
            # 创建临时数据库
            db_path, table_name = create_temp_db(df)
            if not db_path:
                return jsonify({
                    'success': False,
                    'message': "创建临时数据库失败"
                }), 500
            
            # 连接到临时数据库
            analysis_db.connect_db(db_path)
            
            # 运行描述性统计分析
            # 这里的逻辑需要根据analysispy实际实现调整
            
            # 生成结果
            results = []
            
            # 处理数值型变量
            num_cols = df.select_dtypes(include=['float', 'int']).columns
            for col in num_cols:
                if col in variables or variables[0] == 'all':
                    stat_result = {
                        'variable': col,
                        'type': 'numeric'
                    }
                    
                    # 计算请求的统计量
                    if 'mean' in stats or not stats:
                        stat_result['mean'] = float(df[col].mean())
                    if 'median' in stats or not stats:
                        stat_result['median'] = float(df[col].median())
                    if 'sd' in stats or not stats:
                        stat_result['sd'] = float(df[col].std())
                    if 'min' in stats or not stats:
                        stat_result['min'] = float(df[col].min())
                    if 'max' in stats or not stats:
                        stat_result['max'] = float(df[col].max())
                    if 'q1' in stats:
                        stat_result['q1'] = float(df[col].quantile(0.25))
                    if 'q3' in stats:
                        stat_result['q3'] = float(df[col].quantile(0.75))
                    
                    results.append(stat_result)
            
            # 处理分类变量
            cat_cols = df.select_dtypes(include=['object', 'category']).columns
            for col in cat_cols:
                if col in variables or variables[0] == 'all':
                    value_counts = df[col].value_counts()
                    categories = []
                    
                    for value, count in value_counts.items():
                        categories.append({
                            'value': str(value),
                            'count': int(count),
                            'percentage': round(float(count) / len(df) * 100, 2)
                        })
                    
                    results.append({
                        'variable': col,
                        'type': 'categorical',
                        'categories': categories
                    })
            
            # 断开数据库连接
            analysis_db.disconnect_db()
            
            # 缓存结果
            cache_id = str(uuid.uuid4())
            analysis_results_cache[cache_id] = {
                'results': results,
                'timestamp': datetime.now(),
                'dataset_id': dataset_id,
                'variables': variables,
                'stats': stats
            }
            
            return jsonify({
                'success': True,
                'results': results,
                'cache_id': cache_id
            })
            
    except Exception as e:
        current_app.logger.error(f"描述性统计分析错误: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f"描述性统计分析错误: {str(e)}"
        }), 500

# API路由 - 假设检验
@analysis_api.route('/hypothesis', methods=['POST'])
def hypothesis_testing():
    """执行假设检验分析"""
    try:
        # 获取请求数据
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': "请求数据无效"
            }), 400
        
        # 获取必要参数
        dataset_id = data.get('dataset_id')
        test_type = data.get('test_type')
        alpha = data.get('alpha', 0.05)
        
        if not dataset_id or not test_type:
            return jsonify({
                'success': False,
                'message': "缺少必要参数: dataset_id 或 test_type"
            }), 400
        
        # 获取数据集
        df = get_dataset(dataset_id)
        if df is None or df.empty:
            return jsonify({
                'success': False,
                'message': f'无法加载数据集 {dataset_id}'
            }), 400
        
        # 导入必要的统计检验函数
        from scipy import stats
        import numpy as np
        
        results = {}
        
        # 根据检验类型执行相应的统计检验
        if test_type == 'ttest_1samp':
            # 单样本t检验
            variable = data.get('variable')
            test_value = data.get('test_value', 0)
            alternative = data.get('alternative', 'two-sided')
            
            if not variable or variable not in df.columns:
                return jsonify({
                    'success': False,
                    'message': f'变量 {variable} 不存在'
                }), 400
            
            # 获取数值数据并去除缺失值
            sample_data = pd.to_numeric(df[variable], errors='coerce').dropna()
            
            if len(sample_data) == 0:
                return jsonify({
                    'success': False,
                    'message': '没有有效的数值数据'
                }), 400
            
            # 执行单样本t检验
            statistic, p_value = stats.ttest_1samp(sample_data, test_value, alternative=alternative)
            
            # 计算效应量 (Cohen's d)
            effect_size = (sample_data.mean() - test_value) / sample_data.std()
            
            # 计算置信区间
            confidence_level = 1 - alpha
            dof = len(sample_data) - 1
            t_critical = stats.t.ppf((1 + confidence_level) / 2, dof)
            margin_of_error = t_critical * (sample_data.std() / np.sqrt(len(sample_data)))
            ci_lower = sample_data.mean() - margin_of_error
            ci_upper = sample_data.mean() + margin_of_error
            
            results = {
                'test_type': test_type,
                'variables': [variable],
                'sample_size': len(sample_data),
                'alpha': alpha,
                'statistic': float(statistic),
                'p_value': float(p_value),
                'degrees_of_freedom': dof,
                'effect_size': float(effect_size),
                'confidence_interval': [float(ci_lower), float(ci_upper)],
                'sample_mean': float(sample_data.mean()),
                'test_value': test_value,
                'conclusion': f'在α={alpha}的显著性水平下，' + 
                             ('拒绝' if p_value < alpha else '不拒绝') + '零假设',
                'interpretation': f'样本均值为 {sample_data.mean():.4f}，' +
                                f'与检验值 {test_value} ' +
                                ('存在显著差异' if p_value < alpha else '不存在显著差异'),
                'null_hypothesis': f'总体均值等于 {test_value}',
                'alternative_hypothesis': f'总体均值不等于 {test_value}' if alternative == 'two-sided' 
                                         else f'总体均值{"小于" if alternative == "less" else "大于"} {test_value}'
            }
            
        elif test_type == 'ttest_ind':
            # 独立样本t检验
            variable = data.get('variable')
            group_var = data.get('group_var')
            alternative = data.get('alternative', 'two-sided')
            equal_var = data.get('equal_var', True)
            
            if not variable or variable not in df.columns:
                return jsonify({
                    'success': False,
                    'message': f'连续变量 {variable} 不存在'
                }), 400
            
            if not group_var or group_var not in df.columns:
                return jsonify({
                    'success': False,
                    'message': f'分组变量 {group_var} 不存在'
                }), 400
            
            # 获取数据并去除缺失值
            clean_df = df[[variable, group_var]].dropna()
            clean_df[variable] = pd.to_numeric(clean_df[variable], errors='coerce')
            clean_df = clean_df.dropna()
            
            # 获取分组
            groups = clean_df[group_var].unique()
            if len(groups) != 2:
                return jsonify({
                    'success': False,
                    'message': f'分组变量必须有且仅有2个分组，当前有 {len(groups)} 个'
                }), 400
            
            group1_data = clean_df[clean_df[group_var] == groups[0]][variable]
            group2_data = clean_df[clean_df[group_var] == groups[1]][variable]
            
            # 执行独立样本t检验
            statistic, p_value = stats.ttest_ind(group1_data, group2_data, 
                                                alternative=alternative, equal_var=equal_var)
            
            # 计算效应量 (Cohen's d)
            pooled_std = np.sqrt(((len(group1_data) - 1) * group1_data.var() + 
                                (len(group2_data) - 1) * group2_data.var()) / 
                               (len(group1_data) + len(group2_data) - 2))
            effect_size = (group1_data.mean() - group2_data.mean()) / pooled_std
            
            results = {
                'test_type': test_type,
                'variables': [variable, group_var],
                'sample_size': len(clean_df),
                'alpha': alpha,
                'statistic': float(statistic),
                'p_value': float(p_value),
                'degrees_of_freedom': len(group1_data) + len(group2_data) - 2,
                'effect_size': float(effect_size),
                'group1_mean': float(group1_data.mean()),
                'group2_mean': float(group2_data.mean()),
                'group1_size': len(group1_data),
                'group2_size': len(group2_data),
                'conclusion': f'在α={alpha}的显著性水平下，' + 
                             ('拒绝' if p_value < alpha else '不拒绝') + '零假设',
                'interpretation': f'组 {groups[0]} 均值为 {group1_data.mean():.4f}，' +
                                f'组 {groups[1]} 均值为 {group2_data.mean():.4f}，' +
                                ('存在显著差异' if p_value < alpha else '不存在显著差异'),
                'null_hypothesis': '两组总体均值相等',
                'alternative_hypothesis': '两组总体均值不相等' if alternative == 'two-sided'
                                         else f'组1总体均值{"小于" if alternative == "less" else "大于"}组2总体均值'
            }
            
        elif test_type == 'chi2':
            # 卡方检验
            var1 = data.get('variable1')
            var2 = data.get('variable2')
            continuity = data.get('continuity_correction', False)
            
            if not var1 or var1 not in df.columns:
                return jsonify({
                    'success': False,
                    'message': f'变量1 {var1} 不存在'
                }), 400
            
            if var2 and var2 not in df.columns:
                return jsonify({
                    'success': False,
                    'message': f'变量2 {var2} 不存在'
                }), 400
            
            if var2:
                # 独立性检验（两个变量）
                contingency_table = pd.crosstab(df[var1], df[var2])
                statistic, p_value, dof, expected = stats.chi2_contingency(contingency_table, 
                                                                          correction=continuity)
                
                results = {
                    'test_type': test_type,
                    'variables': [var1, var2],
                    'sample_size': contingency_table.sum().sum(),
                    'alpha': alpha,
                    'statistic': float(statistic),
                    'p_value': float(p_value),
                    'degrees_of_freedom': int(dof),
                    'conclusion': f'在α={alpha}的显著性水平下，' + 
                                 ('拒绝' if p_value < alpha else '不拒绝') + '零假设',
                    'interpretation': f'变量 {var1} 和 {var2} ' +
                                    ('存在显著关联' if p_value < alpha else '不存在显著关联'),
                    'null_hypothesis': f'{var1} 和 {var2} 相互独立',
                    'alternative_hypothesis': f'{var1} 和 {var2} 存在关联'
                }
            else:
                # 拟合优度检验（单变量）
                observed = df[var1].value_counts()
                expected_freq = len(df) / len(observed)  # 假设等频分布
                expected = [expected_freq] * len(observed)
                
                statistic, p_value = stats.chisquare(observed, expected)
                
                results = {
                    'test_type': test_type,
                    'variables': [var1],
                    'sample_size': len(df),
                    'alpha': alpha,
                    'statistic': float(statistic),
                    'p_value': float(p_value),
                    'degrees_of_freedom': len(observed) - 1,
                    'conclusion': f'在α={alpha}的显著性水平下，' + 
                                 ('拒绝' if p_value < alpha else '不拒绝') + '零假设',
                    'interpretation': f'变量 {var1} ' +
                                    ('不符合' if p_value < alpha else '符合') + '期望分布',
                    'null_hypothesis': f'{var1} 符合期望分布',
                    'alternative_hypothesis': f'{var1} 不符合期望分布'
                }
        
        else:
            return jsonify({
                'success': False,
                'message': f'不支持的检验类型: {test_type}'
            }), 400
        
        # 生成缓存ID并存储结果
        cache_id = f"hypothesis_{int(time.time())}_{hash(str(results))}"
        analysis_results_cache[cache_id] = {
            'results': results,
            'timestamp': datetime.now(),
            'analysis_type': 'hypothesis_test'
        }
        
        results['cache_id'] = cache_id
        
        return jsonify({
            'success': True,
            'results': results,
            'message': "假设检验完成"
        })
        
    except Exception as e:
        current_app.logger.error(f"假设检验错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f"假设检验错误: {str(e)}"
        }), 500

# API路由 - 图表生成
@analysis_api.route('/chart', methods=['POST'])
def generate_chart():
    """生成分析图表"""
    try:
        # 获取请求数据
        data = request.get_json()
        if not data:
            return jsonify({
                'success': False,
                'message': "请求数据无效"
            }), 400
        
        # 获取必要参数
        cache_id = data.get('cache_id')
        chart_type = data.get('chart_type')
        variables = data.get('variables', [])
        
        if not cache_id or not chart_type:
            return jsonify({
                'success': False,
                'message': "缺少必要参数: cache_id 或 chart_type"
            }), 400
        
        # 从缓存获取分析结果
        if cache_id not in analysis_results_cache:
            return jsonify({
                'success': False,
                'message': "分析结果已过期或不存在"
            }), 404
        
        # 生成图表
        # 这里实现图表生成逻辑...
        
        return jsonify({
            'success': True,
            'message': "图表生成功能即将实现",
            'chart_url': '/static/placeholder_chart.png'  # 示例URL
        })
        
    except Exception as e:
        current_app.logger.error(f"图表生成错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f"图表生成错误: {str(e)}"
        }), 500

# API路由 - 下载结果
@analysis_api.route('/download/<cache_id>', methods=['GET'])
def download_results(cache_id):
    """下载分析结果"""
    try:
        format_type = request.args.get('format', 'csv')
        
        if cache_id not in analysis_results_cache:
            return jsonify({
                'success': False,
                'message': "分析结果已过期或不存在"
            }), 404
        
        # 获取缓存结果
        cache_data = analysis_results_cache[cache_id]
        results = cache_data['results']
        
        # 根据格式生成不同类型的文件
        if format_type == 'csv':
            # 转换结果为CSV格式
            output = io.StringIO()
            writer = pd.DataFrame(results).to_csv(output, index=False)
            output.seek(0)
            
            return send_file(
                io.BytesIO(output.getvalue().encode('utf-8')),
                mimetype='text/csv',
                as_attachment=True,
                download_name=f'analysis_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
            )
            
        elif format_type == 'json':
            return jsonify(results)
            
        elif format_type == 'excel':
            # 转换结果为Excel格式
            output = io.BytesIO()
            writer = pd.ExcelWriter(output, engine='xlsxwriter')
            pd.DataFrame(results).to_excel(writer, index=False, sheet_name='分析结果')
            writer.save()
            output.seek(0)
            
            return send_file(
                output,
                mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                as_attachment=True,
                download_name=f'analysis_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
            )
        
        else:
            return jsonify({
                'success': False,
                'message': f"不支持的导出格式: {format_type}"
            }), 400
            
    except Exception as e:
        current_app.logger.error(f"下载结果错误: {str(e)}")
        return jsonify({
            'success': False,
            'message': f"下载结果错误: {str(e)}"
        }), 500

# 因果推断分析API
@analysis_api.route('/causal', methods=['POST'])
def causal_inference_analysis():
    try:
        # 获取请求数据
        data = request.json
        
        # 验证必要参数
        if not data.get('dataset_id'):
            return jsonify({'success': False, 'message': '缺少数据集ID'})
        if not data.get('causal_method'):
            return jsonify({'success': False, 'message': '缺少因果推断方法'})
        if not data.get('treatment_var'):
            return jsonify({'success': False, 'message': '缺少处理变量'})
        if not data.get('outcome_var'):
            return jsonify({'success': False, 'message': '缺少结果变量'})
        if not data.get('covariates') or len(data.get('covariates')) == 0:
            return jsonify({'success': False, 'message': '缺少协变量'})
        
        # 获取数据集
        dataset_id = data['dataset_id']
        df = get_dataset(dataset_id)
        
        if df is None or df.empty:
            return jsonify({'success': False, 'message': f'无法加载数据集 {dataset_id}'})
        
        # 获取分析参数
        causal_method = data['causal_method']
        treatment_var = data['treatment_var']
        outcome_var = data['outcome_var']
        covariates = data['covariates']
        
        # 根据不同因果推断方法执行分析
        results = {}
        
        if causal_method == 'psm':
            # 执行倾向性得分匹配
            caliper = data.get('psm_caliper', 0.05)
            ratio = int(data.get('psm_ratio', 1))
            
            # 调用analysispy中的PSM方法
            from analysispy.causal import propensity_score_matching
            
            psm_results = propensity_score_matching(
                df=df,
                treatment=treatment_var,
                outcome=outcome_var,
                covariates=covariates,
                caliper=caliper,
                matching_ratio=ratio
            )
            
            results = {
                'method': 'PSM',
                'treatment_effect': {
                    'ate': psm_results.average_treatment_effect,
                    'att': psm_results.average_treatment_effect_treated,
                    'atc': psm_results.average_treatment_effect_control,
                    'std_error': psm_results.std_error,
                    'p_value': psm_results.p_value,
                    'ci_lower': psm_results.conf_int[0],
                    'ci_upper': psm_results.conf_int[1]
                },
                'balance': {
                    'before': psm_results.balance_before,
                    'after': psm_results.balance_after
                },
                'matching_summary': {
                    'treated_units': psm_results.n_treated,
                    'control_units': psm_results.n_control,
                    'matched_treated': psm_results.n_matched_treated,
                    'matched_control': psm_results.n_matched_control,
                    'unmatched_treated': psm_results.n_unmatched_treated,
                    'unmatched_control': psm_results.n_unmatched_control
                }
            }
            
        elif causal_method == 'ipw':
            # 执行逆概率加权
            trim = data.get('ipw_trim', True)
            
            # 调用analysispy中的IPW方法
            from analysispy.causal import inverse_probability_weighting
            
            ipw_results = inverse_probability_weighting(
                df=df,
                treatment=treatment_var,
                outcome=outcome_var,
                covariates=covariates,
                trim_weights=trim
            )
            
            results = {
                'method': 'IPW',
                'treatment_effect': {
                    'ate': ipw_results.average_treatment_effect,
                    'att': ipw_results.average_treatment_effect_treated,
                    'atc': ipw_results.average_treatment_effect_control,
                    'std_error': ipw_results.std_error,
                    'p_value': ipw_results.p_value,
                    'ci_lower': ipw_results.conf_int[0],
                    'ci_upper': ipw_results.conf_int[1]
                },
                'weights_summary': {
                    'min_weight': ipw_results.weights_summary['min'],
                    'max_weight': ipw_results.weights_summary['max'],
                    'mean_weight': ipw_results.weights_summary['mean'],
                    'median_weight': ipw_results.weights_summary['median']
                },
                'balance': {
                    'before': ipw_results.balance_before,
                    'after': ipw_results.balance_after
                }
            }
            
        elif causal_method == 'matching':
            # 执行匹配法
            method = data.get('matching_method', 'nearest')
            replace = data.get('matching_replace', False)
            
            # 调用analysispy中的Matching方法
            from analysispy.causal import matching
            
            matching_results = matching(
                df=df,
                treatment=treatment_var,
                outcome=outcome_var,
                covariates=covariates,
                method=method,
                replace=replace
            )
            
            results = {
                'method': 'Matching',
                'method_details': method,
                'treatment_effect': {
                    'ate': matching_results.average_treatment_effect,
                    'att': matching_results.average_treatment_effect_treated,
                    'std_error': matching_results.std_error,
                    'p_value': matching_results.p_value,
                    'ci_lower': matching_results.conf_int[0],
                    'ci_upper': matching_results.conf_int[1]
                },
                'matching_summary': {
                    'treated_units': matching_results.n_treated,
                    'control_units': matching_results.n_control,
                    'matched_pairs': matching_results.n_matched_pairs
                },
                'balance': {
                    'before': matching_results.balance_before,
                    'after': matching_results.balance_after
                }
            }
            
        elif causal_method == 'did':
            # 执行双重差分法
            time_var = data.get('time_var')
            parallel_test = data.get('parallel_test', True)
            
            if not time_var:
                return jsonify({'success': False, 'message': '双重差分法需要提供时间变量'})
                
            # 调用analysispy中的DID方法
            from analysispy.causal import difference_in_differences
            
            did_results = difference_in_differences(
                df=df,
                treatment=treatment_var,
                outcome=outcome_var,
                time=time_var,
                covariates=covariates,
                test_parallel_trends=parallel_test
            )
            
            results = {
                'method': 'DiD',
                'treatment_effect': {
                    'did_estimate': did_results.did_estimate,
                    'std_error': did_results.std_error,
                    'p_value': did_results.p_value,
                    'ci_lower': did_results.conf_int[0],
                    'ci_upper': did_results.conf_int[1]
                },
                'groups': {
                    'pre_treatment': {
                        'treated': did_results.pre_treatment_treated,
                        'control': did_results.pre_treatment_control
                    },
                    'post_treatment': {
                        'treated': did_results.post_treatment_treated,
                        'control': did_results.post_treatment_control
                    }
                }
            }
            
            if parallel_test and hasattr(did_results, 'parallel_trends_test'):
                results['parallel_trends'] = {
                    'test_statistic': did_results.parallel_trends_test['statistic'],
                    'p_value': did_results.parallel_trends_test['p_value'],
                    'assumption_met': did_results.parallel_trends_test['assumption_met']
                }
        
        else:
            return jsonify({'success': False, 'message': f'不支持的因果推断方法: {causal_method}'})
        
        # 返回分析结果
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        # 捕获所有异常并返回错误信息
        return jsonify({
            'success': False,
            'message': f'因果推断分析出错: {str(e)}',
            'error_type': type(e).__name__
        })

# 网络分析API
@analysis_api.route('/network', methods=['POST'])
def network_analysis():
    try:
        # 获取请求数据
        data = request.json
        
        # 验证必要参数
        if not data.get('dataset_id'):
            return jsonify({'success': False, 'message': '缺少数据集ID'})
        if not data.get('network_type'):
            return jsonify({'success': False, 'message': '缺少网络分析类型'})
        
        # 获取数据集
        dataset_id = data['dataset_id']
        df = get_dataset(dataset_id)
        
        if df is None or df.empty:
            return jsonify({'success': False, 'message': f'无法加载数据集 {dataset_id}'})
        
        # 获取分析参数
        network_type = data['network_type']
        
        # 根据不同网络分析类型执行分析
        results = {}
        
        if network_type == 'correlation':
            # 执行相关性网络分析
            variables = data.get('variables', [])
            if not variables or len(variables) < 2:
                return jsonify({'success': False, 'message': '需要至少2个变量进行相关性网络分析'})
                
            corr_method = data.get('corr_method', 'pearson')
            threshold = data.get('threshold', 0.3)
            
            # 调试信息：记录接收到的参数
            current_app.logger.info(f"网络分析参数: variables={variables}, df.columns={list(df.columns)}")
            
            # 检查变量是否存在于数据集中
            missing_vars = [var for var in variables if var not in df.columns]
            if missing_vars:
                return jsonify({'success': False, 'message': f'变量不存在于数据集中: {missing_vars}。可用变量: {list(df.columns)}'})
            
            # 保留仅需要的变量
            df_network = df[variables].copy()
            
            # 调试信息：记录数据类型
            current_app.logger.info(f"选择的变量数据类型: {df_network.dtypes.to_dict()}")
            
            # 计算相关性矩阵
            network_results = perform_correlation_network_analysis(
                df=df_network,
                method=corr_method,
                threshold=threshold
            )
            
            # 转换结果
            results = {
                'network_type': 'correlation',
                'method': corr_method,
                'threshold': threshold,
                'nodes': network_results.nodes,
                'edges': network_results.edges,
                'centrality': network_results.centrality_measures,
                'communities': network_results.communities,
                'stats': {
                    'n_nodes': network_results.n_nodes,
                    'n_edges': network_results.n_edges,
                    'density': network_results.density,
                    'avg_path_length': network_results.average_path_length,
                    'avg_clustering': network_results.average_clustering
                }
            }
            
        elif network_type == 'cooccurrence':
            # 执行共现网络分析
            event_var = data.get('event_var')
            entity_var = data.get('entity_var')
            
            if not event_var or not entity_var:
                return jsonify({'success': False, 'message': '需要提供事件变量和实体变量'})
                
            weight_threshold = data.get('weight_threshold', 2)
            
            # 执行共现网络分析
            network_results = perform_cooccurrence_network_analysis(
                df=df,
                event_column=event_var,
                entity_column=entity_var,
                weight_threshold=weight_threshold
            )
            
            # 转换结果
            results = {
                'network_type': 'cooccurrence',
                'weight_threshold': weight_threshold,
                'nodes': network_results.nodes,
                'edges': network_results.edges,
                'centrality': network_results.centrality_measures,
                'communities': network_results.communities,
                'stats': {
                    'n_nodes': network_results.n_nodes,
                    'n_edges': network_results.n_edges,
                    'density': network_results.density,
                    'avg_path_length': network_results.average_path_length,
                    'avg_clustering': network_results.average_clustering
                }
            }
            
        elif network_type == 'bipartite':
            # 执行二分网络分析
            left_var = data.get('left_var')
            right_var = data.get('right_var')
            
            if not left_var or not right_var:
                return jsonify({'success': False, 'message': '需要提供左侧和右侧变量'})
                
            weight_var = data.get('weight_var')
            
            # 执行二分网络分析
            network_results = perform_bipartite_network_analysis(
                df=df,
                left_column=left_var,
                right_column=right_var,
                weight_column=weight_var
            )
            
            # 转换结果
            results = {
                'network_type': 'bipartite',
                'nodes': {
                    'left': network_results.left_nodes,
                    'right': network_results.right_nodes
                },
                'edges': network_results.edges,
                'centrality': {
                    'left': network_results.left_centrality,
                    'right': network_results.right_centrality
                },
                'stats': {
                    'n_left_nodes': network_results.n_left_nodes,
                    'n_right_nodes': network_results.n_right_nodes,
                    'n_edges': network_results.n_edges,
                    'density': network_results.density
                }
            }
            
        else:
            return jsonify({'success': False, 'message': f'不支持的网络分析类型: {network_type}'})
        
        # 返回分析结果
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        # 捕获所有异常并返回错误信息
        return jsonify({
            'success': False,
            'message': f'网络分析出错: {str(e)}',
            'error_type': type(e).__name__
        })

# API路由 - 时间序列分析
@analysis_api.route('/timeseries', methods=['POST'])
def timeseries_analysis():
    try:
        # 获取请求数据
        data = request.json
        
        # 验证必要参数
        if not data.get('dataset_id'):
            return jsonify({'success': False, 'message': '缺少数据集ID'})
        if not data.get('time_column'):
            return jsonify({'success': False, 'message': '缺少时间列'})
        if not data.get('value_column'):
            return jsonify({'success': False, 'message': '缺少值列'})
        if not data.get('model_type'):
            return jsonify({'success': False, 'message': '缺少模型类型'})
        
        # 获取数据集
        dataset_id = data['dataset_id']
        df = get_dataset(dataset_id)
        
        if df is None or df.empty:
            return jsonify({'success': False, 'message': f'无法加载数据集 {dataset_id}'})
        
        # 获取分析参数
        time_column = data['time_column']
        value_column = data['value_column']
        model_type = data['model_type']
        seasonal = data.get('seasonal', True)
        periods = data.get('periods', 12)
        forecast_periods = data.get('forecast_periods', 10)
        
        # 检查列是否存在
        if time_column not in df.columns:
            return jsonify({'success': False, 'message': f'时间列不存在: {time_column}'})
        if value_column not in df.columns:
            return jsonify({'success': False, 'message': f'值列不存在: {value_column}'})
        
        # 校验模型类型
        valid_models = ['ARIMA', 'SARIMA', 'Prophet', '指数平滑']
        if model_type not in valid_models:
            return jsonify({
                'success': False, 
                'message': f'不支持的模型类型: {model_type}，支持的类型有: {", ".join(valid_models)}'
            })
        
        # 确保时间列是datetime类型
        try:
            if df[time_column].dtype != 'datetime64[ns]':
                df[time_column] = pd.to_datetime(df[time_column])
        except Exception as e:
            return jsonify({
                'success': False,
                'message': f'无法将时间列转换为日期时间格式: {str(e)}'
            })
        
        # 确保值列是数值类型
        if not np.issubdtype(df[value_column].dtype, np.number):
            return jsonify({
                'success': False,
                'message': f'值列必须是数值类型，当前类型: {df[value_column].dtype}'
            })
        
        # 检查是否有缓存结果
        cache_params = {
            'dataset_id': dataset_id,
            'time_column': time_column,
            'value_column': value_column,
            'model_type': model_type,
            'seasonal': seasonal,
            'periods': periods,
            'forecast_periods': forecast_periods
        }
        
        # 生成缓存键
        import hashlib
        import json
        params_str = json.dumps(cache_params, sort_keys=True)
        cache_key = f"timeseries_{hashlib.md5(params_str.encode()).hexdigest()}"
        
        # 尝试从缓存获取结果
        cached_result, meta = ResultCache.get_result(cache_key)
        if cached_result:
            current_app.logger.info(f"从缓存获取时间序列分析结果: {cache_key}")
            return jsonify({
                'success': True,
                'results': cached_result,
                'cache_id': cache_key,
                'from_cache': True
            })
        
        # 调用时间序列分析工具
        from analysispy.utils.time_series_analysis import time_series_analysis
        
        # 执行时间序列分析
        ts_results = time_series_analysis(
            df=df,
            time_column=time_column,
            value_column=value_column,
            model_type=model_type,
            seasonal=seasonal,
            periods=periods,
            forecast_periods=forecast_periods
        )
        
        # 转换结果为可序列化格式
        forecast_df = ts_results['forecast']
        
        # 将日期时间转换为字符串
        if pd.api.types.is_datetime64_any_dtype(forecast_df[time_column]):
            forecast_df[time_column] = forecast_df[time_column].dt.strftime('%Y-%m-%d %H:%M:%S')
        
        # 构建结果字典
        results = {
            'model_type': model_type,
            'seasonal': seasonal,
            'periods': periods,
            'metrics': {
                'rmse': float(ts_results['rmse']),
                'mae': float(ts_results['mae']),
                'mape': float(ts_results['mape']),
                'r2': float(ts_results['r2'])
            },
            'forecast': forecast_df.to_dict(orient='records'),
            'forecast_periods': forecast_periods,
            'train_periods': len(ts_results['train_data']),
            'test_periods': len(ts_results['test_data'])
        }
        
        # 缓存结果
        meta_info = {
            'dataset_id': dataset_id,
            'time_column': time_column,
            'value_column': value_column,
            'created': datetime.now().isoformat()
        }
        
        ResultCache.cache_result(
            result_data=results,
            analysis_type='timeseries',
            parameters=cache_params,
            meta_info=meta_info
        )
        
        # 返回分析结果
        return jsonify({
            'success': True,
            'results': results,
            'cache_id': cache_key
        })
        
    except Exception as e:
        # 捕获所有异常并返回错误信息
        current_app.logger.error(f"时间序列分析出错: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f'时间序列分析出错: {str(e)}',
            'error_type': type(e).__name__
        })

# API路由 - 聚类分析
@analysis_api.route('/clustering', methods=['POST'])
def clustering_analysis():
    try:
        # 获取请求数据
        data = request.json
        
        # 验证必要参数
        if not data.get('dataset_id'):
            return jsonify({'success': False, 'message': '缺少数据集ID'})
        if not data.get('variables'):
            return jsonify({'success': False, 'message': '缺少变量列表'})
        if not data.get('algorithm'):
            return jsonify({'success': False, 'message': '缺少聚类算法'})
        
        # 获取数据集
        dataset_id = data['dataset_id']
        df = get_dataset(dataset_id)
        
        if df is None or df.empty:
            return jsonify({'success': False, 'message': f'无法加载数据集 {dataset_id}'})
        
        # 获取分析参数
        variables = data['variables']
        algorithm = data['algorithm']
        n_clusters = data.get('n_clusters', 3)
        
        # 如果指定了所有变量，则使用所有数值型变量
        if len(variables) == 1 and variables[0] == 'all':
            variables = df.select_dtypes(include=['float', 'int']).columns.tolist()
            
            if not variables:
                return jsonify({'success': False, 'message': '数据集中没有数值型变量可用于聚类分析'})
        
        # 检查变量是否存在
        missing_vars = [var for var in variables if var not in df.columns]
        if missing_vars:
            return jsonify({'success': False, 'message': f'变量不存在: {", ".join(missing_vars)}'})
        
        # 检查变量是否为数值型，如果不是则尝试转换
        non_numeric_vars = []
        conversion_info = []
        
        for var in variables:
            if not np.issubdtype(df[var].dtype, np.number):
                # 尝试转换为数值型
                try:
                    # 先转换为字符串，处理可能的NaN
                    var_series = df[var].astype(str)
                    
                    # 清理数据：移除空格、换行符等
                    var_series = var_series.str.strip()
                    
                    # 将空字符串、'nan'、'null'等转换为NaN
                    var_series = var_series.replace(['', 'nan', 'null', 'NULL', 'NaN', 'none', 'None'], np.nan)
                    
                    # 尝试转换为数值型
                    df[var] = pd.to_numeric(var_series, errors='coerce')
                    
                    # 检查转换结果
                    if df[var].notna().sum() == 0:
                        # 如果所有值都转换失败
                        non_numeric_vars.append(var)
                    else:
                        # 记录转换信息
                        original_count = len(df[var])
                        valid_count = df[var].notna().sum()
                        conversion_info.append(f"{var}: {valid_count}/{original_count} 个值成功转换为数值型")
                        
                except Exception as e:
                    current_app.logger.warning(f"变量 {var} 转换为数值型失败: {str(e)}")
                    non_numeric_vars.append(var)
        
        if non_numeric_vars:
            return jsonify({
                'success': False,
                'message': f'以下变量无法转换为数值型: {", ".join(non_numeric_vars)}。请检查数据格式或选择其他变量。'
            })
        
        # 如果有转换信息，记录日志
        if conversion_info:
            current_app.logger.info(f"变量类型转换结果: {'; '.join(conversion_info)}")
        
        # 校验聚类算法
        valid_algorithms = ['K-Means', 'DBSCAN', '层次聚类', '谱聚类']
        if algorithm not in valid_algorithms:
            return jsonify({
                'success': False, 
                'message': f'不支持的聚类算法: {algorithm}，支持的算法有: {", ".join(valid_algorithms)}'
            })
        
        # 检查是否有缓存结果
        cache_params = {
            'dataset_id': dataset_id,
            'variables': variables,
            'algorithm': algorithm,
            'n_clusters': n_clusters
        }
        
        # 添加算法特定参数
        if algorithm == 'DBSCAN':
            cache_params['eps'] = data.get('eps', 0.5)
            cache_params['min_samples'] = data.get('min_samples', 5)
        elif algorithm == '层次聚类':
            cache_params['linkage'] = data.get('linkage', 'ward')
        elif algorithm == '谱聚类':
            cache_params['affinity'] = data.get('affinity', 'rbf')
        
        # 生成缓存键
        import hashlib
        import json
        params_str = json.dumps(cache_params, sort_keys=True)
        cache_key = f"clustering_{hashlib.md5(params_str.encode()).hexdigest()}"
        
        # 尝试从缓存获取结果
        cached_result, meta = ResultCache.get_result(cache_key)
        if cached_result:
            current_app.logger.info(f"从缓存获取聚类分析结果: {cache_key}")
            return jsonify({
                'success': True,
                'results': cached_result,
                'cache_id': cache_key,
                'from_cache': True
            })
        
        # 准备数据
        X = df[variables].copy()
        
        # 处理缺失值
        X = X.dropna()
        if X.empty:
            return jsonify({'success': False, 'message': '数据包含缺失值，无法进行聚类分析'})
        
        # 调用聚类分析工具
        from analysispy.utils.clustering_analysis import clustering_analysis
        
        # 准备算法特定参数
        algo_params = {}
        if algorithm == 'K-Means':
            algo_params['n_clusters'] = n_clusters
        elif algorithm == 'DBSCAN':
            algo_params['eps'] = data.get('eps', 0.5)
            algo_params['min_samples'] = data.get('min_samples', 5)
        elif algorithm == '层次聚类':
            algo_params['n_clusters'] = n_clusters
            algo_params['linkage'] = data.get('linkage', 'ward')
        elif algorithm == '谱聚类':
            algo_params['n_clusters'] = n_clusters
            algo_params['affinity'] = data.get('affinity', 'rbf')
        
        # 执行聚类分析
        cluster_results = clustering_analysis(
            df=X,
            algorithm=algorithm,
            **algo_params
        )
        
        # 执行PCA降维用于可视化
        pca_result = None
        try:
            from sklearn.decomposition import PCA
            from sklearn.preprocessing import StandardScaler
            
            # 标准化数据
            scaler = StandardScaler()
            X_scaled = scaler.fit_transform(X)
            
            # PCA降维到2维
            pca = PCA(n_components=2)
            X_pca = pca.fit_transform(X_scaled)
            
            # 获取聚类标签
            cluster_labels = cluster_results.get('cluster_labels', [])
            
            if cluster_labels is not None and len(cluster_labels) == len(X_pca):
                pca_result = []
                for i, (x, y) in enumerate(X_pca):
                    pca_result.append({
                        'x': float(x),
                        'y': float(y),
                        'cluster': int(cluster_labels[i]) if cluster_labels[i] != -1 else -1  # DBSCAN噪声点标记为-1
                    })
            
        except Exception as e:
            current_app.logger.warning(f"PCA降维失败: {str(e)}")
        
        # 构建结果字典
        results = {
            'algorithm': algorithm,
            'n_samples': len(X),
            'n_features': len(variables),
            'n_clusters': cluster_results['n_clusters'],
            'cluster_sizes': cluster_results['cluster_sizes'],
            'silhouette_score': float(cluster_results['silhouette_score']),
            'feature_importance': cluster_results.get('feature_importance', {}),
            'cluster_centers': cluster_results.get('cluster_centers', {}),
            'cluster_samples': cluster_results.get('cluster_samples', {}),
            'pca_result': pca_result
        }
        
        # 添加算法特定结果
        if algorithm == 'K-Means':
            results['inertia'] = float(cluster_results.get('inertia', 0))
        elif algorithm == 'DBSCAN':
            results['n_noise'] = int(cluster_results.get('n_noise', 0))
        
        # 缓存结果
        meta_info = {
            'dataset_id': dataset_id,
            'variables': variables,
            'algorithm': algorithm,
            'created': datetime.now().isoformat()
        }
        
        ResultCache.cache_result(
            result_data=results,
            analysis_type='clustering',
            parameters=cache_params,
            meta_info=meta_info
        )
        
        # 返回分析结果
        return jsonify({
            'success': True,
            'results': results,
            'cache_id': cache_key
        })
        
    except Exception as e:
        # 捕获所有异常并返回错误信息
        current_app.logger.error(f"聚类分析出错: {str(e)}")
        current_app.logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f'聚类分析出错: {str(e)}',
            'error_type': type(e).__name__
        })

# 初始化函数 - 用于Flask应用
def init_analysis_api(app):
    """初始化分析API"""
    app.register_blueprint(analysis_api)
    
    # 标记是否已执行清理
    cleanup_executed = False
    
    # 定期清理临时文件 - 在第一次请求时执行
    def cleanup_on_startup():
        """应用启动时清理旧临时文件"""
        nonlocal cleanup_executed
        if cleanup_executed:
            return
            
        try:
            # 清理临时文件
            cleanup_temp_files()
            
            # 清理过期的分析结果缓存
            try:
                for cache_id in list(analysis_results_cache.keys()):
                    if ResultCache.is_expired(cache_id):
                        del analysis_results_cache[cache_id]
            except Exception as e:
                # 使用简单的打印避免应用上下文问题
                print(f"清理数据集缓存失败: {str(e)}")
                
            cleanup_executed = True
            print("临时文件清理完成")
            
        except Exception as e:
            # 使用简单的打印避免应用上下文问题
            print(f"清理临时文件失败: {str(e)}")
            cleanup_executed = True
    
    # 添加请求处理中间件，在首次请求时执行清理
    @app.before_request
    def before_request_func():
        cleanup_on_startup()  # 会在第一次请求时执行，之后不再执行
    
    @app.route('/api/datasets/<dataset_id>/variable_distribution', methods=['GET'])
    def get_variable_distribution(dataset_id):
        """获取数据集中变量的分布信息
        
        参数:
        dataset_id: 数据集ID
        variable: 变量名称
        
        返回:
        分布数据(直方图数据)
        """
        try:
            variable = request.args.get('variable')
            if not variable:
                return jsonify({
                    'success': False,
                    'message': '缺少必要参数: variable'
                }), 400
                
            # 获取数据集
            df = get_dataset(dataset_id)
            if df is None or variable not in df.columns:
                return jsonify({
                    'success': False,
                    'message': f'数据集不存在或变量不存在: {variable}'
                }), 404
                
            # 检查变量是否是数值型
            if not pd.api.types.is_numeric_dtype(df[variable]):
                return jsonify({
                    'success': False, 
                    'message': f'变量不是数值型: {variable}'
                }), 400
                
            # 计算基本统计信息
            stats = {
                'mean': float(df[variable].mean()),
                'median': float(df[variable].median()),
                'min': float(df[variable].min()),
                'max': float(df[variable].max()),
                'std': float(df[variable].std())
            }
            
            # 计算直方图数据
            counts, bins = np.histogram(df[variable].dropna(), bins=10)
            
            # 格式化直方图数据
            histogram_data = []
            for i in range(len(counts)):
                histogram_data.append({
                    'bin': float(bins[i]),
                    'count': int(counts[i]),
                    'bin_end': float(bins[i+1])
                })
                
            return jsonify({
                'success': True,
                'variable': variable,
                'stats': stats,
                'histogram': histogram_data
            })
            
        except Exception as e:
            current_app.logger.error(f"获取变量分布信息失败: {str(e)}")
            current_app.logger.error(traceback.format_exc())
            return jsonify({
                'success': False,
                'message': f"获取变量分布信息失败: {str(e)}"
            }), 500
    
    return app

# 网络分析实现函数

def perform_correlation_network_analysis(df, method='pearson', threshold=0.3):
    """执行相关性网络分析"""
    import pandas as pd
    import numpy as np
    import networkx as nx
    from scipy.stats import pearsonr, spearmanr
    
    # 智能识别数值列 - 包括能转换为数值的列
    numeric_cols = []
    for col in df.columns:
        # 先尝试标准数值类型检测
        if pd.api.types.is_numeric_dtype(df[col]):
            numeric_cols.append(col)
        else:
            # 尝试转换为数值
            try:
                # 去除空值后尝试转换
                test_series = pd.to_numeric(df[col].dropna(), errors='raise')
                # 如果转换成功且有足够的数值数据
                if len(test_series) > 0:
                    numeric_cols.append(col)
            except (ValueError, TypeError):
                # 转换失败，跳过此列
                continue
    
    if len(numeric_cols) < 2:
        available_cols = list(df.columns)
        col_types = {col: str(df[col].dtype) for col in df.columns}
        raise ValueError(f"需要至少2个数值变量进行相关性网络分析。可用列: {available_cols}，列类型: {col_types}。识别到的数值列: {numeric_cols}")
    
    # 创建数值数据框并转换数据类型
    df_numeric = df[numeric_cols].copy()
    for col in numeric_cols:
        if not pd.api.types.is_numeric_dtype(df_numeric[col]):
            df_numeric[col] = pd.to_numeric(df_numeric[col], errors='coerce')
    
    # 计算相关系数矩阵
    if method == 'pearson':
        corr_matrix = df_numeric.corr(method='pearson')
    elif method == 'spearman':
        corr_matrix = df_numeric.corr(method='spearman')
    else:
        raise ValueError(f"不支持的相关方法: {method}")
    
    # 创建网络图
    G = nx.Graph()
    
    # 添加节点
    nodes = []
    for var in numeric_cols:
        nodes.append({
            'id': var,
            'label': var,
            'type': 'variable'
        })
        G.add_node(var)
    
    # 添加边（相关系数大于阈值的）
    edges = []
    for i, var1 in enumerate(numeric_cols):
        for j, var2 in enumerate(numeric_cols):
            if i < j:  # 避免重复
                corr_val = corr_matrix.loc[var1, var2]
                if abs(corr_val) >= threshold:
                    edges.append({
                        'source': var1,
                        'target': var2,
                        'weight': float(corr_val),
                        'type': 'correlation'
                    })
                    G.add_edge(var1, var2, weight=abs(corr_val))
    
    # 计算中心性指标
    centrality = {}
    if G.number_of_edges() > 0:
        centrality = {
            'degree': dict(nx.degree_centrality(G)),
            'betweenness': dict(nx.betweenness_centrality(G)),
            'closeness': dict(nx.closeness_centrality(G)),
            'eigenvector': dict(nx.eigenvector_centrality(G, max_iter=1000))
        }
    
    # 社区检测
    communities = []
    if G.number_of_edges() > 0:
        try:
            import community as community_louvain
            partition = community_louvain.best_partition(G)
            community_dict = {}
            for node, comm_id in partition.items():
                if comm_id not in community_dict:
                    community_dict[comm_id] = []
                community_dict[comm_id].append(node)
            communities = list(community_dict.values())
        except ImportError:
            # 如果没有community库，使用简单的连通分量
            communities = list(nx.connected_components(G))
            communities = [list(comp) for comp in communities]
    
    # 网络统计
    stats = {
        'n_nodes': G.number_of_nodes(),
        'n_edges': G.number_of_edges(),
        'density': nx.density(G),
        'average_path_length': None,
        'average_clustering': nx.average_clustering(G) if G.number_of_edges() > 0 else 0
    }
    
    if nx.is_connected(G):
        stats['average_path_length'] = nx.average_shortest_path_length(G)
    
    # 创建结果对象
    class NetworkResult:
        def __init__(self):
            self.nodes = nodes
            self.edges = edges
            self.centrality_measures = centrality
            self.communities = communities
            self.n_nodes = stats['n_nodes']
            self.n_edges = stats['n_edges']
            self.density = stats['density']
            self.average_path_length = stats['average_path_length']
            self.average_clustering = stats['average_clustering']
    
    return NetworkResult()


def perform_cooccurrence_network_analysis(df, event_column, entity_column, weight_threshold=2):
    """执行共现网络分析"""
    import pandas as pd
    import numpy as np
    import networkx as nx
    from itertools import combinations
    
    # 检查列是否存在
    if event_column not in df.columns or entity_column not in df.columns:
        raise ValueError("指定的列不存在")
    
    # 清理数据
    df_clean = df[[event_column, entity_column]].dropna()
    
    # 按事件分组，获取每个事件中的实体列表
    event_entities = df_clean.groupby(event_column)[entity_column].apply(list).to_dict()
    
    # 计算实体共现频次
    cooccurrence = {}
    for event, entities in event_entities.items():
        # 对于每个事件中的实体对，增加共现计数
        for entity1, entity2 in combinations(set(entities), 2):
            pair = tuple(sorted([entity1, entity2]))
            cooccurrence[pair] = cooccurrence.get(pair, 0) + 1
    
    # 创建网络图
    G = nx.Graph()
    
    # 获取所有实体作为节点
    all_entities = set(df_clean[entity_column])
    nodes = []
    for entity in all_entities:
        nodes.append({
            'id': str(entity),
            'label': str(entity),
            'type': 'entity'
        })
        G.add_node(str(entity))
    
    # 添加边（共现频次大于阈值的）
    edges = []
    for (entity1, entity2), weight in cooccurrence.items():
        if weight >= weight_threshold:
            edges.append({
                'source': str(entity1),
                'target': str(entity2),
                'weight': weight,
                'type': 'cooccurrence'
            })
            G.add_edge(str(entity1), str(entity2), weight=weight)
    
    # 计算中心性指标
    centrality = {}
    if G.number_of_edges() > 0:
        centrality = {
            'degree': dict(nx.degree_centrality(G)),
            'betweenness': dict(nx.betweenness_centrality(G)),
            'closeness': dict(nx.closeness_centrality(G)),
            'eigenvector': dict(nx.eigenvector_centrality(G, max_iter=1000))
        }
    
    # 社区检测
    communities = []
    if G.number_of_edges() > 0:
        try:
            import community as community_louvain
            partition = community_louvain.best_partition(G)
            community_dict = {}
            for node, comm_id in partition.items():
                if comm_id not in community_dict:
                    community_dict[comm_id] = []
                community_dict[comm_id].append(node)
            communities = list(community_dict.values())
        except ImportError:
            communities = list(nx.connected_components(G))
            communities = [list(comp) for comp in communities]
    
    # 网络统计
    stats = {
        'n_nodes': G.number_of_nodes(),
        'n_edges': G.number_of_edges(),
        'density': nx.density(G),
        'average_path_length': None,
        'average_clustering': nx.average_clustering(G) if G.number_of_edges() > 0 else 0
    }
    
    if nx.is_connected(G):
        stats['average_path_length'] = nx.average_shortest_path_length(G)
    
    # 创建结果对象
    class NetworkResult:
        def __init__(self):
            self.nodes = nodes
            self.edges = edges
            self.centrality_measures = centrality
            self.communities = communities
            self.n_nodes = stats['n_nodes']
            self.n_edges = stats['n_edges']
            self.density = stats['density']
            self.average_path_length = stats['average_path_length']
            self.average_clustering = stats['average_clustering']
    
    return NetworkResult()


def perform_bipartite_network_analysis(df, left_column, right_column, weight_column=None):
    """执行二分网络分析"""
    import pandas as pd
    import numpy as np
    import networkx as nx
    
    # 检查列是否存在
    required_cols = [left_column, right_column]
    if weight_column:
        required_cols.append(weight_column)
    
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"列不存在: {missing_cols}")
    
    # 清理数据
    df_clean = df[required_cols].dropna()
    
    if df_clean.empty:
        raise ValueError("清理数据后没有有效记录")
    
    # 创建二分图
    B = nx.Graph()
    
    # 添加左侧节点
    left_nodes = []
    left_entities = set(df_clean[left_column])
    for entity in left_entities:
        node_id = f"L_{entity}"
        left_nodes.append({
            'id': node_id,
            'label': str(entity),
            'type': 'left',
            'bipartite': 0
        })
        B.add_node(node_id, bipartite=0)
    
    # 添加右侧节点
    right_nodes = []
    right_entities = set(df_clean[right_column])
    for entity in right_entities:
        node_id = f"R_{entity}"
        right_nodes.append({
            'id': node_id,
            'label': str(entity),
            'type': 'right',
            'bipartite': 1
        })
        B.add_node(node_id, bipartite=1)
    
    # 添加边
    edges = []
    for _, row in df_clean.iterrows():
        left_id = f"L_{row[left_column]}"
        right_id = f"R_{row[right_column]}"
        
        weight = 1
        if weight_column:
            weight = row[weight_column]
        
        edges.append({
            'source': left_id,
            'target': right_id,
            'weight': weight,
            'type': 'bipartite'
        })
        
        if B.has_edge(left_id, right_id):
            B[left_id][right_id]['weight'] += weight
        else:
            B.add_edge(left_id, right_id, weight=weight)
    
    # 计算中心性指标
    left_centrality = {}
    right_centrality = {}
    
    if B.number_of_edges() > 0:
        degree_cent = nx.degree_centrality(B)
        betweenness_cent = nx.betweenness_centrality(B)
        
        # 分别计算左右节点的中心性
        for node in B.nodes():
            centrality_data = {
                'degree': degree_cent[node],
                'betweenness': betweenness_cent[node]
            }
            
            if node.startswith('L_'):
                left_centrality[node] = centrality_data
            else:
                right_centrality[node] = centrality_data
    
    # 网络统计
    stats = {
        'n_left_nodes': len(left_nodes),
        'n_right_nodes': len(right_nodes),
        'n_edges': B.number_of_edges(),
        'density': nx.density(B)
    }
    
    # 创建结果对象
    class BipartiteNetworkResult:
        def __init__(self):
            self.left_nodes = left_nodes
            self.right_nodes = right_nodes
            self.edges = edges
            self.left_centrality = left_centrality
            self.right_centrality = right_centrality
            self.n_left_nodes = stats['n_left_nodes']
            self.n_right_nodes = stats['n_right_nodes']
            self.n_edges = stats['n_edges']
            self.density = stats['density']
    
    return BipartiteNetworkResult()


# 当直接运行此脚本时，执行测试
if __name__ == '__main__':
    print("分析API测试...")
    # 这里可以添加一些单元测试代码 