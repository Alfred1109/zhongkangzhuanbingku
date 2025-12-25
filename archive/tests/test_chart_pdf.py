#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import matplotlib
matplotlib.use('Agg')  # 使用非交互式后端
import matplotlib.pyplot as plt
import numpy as np
from base64 import b64encode
import tempfile
import logging
from weasyprint import HTML, CSS

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger('test_chart_pdf')

def create_chart():
    """创建一个图表并返回base64编码的图像数据"""
    
    logger.info("生成测试图表...")
    
    # 创建临时文件
    chart_dir = tempfile.mkdtemp()
    logger.info(f"创建临时图表目录: {chart_dir}")
    
    try:
        # 创建饼图
        fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
        labels = ['A', 'B', 'C', 'D']  # 使用英文标签避免中文字体问题
        values = [15, 30, 45, 10]
        colors = ['#dc3545', '#ffc107', '#17a2b8', '#28a745']
        
        ax.pie(values, labels=labels, autopct='%1.1f%%', startangle=90, colors=colors)
        ax.axis('equal')
        plt.title("Test Chart")
        
        # 保存图表到文件
        img_path = os.path.join(chart_dir, 'chart.png')
        plt.savefig(img_path, bbox_inches='tight')
        plt.close()
        
        # 检查并读取图像文件
        if os.path.exists(img_path) and os.path.getsize(img_path) > 0:
            logger.info(f"图表生成成功，大小: {os.path.getsize(img_path)} 字节")
            with open(img_path, 'rb') as img_file:
                img_data = b64encode(img_file.read()).decode('utf-8')
                return f'data:image/png;base64,{img_data}'
        else:
            logger.error("图表生成失败或文件为空")
            return None
    except Exception as e:
        logger.error(f"图表生成过程中发生错误: {str(e)}")
        return None
    finally:
        # 清理临时目录
        import shutil
        try:
            shutil.rmtree(chart_dir)
            logger.info(f"已清理临时图表目录: {chart_dir}")
        except Exception as e:
            logger.error(f"清理临时目录失败: {str(e)}")

def generate_pdf_with_chart(chart_data_uri):
    """使用WeasyPrint生成包含图表的PDF"""
    
    logger.info("开始生成包含图表的PDF...")
    
    # 创建包含图表的HTML内容
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Chart PDF Test</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            h1 {{ color: #0066cc; }}
            .container {{ border: 1px solid #ddd; padding: 20px; margin-top: 20px; }}
            .chart-container {{ margin: 20px 0; text-align: center; }}
        </style>
    </head>
    <body>
        <h1>PDF with Chart Test</h1>
        <p>This is a test document with an embedded chart.</p>
        <div class="container">
            <h2>Test Chart</h2>
            <div class="chart-container">
                <img src="{chart_data_uri}" alt="Test Chart" style="max-width:600px; margin:0 auto;">
            </div>
            <p>If the chart above is visible, the test is successful.</p>
        </div>
    </body>
    </html>
    """
    
    try:
        # 创建临时文件
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_pdf:
            pdf_path = tmp_pdf.name
            logger.info(f"临时PDF文件路径: {pdf_path}")
        
        # 生成PDF
        HTML(string=html_content).write_pdf(
            pdf_path,
            stylesheets=[
                CSS(string="""
                    @page { size: A4; margin: 1cm; }
                    body { font-family: Arial, sans-serif; }
                """)
            ]
        )
        
        # 检查PDF文件
        if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 0:
            logger.info(f"PDF生成成功，大小: {os.path.getsize(pdf_path)} 字节")
            return True, pdf_path
        else:
            logger.error("PDF生成失败或文件为空")
            return False, None
    except Exception as e:
        logger.error(f"PDF生成过程中发生错误: {str(e)}")
        return False, None

def run_test():
    """运行完整的测试流程"""
    
    # 1. 创建图表
    chart_data_uri = create_chart()
    if not chart_data_uri:
        logger.error("图表创建失败，测试中止")
        return False
    
    # 2. 生成PDF
    success, pdf_path = generate_pdf_with_chart(chart_data_uri)
    
    # 3. 清理文件
    if pdf_path and os.path.exists(pdf_path):
        try:
            os.unlink(pdf_path)
            logger.info(f"已清理临时PDF文件: {pdf_path}")
        except Exception as e:
            logger.error(f"清理PDF文件失败: {str(e)}")
    
    return success

if __name__ == "__main__":
    success = run_test()
    print(f"测试结果: {'成功' if success else '失败'}") 