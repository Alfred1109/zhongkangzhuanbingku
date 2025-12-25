#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
生存分析模块
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.express as px
import plotly.graph_objects as go
from analysispy.utils import db, visualization
from lifelines import KaplanMeierFitter, CoxPHFitter, LogNormalFitter
from lifelines.statistics import logrank_test

def run_app():
    """运行生存分析应用"""
    st.header("生存分析")
    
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
            ["Kaplan-Meier生存曲线", "Cox比例风险模型", "参数化生存模型"]
        )
        
        # 所有列
        all_columns = df.columns.tolist()
        num_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
        cat_columns = df.select_dtypes(include=['object', 'category']).columns.tolist()
        
        # 根据分析类型显示相应的参数配置
        if analysis_type == "Kaplan-Meier生存曲线":
            # 选择时间和事件变量
            time_var = st.selectbox("时间变量", num_columns, index=0 if num_columns else None)
            event_var = st.selectbox("事件变量 (1=事件发生, 0=截尾)", num_columns, 
                                  index=min(1, len(num_columns)-1) if len(num_columns) > 1 else None)
            
            # 可选：选择分组变量
            use_groups = st.checkbox("按组别分析", value=True if cat_columns else False)
            
            if use_groups and cat_columns:
                group_var = st.selectbox("分组变量", cat_columns)
                # 获取唯一组别
                groups = df[group_var].unique().tolist()
                selected_groups = st.multiselect("选择要比较的组别", groups, default=groups[:min(3, len(groups))])
            else:
                group_var = None
                selected_groups = None
            
            # 配置选项
            show_ci = st.checkbox("显示置信区间", value=True)
            ci_level = st.slider("置信水平", min_value=0.8, max_value=0.99, value=0.95, step=0.01)
            
            # 执行按钮
            if st.button("执行生存分析"):
                if time_var and event_var:
                    with right_col:
                        if group_var and selected_groups and len(selected_groups) > 0:
                            run_km_survival_groups(df, time_var, event_var, group_var, selected_groups, show_ci, ci_level)
                        else:
                            run_km_survival(df, time_var, event_var, show_ci, ci_level)
                else:
                    st.error("请选择时间和事件变量")
                    
        elif analysis_type == "Cox比例风险模型":
            # 选择时间和事件变量
            time_var = st.selectbox("时间变量", num_columns, index=0 if num_columns else None)
            event_var = st.selectbox("事件变量 (1=事件发生, 0=截尾)", num_columns, 
                                 index=min(1, len(num_columns)-1) if len(num_columns) > 1 else None)
            
            # 选择协变量
            available_covariates = [col for col in all_columns if col not in [time_var, event_var]]
            selected_covariates = st.multiselect("选择协变量", available_covariates)
            
            # 选项
            penalizer = st.slider("正则化参数", min_value=0.0, max_value=1.0, value=0.01, step=0.01)
            
            if st.button("执行Cox回归"):
                if time_var and event_var and selected_covariates:
                    with right_col:
                        run_cox_regression(df, time_var, event_var, selected_covariates, penalizer)
                else:
                    st.error("请选择时间、事件变量和至少一个协变量")
                    
        else:  # 参数化生存模型
            st.info("参数化生存模型功能正在开发中...")
    
    # 右侧结果区域
    with right_col:
        # 数据预览
        st.subheader("数据预览")
        if table_name:
            preview_data = df.head(10)
            st.dataframe(preview_data, use_container_width=True)
        
        # 创建结果标签页
        result_tab1, result_tab2, result_tab3 = st.tabs(["分析结果", "分析图表", "分析报告"])
        
        # 初始显示或显示分析结果
        if 'survival_result' not in st.session_state:
            with result_tab1:
                st.info("请在左侧配置参数并执行分析")
            with result_tab2:
                st.info("分析图表将显示在这里")
            with result_tab3:
                st.info("分析报告将显示在这里")
        else:
            # 如果已经有分析结果，显示结果
            if st.session_state.survival_result['analysis_type'] == 'km':
                run_km_survival(
                    st.session_state.survival_result['df'],
                    st.session_state.survival_result['time_var'],
                    st.session_state.survival_result['event_var'],
                    st.session_state.survival_result['show_ci'],
                    st.session_state.survival_result['ci_level'],
                    result_tab1, result_tab2, result_tab3
                )
            elif st.session_state.survival_result['analysis_type'] == 'km_groups':
                run_km_survival_groups(
                    st.session_state.survival_result['df'],
                    st.session_state.survival_result['time_var'],
                    st.session_state.survival_result['event_var'],
                    st.session_state.survival_result['group_var'],
                    st.session_state.survival_result['selected_groups'],
                    st.session_state.survival_result['show_ci'],
                    st.session_state.survival_result['ci_level'],
                    result_tab1, result_tab2, result_tab3
                )
            elif st.session_state.survival_result['analysis_type'] == 'cox':
                run_cox_regression(
                    st.session_state.survival_result['df'],
                    st.session_state.survival_result['time_var'],
                    st.session_state.survival_result['event_var'],
                    st.session_state.survival_result['covariates'],
                    st.session_state.survival_result['penalizer'],
                    result_tab1, result_tab2, result_tab3
                )


# Kaplan-Meier生存曲线函数 (无分组)
def run_km_survival(df, time_var, event_var, show_ci, ci_level, result_tab1=None, result_tab2=None, result_tab3=None):
    """执行Kaplan-Meier生存分析"""
    # 如果没有传入标签页，则使用当前上下文中的标签页
    if result_tab1 is None or result_tab2 is None or result_tab3 is None:
        # 保存分析参数到session_state
        st.session_state.survival_result = {
            'analysis_type': 'km',
            'df': df,
            'time_var': time_var,
            'event_var': event_var,
            'show_ci': show_ci,
            'ci_level': ci_level
        }
        # 刷新页面以使用已创建的标签页
        st.experimental_rerun()
        return
    
    # 准备数据
    survival_data = df[[time_var, event_var]].dropna()
    
    # 检查数据有效性
    if len(survival_data) == 0:
        with result_tab1:
            st.error("没有有效的生存数据")
        return
    
    # 拟合KM模型
    kmf = KaplanMeierFitter()
    kmf.fit(survival_data[time_var], survival_data[event_var], label="KM估计")
    
    # 结果标签页
    with result_tab1:
        st.subheader("Kaplan-Meier生存分析结果")
        
        # 基本信息
        st.write(f"**总样本量**: {len(survival_data)}")
        st.write(f"**事件发生数**: {survival_data[event_var].sum()}")
        st.write(f"**截尾数**: {len(survival_data) - survival_data[event_var].sum()}")
        
        # 生存概率表
        survival_df = kmf.survival_function_
        survival_df.columns = ["生存概率"]
        survival_df["标准误"] = kmf.confidence_interval_["KM估计_upper"] - kmf.survival_function_
        
        if show_ci:
            ci_df = kmf.confidence_interval_
            ci_df.columns = [f"下限({ci_level:.0%})", f"上限({ci_level:.0%})"]
            survival_df = pd.concat([survival_df, ci_df], axis=1)
        
        st.write("**生存概率表** (显示前10行):")
        st.dataframe(survival_df.head(10))
        
        # 生存统计量
        st.subheader("生存统计量")
        
        # 中位生存时间
        median_survival = kmf.median_survival_time_
        st.write(f"**中位生存时间**: {median_survival:.4f}")
        
        # 各时间点的生存率
        st.write("**特定时间点的生存率**:")
        time_points = np.percentile(survival_data[time_var], [25, 50, 75])
        for t in time_points:
            surv_prob = kmf.predict(t)
            st.write(f"时间 {t:.2f}: {surv_prob:.4f}")
    
    # 图表标签页
    with result_tab2:
        st.subheader("生存曲线")
        
        # 绘制KM曲线
        fig, ax = plt.subplots(figsize=(10, 6))
        kmf.plot_survival_function(ax=ax, ci_show=show_ci, ci_alpha=0.2)
        plt.title("Kaplan-Meier生存曲线")
        plt.xlabel("时间")
        plt.ylabel("生存概率")
        plt.grid(alpha=0.3)
        st.pyplot(fig)
        
        # 累积风险函数
        st.subheader("累积风险函数")
        fig, ax = plt.subplots(figsize=(10, 6))
        kmf.plot_cumulative_density(ax=ax, ci_show=show_ci, ci_alpha=0.2)
        plt.title("累积风险函数")
        plt.xlabel("时间")
        plt.ylabel("累积风险")
        plt.grid(alpha=0.3)
        st.pyplot(fig)
    
    # 报告标签页
    with result_tab3:
        st.subheader("生存分析报告")
        
        st.markdown("""
        ## Kaplan-Meier生存分析报告
        
        ### 分析概述
        Kaplan-Meier方法是一种非参数方法，用于估计随时间变化的生存概率。
        
        ### 生存分析假设
        1. 截尾独立假设：被截尾的受试者和未被截尾的受试者具有相同的生存前景
        2. 在不同时间点入组的受试者具有相同的生存前景
        3. 事件发生时间被准确记录
        
        ### 分析结果
        """)
        
        st.write(f"**分析变量**:")
        st.write(f"- 时间变量: {time_var}")
        st.write(f"- 事件变量: {event_var}")
        
        st.write(f"**样本信息**:")
        st.write(f"- 总样本量: {len(survival_data)}")
        st.write(f"- 事件发生数: {survival_data[event_var].sum()}")
        st.write(f"- 截尾数: {len(survival_data) - survival_data[event_var].sum()}")
        st.write(f"- 截尾率: {(1 - survival_data[event_var].mean()):.2%}")
        
        st.write(f"**生存统计量**:")
        st.write(f"- 中位生存时间: {median_survival:.4f}")
        
        # 特定生存概率对应的时间
        st.write(f"**特定生存概率对应的时间**:")
        for p in [0.75, 0.5, 0.25]:
            try:
                t = kmf.percentile(p)
                st.write(f"- 生存概率为{p:.0%}的时间: {t:.4f}")
            except:
                st.write(f"- 生存概率为{p:.0%}的时间: 无法估计")


# Kaplan-Meier生存曲线函数 (分组)
def run_km_survival_groups(df, time_var, event_var, group_var, selected_groups, show_ci, ci_level, result_tab1=None, result_tab2=None, result_tab3=None):
    """执行分组Kaplan-Meier生存分析"""
    # 如果没有传入标签页，则使用当前上下文中的标签页
    if result_tab1 is None or result_tab2 is None or result_tab3 is None:
        # 保存分析参数到session_state
        st.session_state.survival_result = {
            'analysis_type': 'km_groups',
            'df': df,
            'time_var': time_var,
            'event_var': event_var,
            'group_var': group_var,
            'selected_groups': selected_groups,
            'show_ci': show_ci,
            'ci_level': ci_level
        }
        # 刷新页面以使用已创建的标签页
        st.experimental_rerun()
        return
    
    # 筛选所选组别数据
    df_filtered = df[df[group_var].isin(selected_groups)]
    
    # 准备数据
    survival_data = df_filtered[[time_var, event_var, group_var]].dropna()
    
    # 检查数据有效性
    if len(survival_data) == 0:
        with result_tab1:
            st.error("没有有效的生存数据")
        return
    
    # 结果标签页
    with result_tab1:
        st.subheader("分组Kaplan-Meier生存分析结果")
        
        # 各组基本信息
        st.write("**各组样本信息**:")
        
        group_stats = []
        for group in selected_groups:
            group_data = survival_data[survival_data[group_var] == group]
            group_stats.append({
                "组别": group,
                "样本量": len(group_data),
                "事件数": group_data[event_var].sum(),
                "截尾数": len(group_data) - group_data[event_var].sum(),
                "截尾率": (1 - group_data[event_var].mean())
            })
        
        group_stats_df = pd.DataFrame(group_stats)
        st.dataframe(group_stats_df)
        
        # 拟合KM模型并计算各组统计量
        st.subheader("各组生存统计量")
        
        median_survivals = {}
        for group in selected_groups:
            group_data = survival_data[survival_data[group_var] == group]
            
            kmf = KaplanMeierFitter()
            kmf.fit(group_data[time_var], group_data[event_var], label=str(group))
            
            try:
                median = kmf.median_survival_time_
                median_survivals[group] = median
                st.write(f"**{group}组 中位生存时间**: {median:.4f}")
            except:
                median_survivals[group] = np.nan
                st.write(f"**{group}组 中位生存时间**: 无法估计")
        
        # 组间生存比较 (Log-rank检验)
        if len(selected_groups) >= 2:
            st.subheader("Log-rank检验结果")
            
            # 如果只有两组，直接做log-rank检验
            if len(selected_groups) == 2:
                group1_data = survival_data[survival_data[group_var] == selected_groups[0]]
                group2_data = survival_data[survival_data[group_var] == selected_groups[1]]
                
                results = logrank_test(
                    group1_data[time_var], group2_data[time_var],
                    group1_data[event_var], group2_data[event_var]
                )
                
                st.write(f"**比较组别**: {selected_groups[0]} vs {selected_groups[1]}")
                st.write(f"**检验统计量**: {results.test_statistic:.4f}")
                st.write(f"**p值**: {results.p_value:.4f}")
                
                if results.p_value < 0.05:
                    st.success("结论: 两组间存在显著差异 (p < 0.05)")
                else:
                    st.info("结论: 两组间无显著差异 (p >= 0.05)")
            
            # 如果有多组，输出所有可能的两两比较
            else:
                st.write("**两两组别比较**:")
                
                for i, group1 in enumerate(selected_groups):
                    for group2 in selected_groups[i+1:]:
                        group1_data = survival_data[survival_data[group_var] == group1]
                        group2_data = survival_data[survival_data[group_var] == group2]
                        
                        results = logrank_test(
                            group1_data[time_var], group2_data[time_var],
                            group1_data[event_var], group2_data[event_var]
                        )
                        
                        st.write(f"**{group1} vs {group2}**: "
                               f"统计量 = {results.test_statistic:.4f}, "
                               f"p值 = {results.p_value:.4f} "
                               f"({'显著差异' if results.p_value < 0.05 else '无显著差异'})")
    
    # 图表标签页
    with result_tab2:
        st.subheader("分组生存曲线")
        
        # 绘制分组KM曲线
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # 创建颜色映射
        color_map = plt.cm.get_cmap('tab10', len(selected_groups))
        
        for i, group in enumerate(selected_groups):
            group_data = survival_data[survival_data[group_var] == group]
            
            kmf = KaplanMeierFitter()
            kmf.fit(group_data[time_var], group_data[event_var], label=str(group))
            kmf.plot_survival_function(ax=ax, ci_show=show_ci, ci_alpha=0.1, color=color_map(i))
        
        plt.title(f"分组Kaplan-Meier生存曲线 (按 {group_var})")
        plt.xlabel("时间")
        plt.ylabel("生存概率")
        plt.grid(alpha=0.3)
        st.pyplot(fig)
        
        # 绘制分组累积风险函数
        st.subheader("分组累积风险函数")
        fig, ax = plt.subplots(figsize=(10, 6))
        
        for i, group in enumerate(selected_groups):
            group_data = survival_data[survival_data[group_var] == group]
            
            kmf = KaplanMeierFitter()
            kmf.fit(group_data[time_var], group_data[event_var], label=str(group))
            kmf.plot_cumulative_density(ax=ax, ci_show=show_ci, ci_alpha=0.1, color=color_map(i))
        
        plt.title(f"分组累积风险函数 (按 {group_var})")
        plt.xlabel("时间")
        plt.ylabel("累积风险")
        plt.grid(alpha=0.3)
        st.pyplot(fig)
    
    # 报告标签页
    with result_tab3:
        st.subheader("分组生存分析报告")
        
        st.markdown("""
        ## 分组Kaplan-Meier生存分析报告
        
        ### 分析概述
        分组Kaplan-Meier分析用于比较不同组别间的生存曲线，并通过Log-rank检验评估组间差异的统计显著性。
        
        ### 生存分析假设
        1. 截尾独立假设：被截尾的受试者和未被截尾的受试者具有相同的生存前景
        2. 在不同时间点入组的受试者具有相同的生存前景
        3. 事件发生时间被准确记录
        4. 各组的生存曲线在任何时间点的比值都是恒定的(比例风险假设)
        
        ### 分析结果
        """)
        
        st.write(f"**分析变量**:")
        st.write(f"- 时间变量: {time_var}")
        st.write(f"- 事件变量: {event_var}")
        st.write(f"- 分组变量: {group_var}")
        
        st.write(f"**样本信息**:")
        st.dataframe(group_stats_df)
        
        st.write(f"**各组中位生存时间**:")
        median_df = pd.DataFrame({"组别": list(median_survivals.keys()), 
                                 "中位生存时间": list(median_survivals.values())})
        st.dataframe(median_df)
        
        # Log-rank检验结果
        if len(selected_groups) >= 2:
            st.write("**组间比较(Log-rank检验)**:")
            
            results_list = []
            for i, group1 in enumerate(selected_groups):
                for group2 in selected_groups[i+1:]:
                    group1_data = survival_data[survival_data[group_var] == group1]
                    group2_data = survival_data[survival_data[group_var] == group2]
                    
                    results = logrank_test(
                        group1_data[time_var], group2_data[time_var],
                        group1_data[event_var], group2_data[event_var]
                    )
                    
                    results_list.append({
                        "比较组别": f"{group1} vs {group2}",
                        "统计量": results.test_statistic,
                        "p值": results.p_value,
                        "显著性": "是" if results.p_value < 0.05 else "否"
                    })
            
            results_df = pd.DataFrame(results_list)
            st.dataframe(results_df)
            
            # 综合结论
            significant_pairs = results_df[results_df["显著性"] == "是"]
            if len(significant_pairs) > 0:
                st.success(f"结论: 在{len(significant_pairs)}对组别比较中发现显著差异。")
            else:
                st.info("结论: 所有组别之间均未发现显著差异。")


# Cox比例风险回归函数
def run_cox_regression(df, time_var, event_var, covariates, penalizer, result_tab1=None, result_tab2=None, result_tab3=None):
    """执行Cox比例风险回归分析"""
    # 如果没有传入标签页，则使用当前上下文中的标签页
    if result_tab1 is None or result_tab2 is None or result_tab3 is None:
        # 保存分析参数到session_state
        st.session_state.survival_result = {
            'analysis_type': 'cox',
            'df': df,
            'time_var': time_var,
            'event_var': event_var,
            'covariates': covariates,
            'penalizer': penalizer
        }
        # 刷新页面以使用已创建的标签页
        st.experimental_rerun()
        return
    
    # 准备数据
    cox_data = df[[time_var, event_var] + covariates].dropna()
    
    # 检查数据有效性
    if len(cox_data) == 0:
        with result_tab1:
            st.error("没有有效的回归数据")
        return
    
    # 拟合Cox模型
    cph = CoxPHFitter(penalizer=penalizer)
    cph.fit(cox_data, duration_col=time_var, event_col=event_var)
    
    # 结果标签页
    with result_tab1:
        st.subheader("Cox比例风险回归结果")
        
        # 模型摘要
        st.write("**模型摘要**:")
        
        # 转换摘要为DataFrame以便显示
        summary_df = cph.summary.copy()
        summary_df.columns = ["协变量系数", "风险比", "标准误", "z值", "p值", "下限(95%CI)", "上限(95%CI)"]
        
        # 添加显著性标记
        summary_df["显著性"] = summary_df["p值"].apply(
            lambda p: "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else "ns"
        )
        
        st.dataframe(summary_df)
        
        # 模型整体评估
        st.subheader("模型整体评估")
        
        st.write(f"**样本量**: {cph._n_unique}")
        st.write(f"**事件数**: {cph.event_observed.sum()}")
        st.write(f"**对数似然比**: {cph.log_likelihood_ratio_:.4f}")
        st.write(f"**AIC**: {cph.AIC_:.4f}")
        st.write(f"**p值**: {cph._log_likelihood_test_p_value:.4e}")
        
        if cph._log_likelihood_test_p_value < 0.05:
            st.success("模型整体显著 (p < 0.05)")
        else:
            st.info("模型整体不显著 (p >= 0.05)")
        
        # 风险比解释
        st.subheader("风险比解释")
        
        for covariate in covariates:
            hr = np.exp(cph.params_[covariate])
            p = cph.summary.loc[covariate, 'p']
            
            if p < 0.05:
                if hr > 1:
                    st.write(f"**{covariate}**: 风险比 = {hr:.4f}, p = {p:.4f}。**{covariate}每增加一个单位，风险增加{(hr-1)*100:.1f}%**")
                else:
                    st.write(f"**{covariate}**: 风险比 = {hr:.4f}, p = {p:.4f}。**{covariate}每增加一个单位，风险降低{(1-hr)*100:.1f}%**")
            else:
                st.write(f"**{covariate}**: 风险比 = {hr:.4f}, p = {p:.4f}。影响不显著")
    
    # 图表标签页
    with result_tab2:
        st.subheader("Cox回归结果图表")
        
        # 森林图
        st.write("**风险比森林图**:")
        fig = plt.figure(figsize=(10, max(6, len(covariates) * 0.8)))
        cph.plot(figsize=(10, max(6, len(covariates) * 0.8)))
        plt.title("风险比森林图 (95% CI)")
        plt.grid(alpha=0.3)
        st.pyplot(fig)
        
        # 基线生存函数
        st.write("**基线生存函数**:")
        fig = plt.figure(figsize=(10, 6))
        cph.plot_baseline_survival(figsize=(10, 6))
        plt.title("基线生存函数")
        plt.grid(alpha=0.3)
        st.pyplot(fig)
        
        # 部分风险图
        if len(covariates) > 0:
            st.write("**部分风险图**:")
            fig = plt.figure(figsize=(10, 6))
            sample_covariates = cox_data[covariates].iloc[:5].copy()  # 使用前5个样本
            cph.plot_partial_effects_on_outcome(covariates[0], values=sample_covariates, figsize=(10, 6))
            plt.title(f"{covariates[0]}的部分风险图")
            plt.grid(alpha=0.3)
            st.pyplot(fig)
    
    # 报告标签页
    with result_tab3:
        st.subheader("Cox回归分析报告")
        
        st.markdown("""
        ## Cox比例风险回归分析报告
        
        ### 分析概述
        Cox比例风险回归模型是一种半参数模型，用于评估多个协变量对生存时间的影响，同时不需要指定基线风险函数的具体形式。
        
        ### 模型假设
        1. **比例风险假设**: 不同组别的风险函数之比在任何时间点都是恒定的
        2. **线性假设**: 协变量与对数风险函数呈线性关系
        3. **独立观测**: 样本之间相互独立
        
        ### 参数解释
        - **风险比(Hazard Ratio)**: 表示协变量每增加一个单位，风险增加的倍数
            - 风险比 > 1: 风险增加，生存时间减少
            - 风险比 < 1: 风险降低，生存时间增加
            - 风险比 = 1: 无影响
        
        ### 分析结果
        """)
        
        st.write(f"**分析变量**:")
        st.write(f"- 时间变量: {time_var}")
        st.write(f"- 事件变量: {event_var}")
        st.write(f"- 协变量: {', '.join(covariates)}")
        
        st.write(f"**样本信息**:")
        st.write(f"- 总样本量: {cph._n_unique}")
        st.write(f"- 事件发生数: {cph.event_observed.sum()}")
        st.write(f"- 截尾数: {cph._n_unique - cph.event_observed.sum()}")
        
        st.write(f"**模型拟合度**:")
        st.write(f"- 对数似然: {cph._log_likelihood:.4f}")
        st.write(f"- 对数似然比: {cph.log_likelihood_ratio_:.4f}")
        st.write(f"- AIC: {cph.AIC_:.4f}")
        st.write(f"- 一致性指数(C-index): {cph.concordance_index_:.4f}")
        
        st.write(f"**模型系数和风险比**:")
        display_df = summary_df[["协变量系数", "风险比", "p值", "下限(95%CI)", "上限(95%CI)", "显著性"]]
        st.dataframe(display_df)
        
        # 显著性变量
        sig_vars = summary_df[summary_df["p值"] < 0.05]
        if not sig_vars.empty:
            st.success(f"**显著影响因素** (p < 0.05):")
            for idx, row in sig_vars.iterrows():
                hr = row["风险比"]
                if hr > 1:
                    st.write(f"- **{idx}**: 风险比 = {hr:.4f} (95% CI: {row['下限(95%CI)']:.4f}-{row['上限(95%CI)']:.4f}), p = {row['p值']:.4f}")
                    st.write(f"  解释: {idx}每增加一个单位，事件发生风险增加{(hr-1)*100:.1f}%")
                else:
                    st.write(f"- **{idx}**: 风险比 = {hr:.4f} (95% CI: {row['下限(95%CI)']:.4f}-{row['上限(95%CI)']:.4f}), p = {row['p值']:.4f}")
                    st.write(f"  解释: {idx}每增加一个单位，事件发生风险降低{(1-hr)*100:.1f}%")
        else:
            st.info("没有协变量显示出统计学显著性 (p < 0.05)")
        
        # 比例风险假设检验
        st.write("**比例风险假设检验**:")
        try:
            proportional_test = cph.check_assumptions()
            st.info("请注意：比例风险假设是Cox回归的重要前提。如果p值<0.05，表示相应变量可能违反比例风险假设。")
        except:
            st.warning("无法进行比例风险假设检验，可能是由于数据量不足或其他原因。")
        
        # 模型总结
        st.subheader("总结")
        if cph._log_likelihood_test_p_value < 0.05:
            st.write("该Cox回归模型整体上是统计显著的，表明所选协变量能够有效预测生存结果。")
        else:
            st.write("该Cox回归模型整体上不显著，可能需要考虑其他协变量或建模方法。") 