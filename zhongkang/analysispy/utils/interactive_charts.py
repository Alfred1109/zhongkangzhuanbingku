#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
交互式图表控件模块
提供基于Plotly的交互式数据可视化组件
"""

import plotly.graph_objects as go
import plotly.express as px
import plotly.figure_factory as ff
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional, Union, Any, Callable
import json
import uuid

class InteractiveChart:
    """交互式图表基类，提供通用的图表配置和交互功能"""
    
    def __init__(self, title: str = "交互式图表"):
        """
        初始化交互式图表
        
        参数:
        ----
        title : str
            图表标题
        """
        self.title = title
        self.figure = None
        self.config = {
            'scrollZoom': True,
            'displayModeBar': True,
            'editable': True,
            'toImageButtonOptions': {
                'format': 'png',
                'filename': f'chart_{uuid.uuid4().hex[:8]}',
                'height': 800,
                'width': 1200,
                'scale': 2
            }
        }
        self.layout_template = "plotly_white"
    
    def update_layout(self, **kwargs):
        """
        更新图表布局
        
        参数:
        ----
        **kwargs : 
            传递给plotly.graph_objects.Figure.update_layout的参数
        """
        if self.figure is not None:
            self.figure.update_layout(**kwargs)
    
    def add_annotation(self, text: str, x: Any, y: Any, **kwargs):
        """
        添加图表注释
        
        参数:
        ----
        text : str
            注释文本
        x : Any
            x坐标
        y : Any
            y坐标
        **kwargs : 
            传递给plotly.graph_objects.Figure.add_annotation的参数
        """
        if self.figure is not None:
            self.figure.add_annotation(
                text=text,
                x=x,
                y=y,
                showarrow=True,
                arrowhead=2,
                **kwargs
            )
    
    def add_shapes(self, shapes: List[Dict]):
        """
        添加图形对象
        
        参数:
        ----
        shapes : List[Dict]
            图形对象列表
        """
        if self.figure is not None:
            self.figure.update_layout(shapes=shapes)
    
    def to_html(self, include_plotlyjs: bool = True, full_html: bool = True) -> str:
        """
        将图表转换为HTML
        
        参数:
        ----
        include_plotlyjs : bool
            是否包含plotly.js
        full_html : bool
            是否生成完整HTML
            
        返回:
        ----
        str
            HTML字符串
        """
        if self.figure is not None:
            return self.figure.to_html(
                include_plotlyjs=include_plotlyjs,
                full_html=full_html,
                config=self.config
            )
        return ""
    
    def to_json(self) -> str:
        """
        将图表转换为JSON
        
        返回:
        ----
        str
            JSON字符串
        """
        if self.figure is not None:
            return self.figure.to_json()
        return "{}"
    
    def to_image(self, format: str = "png", width: int = 1200, height: int = 800) -> bytes:
        """
        将图表转换为图片
        
        参数:
        ----
        format : str
            图片格式，可选值: "png", "jpeg", "webp", "svg", "pdf"
        width : int
            图片宽度
        height : int
            图片高度
            
        返回:
        ----
        bytes
            图片二进制数据
        """
        if self.figure is not None:
            return self.figure.to_image(
                format=format,
                width=width,
                height=height
            )
        return b""
    
    def show(self):
        """显示图表"""
        if self.figure is not None:
            self.figure.show(config=self.config)


class InteractiveLineChart(InteractiveChart):
    """交互式折线图"""
    
    def __init__(self, title: str = "交互式折线图"):
        """
        初始化交互式折线图
        
        参数:
        ----
        title : str
            图表标题
        """
        super().__init__(title)
    
    def create(self, 
               data: pd.DataFrame, 
               x: str, 
               y: Union[str, List[str]],
               color: Optional[str] = None,
               line_dash: Optional[str] = None,
               markers: bool = True,
               x_title: Optional[str] = None,
               y_title: Optional[str] = None):
        """
        创建交互式折线图
        
        参数:
        ----
        data : pd.DataFrame
            数据
        x : str
            x轴列名
        y : str 或 List[str]
            y轴列名，可以是单个列名或列名列表
        color : str, 可选
            颜色分组列
        line_dash : str, 可选
            线型分组列
        markers : bool
            是否显示标记点
        x_title : str, 可选
            x轴标题
        y_title : str, 可选
            y轴标题
        """
        # 确保y是列表
        if isinstance(y, str):
            y = [y]
        
        # 创建图表
        self.figure = go.Figure()
        
        # 添加每个y列的折线
        if color is not None or line_dash is not None:
            # 使用分组
            fig = px.line(
                data, 
                x=x, 
                y=y,
                color=color,
                line_dash=line_dash,
                title=self.title,
                markers=markers
            )
            self.figure = fig
        else:
            # 手动添加每条线
            for col in y:
                self.figure.add_trace(
                    go.Scatter(
                        x=data[x],
                        y=data[col],
                        mode='lines+markers' if markers else 'lines',
                        name=col
                    )
                )
        
        # 更新布局
        self.figure.update_layout(
            title=self.title,
            xaxis_title=x_title if x_title else x,
            yaxis_title=y_title if y_title else (y[0] if len(y) == 1 else "值"),
            template=self.layout_template,
            hovermode="closest",
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="right",
                x=1
            )
        )
        
        # 添加范围选择工具
        self.figure.update_layout(
            xaxis=dict(
                rangeslider=dict(visible=True),
                type='linear'
            )
        )
        
        return self
    
    def add_trend_line(self, 
                       data: pd.DataFrame, 
                       x: str, 
                       y: str,
                       degree: int = 1,
                       name: Optional[str] = None,
                       color: str = 'red',
                       width: int = 2):
        """
        添加趋势线
        
        参数:
        ----
        data : pd.DataFrame
            数据
        x : str
            x轴列名
        y : str
            y轴列名
        degree : int
            多项式拟合的阶数，1为线性
        name : str, 可选
            趋势线名称
        color : str
            线条颜色
        width : int
            线条宽度
        """
        if self.figure is None:
            return
        
        # 获取数据
        x_data = data[x].values
        y_data = data[y].values
        
        # 拟合多项式
        coeffs = np.polyfit(x_data, y_data, degree)
        polynomial = np.poly1d(coeffs)
        
        # 生成趋势线数据点
        x_range = np.linspace(min(x_data), max(x_data), 100)
        y_fit = polynomial(x_range)
        
        # 添加趋势线
        self.figure.add_trace(
            go.Scatter(
                x=x_range,
                y=y_fit,
                mode='lines',
                name=name if name else f"{y} 趋势线",
                line=dict(color=color, width=width, dash='dash')
            )
        )
        
        return self


class InteractiveBarChart(InteractiveChart):
    """交互式柱状图"""
    
    def __init__(self, title: str = "交互式柱状图"):
        """
        初始化交互式柱状图
        
        参数:
        ----
        title : str
            图表标题
        """
        super().__init__(title)
    
    def create(self, 
               data: pd.DataFrame, 
               x: str,
               y: Optional[str] = None,
               color: Optional[str] = None,
               orientation: str = 'v',
               text_auto: bool = True,
               sort_values: bool = False,
               x_title: Optional[str] = None,
               y_title: Optional[str] = None):
        """
        创建交互式柱状图
        
        参数:
        ----
        data : pd.DataFrame
            数据
        x : str
            x轴列名
        y : str, 可选
            y轴列名，如果为None则计算x的频数
        color : str, 可选
            颜色分组列
        orientation : str
            方向，'v'为垂直，'h'为水平
        text_auto : bool
            是否自动显示数值
        sort_values : bool
            是否按值排序
        x_title : str, 可选
            x轴标题
        y_title : str, 可选
            y轴标题
        """
        # 如果y未指定，则计算x的频数
        if y is None:
            count_df = data[x].value_counts().reset_index()
            count_df.columns = [x, 'count']
            if sort_values:
                count_df = count_df.sort_values('count')
            
            if orientation == 'v':
                x_col, y_col = x, 'count'
            else:
                x_col, y_col = 'count', x
                
            self.figure = px.bar(
                count_df,
                x=x_col,
                y=y_col,
                color=color,
                orientation=orientation,
                title=self.title,
                text_auto=text_auto
            )
        else:
            # 使用指定的y列
            plot_data = data.copy()
            if sort_values:
                if orientation == 'v':
                    plot_data = plot_data.sort_values(y)
                else:
                    plot_data = plot_data.sort_values(x)
            
            if orientation == 'v':
                x_col, y_col = x, y
            else:
                x_col, y_col = y, x
                
            self.figure = px.bar(
                plot_data,
                x=x_col,
                y=y_col,
                color=color,
                orientation=orientation,
                title=self.title,
                text_auto=text_auto
            )
        
        # 更新布局
        self.figure.update_layout(
            title=self.title,
            xaxis_title=x_title if x_title else (x if orientation == 'v' else (y if y else "频数")),
            yaxis_title=y_title if y_title else ((y if y else "频数") if orientation == 'v' else x),
            template=self.layout_template,
            hovermode="closest"
        )
        
        return self
    
    def add_average_line(self, 
                         color: str = 'red', 
                         width: int = 2, 
                         dash: str = 'dash',
                         annotation: bool = True):
        """
        添加平均值线
        
        参数:
        ----
        color : str
            线条颜色
        width : int
            线条宽度
        dash : str
            线型，可选值: 'solid', 'dash', 'dot', 'dashdot'
        annotation : bool
            是否添加注释
        """
        if self.figure is None or len(self.figure.data) == 0:
            return
        
        # 获取y值
        y_values = []
        for trace in self.figure.data:
            y_values.extend(trace.y)
        
        # 计算平均值
        avg = sum(y_values) / len(y_values)
        
        # 添加平均值线
        self.figure.add_shape(
            type="line",
            x0=0,
            y0=avg,
            x1=1,
            y1=avg,
            xref="paper",
            line=dict(
                color=color,
                width=width,
                dash=dash
            )
        )
        
        # 添加注释
        if annotation:
            self.figure.add_annotation(
                text=f"平均值: {avg:.2f}",
                x=1,
                y=avg,
                xref="paper",
                showarrow=True,
                arrowhead=2,
                arrowcolor=color,
                arrowsize=1,
                arrowwidth=2,
                ax=50,
                ay=0
            )
        
        return self


class InteractiveScatterChart(InteractiveChart):
    """交互式散点图"""
    
    def __init__(self, title: str = "交互式散点图"):
        """
        初始化交互式散点图
        
        参数:
        ----
        title : str
            图表标题
        """
        super().__init__(title)
    
    def create(self, 
               data: pd.DataFrame, 
               x: str, 
               y: str,
               color: Optional[str] = None,
               size: Optional[str] = None,
               hover_name: Optional[str] = None,
               hover_data: Optional[List[str]] = None,
               text: Optional[str] = None,
               x_title: Optional[str] = None,
               y_title: Optional[str] = None):
        """
        创建交互式散点图
        
        参数:
        ----
        data : pd.DataFrame
            数据
        x : str
            x轴列名
        y : str
            y轴列名
        color : str, 可选
            颜色分组列
        size : str, 可选
            点大小列
        hover_name : str, 可选
            悬停时显示的名称列
        hover_data : List[str], 可选
            悬停时显示的额外数据列
        text : str, 可选
            点上显示的文本列
        x_title : str, 可选
            x轴标题
        y_title : str, 可选
            y轴标题
        """
        # 创建散点图
        self.figure = px.scatter(
            data,
            x=x,
            y=y,
            color=color,
            size=size,
            hover_name=hover_name,
            hover_data=hover_data,
            text=text,
            title=self.title
        )
        
        # 更新布局
        self.figure.update_layout(
            title=self.title,
            xaxis_title=x_title if x_title else x,
            yaxis_title=y_title if y_title else y,
            template=self.layout_template,
            hovermode="closest"
        )
        
        # 添加缩放和平移工具
        self.figure.update_layout(
            dragmode="zoom",
            selectdirection="h"
        )
        
        return self
    
    def add_trend_line(self, 
                       data: pd.DataFrame, 
                       x: str, 
                       y: str,
                       degree: int = 1,
                       name: Optional[str] = None,
                       color: str = 'red',
                       width: int = 2):
        """
        添加趋势线
        
        参数:
        ----
        data : pd.DataFrame
            数据
        x : str
            x轴列名
        y : str
            y轴列名
        degree : int
            多项式拟合的阶数，1为线性
        name : str, 可选
            趋势线名称
        color : str
            线条颜色
        width : int
            线条宽度
        """
        if self.figure is None:
            return
        
        # 获取数据
        x_data = data[x].values
        y_data = data[y].values
        
        # 拟合多项式
        coeffs = np.polyfit(x_data, y_data, degree)
        polynomial = np.poly1d(coeffs)
        
        # 生成趋势线数据点
        x_range = np.linspace(min(x_data), max(x_data), 100)
        y_fit = polynomial(x_range)
        
        # 添加趋势线
        self.figure.add_trace(
            go.Scatter(
                x=x_range,
                y=y_fit,
                mode='lines',
                name=name if name else f"{y} 趋势线",
                line=dict(color=color, width=width, dash='dash')
            )
        )
        
        # 添加公式注释
        if degree == 1:
            formula = f"y = {coeffs[0]:.4f}x + {coeffs[1]:.4f}"
        elif degree == 2:
            formula = f"y = {coeffs[0]:.4f}x² + {coeffs[1]:.4f}x + {coeffs[2]:.4f}"
        elif degree == 3:
            formula = f"y = {coeffs[0]:.4f}x³ + {coeffs[1]:.4f}x² + {coeffs[2]:.4f}x + {coeffs[3]:.4f}"
        else:
            formula = f"y = 多项式拟合 (阶数: {degree})"
        
        self.figure.add_annotation(
            text=formula,
            x=0.5,
            y=1.05,
            xref="paper",
            yref="paper",
            showarrow=False,
            font=dict(size=12, color=color)
        )
        
        return self
    
    def add_clusters(self, 
                     labels: List[int], 
                     centroids: Optional[np.ndarray] = None,
                     centroid_markers: bool = True):
        """
        添加聚类结果
        
        参数:
        ----
        labels : List[int]
            聚类标签
        centroids : np.ndarray, 可选
            聚类中心点坐标，形状为(n_clusters, 2)
        centroid_markers : bool
            是否显示中心点标记
        """
        if self.figure is None:
            return
        
        # 更新现有点的颜色映射为聚类标签
        self.figure.update_traces(
            marker=dict(
                color=labels,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(
                    title="聚类",
                    tickvals=list(set(labels)),
                    ticktext=[f"聚类 {i}" for i in set(labels)]
                )
            )
        )
        
        # 添加中心点
        if centroids is not None and centroid_markers:
            self.figure.add_trace(
                go.Scatter(
                    x=centroids[:, 0],
                    y=centroids[:, 1],
                    mode='markers',
                    marker=dict(
                        color='black',
                        size=12,
                        symbol='x'
                    ),
                    name='聚类中心'
                )
            )
        
        return self


class InteractiveHeatmapChart(InteractiveChart):
    """交互式热力图"""
    
    def __init__(self, title: str = "交互式热力图"):
        """
        初始化交互式热力图
        
        参数:
        ----
        title : str
            图表标题
        """
        super().__init__(title)
    
    def create(self, 
               data: pd.DataFrame, 
               columns: Optional[List[str]] = None,
               colorscale: str = 'RdBu_r',
               show_values: bool = True,
               x_title: Optional[str] = None,
               y_title: Optional[str] = None):
        """
        创建交互式热力图
        
        参数:
        ----
        data : pd.DataFrame
            数据
        columns : List[str], 可选
            要包含的列，如果为None则使用所有数值列
        colorscale : str
            颜色比例尺，可选值: 'Viridis', 'Plasma', 'RdBu', 'RdBu_r', 等
        show_values : bool
            是否显示数值
        x_title : str, 可选
            x轴标题
        y_title : str, 可选
            y轴标题
        """
        # 选择列
        if columns is None:
            # 使用所有数值列
            numeric_cols = data.select_dtypes(include=['float', 'int']).columns.tolist()
            if len(numeric_cols) < 2:
                raise ValueError("数据中至少需要两个数值列来创建热力图")
            df = data[numeric_cols]
        else:
            df = data[columns]
        
        # 计算相关矩阵
        corr_matrix = df.corr()
        
        # 创建热力图
        self.figure = go.Figure(
            data=go.Heatmap(
                z=corr_matrix.values,
                x=corr_matrix.columns,
                y=corr_matrix.index,
                colorscale=colorscale,
                zmin=-1,
                zmax=1,
                text=corr_matrix.values if show_values else None,
                texttemplate="%{text:.2f}" if show_values else None,
                colorbar=dict(title="相关系数")
            )
        )
        
        # 更新布局
        self.figure.update_layout(
            title=self.title,
            xaxis_title=x_title if x_title else "特征",
            yaxis_title=y_title if y_title else "特征",
            template=self.layout_template
        )
        
        return self
    
    def create_from_matrix(self, 
                           matrix: np.ndarray,
                           x_labels: Optional[List[str]] = None,
                           y_labels: Optional[List[str]] = None,
                           colorscale: str = 'RdBu_r',
                           show_values: bool = True,
                           x_title: Optional[str] = None,
                           y_title: Optional[str] = None):
        """
        从矩阵创建交互式热力图
        
        参数:
        ----
        matrix : np.ndarray
            二维矩阵数据
        x_labels : List[str], 可选
            x轴标签
        y_labels : List[str], 可选
            y轴标签
        colorscale : str
            颜色比例尺，可选值: 'Viridis', 'Plasma', 'RdBu', 'RdBu_r', 等
        show_values : bool
            是否显示数值
        x_title : str, 可选
            x轴标题
        y_title : str, 可选
            y轴标题
        """
        # 检查矩阵维度
        if matrix.ndim != 2:
            raise ValueError("矩阵必须是二维的")
        
        # 生成默认标签
        if x_labels is None:
            x_labels = [f"X{i}" for i in range(matrix.shape[1])]
        if y_labels is None:
            y_labels = [f"Y{i}" for i in range(matrix.shape[0])]
        
        # 创建热力图
        self.figure = go.Figure(
            data=go.Heatmap(
                z=matrix,
                x=x_labels,
                y=y_labels,
                colorscale=colorscale,
                text=matrix if show_values else None,
                texttemplate="%{text:.2f}" if show_values else None,
                colorbar=dict(title="值")
            )
        )
        
        # 更新布局
        self.figure.update_layout(
            title=self.title,
            xaxis_title=x_title if x_title else "",
            yaxis_title=y_title if y_title else "",
            template=self.layout_template
        )
        
        return self


class InteractivePieChart(InteractiveChart):
    """交互式饼图/环图"""
    
    def __init__(self, title: str = "交互式饼图"):
        """
        初始化交互式饼图
        
        参数:
        ----
        title : str
            图表标题
        """
        super().__init__(title)
    
    def create(self, 
               data: pd.DataFrame, 
               column: str,
               values: Optional[str] = None,
               hole: float = 0.0,
               color_discrete_sequence: Optional[List[str]] = None,
               limit_categories: Optional[int] = None):
        """
        创建交互式饼图/环图
        
        参数:
        ----
        data : pd.DataFrame
            数据
        column : str
            分类列名
        values : str, 可选
            值列名，如果为None则计算频数
        hole : float
            中心孔洞的大小，0-1之间，0表示饼图，>0表示环图
        color_discrete_sequence : List[str], 可选
            自定义颜色列表
        limit_categories : int, 可选
            限制显示的类别数量，超出部分合并为"其他"
        """
        if values is None:
            # 计算频数
            value_counts = data[column].value_counts()
            
            # 限制类别数量
            if limit_categories and len(value_counts) > limit_categories:
                top_n = value_counts.nlargest(limit_categories)
                others_sum = value_counts[~value_counts.index.isin(top_n.index)].sum()
                plot_data = pd.DataFrame({
                    column: list(top_n.index) + ['其他'],
                    'count': list(top_n.values) + [others_sum]
                })
            else:
                plot_data = pd.DataFrame({
                    column: value_counts.index,
                    'count': value_counts.values
                })
                
            # 创建饼图
            self.figure = px.pie(
                plot_data,
                names=column,
                values='count',
                title=self.title,
                hole=hole,
                color_discrete_sequence=color_discrete_sequence
            )
        else:
            # 使用值列
            if limit_categories:
                # 计算每个类别的总值
                category_sums = data.groupby(column)[values].sum().sort_values(ascending=False)
                
                # 限制类别数量
                if len(category_sums) > limit_categories:
                    top_categories = category_sums.nlargest(limit_categories).index
                    plot_data = data.copy()
                    plot_data[column] = plot_data[column].apply(
                        lambda x: x if x in top_categories else '其他'
                    )
                else:
                    plot_data = data
            else:
                plot_data = data
                
            # 创建饼图
            self.figure = px.pie(
                plot_data,
                names=column,
                values=values,
                title=self.title,
                hole=hole,
                color_discrete_sequence=color_discrete_sequence
            )
        
        # 更新布局
        self.figure.update_layout(
            template=self.layout_template
        )
        
        # 更新痕迹
        self.figure.update_traces(
            textposition='inside',
            textinfo='percent+label',
            hoverinfo='label+percent+value',
            textfont_size=12
        )
        
        return self
    
    def add_center_text(self, text: str, font_size: int = 20, font_color: str = 'black'):
        """
        添加中心文本（仅适用于环图）
        
        参数:
        ----
        text : str
            中心文本
        font_size : int
            字体大小
        font_color : str
            字体颜色
        """
        if self.figure is None:
            return
        
        self.figure.update_layout(
            annotations=[
                dict(
                    text=text,
                    font=dict(size=font_size, color=font_color),
                    showarrow=False,
                    x=0.5,
                    y=0.5
                )
            ]
        )
        
        return self


class InteractiveBoxChart(InteractiveChart):
    """交互式箱线图"""
    
    def __init__(self, title: str = "交互式箱线图"):
        """
        初始化交互式箱线图
        
        参数:
        ----
        title : str
            图表标题
        """
        super().__init__(title)
    
    def create(self, 
               data: pd.DataFrame, 
               x: Optional[str] = None,
               y: str = None,
               color: Optional[str] = None,
               points: str = 'outliers',
               notched: bool = False,
               x_title: Optional[str] = None,
               y_title: Optional[str] = None):
        """
        创建交互式箱线图
        
        参数:
        ----
        data : pd.DataFrame
            数据
        x : str, 可选
            分组变量
        y : str
            数值变量
        color : str, 可选
            颜色分组变量
        points : str
            显示点的方式，可选值: 'outliers', 'all', False
        notched : bool
            是否显示缺口（表示中位数置信区间）
        x_title : str, 可选
            x轴标题
        y_title : str, 可选
            y轴标题
        """
        # 创建箱线图
        self.figure = px.box(
            data,
            x=x,
            y=y,
            color=color,
            title=self.title,
            notched=notched,
            points=points
        )
        
        # 更新布局
        self.figure.update_layout(
            title=self.title,
            xaxis_title=x_title if x_title else (x if x else ""),
            yaxis_title=y_title if y_title else (y if y else ""),
            template=self.layout_template,
            boxmode='group'
        )
        
        return self
    
    def add_mean_markers(self, color: str = 'red', size: int = 10):
        """
        添加均值标记
        
        参数:
        ----
        color : str
            标记颜色
        size : int
            标记大小
        """
        if self.figure is None:
            return
        
        # 对于每个箱线图，添加均值标记
        for i, trace in enumerate(self.figure.data):
            if hasattr(trace, 'y') and trace.y is not None:
                mean_val = sum(trace.y) / len(trace.y)
                
                # 添加均值标记
                self.figure.add_trace(
                    go.Scatter(
                        x=[trace.name if hasattr(trace, 'name') and trace.name else i],
                        y=[mean_val],
                        mode='markers',
                        marker=dict(color=color, size=size, symbol='diamond'),
                        name=f"均值 ({trace.name})" if hasattr(trace, 'name') and trace.name else f"均值 {i+1}"
                    )
                )
                
                # 添加注释
                self.figure.add_annotation(
                    text=f"均值: {mean_val:.2f}",
                    x=trace.name if hasattr(trace, 'name') and trace.name else i,
                    y=mean_val,
                    showarrow=True,
                    arrowhead=2,
                    arrowcolor=color,
                    arrowsize=1,
                    arrowwidth=2,
                    ax=30,
                    ay=-30
                )
        
        return self


# 便捷函数
def create_line_chart(data: pd.DataFrame, x: str, y: Union[str, List[str]], **kwargs) -> InteractiveLineChart:
    """创建交互式折线图的便捷函数"""
    chart = InteractiveLineChart(kwargs.pop("title", "交互式折线图"))
    return chart.create(data, x, y, **kwargs)

def create_bar_chart(data: pd.DataFrame, x: str, y: Optional[str] = None, **kwargs) -> InteractiveBarChart:
    """创建交互式柱状图的便捷函数"""
    chart = InteractiveBarChart(kwargs.pop("title", "交互式柱状图"))
    return chart.create(data, x, y, **kwargs)

def create_scatter_chart(data: pd.DataFrame, x: str, y: str, **kwargs) -> InteractiveScatterChart:
    """创建交互式散点图的便捷函数"""
    chart = InteractiveScatterChart(kwargs.pop("title", "交互式散点图"))
    return chart.create(data, x, y, **kwargs)

def create_heatmap_chart(data: pd.DataFrame, columns: Optional[List[str]] = None, **kwargs) -> InteractiveHeatmapChart:
    """创建交互式热力图的便捷函数"""
    chart = InteractiveHeatmapChart(kwargs.pop("title", "交互式热力图"))
    return chart.create(data, columns, **kwargs)

def create_pie_chart(data: pd.DataFrame, column: str, values: Optional[str] = None, **kwargs) -> InteractivePieChart:
    """创建交互式饼图的便捷函数"""
    chart = InteractivePieChart(kwargs.pop("title", "交互式饼图"))
    return chart.create(data, column, values, **kwargs)

def create_box_chart(data: pd.DataFrame, x: Optional[str] = None, y: str = None, **kwargs) -> InteractiveBoxChart:
    """创建交互式箱线图的便捷函数"""
    chart = InteractiveBoxChart(kwargs.pop("title", "交互式箱线图"))
    return chart.create(data, x, y, **kwargs) 