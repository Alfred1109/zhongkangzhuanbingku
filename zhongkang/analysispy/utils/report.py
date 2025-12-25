#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
报告生成工具模块
用于生成数据分析报告
"""

import os
import base64
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
from io import BytesIO


class ReportGenerator:
    """报告生成类，用于生成HTML格式的数据分析报告"""
    
    def __init__(self):
        """初始化报告生成器"""
        # 创建保存报告的目录
        os.makedirs('reports', exist_ok=True)
    
    def _figure_to_html(self, fig: go.Figure) -> str:
        """
        将Plotly图表对象转换为HTML代码
        
        Args:
            fig: Plotly图表对象
            
        Returns:
            str: HTML代码
        """
        return fig.to_html(include_plotlyjs=False, full_html=False)
    
    def _figure_to_image_tag(self, fig: go.Figure) -> str:
        """
        将Plotly图表对象转换为HTML img标签
        
        Args:
            fig: Plotly图表对象
            
        Returns:
            str: HTML img标签
        """
        img_bytes = fig.to_image(format="png", width=900, height=500, scale=1.5)
        encoded = base64.b64encode(img_bytes).decode('ascii')
        return f'<img src="data:image/png;base64,{encoded}" alt="Analysis Chart" style="max-width:100%;">'
    
    def _dataframe_to_html(self, df: pd.DataFrame, max_rows: int = 20) -> str:
        """
        将DataFrame转换为HTML表格
        
        Args:
            df: 数据表
            max_rows: 最大显示行数
            
        Returns:
            str: HTML表格
        """
        return df.head(max_rows).to_html(
            classes="table table-striped table-hover", 
            border=0, 
            index=False
        )
    
    def generate_html_report(
        self,
        title: str,
        dataset_info: str,
        analysis_type: str,
        content_sections: List[Dict[str, Any]],
        output_file: Optional[str] = None,
        summary: Optional[str] = None,
        interactive: bool = False
    ) -> str:
        """
        生成HTML格式的分析报告
        
        Args:
            title: 报告标题
            dataset_info: 数据集信息描述
            analysis_type: 分析类型描述
            content_sections: 报告内容部分列表
            output_file: 输出文件名，None则自动生成
            summary: 摘要内容
            interactive: 是否生成交互式图表
            
        Returns:
            str: 报告文件路径
        """
        # 处理各部分内容
        processed_sections = []
        
        for section in content_sections:
            processed_section = {
                'title': section.get('title', ''),
                'content': []
            }
            
            # 添加描述
            if 'description' in section and section['description']:
                processed_section['content'].append(f"<p>{section['description']}</p>")
            
            # 处理数据表格
            if 'tables' in section and section['tables']:
                for table in section['tables']:
                    table_html = f"<h3>{table.get('title', '')}</h3>"
                    if 'description' in table and table['description']:
                        table_html += f"<p>{table['description']}</p>"
                    
                    if 'data' in table and isinstance(table['data'], pd.DataFrame):
                        table_html += self._dataframe_to_html(
                            table['data'], 
                            table.get('max_rows', 20)
                        )
                    elif 'html' in table:
                        table_html += table['html']
                        
                    processed_section['content'].append(table_html)
            
            # 处理图表
            if 'charts' in section and section['charts']:
                for chart in section['charts']:
                    chart_html = f"<h3>{chart.get('title', '')}</h3>"
                    if 'description' in chart and chart['description']:
                        chart_html += f"<p>{chart['description']}</p>"
                    
                    if 'figure' in chart and isinstance(chart['figure'], go.Figure):
                        if interactive:
                            chart_html += self._figure_to_html(chart['figure'])
                        else:
                            chart_html += self._figure_to_image_tag(chart['figure'])
                    elif 'html' in chart:
                        chart_html += chart['html']
                        
                    processed_section['content'].append(
                        f'<div class="chart-container">{chart_html}</div>'
                    )
            
            # 处理额外文本
            if 'text' in section and section['text']:
                processed_section['content'].append(section['text'])
                
            processed_sections.append(processed_section)
        
        # 生成报告HTML
        html_parts = [
            '<!DOCTYPE html>',
            '<html lang="zh-CN">',
            '<head>',
            '    <meta charset="UTF-8">',
            '    <meta name="viewport" content="width=device-width, initial-scale=1.0">',
            f'    <title>{title}</title>',
            '    <style>',
            '        body { font-family: Arial, sans-serif; line-height: 1.6; color: #333; max-width: 1200px; margin: 0 auto; padding: 20px; }',
            '        h1 { text-align: center; padding-bottom: 10px; border-bottom: 2px solid #eee; color: #2C3E50; }',
            '        h2 { margin-top: 30px; padding-bottom: 5px; border-bottom: 1px solid #eee; color: #2C3E50; }',
            '        h3 { margin-top: 20px; color: #2C3E50; }',
            '        .summary { background-color: #f8f9fa; padding: 15px; border-radius: 5px; margin-bottom: 20px; }',
            '        table { border-collapse: collapse; width: 100%; margin: 15px 0; }',
            '        th, td { padding: 8px; border-bottom: 1px solid #ddd; text-align: left; }',
            '        th { background-color: #f2f2f2; }',
            '        tr:hover { background-color: #f5f5f5; }',
            '        .chart-container { margin: 20px 0; padding: 15px; border: 1px solid #eee; border-radius: 5px; }',
            '        .footer { margin-top: 40px; padding-top: 10px; border-top: 1px solid #eee; text-align: center; font-size: 0.9em; color: #777; }',
            '        @media print { body { font-size: 12pt; } .chart-container img { max-width: 100%; } }',
            '    </style>',
        ]
        
        # 添加Plotly JS库引用（仅当需要交互图表时）
        if interactive:
            html_parts.append('    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>')
            
        html_parts.extend([
            '</head>',
            '<body>',
            f'    <h1>{title}</h1>',
            '    <div class="summary">',
            f'        <p><strong>生成时间:</strong> {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>',
            f'        <p><strong>数据集:</strong> {dataset_info}</p>',
            f'        <p><strong>分析类型:</strong> {analysis_type}</p>'
        ])
        
        # 添加摘要
        if summary:
            html_parts.append(f'        <p><strong>摘要:</strong> {summary}</p>')
            
        html_parts.append('    </div>')
        
        # 添加各内容部分
        for section in processed_sections:
            html_parts.append(f'    <h2>{section["title"]}</h2>')
            for content in section['content']:
                html_parts.append(f'    <div>{content}</div>')
        
        # 添加页脚
        html_parts.extend([
            '    <div class="footer">',
            f'        <p>此报告由数据分析平台自动生成 &copy; {datetime.now().strftime("%Y-%m-%d")}</p>',
            '    </div>',
            '</body>',
            '</html>'
        ])
        
        # 合并HTML
        html_content = '\n'.join(html_parts)
        
        # 生成输出文件名
        if output_file is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"reports/{analysis_type.replace(' ', '_')}_{timestamp}.html"
        else:
            if not output_file.startswith('reports/'):
                output_file = f"reports/{output_file}"
            if not output_file.endswith('.html'):
                output_file += '.html'
        
        # 保存报告
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_file


# 全局单例实例
report_generator = ReportGenerator()

def generate_report(title, dataset_info, analysis_type, content_sections, **kwargs):
    """生成HTML报告"""
    return report_generator.generate_html_report(
        title=title,
        dataset_info=dataset_info,
        analysis_type=analysis_type,
        content_sections=content_sections,
        **kwargs
    )

def create_section(title, description=None, tables=None, charts=None, text=None):
    """
    创建报告章节
    
    Args:
        title: 章节标题
        description: 章节描述
        tables: 表格列表，每个表格是包含'title'、'data'等键的字典
        charts: 图表列表，每个图表是包含'title'、'figure'等键的字典
        text: 额外HTML文本
        
    Returns:
        Dict: 章节字典
    """
    section = {'title': title}
    
    if description:
        section['description'] = description
    if tables:
        section['tables'] = tables
    if charts:
        section['charts'] = charts
    if text:
        section['text'] = text
        
    return section

def create_table_item(title, data=None, html=None, description=None, max_rows=20):
    """
    创建表格项
    
    Args:
        title: 表格标题
        data: pandas DataFrame对象
        html: HTML表格代码（与data二选一）
        description: 表格描述
        max_rows: 最大显示行数
        
    Returns:
        Dict: 表格项字典
    """
    item = {'title': title}
    
    if data is not None:
        item['data'] = data
    if html is not None:
        item['html'] = html
    if description:
        item['description'] = description
    if max_rows != 20:
        item['max_rows'] = max_rows
        
    return item

def create_chart_item(title, figure=None, html=None, description=None):
    """
    创建图表项
    
    Args:
        title: 图表标题
        figure: plotly Figure对象
        html: HTML图表代码（与figure二选一）
        description: 图表描述
        
    Returns:
        Dict: 图表项字典
    """
    item = {'title': title}
    
    if figure is not None:
        item['figure'] = figure
    if html is not None:
        item['html'] = html
    if description:
        item['description'] = description
        
    return item