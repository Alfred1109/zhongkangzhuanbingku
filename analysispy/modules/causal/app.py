#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
因果推断分析模块
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from analysispy.utils import db, visualization
import statsmodels.api as sm
from statsmodels.formula.api import ols
import scipy.stats as stats

def run_app():
    """运行因果推断分析应用"""
    st.header("因果推断")
    
    # 确保已经连接到数据库并选择了表
    if not st.session_state.db_connected or not st.session_state.current_table:
        st.warning("请先连接数据库并选择数据表")
        return
    
    # 获取当前选择的表数据
    table_name = st.session_state.current_table
    df = db.get_table_data(table_name)
    
    if df is None or df.empty:
        st.error(f"无法获取表 {table_name} 的数据")
        return
    
    # 创建左右布局
    left_col, right_col = st.columns([1, 2])
    
    # 左侧参数配置区域
    with left_col:
        st.subheader("参数配置")
        
        # 选择分析类型
        analysis_type = st.selectbox(
            "选择分析类型",
            ["差分法", "倾向得分匹配", "工具变量法", "断点回归"]
        )
        
        # 根据分析类型显示相应的参数配置
        if analysis_type == "差分法":
            # 所有列
            all_columns = df.columns.tolist()
            num_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
            cat_columns = df.select_dtypes(include=['object', 'category']).columns.tolist()
            
            # 选择处理变量和结果变量
            treatment_var = st.selectbox("处理变量", cat_columns if cat_columns else all_columns)
            outcome_var = st.selectbox("结果变量", num_columns if num_columns else all_columns)
            
            # 选择控制变量
            control_vars = st.multiselect(
                "控制变量 (可选)",
                [col for col in all_columns if col not in [treatment_var, outcome_var]]
            )
            
            # 执行按钮
            if st.button("执行因果分析"):
                if treatment_var and outcome_var:
                    with right_col:
                        run_diff_in_diff(df, treatment_var, outcome_var, control_vars)
                else:
                    st.error("请选择处理变量和结果变量")
        
        elif analysis_type == "倾向得分匹配":
            st.info("倾向得分匹配功能正在开发中...")
            
        elif analysis_type == "工具变量法":
            st.info("工具变量法功能正在开发中...")
            
        elif analysis_type == "断点回归":
            st.info("断点回归功能正在开发中...")
    
    # 右侧结果区域
    with right_col:
        # 数据预览
        st.subheader("数据预览")
        if table_name:
            preview_data = df.head(10)
            st.dataframe(preview_data, use_container_width=True)
        
        # 结果标签页 - 初始显示
        if 'causal_result' not in st.session_state:
            result_tab1, result_tab2, result_tab3 = st.tabs(["分析结果", "分析图表", "分析报告"])
            with result_tab1:
                st.info("请在左侧配置参数并执行分析")
            with result_tab2:
                st.info("分析图表将显示在这里")
            with result_tab3:
                st.info("分析报告将显示在这里")


# 差分法函数
def run_diff_in_diff(df, treatment_var, outcome_var, control_vars):
    """执行差分法分析"""
    # 创建结果标签页
    result_tab1, result_tab2, result_tab3 = st.tabs(["分析结果", "分析图表", "分析报告"])
    
    # 准备数据
    # 将处理变量转为二元变量
    unique_values = df[treatment_var].unique()
    
    if len(unique_values) != 2:
        with result_tab1:
            st.error(f"处理变量 {treatment_var} 必须只有两个唯一值。当前有 {len(unique_values)} 个值。")
            return
    
    # 创建处理组变量 (0/1)
    treatment_values = list(unique_values)
    df_did = df.copy()
    df_did['treatment'] = (df_did[treatment_var] == treatment_values[1]).astype(int)
    
    # 基本分析：计算各组均值差异
    with result_tab1:
        st.subheader("差分法分析结果")
        
        # 计算各组均值
        group_means = df_did.groupby('treatment')[outcome_var].mean().reset_index()
        group_means.columns = ['处理组', outcome_var]
        group_means['处理组'] = group_means['处理组'].map({0: f"对照组 ({treatment_values[0]})", 1: f"处理组 ({treatment_values[1]})"})
        
        st.write("**各组均值比较**:")
        st.dataframe(group_means)
        
        # 计算平均处理效应 (ATE)
        control_mean = df_did[df_did['treatment'] == 0][outcome_var].mean()
        treatment_mean = df_did[df_did['treatment'] == 1][outcome_var].mean()
        ate = treatment_mean - control_mean
        
        st.write(f"**平均处理效应 (ATE)**: {ate:.4f}")
        
        # 统计检验：t检验
        t_stat, p_value = stats.ttest_ind(
            df_did[df_did['treatment'] == 1][outcome_var],
            df_did[df_did['treatment'] == 0][outcome_var],
            equal_var=False  # Welch's t-test (不假设等方差)
        )
        
        st.write(f"**两样本t检验**: t = {t_stat:.4f}, p = {p_value:.4f}")
        
        if p_value < 0.05:
            st.success("处理效应在统计上显著 (p < 0.05)")
        else:
            st.info("处理效应在统计上不显著 (p >= 0.05)")
        
        # 回归分析（考虑控制变量）
        st.subheader("回归分析结果")
        
        # 构建回归公式
        formula = f"{outcome_var} ~ treatment"
        if control_vars:
            formula += " + " + " + ".join(control_vars)
        
        # 运行回归
        model = ols(formula, data=df_did).fit()
        
        # 展示回归结果
        st.write("**回归模型摘要**:")
        # 提取并格式化回归结果
        results_df = pd.DataFrame({
            '系数': model.params,
            '标准误': model.bse,
            't值': model.tvalues,
            'p值': model.pvalues,
            '显著性': ['***' if p < 0.001 else '**' if p < 0.01 else '*' if p < 0.05 else '' for p in model.pvalues],
            '95%置信区间下限': model.conf_int()[0],
            '95%置信区间上限': model.conf_int()[1]
        })
        
        st.dataframe(results_df)
        
        # 模型整体评估
        st.write(f"**观测数**: {model.nobs}")
        st.write(f"**R方**: {model.rsquared:.4f}")
        st.write(f"**调整R方**: {model.rsquared_adj:.4f}")
        st.write(f"**F统计量**: {model.fvalue:.4f}")
        st.write(f"**F检验p值**: {model.f_pvalue:.4e}")
        
        # 重点解释处理效应
        treatment_coef = model.params['treatment']
        treatment_p = model.pvalues['treatment']
        treatment_ci = model.conf_int().loc['treatment']
        
        st.subheader("处理效应解释")
        
        if treatment_p < 0.05:
            st.success(f"**处理效应在控制其他变量后依然显著** (p = {treatment_p:.4f})")
            if treatment_coef > 0:
                st.write(f"处理组 ({treatment_values[1]}) 的 {outcome_var} 平均比对照组 ({treatment_values[0]}) 高 {treatment_coef:.4f} 个单位")
            else:
                st.write(f"处理组 ({treatment_values[1]}) 的 {outcome_var} 平均比对照组 ({treatment_values[0]}) 低 {abs(treatment_coef):.4f} 个单位")
        else:
            st.info(f"**处理效应在控制其他变量后不显著** (p = {treatment_p:.4f})")
    
    # 图表标签页
    with result_tab2:
        st.subheader("差分法分析图表")
        
        # 均值比较图
        st.write("**各组均值比较**:")
        fig = plt.figure(figsize=(10, 6))
        sns.barplot(x='处理组', y=outcome_var, data=group_means)
        plt.title(f"{treatment_var} 对 {outcome_var} 的影响")
        plt.ylabel(outcome_var)
        plt.grid(alpha=0.3)
        st.pyplot(fig)
        
        # 箱线图
        st.write("**各组分布比较**:")
        fig = plt.figure(figsize=(10, 6))
        sns.boxplot(x=treatment_var, y=outcome_var, data=df)
        plt.title(f"{outcome_var} 在不同 {treatment_var} 组的分布")
        plt.grid(alpha=0.3)
        st.pyplot(fig)
        
        # 回归系数图
        st.write("**回归系数可视化**:")
        # 筛选非截距项
        coef_df = results_df.copy()
        coef_df = coef_df[coef_df.index != 'Intercept']
        
        fig = plt.figure(figsize=(10, 6))
        
        # 绘制系数及其置信区间
        plt.errorbar(
            x=coef_df.index,
            y=coef_df['系数'],
            yerr=[coef_df['系数'] - coef_df['95%置信区间下限'], coef_df['95%置信区间上限'] - coef_df['系数']],
            fmt='o',
            capsize=5
        )
        
        # 添加零线
        plt.axhline(y=0, color='r', linestyle='-', alpha=0.3)
        
        plt.title("回归系数及95%置信区间")
        plt.ylabel("系数值")
        plt.grid(alpha=0.3)
        plt.xticks(rotation=45, ha='right')
        st.pyplot(fig)
    
    # 报告标签页
    with result_tab3:
        st.subheader("因果推断分析报告")
        
        st.markdown("""
        ## 差分法因果分析报告
        
        ### 分析概述
        差分法是一种准实验方法，用于估计处理组和对照组之间的差异，从而推断因果关系。该方法比较了处理组和对照组的结果变量，尝试排除其他混杂因素的影响。
        
        ### 因果推断假设
        1. **平行趋势假设**: 在无处理的情况下，处理组和对照组的结果变量应具有相同的变化趋势
        2. **随机分配**: 理想情况下，个体应该随机分配到处理组和对照组
        3. **无干扰**: 一个个体的处理状态不应影响其他个体的结果
        
        ### 分析结果
        """)
        
        st.write(f"**分析变量**:")
        st.write(f"- 处理变量: {treatment_var} (对照组={treatment_values[0]}, 处理组={treatment_values[1]})")
        st.write(f"- 结果变量: {outcome_var}")
        if control_vars:
            st.write(f"- 控制变量: {', '.join(control_vars)}")
        
        st.write(f"**样本信息**:")
        st.write(f"- 总样本量: {len(df_did)}")
        st.write(f"- 对照组样本量: {sum(df_did['treatment'] == 0)}")
        st.write(f"- 处理组样本量: {sum(df_did['treatment'] == 1)}")
        
        st.write(f"**处理效应估计**:")
        st.write(f"- 对照组平均值: {control_mean:.4f}")
        st.write(f"- 处理组平均值: {treatment_mean:.4f}")
        st.write(f"- 未调整平均处理效应: {ate:.4f}")
        st.write(f"- 调整后处理效应 (回归系数): {treatment_coef:.4f}")
        st.write(f"- 95%置信区间: [{treatment_ci[0]:.4f}, {treatment_ci[1]:.4f}]")
        st.write(f"- p值: {treatment_p:.4f}")
        
        # 检验结果解释
        st.subheader("结论")
        
        if treatment_p < 0.05:
            st.success(f"**在控制相关变量后，{treatment_var}对{outcome_var}存在统计显著的因果效应** (p < 0.05)")
            effect_size = abs(treatment_coef) / df_did[outcome_var].std()
            effect_desc = "小" if effect_size < 0.2 else "中等" if effect_size < 0.5 else "大"
            
            st.write(f"**效应量**: {effect_size:.2f} (标准化后，{effect_desc}效应)")
            
            if treatment_coef > 0:
                st.write(f"**解释**: 相比于{treatment_values[0]}组，{treatment_values[1]}组的{outcome_var}平均增加了{treatment_coef:.4f}个单位。")
            else:
                st.write(f"**解释**: 相比于{treatment_values[0]}组，{treatment_values[1]}组的{outcome_var}平均降低了{abs(treatment_coef):.4f}个单位。")
        else:
            st.info(f"**未发现{treatment_var}对{outcome_var}的统计显著因果效应** (p >= 0.05)")
            st.write("可能的解释包括：样本量不足、效应太小、存在未控制的混杂因素，或者确实不存在因果关系。")
        
        # 警告和注意事项
        st.warning("""
        **注意事项**:
        1. 本分析基于可观测数据，无法完全排除所有未观测混杂因素的影响
        2. 因果推断的有效性依赖于研究设计和数据收集的质量
        3. 建议结合领域知识和其他研究方法来验证发现的因果关系
        """)
        
        # 如果有控制变量，解释其影响
        if control_vars and len(control_vars) > 0:
            st.subheader("控制变量影响")
            
            sig_controls = []
            for var in control_vars:
                if var in model.pvalues and model.pvalues[var] < 0.05:
                    sig_controls.append({
                        "变量": var,
                        "系数": model.params[var],
                        "p值": model.pvalues[var]
                    })
            
            if sig_controls:
                st.write("**显著的控制变量**:")
                for ctrl in sig_controls:
                    st.write(f"- {ctrl['变量']}: 系数 = {ctrl['系数']:.4f}, p = {ctrl['p值']:.4f}")
            else:
                st.write("没有控制变量显示出统计显著性") 