#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
交互式图表示例脚本
展示如何使用analysispy的交互式图表控件
"""

import os
import numpy as np
import pandas as pd
from analysispy.utils import interactive_charts
from sklearn.datasets import load_iris, make_blobs

def generate_sample_data():
    """生成示例数据"""
    # 时间序列数据
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    ts_data = pd.DataFrame({
        'date': dates,
        'value': np.cumsum(np.random.normal(0, 1, 100)) + 100,
        'value2': np.cumsum(np.random.normal(0, 2, 100)) + 120,
        'category': np.random.choice(['A', 'B', 'C'], 100)
    })
    
    # 分类数据
    category_data = pd.DataFrame({
        'category': ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'],
        'value': [10, 24, 15, 8, 12, 18, 9, 7],
        'group': ['Group 1', 'Group 1', 'Group 1', 'Group 1', 
                  'Group 2', 'Group 2', 'Group 2', 'Group 2']
    })
    
    # Iris数据集
    iris = load_iris()
    iris_data = pd.DataFrame(
        data=iris.data,
        columns=['sepal_length', 'sepal_width', 'petal_length', 'petal_width']
    )
    iris_data['species'] = [iris.target_names[i] for i in iris.target]
    
    # 相关矩阵数据
    corr_matrix = iris_data.iloc[:, :4].corr()
    
    # 聚类数据
    X, y = make_blobs(n_samples=200, n_features=2, centers=4, random_state=42)
    cluster_data = pd.DataFrame(X, columns=['feature1', 'feature2'])
    cluster_data['cluster'] = y
    
    return {
        'time_series': ts_data,
        'category': category_data,
        'iris': iris_data,
        'correlation': corr_matrix,
        'cluster': cluster_data
    }

def line_chart_example(data):
    """折线图示例"""
    print("\n示例1: 交互式折线图")
    
    # 基本折线图
    line_chart = interactive_charts.InteractiveLineChart("时间序列数据")
    line_chart.create(
        data=data['time_series'],
        x='date',
        y=['value', 'value2'],
        markers=True,
        x_title="日期",
        y_title="数值"
    )
    
    # 添加趋势线
    line_chart.add_trend_line(
        data=data['time_series'],
        x='date',
        y='value',
        degree=1,
        name="趋势线",
        color='red'
    )
    
    # 导出为HTML并打开
    with open("examples/output/line_chart.html", "w", encoding="utf-8") as f:
        f.write(line_chart.to_html())
    
    print(f"- 折线图已保存至 examples/output/line_chart.html")
    
    # 使用便捷函数
    line_chart2 = interactive_charts.create_line_chart(
        data=data['time_series'],
        x='date',
        y='value',
        color='category',
        title="按类别分组的时间序列"
    )
    
    # 导出为HTML并打开
    with open("examples/output/line_chart_grouped.html", "w", encoding="utf-8") as f:
        f.write(line_chart2.to_html())
    
    print(f"- 分组折线图已保存至 examples/output/line_chart_grouped.html")

def bar_chart_example(data):
    """柱状图示例"""
    print("\n示例2: 交互式柱状图")
    
    # 基本柱状图
    bar_chart = interactive_charts.InteractiveBarChart("类别分布")
    bar_chart.create(
        data=data['category'],
        x='category',
        y='value',
        color='group',
        text_auto=True,
        x_title="类别",
        y_title="数值"
    )
    
    # 添加平均值线
    bar_chart.add_average_line()
    
    # 导出为HTML并打开
    with open("examples/output/bar_chart.html", "w", encoding="utf-8") as f:
        f.write(bar_chart.to_html())
    
    print(f"- 柱状图已保存至 examples/output/bar_chart.html")
    
    # 使用便捷函数创建频数柱状图
    bar_chart2 = interactive_charts.create_bar_chart(
        data=data['iris'],
        x='species',
        title="鸢尾花品种分布",
        orientation='h',
        sort_values=True
    )
    
    # 导出为HTML并打开
    with open("examples/output/bar_chart_count.html", "w", encoding="utf-8") as f:
        f.write(bar_chart2.to_html())
    
    print(f"- 频数柱状图已保存至 examples/output/bar_chart_count.html")

def scatter_chart_example(data):
    """散点图示例"""
    print("\n示例3: 交互式散点图")
    
    # 基本散点图
    scatter_chart = interactive_charts.InteractiveScatterChart("鸢尾花数据")
    scatter_chart.create(
        data=data['iris'],
        x='sepal_length',
        y='sepal_width',
        color='species',
        hover_data=['petal_length', 'petal_width'],
        x_title="萼片长度",
        y_title="萼片宽度"
    )
    
    # 添加趋势线
    scatter_chart.add_trend_line(
        data=data['iris'],
        x='sepal_length',
        y='sepal_width',
        degree=1,
        color='black'
    )
    
    # 导出为HTML并打开
    with open("examples/output/scatter_chart.html", "w", encoding="utf-8") as f:
        f.write(scatter_chart.to_html())
    
    print(f"- 散点图已保存至 examples/output/scatter_chart.html")
    
    # 使用便捷函数展示聚类结果
    scatter_chart2 = interactive_charts.create_scatter_chart(
        data=data['cluster'],
        x='feature1',
        y='feature2',
        color='cluster',
        title="聚类结果可视化"
    )
    
    # 导出为HTML并打开
    with open("examples/output/scatter_chart_cluster.html", "w", encoding="utf-8") as f:
        f.write(scatter_chart2.to_html())
    
    print(f"- 聚类散点图已保存至 examples/output/scatter_chart_cluster.html")

def heatmap_chart_example(data):
    """热力图示例"""
    print("\n示例4: 交互式热力图")
    
    # 基本热力图
    heatmap_chart = interactive_charts.InteractiveHeatmapChart("特征相关性矩阵")
    heatmap_chart.create(
        data=data['iris'],
        columns=['sepal_length', 'sepal_width', 'petal_length', 'petal_width'],
        show_values=True,
        x_title="特征",
        y_title="特征"
    )
    
    # 导出为HTML并打开
    with open("examples/output/heatmap_chart.html", "w", encoding="utf-8") as f:
        f.write(heatmap_chart.to_html())
    
    print(f"- 热力图已保存至 examples/output/heatmap_chart.html")
    
    # 使用便捷函数和矩阵创建热力图
    heatmap_chart2 = interactive_charts.InteractiveHeatmapChart("相关矩阵")
    heatmap_chart2.create_from_matrix(
        matrix=data['correlation'].values,
        x_labels=data['correlation'].columns,
        y_labels=data['correlation'].index,
        colorscale="RdBu_r"
    )
    
    # 导出为HTML并打开
    with open("examples/output/heatmap_chart_matrix.html", "w", encoding="utf-8") as f:
        f.write(heatmap_chart2.to_html())
    
    print(f"- 矩阵热力图已保存至 examples/output/heatmap_chart_matrix.html")

def pie_chart_example(data):
    """饼图示例"""
    print("\n示例5: 交互式饼图")
    
    # 基本饼图
    pie_chart = interactive_charts.InteractivePieChart("类别分布")
    pie_chart.create(
        data=data['category'],
        column='category',
        values='value'
    )
    
    # 导出为HTML并打开
    with open("examples/output/pie_chart.html", "w", encoding="utf-8") as f:
        f.write(pie_chart.to_html())
    
    print(f"- 饼图已保存至 examples/output/pie_chart.html")
    
    # 使用便捷函数创建环图
    pie_chart2 = interactive_charts.create_pie_chart(
        data=data['iris'],
        column='species',
        hole=0.4,
        title="鸢尾花品种分布",
        limit_categories=2
    )
    
    # 添加中心文本
    pie_chart2.add_center_text("鸢尾花")
    
    # 导出为HTML并打开
    with open("examples/output/donut_chart.html", "w", encoding="utf-8") as f:
        f.write(pie_chart2.to_html())
    
    print(f"- 环图已保存至 examples/output/donut_chart.html")

def box_chart_example(data):
    """箱线图示例"""
    print("\n示例6: 交互式箱线图")
    
    # 基本箱线图
    box_chart = interactive_charts.InteractiveBoxChart("鸢尾花萼片长度分布")
    box_chart.create(
        data=data['iris'],
        y='sepal_length',
        x='species',
        color='species',
        x_title="品种",
        y_title="萼片长度"
    )
    
    # 添加均值标记
    box_chart.add_mean_markers()
    
    # 导出为HTML并打开
    with open("examples/output/box_chart.html", "w", encoding="utf-8") as f:
        f.write(box_chart.to_html())
    
    print(f"- 箱线图已保存至 examples/output/box_chart.html")
    
    # 使用便捷函数创建多个箱线图
    box_chart2 = interactive_charts.create_box_chart(
        data=data['iris'].melt(
            id_vars=['species'],
            value_vars=['sepal_length', 'sepal_width', 'petal_length', 'petal_width'],
            var_name='measurement',
            value_name='value'
        ),
        x='measurement',
        y='value',
        color='species',
        title="鸢尾花各测量值分布",
        points='outliers',
        notched=True
    )
    
    # 导出为HTML并打开
    with open("examples/output/box_chart_grouped.html", "w", encoding="utf-8") as f:
        f.write(box_chart2.to_html())
    
    print(f"- 分组箱线图已保存至 examples/output/box_chart_grouped.html")

def main():
    """主函数"""
    # 创建输出目录
    os.makedirs("examples/output", exist_ok=True)
    
    # 生成示例数据
    print("生成示例数据...")
    data = generate_sample_data()
    
    # 运行各类图表示例
    line_chart_example(data)
    bar_chart_example(data)
    scatter_chart_example(data)
    heatmap_chart_example(data)
    pie_chart_example(data)
    box_chart_example(data)
    
    print("\n所有图表已生成完成！可在examples/output目录下查看HTML文件。")

if __name__ == "__main__":
    main() 