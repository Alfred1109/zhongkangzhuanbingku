#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
时间序列分析模块
"""

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.express as px
import statsmodels.api as sm
from scipy import stats

def run_app():
    """运行时间序列分析应用"""
    st.header("时间序列分析")
    
    # 确保已经连接到数据库并选择了表
    if not st.session_state.db_connected or not st.session_state.current_table:
        st.warning("请先连接数据库并选择数据表")
        return
    
    # 获取当前选择的表数据
    table_name = st.session_state.current_table
    from analysispy.utils import db
    df = db.get_table_data(table_name)
    
    if df is None or df.empty:
        st.error(f"无法获取表 {table_name} 的数据")
        return
    
    # 创建左右布局
    left_col, right_col = st.columns([1, 2])
    
    # 左侧参数配置区域
    with left_col:
        st.subheader("参数设置")
        
        # 选择时间列和值列
        date_columns = [col for col in df.columns if df[col].dtype in ['datetime64[ns]', 'object']]
        if not date_columns:
            st.error("未找到可用作时间列的字段，请确保数据中包含日期时间类型列")
            return
        
        time_column = st.selectbox("选择时间列", date_columns)
        
        # 如果时间列是字符串类型，尝试转换为日期时间类型
        if df[time_column].dtype == 'object':
            try:
                df[time_column] = pd.to_datetime(df[time_column])
            except Exception as e:
                st.error(f"无法将列 '{time_column}' 转换为日期时间格式: {str(e)}")
                return
        
        # 选择值列（数值型）
        numeric_columns = df.select_dtypes(include=['float', 'int']).columns.tolist()
        if not numeric_columns:
            st.error("未找到数值型列，无法进行时间序列分析")
            return
        
        value_column = st.selectbox("选择要分析的值列", numeric_columns)
        
        # 选择模型类型
        model_type = st.selectbox(
            "选择时间序列模型",
            ["ARIMA", "SARIMA", "Prophet", "指数平滑"]
        )
        
        # 季节性参数
        seasonal = st.checkbox("包含季节性", value=True)
        
        # 根据模型类型显示不同的参数设置
        if seasonal:
            periods = st.selectbox(
                "季节性周期",
                [7, 12, 24, 30, 52, 365],
                index=1,
                help="7=周, 12=月, 24=日内小时, 30=月, 52=周/年, 365=日/年"
            )
        else:
            periods = 1
        
        # 预测周期数
        forecast_periods = st.slider("预测周期数", min_value=1, max_value=50, value=10)
        
        # 执行分析按钮
        if st.button("执行时间序列分析"):
            # 这里我们假设有一个时间序列分析函数
            # 实际应用中需要实现这个函数
            from utils.time_series_analysis import time_series_analysis
            
            # 运行时间序列分析
            with st.spinner("时间序列分析中..."):
                result = time_series_analysis(
                    df, 
                    time_column, 
                    value_column, 
                    model_type, 
                    seasonal=seasonal,
                    periods=periods,
                    forecast_periods=forecast_periods
                )
                
                # 将结果保存到session_state
                st.session_state.time_series_result = result
                st.session_state.time_series_params = {
                    'time_column': time_column,
                    'value_column': value_column,
                    'model_type': model_type,
                    'periods': periods
                }
    
    # 右侧结果区域
    with right_col:
        # 数据预览
        st.subheader("数据预览")
        if table_name:
            preview_data = df.head(10)
            st.dataframe(preview_data, use_container_width=True)
        
        # 创建结果标签页
        result_tab1, result_tab2, result_tab3 = st.tabs(["结果", "图表", "报告"])
        
        # 检查是否有分析结果
        if 'time_series_result' in st.session_state:
            result = st.session_state.time_series_result
            params = st.session_state.time_series_params
            time_column = params['time_column']
            value_column = params['value_column']
            model_type = params['model_type']
            periods = params['periods']
            
            # 分析结果标签页
            with result_tab1:
                # 显示模型评估指标
                st.subheader("模型评估指标")
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("RMSE", f"{result['rmse']:.4f}")
                with col2:
                    st.metric("MAE", f"{result['mae']:.4f}")
                with col3:
                    st.metric("MAPE", f"{result['mape']:.4f}%")
                with col4:
                    st.metric("R²", f"{result['r2']:.4f}")
                
                # 显示预测数据表格
                st.subheader("预测结果")
                forecast_df = result['forecast']
                # 将时间列格式化为字符串，便于显示
                if pd.api.types.is_datetime64_any_dtype(forecast_df[time_column]):
                    forecast_df[time_column] = forecast_df[time_column].dt.strftime('%Y-%m-%d %H:%M:%S')
                else:
                    # 如果不是日期时间类型，尝试转换
                    try:
                        forecast_df[time_column] = pd.to_datetime(forecast_df[time_column]).dt.strftime('%Y-%m-%d %H:%M:%S')
                    except:
                        # 如果转换失败，保持原样
                        pass
                # 在预测部分添加标记
                forecast_df['类型'] = ['历史数据'] * len(result['train_data']) + ['预测'] * len(result['forecast_index'])
                st.dataframe(forecast_df)
                
                # 提供下载预测数据的功能
                st.download_button(
                    label="下载预测数据",
                    data=forecast_df.to_csv(index=False).encode('utf-8'),
                    file_name='forecast_results.csv',
                    mime='text/csv',
                )
            
            # 分析图表标签页
            with result_tab2:
                # 显示时间序列图表
                st.subheader("时间序列与预测")
                
                # 使用plotly绘制时间序列图
                fig = px.line(
                    forecast_df, 
                    x=time_column, 
                    y=value_column,
                    color='类型',
                    title=f"{value_column}随{time_column}的变化趋势与预测",
                    color_discrete_map={'历史数据': 'blue', '预测': 'red'}
                )
                fig.update_layout(
                    xaxis_title=time_column,
                    yaxis_title=value_column,
                    legend_title="数据类型",
                    hovermode="x unified"
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # 显示残差图
                if 'residuals' in result:
                    st.subheader("残差分析")
                    
                    residuals = result['residuals']
                    fig, axes = plt.subplots(2, 2, figsize=(15, 10))
                    
                    # 残差时间序列图
                    axes[0, 0].plot(residuals)
                    axes[0, 0].set_title('残差时间序列')
                    axes[0, 0].set_xlabel('观测点')
                    axes[0, 0].set_ylabel('残差')
                    axes[0, 0].axhline(y=0, color='r', linestyle='-')
                    
                    # 残差直方图
                    axes[0, 1].hist(residuals, bins=20, color='skyblue', edgecolor='black')
                    axes[0, 1].set_title('残差直方图')
                    axes[0, 1].set_xlabel('残差值')
                    axes[0, 1].set_ylabel('频率')
                    
                    # 残差QQ图
                    sm.qqplot(residuals, line='45', fit=True, ax=axes[1, 0])
                    axes[1, 0].set_title('残差QQ图')
                    
                    # 残差自相关图
                    sm.graphics.tsa.plot_acf(residuals, lags=20, ax=axes[1, 1])
                    axes[1, 1].set_title('残差自相关图')
                    
                    plt.tight_layout()
                    st.pyplot(fig)
                
                # 如果模型是SARIMA或Prophet，显示分解图
                if model_type in ['SARIMA', 'Prophet'] and 'decomposition' in result:
                    st.subheader("时间序列分解")
                    st.pyplot(result['decomposition'])
            
            # 分析报告标签页
            with result_tab3:
                st.subheader("时间序列模型解释")
                
                # 提供更详细的模型解释
                st.write("### 模型概述")
                
                if model_type == "ARIMA":
                    st.write("""
                    **ARIMA** (自回归积分移动平均模型) 是一种常用的时间序列预测模型，由以下三部分组成：
                    - **AR**: 自回归部分，使用过去值的线性组合
                    - **I**: 积分部分，对非平稳时间序列进行差分使其平稳
                    - **MA**: 移动平均部分，使用过去预测误差的线性组合
                    
                    ARIMA适合捕捉时间序列中的线性模式，但不能直接建模季节性因素。
                    """)
                elif model_type == "SARIMA":
                    st.write(f"""
                    **SARIMA** (季节性ARIMA模型) 是ARIMA的扩展，可以处理时间序列中的季节性模式。
                    
                    该模型通过添加季节性参数来捕捉固定周期的模式，如每周、每月或每年的变化。
                    - 当前季节性周期: {periods}
                    
                    SARIMA特别适合于具有明显季节性特征的数据，如零售销售、旅游人数等。
                    """)
                elif model_type == "Prophet":
                    st.write(f"""
                    **Prophet** 是Facebook开发的时间序列预测模型，专为具有强季节性和多个季节性的业务时间序列设计。
                    
                    Prophet将时间序列分解为几个组成部分：
                    - 趋势: 非周期性的变化
                    - 季节性: 周期性的变化（周、月、年）
                    - 节假日效应: 特殊事件或节假日的影响
                    
                    Prophet模型强大且灵活，适合处理缺失值、异常值和趋势变化。
                    """)
                elif model_type == "指数平滑":
                    st.write("""
                    **指数平滑** 是一种时间序列预测方法，通过对过去观测值分配指数衰减的权重来预测未来值。
                    
                    该模型有三种主要变体：
                    - 单指数平滑: 适用于无趋势无季节性的数据
                    - 双指数平滑: 适用于有趋势无季节性的数据
                    - 三指数平滑(Holt-Winters): 适用于有趋势有季节性的数据
                    
                    指数平滑模型简单高效，适合短期预测，但可能无法捕捉复杂的时间序列模式。
                    """)
                
                # 结果解读
                st.write("### 结果解读")
                
                r2 = result['r2']
                if r2 > 0.9:
                    st.success(f"模型拟合优秀，R²值为{r2:.4f}，说明模型能解释约{r2*100:.1f}%的数据变异。")
                elif r2 > 0.7:
                    st.success(f"模型拟合良好，R²值为{r2:.4f}，说明模型能解释约{r2*100:.1f}%的数据变异。")
                elif r2 > 0.5:
                    st.info(f"模型拟合一般，R²值为{r2:.4f}，说明模型能解释约{r2*100:.1f}%的数据变异。")
                else:
                    st.warning(f"模型拟合不佳，R²值为{r2:.4f}，说明模型只能解释约{r2*100:.1f}%的数据变异。")
                
                # 添加模型诊断信息
                if 'residuals' in result:
                    residuals = result['residuals']
                    
                    # 残差正态性检验
                    from scipy import stats
                    _, p_value = stats.shapiro(residuals)
                    
                    st.write("### 模型诊断")
                    
                    if p_value > 0.05:
                        st.success(f"残差服从正态分布(Shapiro检验p值={p_value:.4f} > 0.05)，模型假设成立。")
                    else:
                        st.warning(f"残差可能不服从正态分布(Shapiro检验p值={p_value:.4f} < 0.05)，可能影响预测准确性。")
                    
                    # 残差自相关检验
                    from statsmodels.stats.diagnostic import acorr_ljungbox
                    try:
                        _, p_values = acorr_ljungbox(residuals, lags=[10])
                        if p_values[0] > 0.05:
                            st.success(f"残差无显著自相关性(Ljung-Box检验p值={p_values[0]:.4f} > 0.05)，模型捕捉了时间序列的依赖关系。")
                        else:
                            st.warning(f"残差可能存在自相关性(Ljung-Box检验p值={p_values[0]:.4f} < 0.05)，模型可能未捕捉全部时间依赖。")
                    except:
                        st.info("无法进行残差自相关检验，可能是数据量不足。")
                
                # 提供改进建议
                st.write("### 改进建议")
                
                st.write("""
                - 数据预处理: 检查并处理异常值、缺失值和季节性调整
                - 特征工程: 考虑添加外部变量（如天气、节假日等）以提高预测精度
                - 模型选择: 尝试不同的时间序列模型并比较性能
                - 超参数调优: 对模型参数进行网格搜索以找到最佳配置
                - 集成方法: 组合多个模型的预测结果可能获得更稳定的预测
                """)
        else:
            # 初始状态，显示提示信息
            with result_tab1:
                st.info("请在左侧配置参数并执行分析")
            with result_tab2:
                st.info("分析图表将显示在这里")
            with result_tab3:
                st.info("分析报告将显示在这里") 