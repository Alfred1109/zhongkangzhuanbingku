#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
时间序列分析工具模块
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import statsmodels.api as sm
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import warnings
warnings.filterwarnings('ignore')

def time_series_analysis(df, time_column, value_column, model_type, seasonal=True, periods=12, forecast_periods=10):
    """
    执行时间序列分析并返回结果
    
    参数:
    df (DataFrame): 包含时间序列数据的DataFrame
    time_column (str): 时间列名
    value_column (str): 值列名
    model_type (str): 模型类型，可选 'ARIMA', 'SARIMA', 'Prophet', '指数平滑'
    seasonal (bool): 是否考虑季节性
    periods (int): 季节性周期长度
    forecast_periods (int): 预测周期数
    
    返回:
    dict: 包含预测结果和评估指标的字典
    """
    # 确保时间列是datetime类型
    df = df.copy()
    if df[time_column].dtype != 'datetime64[ns]':
        df[time_column] = pd.to_datetime(df[time_column])
    
    # 按时间排序
    df = df.sort_values(by=time_column).reset_index(drop=True)
    
    # 提取时间序列数据
    ts_data = df[[time_column, value_column]].copy()
    
    # 处理缺失值
    ts_data = ts_data.dropna()
    
    if len(ts_data) == 0:
        raise ValueError(f"处理缺失值后没有可用数据，请检查 {value_column} 列")
    
    ts_data = ts_data.set_index(time_column)
    
    # 划分训练集和测试集（使用80%的数据作为训练集）
    train_size = int(len(ts_data) * 0.8)
    train_data = ts_data.iloc[:train_size]
    test_data = ts_data.iloc[train_size:]
    
    # 根据模型类型执行不同的预测
    if model_type == 'ARIMA':
        result = run_arima(train_data, test_data, value_column, forecast_periods)
    elif model_type == 'SARIMA':
        result = run_sarima(train_data, test_data, value_column, seasonal, periods, forecast_periods)
    elif model_type == 'Prophet':
        result = run_prophet(train_data, test_data, time_column, value_column, seasonal, periods, forecast_periods)
    elif model_type == '指数平滑':
        result = run_exponential_smoothing(train_data, test_data, value_column, seasonal, periods, forecast_periods)
    else:
        raise ValueError(f"不支持的模型类型: {model_type}")
    
    # 将训练数据和预测数据合并
    forecast_df = pd.concat([
        pd.DataFrame({time_column: train_data.index, value_column: train_data[value_column]}),
        pd.DataFrame({time_column: result['forecast_index'], value_column: result['forecast_values']})
    ]).reset_index(drop=True)
    
    # 添加到结果中
    result['forecast'] = forecast_df
    result['train_data'] = train_data
    result['test_data'] = test_data
    
    return result

def run_arima(train_data, test_data, value_column, forecast_periods):
    """运行ARIMA模型"""
    # 自动选择ARIMA参数
    try:
        auto_arima = sm.tsa.arima.auto_arima(
            train_data[value_column],
            seasonal=False,
            stepwise=True,
            suppress_warnings=True,
            error_action="ignore",
            max_p=5, max_q=5, max_d=2,
            trace=False
        )
        
        order = auto_arima.order
    except:
        # 如果自动选择失败，使用默认参数
        order = (1, 1, 1)
    
    # 拟合ARIMA模型
    model = ARIMA(train_data[value_column], order=order)
    model_fit = model.fit()
    
    # 预测测试集
    test_predictions = model_fit.forecast(steps=len(test_data))
    
    # 预测未来值
    future_predictions = model_fit.forecast(steps=forecast_periods)
    
    # 创建预测日期索引
    last_date = test_data.index[-1] if len(test_data) > 0 else train_data.index[-1]
    freq = pd.infer_freq(train_data.index)
    if freq is None:
        # 如果无法推断频率，尝试计算平均时间间隔
        if len(train_data.index) > 1:
            avg_delta = (train_data.index[-1] - train_data.index[0]) / (len(train_data.index) - 1)
            forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=avg_delta)[1:]
        else:
            # 如果只有一个数据点，假设为日频率
            forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq='D')[1:]
    else:
        forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=freq)[1:]
    
    # 计算评估指标
    if len(test_data) > 0:
        # 确保test_predictions有正确的索引
        test_pred_series = pd.Series(test_predictions, index=test_data.index)
        
        # 创建有效数据的掩码（不包含NaN值）
        valid_mask = ~(test_data[value_column].isna() | test_pred_series.isna())
        
        if valid_mask.sum() > 0:
            # 使用Series进行计算，避免索引不匹配问题，并过滤NaN值
            y_true = test_data[value_column][valid_mask]
            y_pred = test_pred_series[valid_mask]
            
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100
            r2 = r2_score(y_true, y_pred)
        else:
            # 如果没有有效数据，设置默认值
            rmse = mae = mape = np.nan
            r2 = -1  # 表示模型不适合数据
    else:
        # 如果没有测试数据，使用训练数据的最后几个点
        train_pred = model_fit.predict(start=len(train_data)-5, end=len(train_data)-1)
        train_actual = train_data[value_column].iloc[-5:]
        
        # 创建有效数据的掩码
        valid_mask = ~(train_actual.isna() | pd.Series(train_pred).isna())
        
        if valid_mask.sum() > 0:
            y_true = train_actual[valid_mask]
            y_pred = pd.Series(train_pred)[valid_mask]
            
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100
            r2 = r2_score(y_true, y_pred)
        else:
            rmse = mae = mape = np.nan
            r2 = -1
    
    # 计算残差
    residuals = model_fit.resid
    # 确保残差中不包含NaN
    residuals = residuals.dropna()
    
    return {
        'forecast_values': future_predictions,
        'forecast_index': forecast_index,
        'rmse': rmse,
        'mae': mae,
        'mape': mape,
        'r2': r2,
        'residuals': residuals,
        'model': model_fit
    }

def run_sarima(train_data, test_data, value_column, seasonal, periods, forecast_periods):
    """运行SARIMA模型"""
    if not seasonal:
        # 如果不需要季节性，退化为ARIMA
        return run_arima(train_data, test_data, value_column, forecast_periods)
    
    # 自动选择SARIMA参数
    try:
        auto_arima = sm.tsa.arima.auto_arima(
            train_data[value_column],
            seasonal=True,
            m=periods,
            stepwise=True,
            suppress_warnings=True,
            error_action="ignore",
            max_p=2, max_q=2, max_d=1,
            max_P=1, max_Q=1, max_D=1,
            trace=False
        )
        
        order = auto_arima.order
        seasonal_order = auto_arima.seasonal_order
    except:
        # 如果自动选择失败，使用默认参数
        order = (1, 1, 1)
        seasonal_order = (1, 0, 0, periods)
    
    # 拟合SARIMA模型
    model = SARIMAX(
        train_data[value_column],
        order=order,
        seasonal_order=seasonal_order
    )
    model_fit = model.fit(disp=False)
    
    # 预测测试集
    test_predictions = model_fit.forecast(steps=len(test_data))
    
    # 预测未来值
    future_predictions = model_fit.forecast(steps=forecast_periods)
    
    # 创建预测日期索引
    last_date = test_data.index[-1] if len(test_data) > 0 else train_data.index[-1]
    freq = pd.infer_freq(train_data.index)
    if freq is None:
        # 如果无法推断频率，尝试计算平均时间间隔
        if len(train_data.index) > 1:
            avg_delta = (train_data.index[-1] - train_data.index[0]) / (len(train_data.index) - 1)
            forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=avg_delta)[1:]
        else:
            # 如果只有一个数据点，假设为日频率
            forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq='D')[1:]
    else:
        forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=freq)[1:]
    
    # 计算评估指标
    if len(test_data) > 0:
        # 确保test_predictions有正确的索引
        test_pred_series = pd.Series(test_predictions, index=test_data.index)
        
        # 创建有效数据的掩码（不包含NaN值）
        valid_mask = ~(test_data[value_column].isna() | test_pred_series.isna())
        
        if valid_mask.sum() > 0:
            # 使用Series进行计算，避免索引不匹配问题，并过滤NaN值
            y_true = test_data[value_column][valid_mask]
            y_pred = test_pred_series[valid_mask]
            
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100
            r2 = r2_score(y_true, y_pred)
        else:
            # 如果没有有效数据，设置默认值
            rmse = mae = mape = np.nan
            r2 = -1  # 表示模型不适合数据
    else:
        # 如果没有测试数据，使用训练数据的最后几个点
        train_pred = model_fit.predict(start=len(train_data)-5, end=len(train_data)-1)
        train_actual = train_data[value_column].iloc[-5:]
        
        # 创建有效数据的掩码
        valid_mask = ~(train_actual.isna() | pd.Series(train_pred).isna())
        
        if valid_mask.sum() > 0:
            y_true = train_actual[valid_mask]
            y_pred = pd.Series(train_pred)[valid_mask]
            
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100
            r2 = r2_score(y_true, y_pred)
        else:
            rmse = mae = mape = np.nan
            r2 = -1
    
    # 计算残差
    residuals = model_fit.resid
    # 确保残差中不包含NaN
    residuals = residuals.dropna()
    
    # 时间序列分解
    try:
        decomposition = sm.tsa.seasonal_decompose(train_data[value_column].dropna(), model='additive', period=periods)
        fig = plt.figure(figsize=(12, 8))
        decomposition.plot()
        plt.tight_layout()
    except:
        decomposition = None
        fig = None
    
    return {
        'forecast_values': future_predictions,
        'forecast_index': forecast_index,
        'rmse': rmse,
        'mae': mae,
        'mape': mape,
        'r2': r2,
        'residuals': residuals,
        'model': model_fit,
        'decomposition': fig
    }

def run_prophet(train_data, test_data, time_column, value_column, seasonal, periods, forecast_periods):
    """运行Prophet模型"""
    try:
        from prophet import Prophet
    except ImportError:
        # 如果没有安装Prophet，退化为SARIMA
        return run_sarima(train_data, test_data, value_column, seasonal, periods, forecast_periods)
    
    # 准备Prophet数据格式
    prophet_data = train_data.reset_index()
    prophet_data = prophet_data.rename(columns={time_column: 'ds', value_column: 'y'})
    
    # 创建并拟合Prophet模型
    model = Prophet(
        yearly_seasonality=seasonal and periods >= 365,
        weekly_seasonality=seasonal and periods >= 7,
        daily_seasonality=seasonal and periods == 1,
        seasonality_mode='additive'
    )
    
    # 添加自定义季节性
    if seasonal and periods not in [1, 7, 365]:
        model.add_seasonality(name='custom', period=periods, fourier_order=5)
    
    model.fit(prophet_data)
    
    # 创建未来日期DataFrame
    last_date = test_data.index[-1] if len(test_data) > 0 else train_data.index[-1]
    future_dates = pd.date_range(start=last_date, periods=forecast_periods+1)[1:]
    future = pd.DataFrame({'ds': future_dates})
    
    # 预测
    forecast = model.predict(future)
    
    # 如果有测试数据，计算评估指标
    if len(test_data) > 0:
        test_dates = pd.DataFrame({'ds': test_data.index})
        test_forecast = model.predict(test_dates)
        
        # 确保索引匹配
        test_pred_series = pd.Series(test_forecast['yhat'].values, index=test_data.index)
        
        # 创建有效数据的掩码（不包含NaN值）
        valid_mask = ~(test_data[value_column].isna() | test_pred_series.isna())
        
        if valid_mask.sum() > 0:
            # 使用Series进行计算，避免索引不匹配问题，并过滤NaN值
            y_true = test_data[value_column][valid_mask]
            y_pred = test_pred_series[valid_mask]
            
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100
            r2 = r2_score(y_true, y_pred)
        else:
            # 如果没有有效数据，设置默认值
            rmse = mae = mape = np.nan
            r2 = -1  # 表示模型不适合数据
    else:
        # 使用训练数据的最后几个点
        train_dates = pd.DataFrame({'ds': train_data.index[-5:]})
        train_forecast = model.predict(train_dates)
        train_actual = train_data[value_column].iloc[-5:]
        
        # 确保索引匹配
        train_pred_series = pd.Series(train_forecast['yhat'].values, index=train_actual.index)
        
        # 创建有效数据的掩码
        valid_mask = ~(train_actual.isna() | train_pred_series.isna())
        
        if valid_mask.sum() > 0:
            y_true = train_actual[valid_mask]
            y_pred = train_pred_series[valid_mask]
            
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100
            r2 = r2_score(y_true, y_pred)
        else:
            rmse = mae = mape = np.nan
            r2 = -1
    
    # 计算残差（使用训练数据）
    train_dates = pd.DataFrame({'ds': train_data.index})
    train_forecast = model.predict(train_dates)
    
    # 确保索引匹配并处理NaN
    train_pred_series = pd.Series(train_forecast['yhat'].values, index=train_data.index)
    valid_mask = ~(train_data[value_column].isna() | train_pred_series.isna())
    
    if valid_mask.sum() > 0:
        residuals = train_data[value_column][valid_mask].values - train_pred_series[valid_mask].values
    else:
        residuals = np.array([])
    
    # 分解图
    try:
        fig = model.plot_components(forecast)
    except:
        fig = None
    
    return {
        'forecast_values': forecast['yhat'].values,
        'forecast_index': future_dates,
        'rmse': rmse,
        'mae': mae,
        'mape': mape,
        'r2': r2,
        'residuals': residuals,
        'model': model,
        'decomposition': fig
    }

def run_exponential_smoothing(train_data, test_data, value_column, seasonal, periods, forecast_periods):
    """运行指数平滑模型"""
    # 确定季节性类型
    if seasonal and periods > 1:
        seasonal_type = 'multiplicative'  # 可以根据数据特性选择'additive'或'multiplicative'
    else:
        seasonal_type = None
    
    # 拟合指数平滑模型
    if seasonal_type:
        model = ExponentialSmoothing(
            train_data[value_column],
            trend='add',
            seasonal=seasonal_type,
            seasonal_periods=periods
        )
    else:
        model = ExponentialSmoothing(
            train_data[value_column],
            trend='add',
            seasonal=None
        )
    
    try:
        model_fit = model.fit()
    except:
        # 如果拟合失败，尝试使用更简单的模型
        model = ExponentialSmoothing(
            train_data[value_column],
            trend=None,
            seasonal=None
        )
        model_fit = model.fit()
    
    # 预测测试集
    if len(test_data) > 0:
        test_predictions = model_fit.forecast(len(test_data))
    else:
        test_predictions = []
    
    # 预测未来值
    future_predictions = model_fit.forecast(forecast_periods)
    
    # 创建预测日期索引
    last_date = test_data.index[-1] if len(test_data) > 0 else train_data.index[-1]
    freq = pd.infer_freq(train_data.index)
    if freq is None:
        # 如果无法推断频率，尝试计算平均时间间隔
        if len(train_data.index) > 1:
            avg_delta = (train_data.index[-1] - train_data.index[0]) / (len(train_data.index) - 1)
            forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=avg_delta)[1:]
        else:
            # 如果只有一个数据点，假设为日频率
            forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq='D')[1:]
    else:
        forecast_index = pd.date_range(start=last_date, periods=forecast_periods+1, freq=freq)[1:]
    
    # 计算评估指标
    if len(test_data) > 0:
        # 确保test_predictions有正确的索引
        test_pred_series = pd.Series(test_predictions, index=test_data.index)
        
        # 创建有效数据的掩码（不包含NaN值）
        valid_mask = ~(test_data[value_column].isna() | test_pred_series.isna())
        
        if valid_mask.sum() > 0:
            # 使用Series进行计算，避免索引不匹配问题，并过滤NaN值
            y_true = test_data[value_column][valid_mask]
            y_pred = test_pred_series[valid_mask]
            
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100
            r2 = r2_score(y_true, y_pred)
        else:
            # 如果没有有效数据，设置默认值
            rmse = mae = mape = np.nan
            r2 = -1  # 表示模型不适合数据
    else:
        # 如果没有测试数据，使用训练数据的最后几个点
        train_pred = model_fit.fittedvalues[-5:]
        train_actual = train_data[value_column].iloc[-5:]
        
        # 创建有效数据的掩码
        valid_mask = ~(train_actual.isna() | pd.Series(train_pred).isna())
        
        if valid_mask.sum() > 0:
            y_true = train_actual[valid_mask]
            y_pred = pd.Series(train_pred)[valid_mask]
            
            rmse = np.sqrt(mean_squared_error(y_true, y_pred))
            mae = mean_absolute_error(y_true, y_pred)
            mape = np.mean(np.abs((y_true - y_pred) / y_true)) * 100
            r2 = r2_score(y_true, y_pred)
        else:
            rmse = mae = mape = np.nan
            r2 = -1
    
    # 计算残差
    # 确保fittedvalues和实际值有相同的索引
    fitted_values = pd.Series(model_fit.fittedvalues, index=train_data.index[:len(model_fit.fittedvalues)])
    
    # 过滤NaN值
    valid_mask = ~(train_data[value_column].isna() | fitted_values.isna())
    
    if valid_mask.sum() > 0:
        residuals = train_data[value_column][valid_mask].values - fitted_values[valid_mask].values
    else:
        residuals = np.array([])
    
    return {
        'forecast_values': future_predictions,
        'forecast_index': forecast_index,
        'rmse': rmse,
        'mae': mae,
        'mape': mape,
        'r2': r2,
        'residuals': residuals,
        'model': model_fit
    } 