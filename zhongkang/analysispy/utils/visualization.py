#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
可视化工具模块
用于生成各类数据分析图表
"""

import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
import plotly.figure_factory as ff
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Union, Any, Callable


class VisualizationManager:
    """可视化管理类，提供各种图表生成功能"""
    
    @staticmethod
    def set_theme():
        """设置默认主题风格"""
        sns.set_theme(style="whitegrid")
        plt.rcParams['font.sans-serif'] = ['SimHei']  # 用来正常显示中文标签
        plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号
    
    @staticmethod
    def create_histogram(
        data: pd.DataFrame, 
        column: str, 
        bins: Optional[int] = None, 
        title: Optional[str] = None,
        color: str = 'steelblue',
        kde: bool = True
    ) -> go.Figure:
        """
        创建直方图
        
        Args:
            data: 数据DataFrame
            column: 列名
            bins: 箱数（None时自动确定）
            title: 图表标题
            color: 图表颜色
            kde: 是否显示核密度估计曲线
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        if title is None:
            title = f"{column}的分布"
            
        fig = px.histogram(data, x=column, title=title, 
                          color_discrete_sequence=[color],
                          marginal="box" if kde else None)
        
        fig.update_layout(
            xaxis_title=column,
            yaxis_title="频数",
            template="plotly_white"
        )
        
        return fig
    
    @staticmethod
    def create_bar_chart(
        data: pd.DataFrame,
        x: str,
        y: Optional[str] = None,
        title: Optional[str] = None,
        color: Optional[str] = None,
        orientation: str = 'v',
        sort_values: bool = True
    ) -> go.Figure:
        """
        创建条形图
        
        Args:
            data: 数据DataFrame
            x: x轴列名
            y: y轴列名（None时为x列的计数）
            title: 图表标题
            color: 颜色分组列
            orientation: 方向，'v'为垂直，'h'为水平
            sort_values: 是否按值排序
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        # 如果y未指定，则使用x的计数统计
        if y is None:
            count_df = data[x].value_counts().reset_index()
            count_df.columns = [x, 'count']
            if sort_values:
                count_df = count_df.sort_values('count')
            fig = px.bar(
                count_df, 
                x=x if orientation == 'v' else 'count',
                y='count' if orientation == 'v' else x,
                color=color,
                title=title if title else f"{x}的频数分布",
                orientation=orientation
            )
        else:
            plot_data = data.copy()
            if sort_values:
                if orientation == 'v':
                    plot_data = plot_data.sort_values(y)
                else:
                    plot_data = plot_data.sort_values(x)
                    
            fig = px.bar(
                plot_data, 
                x=x if orientation == 'v' else y,
                y=y if orientation == 'v' else x,
                color=color,
                title=title if title else f"{x}与{y}的关系",
                orientation=orientation
            )
        
        # 更新布局
        if orientation == 'v':
            fig.update_layout(xaxis_title=x, yaxis_title=y if y else "频数")
        else:
            fig.update_layout(xaxis_title=y if y else "频数", yaxis_title=x)
            
        fig.update_layout(template="plotly_white")
        
        return fig
    
    @staticmethod
    def create_pie_chart(
        data: pd.DataFrame,
        column: str,
        title: Optional[str] = None,
        hole: float = 0.0,
        limit_categories: Optional[int] = None
    ) -> go.Figure:
        """
        创建饼图/环图
        
        Args:
            data: 数据DataFrame
            column: 分类列名
            title: 图表标题
            hole: 中间空洞比例（0-1，0为饼图，>0为环图）
            limit_categories: 限制分类数量，多余的合并为"其他"
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        value_counts = data[column].value_counts()
        
        # 限制类别数量
        if limit_categories and len(value_counts) > limit_categories:
            top_n = value_counts.nlargest(limit_categories)
            others = pd.Series({'其他': value_counts[~value_counts.index.isin(top_n.index)].sum()})
            categories = pd.concat([top_n, others])
        else:
            categories = value_counts
            
        fig = px.pie(
            names=categories.index,
            values=categories.values,
            title=title if title else f"{column}的比例分布",
            hole=hole
        )
        
        fig.update_layout(template="plotly_white")
        fig.update_traces(textposition='inside', textinfo='percent+label')
        
        return fig
    
    @staticmethod
    def create_scatter_plot(
        data: pd.DataFrame,
        x: str,
        y: str,
        color: Optional[str] = None,
        size: Optional[str] = None,
        title: Optional[str] = None,
        trendline: bool = False
    ) -> go.Figure:
        """
        创建散点图
        
        Args:
            data: 数据DataFrame
            x: x轴列名
            y: y轴列名
            color: 颜色分组列
            size: 点大小列
            title: 图表标题
            trendline: 是否添加趋势线
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        fig = px.scatter(
            data,
            x=x,
            y=y,
            color=color,
            size=size,
            title=title if title else f"{x}与{y}的散点图",
            trendline="ols" if trendline else None
        )
        
        fig.update_layout(
            xaxis_title=x,
            yaxis_title=y,
            template="plotly_white"
        )
        
        return fig
    
    @staticmethod
    def create_box_plot(
        data: pd.DataFrame,
        x: str,
        y: str,
        color: Optional[str] = None,
        title: Optional[str] = None
    ) -> go.Figure:
        """
        创建箱线图
        
        Args:
            data: 数据DataFrame
            x: 分组列名
            y: 数值列名
            color: 颜色分组列
            title: 图表标题
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        fig = px.box(
            data,
            x=x,
            y=y,
            color=color,
            title=title if title else f"{y}在不同{x}下的分布",
            points="all"
        )
        
        fig.update_layout(
            xaxis_title=x,
            yaxis_title=y,
            template="plotly_white"
        )
        
        return fig
    
    @staticmethod
    def create_heatmap(
        data: pd.DataFrame,
        columns: Optional[List[str]] = None,
        title: Optional[str] = None,
        colorscale: str = 'RdBu_r',
        annot: bool = True
    ) -> go.Figure:
        """
        创建相关性热图
        
        Args:
            data: 数据DataFrame
            columns: 要包含的列名列表(None表示所有数值列)
            title: 图表标题
            colorscale: 颜色方案
            annot: 是否显示数值标签
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        # 如果未指定列，使用所有数值列
        if columns is None:
            numeric_columns = data.select_dtypes(include=['number']).columns.tolist()
            corr_df = data[numeric_columns].corr()
        else:
            corr_df = data[columns].corr()
        
        # 使用plotly的imshow创建热图
        fig = px.imshow(
            corr_df,
            title=title if title else "相关性热图",
            color_continuous_scale=colorscale,
            zmin=-1, zmax=1
        )
        
        # 添加数值标注
        if annot:
            annotations = []
            for i, row in enumerate(corr_df.values):
                for j, value in enumerate(row):
                    annotations.append(
                        dict(
                            x=j,
                            y=i,
                            text=str(round(value, 2)),
                            showarrow=False,
                            font=dict(size=10)
                        )
                    )
            fig.update_layout(annotations=annotations)
        
        fig.update_layout(template="plotly_white")
        
        return fig
    
    @staticmethod
    def create_line_plot(
        data: pd.DataFrame,
        x: str,
        y: Union[str, List[str]],
        color: Optional[str] = None,
        title: Optional[str] = None,
        markers: bool = True
    ) -> go.Figure:
        """
        创建线图
        
        Args:
            data: 数据DataFrame
            x: x轴列名
            y: y轴列名（可以是列名列表）
            color: 颜色分组列
            title: 图表标题
            markers: 是否显示点标记
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        # 支持单个y列或多个y列
        if isinstance(y, str):
            fig = px.line(
                data,
                x=x,
                y=y,
                color=color,
                title=title if title else f"{y}随{x}的变化",
                markers=markers
            )
        else:
            fig = go.Figure()
            for col in y:
                fig.add_trace(
                    go.Scatter(
                        x=data[x],
                        y=data[col],
                        mode='lines+markers' if markers else 'lines',
                        name=col
                    )
                )
            fig.update_layout(
                title=title if title else f"多变量随{x}的变化",
                xaxis_title=x,
                yaxis_title="值"
            )
        
        fig.update_layout(template="plotly_white")
        
        return fig
    
    @staticmethod
    def create_survival_curve(
        time_data: List[float], 
        event_data: List[int], 
        groups: Optional[List[str]] = None,
        title: Optional[str] = None
    ) -> go.Figure:
        """
        创建生存曲线图
        
        Args:
            time_data: 时间数据列表
            event_data: 事件状态列表（1表示事件发生，0表示截尾）
            groups: 分组标签列表
            title: 图表标题
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        from lifelines import KaplanMeierFitter
        
        fig = go.Figure()
        
        # 如果没有分组，直接绘制单一生存曲线
        if groups is None:
            kmf = KaplanMeierFitter()
            kmf.fit(time_data, event_data, label='Overall')
            
            fig.add_trace(
                go.Scatter(
                    x=kmf.timeline,
                    y=kmf.survival_function_.values.flatten(),
                    mode='lines',
                    name='Overall'
                )
            )
            
            # 添加95%置信区间
            if hasattr(kmf, 'confidence_interval_'):
                ci_lower = kmf.confidence_interval_.iloc[:, 0].values
                ci_upper = kmf.confidence_interval_.iloc[:, 1].values
                
                fig.add_trace(
                    go.Scatter(
                        x=np.concatenate([kmf.timeline, kmf.timeline[::-1]]),
                        y=np.concatenate([ci_upper, ci_lower[::-1]]),
                        fill='toself',
                        fillcolor='rgba(0,100,80,0.2)',
                        line=dict(color='rgba(255,255,255,0)'),
                        hoverinfo='skip',
                        showlegend=False
                    )
                )
        else:
            # 分组绘制多条生存曲线
            unique_groups = list(set(groups))
            for group in unique_groups:
                mask = [g == group for g in groups]
                group_time = [t for t, m in zip(time_data, mask) if m]
                group_event = [e for e, m in zip(event_data, mask) if m]
                
                kmf = KaplanMeierFitter()
                kmf.fit(group_time, group_event, label=str(group))
                
                fig.add_trace(
                    go.Scatter(
                        x=kmf.timeline,
                        y=kmf.survival_function_.values.flatten(),
                        mode='lines',
                        name=str(group)
                    )
                )
        
        fig.update_layout(
            title=title if title else "Kaplan-Meier生存曲线",
            xaxis_title="时间",
            yaxis_title="生存概率",
            template="plotly_white",
            legend_title="组别"
        )
        
        # 添加参考线
        fig.add_shape(type="line",
            xref="paper", yref="y",
            x0=0, y0=0.5, x1=1, y1=0.5,
            line=dict(color="gray", width=1, dash="dot")
        )
        
        return fig

    @staticmethod
    def create_network_graph(
        edges: pd.DataFrame,
        source_col: str,
        target_col: str,
        weight_col: Optional[str] = None,
        node_attr: Optional[pd.DataFrame] = None,
        color_col: Optional[str] = None,
        size_col: Optional[str] = None,
        title: Optional[str] = None
    ) -> go.Figure:
        """
        创建网络图
        
        Args:
            edges: 边列表DataFrame
            source_col: 源节点列名
            target_col: 目标节点列名
            weight_col: 边权重列名
            node_attr: 节点属性DataFrame
            color_col: 节点颜色属性列
            size_col: 节点大小属性列
            title: 图表标题
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        import networkx as nx
        
        # 创建NetworkX图
        G = nx.Graph()
        
        # 添加边
        for _, row in edges.iterrows():
            source = row[source_col]
            target = row[target_col]
            
            if weight_col and weight_col in edges.columns:
                weight = row[weight_col]
                G.add_edge(source, target, weight=weight)
            else:
                G.add_edge(source, target)
        
        # 添加节点属性
        if node_attr is not None:
            for _, row in node_attr.iterrows():
                node_id = row.iloc[0]
                if node_id in G.nodes:
                    for col in node_attr.columns[1:]:
                        G.nodes[node_id][col] = row[col]
        
        # 使用spring布局设置节点位置
        pos = nx.spring_layout(G, seed=42)
        
        # 准备边的数据
        edge_x = []
        edge_y = []
        edge_weights = []
        
        for edge in G.edges(data=True):
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            edge_x.extend([x0, x1, None])
            edge_y.extend([y0, y1, None])
            
            if 'weight' in edge[2]:
                edge_weights.append(edge[2]['weight'])
            else:
                edge_weights.append(1)
        
        # 创建边迹线
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=0.5, color='#888'),
            hoverinfo='none',
            mode='lines')
        
        # 准备节点数据
        node_x = []
        node_y = []
        node_text = []
        node_size = []
        node_color = []
        
        for node in G.nodes():
            x, y = pos[node]
            node_x.append(x)
            node_y.append(y)
            
            # 节点标签
            node_info = f"节点: {node}"
            for key, value in G.nodes[node].items():
                node_info += f"<br>{key}: {value}"
            node_text.append(node_info)
            
            # 节点大小
            if size_col and node_attr is not None and size_col in node_attr.columns:
                try:
                    node_data = node_attr[node_attr.iloc[:, 0] == node]
                    if not node_data.empty:
                        size = node_data[size_col].values[0]
                        node_size.append(size)
                    else:
                        node_size.append(10)
                except:
                    node_size.append(10)
            else:
                node_size.append(10)
                
            # 节点颜色
            if color_col and node_attr is not None and color_col in node_attr.columns:
                try:
                    node_data = node_attr[node_attr.iloc[:, 0] == node]
                    if not node_data.empty:
                        color_value = node_data[color_col].values[0]
                        node_color.append(color_value)
                    else:
                        node_color.append(0)
                except:
                    node_color.append(0)
            else:
                node_color.append(G.degree(node))  # 默认使用度中心性作为颜色
        
        # 调整节点大小以便可视化
        if node_size:
            node_size = np.array(node_size)
            node_size = 5 + 20 * (node_size - node_size.min()) / (node_size.max() - node_size.min() + 1e-6)
            
        # 创建节点迹线
        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers',
            hoverinfo='text',
            marker=dict(
                showscale=True,
                colorscale='YlGnBu',
                color=node_color,
                size=node_size,
                colorbar=dict(
                    thickness=15,
                    title='节点值',
                    xanchor='left',
                    titleside='right'
                ),
                line=dict(width=2)
            ),
            text=node_text
        )
        
        # 创建图表
        fig = go.Figure(data=[edge_trace, node_trace],
                      layout=go.Layout(
                          title=title if title else '网络图',
                          showlegend=False,
                          hovermode='closest',
                          margin=dict(b=20, l=5, r=5, t=40),
                          xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                          yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                          template="plotly_white"
                      ))
        
        return fig
    
    @staticmethod
    def create_forest_plot(
        coefs: List[float],
        names: List[str],
        errors: List[float],
        p_values: Optional[List[float]] = None,
        title: Optional[str] = None,
        sort_values: bool = True
    ) -> go.Figure:
        """
        创建森林图（用于展示回归系数等）
        
        Args:
            coefs: 系数值列表
            names: 变量名列表
            errors: 标准误列表
            p_values: p值列表
            title: 图表标题
            sort_values: 是否按系数值排序
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        # 准备数据
        data = pd.DataFrame({
            'coef': coefs,
            'name': names,
            'error': errors
        })
        
        if p_values:
            data['p_value'] = p_values
            data['sig_stars'] = ['***' if p <= 0.001 else 
                                '**' if p <= 0.01 else 
                                '*' if p <= 0.05 else 
                                '.' if p <= 0.1 else '' for p in p_values]
            data['name_labeled'] = data['name'] + ' ' + data['sig_stars']
        else:
            data['name_labeled'] = data['name']
            
        # 排序
        if sort_values:
            data = data.sort_values('coef')
            
        # 计算误差范围
        data['lower'] = data['coef'] - 1.96 * data['error']
        data['upper'] = data['coef'] + 1.96 * data['error']
        
        # 创建图表
        fig = go.Figure()
        
        # 添加垂直参考线
        fig.add_shape(
            type='line',
            x0=0, y0=-1,
            x1=0, y1=len(data),
            line=dict(color='gray', width=1, dash='dot')
        )
        
        # 添加误差条
        fig.add_trace(
            go.Scatter(
                x=data['coef'],
                y=data['name_labeled'],
                mode='markers',
                marker=dict(size=8, color='blue'),
                error_x=dict(
                    type='data',
                    symmetric=False,
                    array=data['upper'] - data['coef'],
                    arrayminus=data['coef'] - data['lower']
                ),
                name='系数与95%置信区间'
            )
        )
        
        fig.update_layout(
            title=title if title else '系数森林图',
            xaxis_title='系数值',
            yaxis_title='变量',
            template="plotly_white"
        )
        
        return fig
    
    @staticmethod
    def create_roc_curve(
        fpr: List[float],
        tpr: List[float],
        auc: float,
        model_name: Optional[str] = None,
        title: Optional[str] = None
    ) -> go.Figure:
        """
        创建ROC曲线图
        
        Args:
            fpr: 假阳性率列表
            tpr: 真阳性率列表
            auc: AUC值
            model_name: 模型名称
            title: 图表标题
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        if model_name is None:
            model_name = "模型"
            
        fig = go.Figure()
        
        # 添加ROC曲线
        fig.add_trace(
            go.Scatter(
                x=fpr,
                y=tpr,
                mode='lines',
                name=f"{model_name} (AUC = {auc:.3f})"
            )
        )
        
        # 添加对角线作为参考（随机猜测）
        fig.add_trace(
            go.Scatter(
                x=[0, 1],
                y=[0, 1],
                mode='lines',
                line=dict(dash='dash', color='gray'),
                name='随机猜测 (AUC = 0.5)'
            )
        )
        
        fig.update_layout(
            title=title if title else 'ROC曲线',
            xaxis=dict(title='假阳性率 (FPR)'),
            yaxis=dict(title='真阳性率 (TPR)'),
            legend=dict(x=0, y=1),
            template="plotly_white"
        )
        
        return fig
    
    @staticmethod
    def create_confusion_matrix(
        conf_matrix: np.ndarray,
        class_names: Optional[List[str]] = None,
        title: Optional[str] = None,
        normalize: bool = False
    ) -> go.Figure:
        """
        创建混淆矩阵热图
        
        Args:
            conf_matrix: 混淆矩阵numpy数组
            class_names: 类别名称列表
            title: 图表标题
            normalize: 是否归一化
            
        Returns:
            plotly.graph_objects.Figure: Plotly图表对象
        """
        if class_names is None:
            class_names = [f"类别{i}" for i in range(conf_matrix.shape[0])]
        
        # 归一化
        if normalize:
            conf_matrix = conf_matrix.astype('float') / conf_matrix.sum(axis=1)[:, np.newaxis]
            fmt = '.2%'
        else:
            fmt = 'd'
            
        # 创建混淆矩阵热图
        fig = ff.create_annotated_heatmap(
            z=conf_matrix,
            x=class_names,
            y=class_names,
            annotation_text=np.around(conf_matrix, 2) if normalize else conf_matrix,
            colorscale='blues',
            showscale=True
        )
        
        # 更新布局
        fig.update_layout(
            title=title if title else "混淆矩阵",
            xaxis=dict(title="预测类别"),
            yaxis=dict(title="真实类别"),
            template="plotly_white"
        )
        
        # 修正坐标轴显示
        fig.update_xaxes(side="bottom")
        
        return fig
    

# 为方便直接调用的函数
def set_theme():
    """设置默认主题风格"""
    VisualizationManager.set_theme()

def create_histogram(data, column, **kwargs):
    """创建直方图"""
    return VisualizationManager.create_histogram(data, column, **kwargs)

def create_bar_chart(data, x, y=None, **kwargs):
    """创建条形图"""
    return VisualizationManager.create_bar_chart(data, x, y, **kwargs)

def create_pie_chart(data, column, **kwargs):
    """创建饼图/环图"""
    return VisualizationManager.create_pie_chart(data, column, **kwargs)

def create_scatter_plot(data, x, y, **kwargs):
    """创建散点图"""
    return VisualizationManager.create_scatter_plot(data, x, y, **kwargs)

def create_box_plot(data, x, y, **kwargs):
    """创建箱线图"""
    return VisualizationManager.create_box_plot(data, x, y, **kwargs)

def create_heatmap(data, columns=None, **kwargs):
    """创建热图"""
    return VisualizationManager.create_heatmap(data, columns, **kwargs)

def create_line_plot(data, x, y, **kwargs):
    """创建线图"""
    return VisualizationManager.create_line_plot(data, x, y, **kwargs)

def create_survival_curve(time_data, event_data, **kwargs):
    """创建生存曲线图"""
    return VisualizationManager.create_survival_curve(time_data, event_data, **kwargs)

def create_network_graph(edges, source_col, target_col, **kwargs):
    """创建网络图"""
    return VisualizationManager.create_network_graph(edges, source_col, target_col, **kwargs)

def create_forest_plot(coefs, names, errors, **kwargs):
    """创建森林图"""
    return VisualizationManager.create_forest_plot(coefs, names, errors, **kwargs)

def create_roc_curve(fpr, tpr, auc, **kwargs):
    """创建ROC曲线图"""
    return VisualizationManager.create_roc_curve(fpr, tpr, auc, **kwargs)

def create_confusion_matrix(conf_matrix, **kwargs):
    """创建混淆矩阵热图"""
    return VisualizationManager.create_confusion_matrix(conf_matrix, **kwargs)