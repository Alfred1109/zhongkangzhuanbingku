#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
测试脚本：测试matplotlib图表生成和WeasyPrint PDF渲染功能
"""

import os
import matplotlib
matplotlib.use('Agg')  # 非交互式后端
import matplotlib.pyplot as plt
import numpy as np
from base64 import b64encode
import tempfile
import shutil
import io
from weasyprint import HTML, CSS

def create_test_charts():
    """创建测试图表，并返回base64编码的图像数据"""
    
    print("开始创建测试图表...")
    
    # 创建临时目录
    chart_dir = tempfile.mkdtemp()
    print(f"创建临时目录: {chart_dir}")
    
    chart_images = {}
    
    try:
        # 1. 创建饼图
        print("生成饼图...")
        fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
        labels = ['严重', '警告', '提示', '正常']
        values = [15, 30, 45, 10]
        colors = ['#dc3545', '#ffc107', '#17a2b8', '#28a745']
        
        ax.pie(values, labels=labels, autopct='%1.1f%%', startangle=90, colors=colors)
        ax.axis('equal')
        plt.title("错误严重程度分布")
        
        pie_img_path = os.path.join(chart_dir, 'pie.png')
        plt.savefig(pie_img_path, bbox_inches='tight')
        plt.close()
        
        with open(pie_img_path, 'rb') as img_file:
            img_data = b64encode(img_file.read()).decode('utf-8')
            chart_images['pie'] = f'data:image/png;base64,{img_data}'
        
        print("饼图生成成功")
        
        # 2. 创建条形图
        print("生成条形图...")
        fig, ax = plt.subplots(figsize=(8, 5), dpi=100)
        fields = ['字段A', '字段B', '字段C', '字段D', '字段E']
        counts = [23, 17, 35, 29, 12]
        
        y_pos = np.arange(len(fields))
        ax.barh(y_pos, counts, align='center', color='#4285F4')
        ax.set_yticks(y_pos)
        ax.set_yticklabels(fields)
        ax.invert_yaxis()
        ax.set_xlabel('错误数量')
        ax.set_title('字段错误分布')
        
        bar_img_path = os.path.join(chart_dir, 'bar.png')
        plt.savefig(bar_img_path, bbox_inches='tight')
        plt.close()
        
        with open(bar_img_path, 'rb') as img_file:
            img_data = b64encode(img_file.read()).decode('utf-8')
            chart_images['bar'] = f'data:image/png;base64,{img_data}'
        
        print("条形图生成成功")
        
        # 3. 创建折线图
        print("生成折线图...")
        fig, ax = plt.subplots(figsize=(8, 4), dpi=100)
        dates = ['2023-01', '2023-02', '2023-03', '2023-04', '2023-05']
        counts = [10, 15, 13, 17, 20]
        
        ax.plot(dates, counts, marker='o', linestyle='-', color='#4285F4')
        ax.set_xlabel('日期')
        ax.set_ylabel('错误数量')
        ax.set_title('错误随时间趋势')
        plt.xticks(rotation=45, ha='right')
        plt.tight_layout()
        
        line_img_path = os.path.join(chart_dir, 'line.png')
        plt.savefig(line_img_path, bbox_inches='tight')
        plt.close()
        
        with open(line_img_path, 'rb') as img_file:
            img_data = b64encode(img_file.read()).decode('utf-8')
            chart_images['line'] = f'data:image/png;base64,{img_data}'
        
        print("折线图生成成功")
        
    except Exception as e:
        print(f"生成图表时发生错误: {str(e)}")
    finally:
        # 清理临时目录
        try:
            shutil.rmtree(chart_dir)
            print(f"已清理临时目录: {chart_dir}")
        except:
            print(f"清理临时目录失败: {chart_dir}")
    
    return chart_images

def generate_test_html(chart_images):
    """生成包含图表图像的HTML"""
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>图表测试报告</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .report-header {{ margin-bottom: 30px; text-align: center; }}
            .chart-container {{ margin-bottom: 30px; }}
            @media print {{
                @page {{ size: A4; margin: 1cm; }}
                body {{ font-size: 12pt; }}
            }}
        </style>
    </head>
    <body>
        <div class="report-container">
            <div class="report-header">
                <h1>测试报告 - 图表渲染</h1>
                <p>这是一个测试报告，用于测试matplotlib图表在PDF中的渲染效果</p>
            </div>
            
            <div class="chart-container">
                <h2>错误严重程度分布</h2>
                <img src="{chart_images.get('pie')}" alt="饼图" style="width:100%; max-width:600px; margin:0 auto; display:block;">
            </div>
            
            <div class="chart-container">
                <h2>字段错误分布</h2>
                <img src="{chart_images.get('bar')}" alt="条形图" style="width:100%; max-width:600px; margin:0 auto; display:block;">
            </div>
            
            <div class="chart-container">
                <h2>错误随时间趋势</h2>
                <img src="{chart_images.get('line')}" alt="折线图" style="width:100%; max-width:600px; margin:0 auto; display:block;">
            </div>
            
            <div class="report-footer" style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; text-align: center; color: #666;">
                <p>测试报告 - 版权所有</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return html

def generate_test_pdf(html, output_path='test_charts.pdf'):
    """使用WeasyPrint生成PDF"""
    
    print(f"开始生成PDF: {output_path}")
    
    try:
        # 测试不同的WeasyPrint版本可能需要的不同调用方式
        try:
            # WeasyPrint 52.5
            HTML(string=html).write_pdf(
                output_path,
                stylesheets=[
                    CSS(string='@page { size: A4; margin: 1cm; }')
                ]
            )
        except TypeError as e:
            # 可能是更新版本的WeasyPrint
            print(f"尝试使用其他WeasyPrint接口: {e}")
            html_obj = HTML(string=html)
            html_obj.write_pdf(output_path)
        
        print(f"PDF生成成功: {output_path}")
        return True
    except Exception as e:
        print(f"生成PDF时发生错误: {str(e)}")
        return False

def main():
    """主函数"""
    print("开始测试matplotlib图表生成和PDF渲染...")
    
    # 创建测试图表
    chart_images = create_test_charts()
    
    if not chart_images:
        print("图表生成失败，测试终止")
        return
    
    # 生成HTML
    html = generate_test_html(chart_images)
    
    # 生成PDF
    result = generate_test_pdf(html)
    
    if result:
        print("测试成功完成")
        print(f"请检查生成的PDF文件: {os.path.abspath('test_charts.pdf')}")
    else:
        print("测试失败")

if __name__ == "__main__":
    main() 