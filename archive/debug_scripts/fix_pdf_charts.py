#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import logging
import tempfile
import json
import requests
from base64 import b64encode
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
import numpy as np
from weasyprint import HTML, CSS

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('fix_pdf_charts')

def check_package_installations():
    """检查所需库的安装情况"""
    required_packages = ['matplotlib', 'weasyprint', 'numpy']
    
    logger.info("检查所需库的安装情况")
    for package in required_packages:
        try:
            __import__(package)
            version = sys.modules[package].__version__
            logger.info(f"✅ {package} 已安装，版本: {version}")
        except ImportError:
            logger.error(f"❌ {package} 未安装，请使用pip安装")
            return False
        except AttributeError:
            logger.info(f"✅ {package} 已安装，但无法获取版本号")
    
    return True

def render_charts_to_images(report_data):
    """将图表数据渲染为图像"""
    
    logger.info("开始服务器端渲染图表为图像...")
    
    chart_data = {}
    for key in ['severity_data', 'field_error_data', 'error_type_data', 'time_trend_data']:
        if key in report_data:
            chart_data[key] = report_data[key]
    
    if not chart_data:
        logger.warning("未找到图表数据")
        return None
        
    try:
        chart_images = {}
        
        # 创建临时目录存储图片
        chart_dir = tempfile.mkdtemp()
        logger.info(f"创建临时目录用于存储图表: {chart_dir}")
        
        # 1. 错误严重程度饼图
        if 'severity_data' in chart_data and chart_data['severity_data']:
            logger.info("生成错误严重程度饼图...")
            fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
            labels = [item['category'] for item in chart_data['severity_data']]
            values = [item['value'] for item in chart_data['severity_data']]
            colors = ['#dc3545', '#ffc107', '#17a2b8', '#28a745'][:len(labels)]
            
            ax.pie(values, labels=labels, autopct='%1.1f%%', startangle=90, colors=colors)
            ax.axis('equal')
            plt.title("Error Severity Distribution")
            
            severity_img_path = os.path.join(chart_dir, 'severity.png')
            plt.savefig(severity_img_path, bbox_inches='tight')
            plt.close()
            
            with open(severity_img_path, 'rb') as img_file:
                img_data = b64encode(img_file.read()).decode('utf-8')
                chart_images['severityChart'] = f'data:image/png;base64,{img_data}'
            
            logger.info(f"饼图生成成功，大小: {os.path.getsize(severity_img_path)} 字节")
        
        # 2. 字段错误条形图
        if 'field_error_data' in chart_data and chart_data['field_error_data']:
            logger.info("生成字段错误条形图...")
            fig, ax = plt.subplots(figsize=(8, 5), dpi=100)
            fields = [item['field'] for item in chart_data['field_error_data']]
            counts = [item['count'] for item in chart_data['field_error_data']]
            
            # 水平条形图，按计数降序排列
            y_pos = np.arange(len(fields))
            ax.barh(y_pos, counts, align='center', color='#4285F4')
            ax.set_yticks(y_pos)
            ax.set_yticklabels(fields)
            ax.invert_yaxis()  # 标签从上到下
            ax.set_xlabel('Error Count')
            ax.set_title('Field Error Distribution')
            
            field_img_path = os.path.join(chart_dir, 'fields.png')
            plt.savefig(field_img_path, bbox_inches='tight')
            plt.close()
            
            with open(field_img_path, 'rb') as img_file:
                img_data = b64encode(img_file.read()).decode('utf-8')
                chart_images['fieldErrorsChart'] = f'data:image/png;base64,{img_data}'
            
            logger.info(f"字段错误图生成成功，大小: {os.path.getsize(field_img_path)} 字节")
        
        # 3. 错误类型条形图
        if 'error_type_data' in chart_data and chart_data['error_type_data']:
            logger.info("生成错误类型条形图...")
            fig, ax = plt.subplots(figsize=(8, 5), dpi=100)
            types = [item['type'] for item in chart_data['error_type_data']]
            counts = [item['count'] for item in chart_data['error_type_data']]
            
            # 水平条形图
            y_pos = np.arange(len(types))
            ax.barh(y_pos, counts, align='center', color='#EA4335')
            ax.set_yticks(y_pos)
            ax.set_yticklabels(types)
            ax.invert_yaxis()  # 标签从上到下
            ax.set_xlabel('Error Count')
            ax.set_title('Error Type Distribution')
            
            type_img_path = os.path.join(chart_dir, 'types.png')
            plt.savefig(type_img_path, bbox_inches='tight')
            plt.close()
            
            with open(type_img_path, 'rb') as img_file:
                img_data = b64encode(img_file.read()).decode('utf-8')
                chart_images['errorTypesChart'] = f'data:image/png;base64,{img_data}'
            
            logger.info(f"错误类型图生成成功，大小: {os.path.getsize(type_img_path)} 字节")
        
        # 4. 时间趋势线图
        if 'time_trend_data' in chart_data and chart_data['time_trend_data']:
            logger.info("生成时间趋势线图...")
            fig, ax = plt.subplots(figsize=(8, 4), dpi=100)
            dates = [item['date'] for item in chart_data['time_trend_data']]
            counts = [item['count'] for item in chart_data['time_trend_data']]
            
            ax.plot(dates, counts, marker='o', linestyle='-', color='#4285F4')
            ax.set_xlabel('Date')
            ax.set_ylabel('Error Count')
            ax.set_title('Error Trend Over Time')
            # 旋转日期标签以避免重叠
            plt.xticks(rotation=45, ha='right')
            plt.tight_layout()
            
            trend_img_path = os.path.join(chart_dir, 'trend.png')
            plt.savefig(trend_img_path, bbox_inches='tight')
            plt.close()
            
            with open(trend_img_path, 'rb') as img_file:
                img_data = b64encode(img_file.read()).decode('utf-8')
                chart_images['timeTrendChart'] = f'data:image/png;base64,{img_data}'
            
            logger.info(f"时间趋势图生成成功，大小: {os.path.getsize(trend_img_path)} 字节")
        
        # 清理临时文件目录
        import shutil
        try:
            shutil.rmtree(chart_dir)
            logger.info("临时图表目录已清理")
        except Exception as e:
            logger.error(f"清理临时图表目录失败: {str(e)}")
        
        return chart_images
        
    except Exception as e:
        logger.error(f"生成图表过程中发生错误: {str(e)}")
        return None

def replace_chart_containers(html_content, chart_images):
    """替换HTML中的图表容器为图片"""
    
    if not chart_images:
        logger.warning("没有图表图像可替换")
        return html_content
    
    logger.info("替换HTML中的图表容器为图片")
    
    # 替换图表容器为图片
    for chart_id, img_data in chart_images.items():
        # 查找原始图表容器
        container_pattern = f'<div id="{chart_id}"></div>'
        img_tag = f'<img src="{img_data}" alt="{chart_id}" style="width:100%; max-width:600px; margin:0 auto; display:block;">'
        
        # 替换图表容器为图片
        if container_pattern in html_content:
            logger.info(f"替换 {chart_id} 容器为图片")
            html_content = html_content.replace(container_pattern, img_tag)
        else:
            logger.warning(f"未找到 {chart_id} 容器")
    
    return html_content

def generate_pdf(html_content, output_path):
    """生成PDF文件"""
    
    logger.info(f"开始生成PDF: {output_path}")
    
    try:
        # 添加完整的HTML头部
        full_html = f'''
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>逻辑核查报告</title>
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
                    <h1>逻辑核查报告</h1>
                </div>
                
                {html_content}
                
                <div class="report-footer text-center text-muted" style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee;">
                    <p>报告生成于测试时间</p>
                </div>
            </div>
        </body>
        </html>
        '''
        
        # 使用WeasyPrint生成PDF
        HTML(string=full_html).write_pdf(
            output_path,
            stylesheets=[
                CSS(string='''
                    @page { size: A4; margin: 1cm; }
                    body { font-family: Arial, sans-serif; }
                ''')
            ]
        )
        
        # 检查文件是否生成成功
        if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
            logger.info(f"PDF生成成功，大小: {os.path.getsize(output_path)} 字节")
            return True
        else:
            logger.error("PDF文件生成失败或为空")
            return False
        
    except Exception as e:
        logger.error(f"生成PDF过程中发生错误: {str(e)}")
        return False

def generate_test_report_data():
    """生成测试用的报告数据"""
    
    # 生成严重程度数据
    severity_data = [
        {"category": "严重", "value": 15, "color": "#dc3545"},
        {"category": "警告", "value": 30, "color": "#ffc107"},
        {"category": "提示", "value": 45, "color": "#17a2b8"}
    ]
    
    # 生成字段错误数据
    field_error_data = [
        {"field": "年龄", "count": 23},
        {"field": "性别", "count": 17},
        {"field": "体重", "count": 35},
        {"field": "病史", "count": 29},
        {"field": "用药记录", "count": 12}
    ]
    
    # 生成错误类型数据
    error_type_data = [
        {"type": "缺失值", "count": 42},
        {"type": "范围错误", "count": 25},
        {"type": "日期错误", "count": 18},
        {"type": "逻辑冲突", "count": 30},
        {"type": "格式错误", "count": 15}
    ]
    
    # 生成时间趋势数据
    import datetime
    time_trend_data = []
    base_date = datetime.datetime.now() - datetime.timedelta(days=30)
    for i in range(31):
        date = (base_date + datetime.timedelta(days=i)).strftime('%Y-%m-%d')
        count = np.random.randint(5, 25)  # 随机生成5-25之间的错误数
        time_trend_data.append({"date": date, "count": count})
    
    # 构建报告数据
    report_data = {
        "success": True,
        "severity_data": severity_data,
        "field_error_data": field_error_data,
        "error_type_data": error_type_data,
        "time_trend_data": time_trend_data
    }
    
    return report_data

def generate_test_report_html():
    """生成测试用的报告HTML"""
    
    html = """
    <div class="report-container">
        <div class="report-section">
            <h4>数据质量总览</h4>
            <div class="row mb-4">
                <div class="col-md-4">
                    <div class="card text-center">
                        <div class="card-body">
                            <h5 class="card-title">数据质量评级</h5>
                            <h1 class="display-4 text-warning">中</h1>
                            <p class="card-text text-muted">数据合格率: 75.50%</p>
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
                                        <div class="stats-value">1000</div>
                                        <div class="stats-label">总记录数</div>
                                    </div>
                                </div>
                                <div class="col-md-3 text-center mb-3">
                                    <div class="stats-item">
                                        <div class="stats-value text-success">755</div>
                                        <div class="stats-label">有效记录数</div>
                                    </div>
                                </div>
                                <div class="col-md-3 text-center mb-3">
                                    <div class="stats-item">
                                        <div class="stats-value text-danger">245</div>
                                        <div class="stats-label">异常记录数</div>
                                    </div>
                                </div>
                                <div class="col-md-3 text-center mb-3">
                                    <div class="stats-item">
                                        <div class="stats-value text-warning">130</div>
                                        <div class="stats-label">逻辑错误数</div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        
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
        
        <div class="report-section mt-4">
            <h4>字段错误分布 (Top 10)</h4>
            <div class="chart-container" style="position: relative; height: 400px;">
                <div id="fieldErrorsChart"></div>
            </div>
        </div>
        
        <div class="report-section mt-4">
            <h4>错误类型分布 (Top 10)</h4>
            <div class="chart-container" style="position: relative; height: 400px;">
                <div id="errorTypesChart"></div>
            </div>
        </div>
        
        <div class="report-section mt-4">
            <h4>错误随时间趋势 (最近30天)</h4>
            <div class="chart-container" style="position: relative; height: 400px;">
                <div id="timeTrendChart"></div>
            </div>
        </div>
        
        <div class="report-section mt-4">
            <h4>数据质量结论</h4>
            <div class="card">
                <div class="card-body">
                    <p><strong>整体评估:</strong></p>
                    <ul>
                        <li>数据合格率: <span class="text-warning">75.50%</span></li>
                        <li>共发现 130 个逻辑错误，涉及 245 条记录</li>
                        <li>严重错误占比: 16.67%</li>
                    </ul>
                    
                    <p><strong>主要问题:</strong></p>
                    <ul>
                        <li>缺失值: 42个</li>
                        <li>范围错误: 25个</li>
                        <li>日期错误: 18个</li>
                    </ul>
                    
                    <p><strong>问题集中的字段:</strong></p>
                    <ul>
                        <li>体重: 35个错误</li>
                        <li>病史: 29个错误</li>
                        <li>年龄: 23个错误</li>
                    </ul>
                    
                    <p><strong>改进建议:</strong></p>
                    <ul>
                        <li>优先修正严重错误，尤其是必填字段缺失和日期逻辑错误</li>
                        <li>检查数据录入流程，规范字段填写格式</li>
                    </ul>
                </div>
            </div>
        </div>
    </div>
    """
    
    return html

def main():
    """主函数"""
    
    logger.info("开始执行PDF图表修复测试")
    
    # 检查依赖库
    if not check_package_installations():
        logger.error("依赖库检查失败，程序终止")
        return
    
    # 生成测试数据
    report_data = generate_test_report_data()
    report_html = generate_test_report_html()
    
    # 渲染图表为图像
    chart_images = render_charts_to_images(report_data)
    if not chart_images:
        logger.error("图表渲染失败，程序终止")
        return
    
    # 替换HTML中的图表容器为图片
    report_html_with_images = replace_chart_containers(report_html, chart_images)
    
    # 生成PDF
    output_path = "test_report_fixed.pdf"
    success = generate_pdf(report_html_with_images, output_path)
    
    if success:
        logger.info(f"测试完成，PDF已生成: {os.path.abspath(output_path)}")
    else:
        logger.error("PDF生成失败")

if __name__ == "__main__":
    main() 