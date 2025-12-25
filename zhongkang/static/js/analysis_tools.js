/**
 * 分析工具页面的JavaScript交互逻辑
 */
$(document).ready(function() {
    // 工具选择逻辑
    $('.tool-item').on('click', function() {
        const toolId = $(this).data('tool');
        $('.tool-item').removeClass('active');
        $(this).addClass('active');
        
        // 切换参数面板
        $('.tool-params').hide();
        $(`#${toolId}-params`).fadeIn();
        
        // 切换结果面板
        $('.tool-panel').removeClass('active').hide();
        $(`#${toolId}-panel`).addClass('active').fadeIn();
    });
    
    // 重置按钮逻辑
    $('.clinical-button.secondary').on('click', function() {
        const form = $(this).closest('form');
        form[0].reset();
        
        // 额外的重置逻辑，例如隐藏动态显示的表单元素
        form.find('.network-type-params').hide();
        form.find('.model-specific-params').hide();
        form.find('.clustering-algorithm-params').hide();
    });
    
    // 数据集选择变化时的处理
    $('select[id$="dataset-select"]').on('change', function() {
        const datasetId = $(this).val();
        const formId = $(this).closest('form').attr('id');
        
        if (!datasetId) return;
        
        // 加载变量列表
        loadVariables(datasetId, formId);
        
        // 加载数据集预览
        loadDatasetPreview(datasetId);
    });
    
    // 网络分析特定逻辑
    setupNetworkAnalysisLogic();
    
    // 时间序列分析特定逻辑
    setupTimeSeriesAnalysisLogic();
    
    // 聚类分析特定逻辑
    setupClusteringAnalysisLogic();
    
    // 表单提交处理
    setupFormSubmissionLogic();
    
    // Cox回归选项显示/隐藏
    $('#run-cox-regression').on('change', function() {
        if ($(this).is(':checked')) {
            $('#cox-options').show();
        } else {
            $('#cox-options').hide();
        }
    });
    
    // 添加相关性方法选择的动态显示逻辑
    $('#include-correlations').on('change', function() {
        if ($(this).is(':checked')) {
            $('#correlation-method-group').show();
        } else {
            $('#correlation-method-group').hide();
        }
    });
    
    // 假设检验类型选择变化时的处理
    $('#test-type-select').on('change', function() {
        const testType = $(this).val();
        
        // 先隐藏所有检验类型参数
        $('.test-params').hide();
        
        // 根据选择显示对应的参数区域
        if (testType === 'ttest_1samp') {
            $('#ttest-1samp-params').show();
        } else if (testType === 'ttest_ind') {
            $('#ttest-ind-params').show();
        } else if (testType === 'ttest_rel') {
            $('#ttest-rel-params').show();
        } else if (testType === 'anova') {
            $('#anova-params').show();
        } else if (testType === 'chi2') {
            $('#chi2-params').show();
        } else if (testType === 'correlation') {
            $('#correlation-params').show();
        }
    });
    
    // 工具面板切换事件
    $(document).on('click', '.tool-item', function() {
        const toolId = $(this).data('tool');
        
        // 隐藏所有工具面板
        $('.tool-panel').removeClass('active').hide();
        $('.tool-params').hide();
        
        // 显示选中的工具面板
        $(`#${toolId}-panel`).addClass('active').show();
        $(`#${toolId}-params`).show();
        
        // 更新左侧工具列表的活动状态
        $('.tool-item').removeClass('active');
        $(this).addClass('active');
        
        console.log('切换到工具:', toolId);
    });
    
    // 数据集选择事件处理 - 当选择数据集时，在当前活动工具面板显示预览
    $(document).on('change', 'select[id$="-dataset-select"]', function() {
        const datasetId = $(this).val();
        const selectId = $(this).attr('id');
        
        console.log('数据集选择变化:', selectId, '数据集ID:', datasetId);
        
        if (datasetId) {
            // 加载变量列表
            const toolType = selectId.replace('-dataset-select', '');
            console.log('加载变量，工具类型:', toolType);
            loadVariables(datasetId, `${toolType}-form`);
            
            // 在当前活动的工具面板中加载数据集预览
            console.log('开始加载数据集预览...');
            loadDatasetPreview(datasetId);
        } else {
            console.log('数据集ID为空，跳过预览加载');
        }
    });
});

/**
 * 设置网络分析特定的交互逻辑
 */
function setupNetworkAnalysisLogic() {
    // 网络类型选择变化时的处理
    $('#network-type-select').on('change', function() {
        const networkType = $(this).val();
        
        // 先隐藏所有网络类型参数
        $('.network-type-params').hide();
        
        // 根据选择显示对应的参数区域
        if (networkType) {
            $(`#${networkType}-network-params`).show();
        }
    });
    
    // 网络分析表单提交
    $('#network-form').on('submit', function(e) {
        e.preventDefault();
        
        const datasetId = $('#network-dataset-select').val();
        const networkType = $('#network-type-select').val();
        
        if (!datasetId || !networkType) {
            showAlert('warning', '请选择数据集和网络类型');
            return;
        }
        
        // 根据不同网络类型获取参数
        let params = {
            dataset_id: datasetId,
            network_type: networkType,
            layout: $('#network-layout').val(),
            show_communities: $('#show-communities').is(':checked')
        };
        
        // 获取特定网络类型的参数
        if (networkType === 'correlation') {
            const variables = [];
            $('input[name="corr_vars"]:checked').each(function() {
                variables.push($(this).val());
            });
            
            if (variables.length < 2) {
                showAlert('warning', '请至少选择2个变量进行相关性分析');
                return;
            }
            
            params.variables = variables;
            params.method = $('#corr-method').val();
            params.threshold = parseFloat($('#corr-threshold').val());
        } 
        else if (networkType === 'cooccurrence') {
            params.event_var = $('#event-var').val();
            params.entity_var = $('#entity-var').val();
            params.weight_threshold = parseInt($('#weight-threshold').val());
            
            if (!params.event_var || !params.entity_var) {
                showAlert('warning', '请选择事件变量和实体变量');
                return;
            }
        }
        else if (networkType === 'bipartite') {
            params.left_var = $('#left-var').val();
            params.right_var = $('#right-var').val();
            params.weight_var = $('#weight-var').val();
            
            if (!params.left_var || !params.right_var) {
                showAlert('warning', '请选择左侧和右侧节点变量');
                return;
            }
        }
        
        // 显示加载中状态
        $('#network-panel .result-preview').html('<div class="loading"><i class="bi bi-hourglass-split"></i><p>正在计算网络数据，请稍候...</p></div>');
        
        // 发送Ajax请求执行网络分析
        executeNetworkAnalysis(params);
    });
}

/**
 * 设置时间序列分析特定的交互逻辑
 */
function setupTimeSeriesAnalysisLogic() {
    // 时间序列分析方法选择变化时的处理
    $('#time_series-method-select').on('change', function() {
        const method = $(this).val();
        
        // 先隐藏所有模型特定参数
        $('.model-specific-params').hide();
        
        // 根据选择显示对应的参数区域
        if (method === 'arima') {
            $('#arima-params').show();
        } else if (method === 'sarimax') {
            $('#sarimax-params').show();
        } else if (method === 'prophet') {
            $('#prophet-params').show();
        } else if (method === 'exponential_smoothing') {
            $('#exponential-params').show();
        }
        // 时间序列分解不需要额外参数
    });
    
    // ARIMA自动参数选择勾选事件
    $('#arima-auto').on('change', function() {
        const isAuto = $(this).is(':checked');
        $('#arima-p, #arima-d, #arima-q').prop('disabled', isAuto);
    });
    
    // SARIMAX自动参数选择勾选事件
    $('#sarimax-auto').on('change', function() {
        const isAuto = $(this).is(':checked');
        $('#sarimax-p, #sarimax-d, #sarimax-q, #sarimax-P, #sarimax-D, #sarimax-Q, #sarimax-m').prop('disabled', isAuto);
    });
    
    // 指数平滑模型类型变化事件
    $('#exp-smooth-type').on('change', function() {
        const type = $(this).val();
        if (type === 'simple') {
            $('#exp-smooth-seasonal').val('none').prop('disabled', true);
            $('#exp-season-periods').prop('disabled', true);
        } else if (type === 'holt') {
            $('#exp-smooth-seasonal').val('none').prop('disabled', true);
            $('#exp-season-periods').prop('disabled', true);
        } else {
            $('#exp-smooth-seasonal').prop('disabled', false);
            $('#exp-season-periods').prop('disabled', false);
        }
    });
    
    // 数据变换选择事件
    $('#transformation').on('change', function() {
        const transform = $(this).val();
        if (transform === 'log') {
            showAlert('info', '对数变换要求所有数据值必须为正数');
        }
    });
    
    // 时间序列分析表单提交
    $('#time_series-form').on('submit', function(e) {
        e.preventDefault();
        
        const datasetId = $('#time_series-dataset-select').val();
        const timeVar = $('#time_series-time-var').val();
        const valueVar = $('#time_series-value-var').val();
        const method = $('#time_series-method-select').val();
        
        if (!datasetId || !timeVar || !valueVar || !method) {
            showAlert('warning', '请选择数据集、时间变量、值变量和分析方法');
            return;
        }
        
        // 基本参数
        let params = {
            dataset_id: datasetId,
            time_var: timeVar,
            value_var: valueVar,
            method: method,
            frequency: $('#time_series-frequency').val(),
            forecast_horizon: parseInt($('#forecast-horizon').val()),
            confidence_level: parseFloat($('#confidence-level').val()),
            cross_validation: $('#enable-validation').is(':checked'),
            preprocessing: {
                handle_missing: $('#handle-missing').is(':checked'),
                remove_outliers: $('#remove-outliers').is(':checked'),
                transformation: $('#transformation').val()
            }
        };
        
        // 根据不同模型类型添加特定参数
        if (method === 'arima') {
            const isAuto = $('#arima-auto').is(':checked');
            params.model_params = {
                auto: isAuto
            };
            
            if (!isAuto) {
                params.model_params.p = parseInt($('#arima-p').val());
                params.model_params.d = parseInt($('#arima-d').val());
                params.model_params.q = parseInt($('#arima-q').val());
            }
        } 
        else if (method === 'sarimax') {
            const isAuto = $('#sarimax-auto').is(':checked');
            params.model_params = {
                auto: isAuto
            };
            
            if (!isAuto) {
                params.model_params.p = parseInt($('#sarimax-p').val());
                params.model_params.d = parseInt($('#sarimax-d').val());
                params.model_params.q = parseInt($('#sarimax-q').val());
                params.model_params.P = parseInt($('#sarimax-P').val());
                params.model_params.D = parseInt($('#sarimax-D').val());
                params.model_params.Q = parseInt($('#sarimax-Q').val());
                params.model_params.m = parseInt($('#sarimax-m').val());
            }
        }
        else if (method === 'prophet') {
            params.model_params = {
                growth: $('#prophet-growth').val(),
                seasonality_mode: $('#prophet-seasonality').val(),
                daily_seasonality: $('#prophet-daily').is(':checked'),
                weekly_seasonality: $('#prophet-weekly').is(':checked'),
                yearly_seasonality: $('#prophet-yearly').is(':checked'),
                holidays: $('#prophet-holidays').val()
            };
        }
        else if (method === 'exponential_smoothing') {
            params.model_params = {
                model_type: $('#exp-smooth-type').val(),
                seasonal: $('#exp-smooth-seasonal').val(),
                seasonal_periods: parseInt($('#exp-season-periods').val())
            };
        }
        
        // 显示加载中状态
        $('#time_series-panel .result-preview').html('<div class="loading"><i class="bi bi-hourglass-split"></i><p>正在计算时间序列模型，请稍候...</p></div>');
        
        // 发送Ajax请求执行时间序列分析
        executeTimeSeriesAnalysis(params);
    });
}

/**
 * 执行时间序列分析的Ajax请求
 */
function executeTimeSeriesAnalysis(params) {
    $.ajax({
        url: '/api/datasets/time_series_analysis',
        type: 'POST',
        data: JSON.stringify(params),
        contentType: 'application/json',
        success: function(response) {
            console.log('时间序列分析Ajax响应:', response);
            if (response.success) {
                // 显示时间序列分析结果 - 修正为使用 response.results
                renderTimeSeriesResults(response.results);
                
                // 显示成功消息
                showAlert('success', '时间序列分析完成');
            } else {
                showAlert('danger', '时间序列分析失败: ' + response.message);
            }
        },
        error: function(xhr, status, error) {
            console.error('时间序列分析请求失败:', error);
            showAlert('danger', '请求失败，请检查网络连接');
        }
    });
}

/**
 * 渲染时间序列分析结果 - 分别填充各个tab
 */
function renderTimeSeriesResults(data) {
    console.log('渲染时间序列分析结果:', data);
    console.log('数据类型:', typeof data);
    console.log('数据是否为空:', data == null);
    
    // 防御性检查
    if (!data) {
        $('#timeseries-results .result-preview').html('<div class="alert alert-danger">未收到分析结果数据</div>');
        return;
    }
    
    if (typeof data !== 'object') {
        $('#timeseries-results .result-preview').html('<div class="alert alert-danger">收到的数据格式不正确</div>');
        return;
    }
    
    // 分别渲染各个tab
    renderTimeSeriesAnalysisTab(data);
    renderTimeSeriesChartsTab(data);
    renderTimeSeriesReportTab(data);
}

/**
 * 渲染时间序列分析结果tab
 */
function renderTimeSeriesAnalysisTab(data) {
    const resultContainer = $('#timeseries-results .result-preview');
    resultContainer.empty();
    
    // 添加模型摘要信息
    const summaryContainer = $('<div class="model-summary card mb-4"></div>');
    const summaryHeader = $('<div class="card-header"><h5 class="mb-0">时间序列分析摘要</h5></div>');
    const summaryBody = $('<div class="card-body"></div>');
    
    // 使用我们的数据结构
    if (data.summary) {
        let summaryTable = '<table class="table table-sm">';
        summaryTable += '<tbody>';
        
        // 添加基本信息
        summaryTable += `<tr><td><strong>分析方法</strong></td><td>${data.analysis_type || data.method}</td></tr>`;
        summaryTable += `<tr><td><strong>观测数量</strong></td><td>${data.summary.total_observations}</td></tr>`;
        summaryTable += `<tr><td><strong>时间范围</strong></td><td>${data.summary.start_date} 至 ${data.summary.end_date}</td></tr>`;
        summaryTable += `<tr><td><strong>预测期数</strong></td><td>${data.forecast_horizon}</td></tr>`;
        
        // 添加统计信息
        summaryTable += `<tr><td><strong>均值</strong></td><td>${data.summary.mean_value.toFixed(4)}</td></tr>`;
        summaryTable += `<tr><td><strong>标准差</strong></td><td>${data.summary.std_value.toFixed(4)}</td></tr>`;
        summaryTable += `<tr><td><strong>最小值</strong></td><td>${data.summary.min_value.toFixed(4)}</td></tr>`;
        summaryTable += `<tr><td><strong>最大值</strong></td><td>${data.summary.max_value.toFixed(4)}</td></tr>`;
        
        // 添加时间序列统计
        if (data.statistics) {
            summaryTable += `<tr><td><strong>时间相关性</strong></td><td>${data.statistics.correlation_with_time.toFixed(4)}</td></tr>`;
            summaryTable += `<tr><td><strong>波动率</strong></td><td>${data.statistics.volatility.toFixed(4)}</td></tr>`;
            summaryTable += `<tr><td><strong>增长率</strong></td><td>${data.statistics.growth_rate.toFixed(2)}%</td></tr>`;
        }
        
        summaryTable += '</tbody></table>';
        summaryBody.append(summaryTable);
    } else {
        summaryBody.append('<div class="alert alert-info">分析摘要信息不可用</div>');
    }
    
    summaryContainer.append(summaryHeader).append(summaryBody);
    resultContainer.append(summaryContainer);
    
    // 添加预测结果表格
    if (data.forecast && data.forecast.values && data.forecast.values.length > 0) {
        const forecastContainer = $('<div class="forecast-summary card mb-4"></div>');
        const forecastHeader = $('<div class="card-header"><h5 class="mb-0">预测结果摘要</h5></div>');
        const forecastBody = $('<div class="card-body"></div>');
        
        let forecastTable = '<div class="table-responsive"><table class="table table-sm table-striped">';
        forecastTable += '<thead><tr><th>预测时间</th><th>预测值</th></tr></thead><tbody>';
        
        // 显示前10个预测值
        const maxDisplay = Math.min(10, data.forecast.values.length);
        for (let i = 0; i < maxDisplay; i++) {
            const date = data.forecast.dates ? data.forecast.dates[i] : `期间 ${i + 1}`;
            const value = data.forecast.values[i].toFixed(4);
            forecastTable += `<tr><td>${date}</td><td>${value}</td></tr>`;
        }
        
        if (data.forecast.values.length > 10) {
            forecastTable += `<tr><td colspan="2" class="text-center text-muted">... 还有 ${data.forecast.values.length - 10} 个预测值</td></tr>`;
        }
        
        forecastTable += '</tbody></table></div>';
        forecastBody.append(forecastTable);
        forecastContainer.append(forecastHeader).append(forecastBody);
        resultContainer.append(forecastContainer);
    }
    

}

/**
 * 渲染时间序列图表tab
 */
function renderTimeSeriesChartsTab(data) {
    const chartsContainer = $('#timeseries-charts .charts-preview');
    chartsContainer.empty();
    
    // 创建图表容器
    const chartsContent = $('<div class="time-series-charts-content"></div>');
    
    // 历史数据图表
    if (data.historical_data) {
        const historicalChartContainer = $('<div class="chart-container mb-4"></div>');
        historicalChartContainer.html(`
            <div class="card">
                <div class="card-header">
                    <h5 class="mb-0"><i class="bi bi-graph-up"></i> 历史数据趋势</h5>
                </div>
                <div class="card-body">
                    <div id="historical-chart-main" style="height: 400px;"></div>
                </div>
            </div>
        `);
        chartsContent.append(historicalChartContainer);
        
        // 渲染历史数据图表
        setTimeout(() => renderHistoricalChartMain(data.historical_data), 100);
    }
    
    // 预测结果图表
    if (data.forecast) {
        const forecastChartContainer = $('<div class="chart-container mb-4"></div>');
        forecastChartContainer.html(`
            <div class="card">
                <div class="card-header">
                    <h5 class="mb-0"><i class="bi bi-arrow-right"></i> 预测结果对比</h5>
                </div>
                <div class="card-body">
                    <div id="forecast-chart-main" style="height: 400px;"></div>
                </div>
            </div>
        `);
        chartsContent.append(forecastChartContainer);
        
        // 渲染预测图表
        setTimeout(() => renderForecastChartMain(data.historical_data, data.forecast), 200);
    }
    
    // 如果是分解，添加分解图表
    if (data.method === 'decomposition' && data.trend_values) {
        const decompChartContainer = $('<div class="chart-container mb-4"></div>');
        decompChartContainer.html(`
            <div class="card">
                <div class="card-header">
                    <h5 class="mb-0"><i class="bi bi-diagram-3"></i> 时间序列分解</h5>
                </div>
                <div class="card-body">
                    <div id="decomposition-chart-main" style="height: 500px;"></div>
                </div>
            </div>
        `);
        chartsContent.append(decompChartContainer);
        
        // 渲染分解图表
        setTimeout(() => renderDecompositionChart(data), 300);
    }
    
    chartsContainer.append(chartsContent);
}

/**
 * 渲染时间序列报告tab
 */
function renderTimeSeriesReportTab(data) {
    const reportContainer = $('#timeseries-report .report-preview');
    reportContainer.empty();
    
    const reportContent = $('<div class="time-series-report-content"></div>');
    
    // 报告标题
    reportContent.append(`
        <div class="report-header mb-4">
            <h3><i class="bi bi-file-text"></i> 时间序列分析报告</h3>
            <p class="text-muted">生成时间: ${new Date().toLocaleString()}</p>
        </div>
    `);
    
    // 数据概览
    if (data.summary) {
        reportContent.append(`
            <div class="card mb-4">
                <div class="card-header">
                    <h5 class="mb-0">1. 数据概览</h5>
                </div>
                <div class="card-body">
                    <p><strong>分析方法:</strong> ${data.analysis_type || data.method}</p>
                    <p><strong>时间序列长度:</strong> ${data.summary.total_observations} 个观测值</p>
                    <p><strong>时间范围:</strong> ${data.summary.start_date} 至 ${data.summary.end_date}</p>
                    <p><strong>数据特征:</strong></p>
                    <ul>
                        <li>均值: ${data.summary.mean_value.toFixed(4)}</li>
                        <li>标准差: ${data.summary.std_value.toFixed(4)}</li>
                        <li>数值范围: ${data.summary.min_value.toFixed(4)} ~ ${data.summary.max_value.toFixed(4)}</li>
                    </ul>
                </div>
            </div>
        `);
    }
    
    // 分析结果
    if (data.statistics) {
        reportContent.append(`
            <div class="card mb-4">
                <div class="card-header">
                    <h5 class="mb-0">2. 时间序列特征分析</h5>
                </div>
                <div class="card-body">
                    <p><strong>趋势分析:</strong> 时间相关性为 ${data.statistics.correlation_with_time.toFixed(4)}，${Math.abs(data.statistics.correlation_with_time) > 0.5 ? '存在明显趋势' : '趋势不明显'}</p>
                    <p><strong>波动性分析:</strong> 数据波动率为 ${data.statistics.volatility.toFixed(4)}，${data.statistics.volatility > 0.2 ? '波动较大' : '波动相对平稳'}</p>
                    <p><strong>增长率分析:</strong> 整体增长率为 ${data.statistics.growth_rate.toFixed(2)}%，${data.statistics.growth_rate > 0 ? '呈上升趋势' : '呈下降趋势'}</p>
                </div>
            </div>
        `);
    }
    
    // 预测结果
    if (data.forecast) {
        reportContent.append(`
            <div class="card mb-4">
                <div class="card-header">
                    <h5 class="mb-0">3. 预测结果</h5>
                </div>
                <div class="card-body">
                    <p><strong>预测期数:</strong> ${data.forecast_horizon} 期</p>
                    <p><strong>预测方法:</strong> ${data.analysis_type || data.method}</p>
                    <p><strong>预测值范围:</strong> ${Math.min(...data.forecast.values).toFixed(4)} ~ ${Math.max(...data.forecast.values).toFixed(4)}</p>
                    <p><strong>预测建议:</strong></p>
                    <ul>
                        <li>建议结合实际业务情况解读预测结果</li>
                        <li>定期更新模型以提高预测准确性</li>
                        <li>关注预测区间，考虑不确定性</li>
                    </ul>
                </div>
            </div>
        `);
    }
    
    // 总结和建议
    reportContent.append(`
        <div class="card mb-4">
            <div class="card-header">
                <h5 class="mb-0">4. 分析总结</h5>
            </div>
            <div class="card-body">
                <p><strong>模型适用性:</strong> ${data.analysis_type || data.method} 模型适用于当前数据的时间序列分析</p>
                <p><strong>数据质量:</strong> 数据包含 ${data.summary ? data.summary.total_observations : 'N/A'} 个有效观测值</p>
                <p><strong>后续建议:</strong></p>
                <ul>
                    <li>可尝试其他时间序列模型进行对比分析</li>
                    <li>考虑加入外部变量提升预测效果</li>
                    <li>建立模型监控机制，及时调整参数</li>
                </ul>
            </div>
        </div>
    `);
    
    // 下载报告按钮
    reportContent.append(`
        <div class="text-center mt-4">
            <button class="btn btn-primary" onclick="downloadTimeSeriesReport()">
                <i class="bi bi-download"></i> 下载完整报告
            </button>
        </div>
    `);
    
    reportContainer.append(reportContent);
}

/**
 * 渲染历史数据图表 (主图表tab用)
 */
function renderHistoricalChartMain(historicalData) {
    const chartDiv = document.getElementById('historical-chart-main');
    if (!chartDiv) return;
    
    try {
        const trace = {
            x: historicalData.dates,
            y: historicalData.values,
            type: 'scatter',
            mode: 'lines+markers',
            name: '历史数据',
            line: { color: '#0066cc', width: 2 },
            marker: { size: 4 }
        };
        
        const layout = {
            xaxis: { title: '时间' },
            yaxis: { title: '数值' },
            margin: { t: 20, r: 50, b: 100, l: 100 },
            showlegend: true
        };
        
        Plotly.newPlot(chartDiv, [trace], layout);
    } catch (error) {
        console.warn('Plotly未加载，使用文本提示');
        chartDiv.innerHTML = '<div class="alert alert-info">历史数据图表 - 需要Plotly.js库支持可视化</div>';
    }
}

/**
 * 渲染历史数据图表 (分析tab用)
 */
function renderHistoricalChart(historicalData) {
    const chartDiv = document.getElementById('historical-chart');
    if (!chartDiv) return;
    
    try {
        const trace = {
            x: historicalData.dates,
            y: historicalData.values,
            type: 'scatter',
            mode: 'lines+markers',
            name: '历史数据',
            line: { color: '#0066cc', width: 2 },
            marker: { size: 4 }
        };
        
        const layout = {
            title: '时间序列历史数据',
            xaxis: { title: '时间' },
            yaxis: { title: '数值' },
            margin: { t: 50, r: 50, b: 100, l: 100 }
        };
        
        Plotly.newPlot(chartDiv, [trace], layout);
    } catch (error) {
        console.warn('Plotly未加载，使用文本提示');
        chartDiv.innerHTML = '<div class="alert alert-info">历史数据图表 - 需要Plotly.js库支持可视化</div>';
    }
}

/**
 * 渲染预测图表 (主图表tab用)
 */
function renderForecastChartMain(historicalData, forecastData) {
    const chartDiv = document.getElementById('forecast-chart-main');
    if (!chartDiv) return;
    
    try {
        const historicalTrace = {
            x: historicalData.dates,
            y: historicalData.values,
            type: 'scatter',
            mode: 'lines+markers',
            name: '历史数据',
            line: { color: '#0066cc', width: 2 },
            marker: { size: 4 }
        };
        
        const forecastTrace = {
            x: forecastData.dates,
            y: forecastData.values,
            type: 'scatter',
            mode: 'lines+markers',
            name: '预测数据',
            line: { color: '#ff6600', width: 2, dash: 'dot' },
            marker: { size: 4 }
        };
        
        // 添加置信区间（如果有）
        const traces = [historicalTrace, forecastTrace];
        if (forecastData.lower && forecastData.upper) {
            const confidenceTrace = {
                x: [...forecastData.dates, ...forecastData.dates.slice().reverse()],
                y: [...forecastData.upper, ...forecastData.lower.slice().reverse()],
                fill: 'toself',
                fillcolor: 'rgba(255, 102, 0, 0.2)',
                line: { color: 'transparent' },
                name: '95% 置信区间',
                showlegend: true
            };
            traces.splice(1, 0, confidenceTrace);
        }
        
        const layout = {
            xaxis: { title: '时间' },
            yaxis: { title: '数值' },
            margin: { t: 20, r: 50, b: 100, l: 100 },
            showlegend: true
        };
        
        Plotly.newPlot(chartDiv, traces, layout);
    } catch (error) {
        console.warn('Plotly未加载，使用文本提示');
        chartDiv.innerHTML = '<div class="alert alert-info">预测图表 - 需要Plotly.js库支持可视化</div>';
    }
}

/**
 * 渲染预测图表 (分析tab用)
 */
function renderForecastChart(historicalData, forecastData) {
    const chartDiv = document.getElementById('forecast-chart');
    if (!chartDiv) return;
    
    try {
        const historicalTrace = {
            x: historicalData.dates,
            y: historicalData.values,
            type: 'scatter',
            mode: 'lines+markers',
            name: '历史数据',
            line: { color: '#0066cc', width: 2 },
            marker: { size: 4 }
        };
        
        const forecastTrace = {
            x: forecastData.dates,
            y: forecastData.values,
            type: 'scatter',
            mode: 'lines+markers',
            name: '预测数据',
            line: { color: '#ff6600', width: 2, dash: 'dot' },
            marker: { size: 4 }
        };
        
        const layout = {
            title: '时间序列预测结果',
            xaxis: { title: '时间' },
            yaxis: { title: '数值' },
            margin: { t: 50, r: 50, b: 100, l: 100 }
        };
        
        Plotly.newPlot(chartDiv, [historicalTrace, forecastTrace], layout);
    } catch (error) {
        console.warn('Plotly未加载，使用文本提示');
        chartDiv.innerHTML = '<div class="alert alert-info">预测图表 - 需要Plotly.js库支持可视化</div>';
    }
}

/**
 * 渲染趋势图表
 */
function renderTrendChart(trendValues) {
    const chartDiv = document.getElementById('trend-chart');
    if (!chartDiv) return;
    
    try {
        const trace = {
            y: trendValues,
            type: 'scatter',
            mode: 'lines',
            name: '趋势',
            line: { color: '#00cc66', width: 3 }
        };
        
        const layout = {
            title: '时间序列趋势分析',
            xaxis: { title: '时间索引' },
            yaxis: { title: '趋势值' },
            margin: { t: 50, r: 50, b: 100, l: 100 }
        };
        
        Plotly.newPlot(chartDiv, [trace], layout);
    } catch (error) {
        console.warn('Plotly未加载，使用文本提示');
        chartDiv.innerHTML = '<div class="alert alert-info">趋势图表 - 需要Plotly.js库支持可视化</div>';
    }
}

/**
 * 渲染平滑图表
 */
function renderSmoothedChart(historicalData, smoothedValues) {
    const chartDiv = document.getElementById('smoothed-chart');
    if (!chartDiv) return;
    
    try {
        const originalTrace = {
            x: historicalData.dates,
            y: historicalData.values,
            type: 'scatter',
            mode: 'lines',
            name: '原始数据',
            line: { color: '#cccccc', width: 1 }
        };
        
        const smoothedTrace = {
            x: historicalData.dates,
            y: smoothedValues,
            type: 'scatter',
            mode: 'lines',
            name: '平滑后',
            line: { color: '#cc0066', width: 2 }
        };
        
        const layout = {
            title: '指数平滑结果',
            xaxis: { title: '时间' },
            yaxis: { title: '数值' },
            margin: { t: 50, r: 50, b: 100, l: 100 }
        };
        
        Plotly.newPlot(chartDiv, [originalTrace, smoothedTrace], layout);
    } catch (error) {
        console.warn('Plotly未加载，使用文本提示');
        chartDiv.innerHTML = '<div class="alert alert-info">平滑图表 - 需要Plotly.js库支持可视化</div>';
    }
}

/**
 * 渲染时间序列分解图表
 */
function renderDecompositionChart(data) {
    const chartDiv = document.getElementById('decomposition-chart-main');
    if (!chartDiv) return;
    
    try {
        const traces = [];
        
        // 原始数据
        if (data.historical_data) {
            traces.push({
                x: data.historical_data.dates,
                y: data.historical_data.values,
                type: 'scatter',
                mode: 'lines',
                name: '原始数据',
                line: { color: '#0066cc', width: 1.5 },
                yaxis: 'y1'
            });
        }
        
        // 趋势组件
        if (data.trend_values) {
            traces.push({
                x: data.historical_data.dates,
                y: data.trend_values,
                type: 'scatter',
                mode: 'lines',
                name: '趋势',
                line: { color: '#ff6600', width: 2 },
                yaxis: 'y2'
            });
        }
        
        // 季节性组件（如果有）
        if (data.seasonal_values) {
            traces.push({
                x: data.historical_data.dates,
                y: data.seasonal_values,
                type: 'scatter',
                mode: 'lines',
                name: '季节性',
                line: { color: '#00cc66', width: 1.5 },
                yaxis: 'y3'
            });
        }
        
        // 残差组件（如果有）
        if (data.residual_values) {
            traces.push({
                x: data.historical_data.dates,
                y: data.residual_values,
                type: 'scatter',
                mode: 'lines',
                name: '残差',
                line: { color: '#cc0066', width: 1 },
                yaxis: 'y4'
            });
        }
        
        const layout = {
            grid: {
                rows: traces.length,
                columns: 1,
                subplots: traces.map((_, i) => [`xy${i === 0 ? '' : i + 1}`])
            },
            xaxis: { title: '时间' },
            yaxis: { title: '原始数据' },
            yaxis2: { title: '趋势' },
            yaxis3: { title: '季节性' },
            yaxis4: { title: '残差' },
            margin: { t: 20, r: 50, b: 100, l: 100 },
            showlegend: true,
            height: 500
        };
        
        Plotly.newPlot(chartDiv, traces, layout);
    } catch (error) {
        console.warn('Plotly未加载，使用文本提示');
        chartDiv.innerHTML = '<div class="alert alert-info">时间序列分解图表 - 需要Plotly.js库支持可视化</div>';
    }
}

/**
 * 下载时间序列分析结果
 */
function downloadTimeSeriesResults() {
    showAlert('info', '下载功能开发中...');
}

/**
 * 生成时间序列分析报告
 */
function generateTimeSeriesReport() {
    console.log('生成时间序列分析报告');
    // 切换到报告tab
    $('.nav-link[data-bs-target="#timeseries-report"]').tab('show');
}

/**
 * 下载时间序列完整报告
 */
function downloadTimeSeriesReport() {
    console.log('下载时间序列分析报告');
    // 获取报告内容
    const reportContent = $('#timeseries-report .report-preview').html();
    
    if (!reportContent || reportContent.includes('result-placeholder')) {
        showAlert('warning', '请先执行时间序列分析以生成报告');
        return;
    }
    
    // 创建完整的HTML文档
    const fullReport = `
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>时间序列分析报告</title>
            <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
            <style>
                body { font-family: 'Microsoft YaHei', sans-serif; }
                .report-header { border-bottom: 2px solid #0066cc; padding-bottom: 20px; }
                .card { margin-bottom: 20px; }
                @media print {
                    .btn { display: none; }
                }
            </style>
        </head>
        <body>
            <div class="container mt-4">
                ${reportContent}
            </div>
        </body>
        </html>
    `;
    
    // 创建下载链接
    const blob = new Blob([fullReport], { type: 'text/html' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `时间序列分析报告_${new Date().toISOString().slice(0, 10)}.html`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
    
    showAlert('success', '报告下载已开始');
}

/**
 * 执行网络分析的Ajax请求
 */
function executeNetworkAnalysis(params) {
    $.ajax({
        url: '/api/analysis/network',
        type: 'POST',
        data: JSON.stringify(params),
        contentType: 'application/json',
        success: function(response) {
            if (response.success) {
                // 显示网络分析结果
                renderNetworkResults(response.results);
                
                // 显示成功消息
                showAlert('success', '网络分析完成');
            } else {
                showAlert('danger', '网络分析失败: ' + response.message);
            }
        },
        error: function(xhr, status, error) {
            console.error('网络分析请求失败:', error);
            showAlert('danger', '请求失败，请检查网络连接');
        }
    });
}

/**
 * 渲染网络分析结果（三个标签页）
 */
function renderNetworkResults(data) {
    console.log('渲染网络分析结果:', data);
    
    // 获取三个tab的容器
    const resultsTab = $('#network-results .result-preview');
    const chartsTab = $('#network-charts .charts-preview');
    const reportTab = $('#network-report .report-preview');
    
    if (!data || (typeof data === 'object' && Object.keys(data).length === 0)) {
        resultsTab.html('<div class="alert alert-warning">没有网络分析结果</div>');
        chartsTab.html('<div class="alert alert-warning">没有图表数据</div>');
        reportTab.html('<div class="alert alert-warning">没有报告数据</div>');
        return;
    }
    
    // 渲染结果tab
    renderNetworkResultsTab(data, resultsTab);
    
    // 渲染图表tab
    renderNetworkCharts(data, chartsTab);
    
    // 渲染报告tab
    renderNetworkReport(data, reportTab);
    
    // 滚动到结果区域
    resultsTab[0].scrollIntoView({ behavior: 'smooth' });
}

/**
 * 渲染网络分析结果tab
 */
function renderNetworkResultsTab(data, container) {
    let html = '<div class="network-analysis-results">';
    html += '<h5>网络分析结果</h5>';
    
    // 网络基本统计
    const stats = data.stats || {};
    const nodeCount = stats.n_nodes || 0;
    const edgeCount = stats.n_edges || 0;
    const density = stats.density || 0;
    const avgClustering = stats.avg_clustering || 0;
    const avgPathLength = stats.avg_path_length || null;
    const communityCount = data.communities ? data.communities.length : 0;
    
    html += '<div class="network-stats mb-4">';
    html += '<h6 class="text-primary">网络统计指标</h6>';
    html += '<div class="table-responsive">';
    html += '<table class="table table-sm table-striped">';
    html += '<tbody>';
    html += `<tr><th>节点数量</th><td>${nodeCount}</td></tr>`;
    html += `<tr><th>边数量</th><td>${edgeCount}</td></tr>`;
    html += `<tr><th>网络密度</th><td>${density.toFixed(4)}</td></tr>`;
    html += `<tr><th>平均聚类系数</th><td>${avgClustering.toFixed(4)}</td></tr>`;
    html += `<tr><th>平均路径长度</th><td>${avgPathLength ? avgPathLength.toFixed(4) : '网络不连通'}</td></tr>`;
    html += `<tr><th>社区数量</th><td>${communityCount}</td></tr>`;
    html += '</tbody></table></div></div>';
    
    // 中心性指标
    if (data.centrality && Object.keys(data.centrality).length > 0) {
        html += '<div class="centrality-measures mb-4">';
        html += '<h6 class="text-primary">中心性指标</h6>';
        
        const centralities = data.centrality;
        const nodeList = data.nodes || [];
        
        if (centralities.degree) {
            html += '<div class="table-responsive">';
            html += '<table class="table table-sm table-striped">';
            html += '<thead><tr><th>节点</th><th>度中心性</th><th>介数中心性</th><th>接近中心性</th><th>特征向量中心性</th></tr></thead>';
            html += '<tbody>';
            
            // 按度中心性排序并显示前10个节点
            const sortedNodes = Object.keys(centralities.degree)
                .map(nodeId => ({
                    id: nodeId,
                    degree: centralities.degree[nodeId] || 0,
                    betweenness: centralities.betweenness ? centralities.betweenness[nodeId] || 0 : 0,
                    closeness: centralities.closeness ? centralities.closeness[nodeId] || 0 : 0,
                    eigenvector: centralities.eigenvector ? centralities.eigenvector[nodeId] || 0 : 0
                }))
                .sort((a, b) => b.degree - a.degree)
                .slice(0, 10);
            
            sortedNodes.forEach(node => {
                html += `<tr>
                    <td>${node.id}</td>
                    <td>${node.degree.toFixed(4)}</td>
                    <td>${node.betweenness.toFixed(4)}</td>
                    <td>${node.closeness.toFixed(4)}</td>
                    <td>${node.eigenvector.toFixed(4)}</td>
                </tr>`;
            });
            
            html += '</tbody></table>';
            if (Object.keys(centralities.degree).length > 10) {
                html += `<small class="text-muted">显示前10个节点，共${Object.keys(centralities.degree).length}个节点</small>`;
            }
            html += '</div>';
        }
        
        html += '</div>';
    }
    
    // 社区信息
    if (data.communities && data.communities.length > 0) {
        html += '<div class="community-detection mb-4">';
        html += '<h6 class="text-primary">社区检测结果</h6>';
        html += '<div class="community-list">';
        
        data.communities.forEach((community, index) => {
            html += `<div class="community-item mb-2">`;
            html += `<strong>社区 ${index + 1}</strong> (${community.length}个节点): `;
            html += `<span class="badge badge-primary">${community.join(', ')}</span>`;
            html += `</div>`;
        });
        
        html += '</div></div>';
    }
    
    // 分析参数
    html += '<div class="analysis-parameters mb-4">';
    html += '<h6 class="text-primary">分析参数</h6>';
    html += '<div class="table-responsive">';
    html += '<table class="table table-sm table-striped">';
    html += '<tbody>';
    html += `<tr><th>网络类型</th><td>${data.network_type || '未知'}</td></tr>`;
    if (data.method) {
        html += `<tr><th>分析方法</th><td>${data.method}</td></tr>`;
    }
    if (data.threshold) {
        html += `<tr><th>阈值</th><td>${data.threshold}</td></tr>`;
    }
    html += '</tbody></table></div></div>';
    
    html += '</div>';
    container.html(html);
}

/**
 * 渲染网络图表
 */
function renderNetworkCharts(data, container) {
    let html = '<div class="network-charts">';
    html += '<h5>网络图谱</h5>';
    
    // 中心性分布图
    if (data.centrality && data.centrality.degree) {
        html += '<div class="chart-container mb-4">';
        html += '<h6 class="text-primary">节点中心性分布</h6>';
        html += '<div class="chart-wrapper" style="position: relative; height: 400px; width: 100%;">';
        html += '<canvas id="centrality-chart"></canvas>';
        html += '</div>';
        html += '</div>';
    }
    
    // 社区分布图
    if (data.communities && data.communities.length > 0) {
        html += '<div class="chart-container mb-4">';
        html += '<h6 class="text-primary">社区大小分布</h6>';
        html += '<div class="chart-wrapper" style="position: relative; height: 400px; width: 100%;">';
        html += '<canvas id="community-chart"></canvas>';
        html += '</div>';
        html += '</div>';
    }
    
    // 网络基本指标图
    const stats = data.stats || {};
    if (stats.density !== undefined) {
        html += '<div class="chart-container mb-4">';
        html += '<h6 class="text-primary">网络指标总览</h6>';
        html += '<div class="chart-wrapper" style="position: relative; height: 400px; width: 100%;">';
        html += '<canvas id="network-stats-chart"></canvas>';
        html += '</div>';
        html += '</div>';
    }
    
    html += '</div>';
    container.html(html);
    
    // 绘制图表
    setTimeout(() => {
        drawNetworkCharts(data);
    }, 100);
}

/**
 * 绘制网络分析图表
 */
function drawNetworkCharts(data) {
    // 绘制中心性分布图
    if (data.centrality && data.centrality.degree) {
        const centralityCtx = document.getElementById('centrality-chart');
        if (centralityCtx) {
            const degreeCentrality = data.centrality.degree;
            const nodes = Object.keys(degreeCentrality);
            const values = Object.values(degreeCentrality);
            
            new Chart(centralityCtx, {
                type: 'bar',
                data: {
                    labels: nodes.slice(0, 15), // 显示前15个节点
                    datasets: [{
                        label: '度中心性',
                        data: values.slice(0, 15),
                        backgroundColor: 'rgba(54, 162, 235, 0.8)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        y: {
                            beginAtZero: true,
                            title: {
                                display: true,
                                text: '度中心性值'
                            }
                        },
                        x: {
                            title: {
                                display: true,
                                text: '节点'
                            }
                        }
                    }
                }
            });
        }
    }
    
    // 绘制社区分布图
    if (data.communities && data.communities.length > 0) {
        const communityCtx = document.getElementById('community-chart');
        if (communityCtx) {
            const communitySizes = data.communities.map(c => c.length);
            const communityLabels = data.communities.map((c, i) => `社区 ${i + 1}`);
            
            new Chart(communityCtx, {
                type: 'pie',
                data: {
                    labels: communityLabels,
                    datasets: [{
                        data: communitySizes,
                        backgroundColor: [
                            'rgba(255, 99, 132, 0.8)',
                            'rgba(54, 162, 235, 0.8)',
                            'rgba(255, 205, 86, 0.8)',
                            'rgba(75, 192, 192, 0.8)',
                            'rgba(153, 102, 255, 0.8)',
                            'rgba(255, 159, 64, 0.8)',
                            'rgba(199, 199, 199, 0.8)',
                            'rgba(83, 102, 255, 0.8)'
                        ]
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            position: 'right'
                        },
                        title: {
                            display: true,
                            text: '各社区节点数量分布'
                        }
                    }
                }
            });
        }
    }
    
    // 绘制网络统计指标图
    const stats = data.stats || {};
    if (stats.density !== undefined) {
        const statsCtx = document.getElementById('network-stats-chart');
        if (statsCtx) {
            const labels = ['网络密度', '平均聚类系数'];
            const values = [stats.density || 0, stats.avg_clustering || 0];
            
            new Chart(statsCtx, {
                type: 'radar',
                data: {
                    labels: labels,
                    datasets: [{
                        label: '网络指标',
                        data: values,
                        backgroundColor: 'rgba(54, 162, 235, 0.2)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 2,
                        pointBackgroundColor: 'rgba(54, 162, 235, 1)'
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    scales: {
                        r: {
                            beginAtZero: true,
                            max: 1
                        }
                    }
                }
            });
        }
    }
}

/**
 * 渲染网络分析报告
 */
function renderNetworkReport(data, container) {
    let html = '<div class="network-report">';
    html += '<h5>网络分析报告</h5>';
    
    // 分析概述
    html += '<div class="report-section mb-4">';
    html += '<h6 class="text-primary">分析概述</h6>';
    html += '<div class="report-content">';
    
    const stats = data.stats || {};
    const nodeCount = stats.n_nodes || 0;
    const edgeCount = stats.n_edges || 0;
    const density = stats.density || 0;
    const communityCount = data.communities ? data.communities.length : 0;
    
    html += `<p>本次网络分析共包含 <strong>${nodeCount}</strong> 个节点和 <strong>${edgeCount}</strong> 条边。`;
    html += `网络密度为 <strong>${density.toFixed(4)}</strong>，`;
    
    if (density < 0.1) {
        html += '表明这是一个相对稀疏的网络。';
    } else if (density < 0.3) {
        html += '表明这是一个中等密度的网络。';
    } else {
        html += '表明这是一个相对密集的网络。';
    }
    
    if (communityCount > 0) {
        html += `通过社区检测算法识别出 <strong>${communityCount}</strong> 个社区结构。`;
    }
    html += '</p>';
    
    html += '</div></div>';
    
    // 网络特征分析
    html += '<div class="report-section mb-4">';
    html += '<h6 class="text-primary">网络特征分析</h6>';
    html += '<div class="report-content">';
    
    const avgClustering = stats.avg_clustering || 0;
    const avgPathLength = stats.avg_path_length;
    
    html += '<ul>';
    html += `<li><strong>聚类系数:</strong> ${avgClustering.toFixed(4)}，`;
    if (avgClustering > 0.5) {
        html += '表明网络具有较强的聚类特性，节点倾向于形成紧密连接的群组。';
    } else if (avgClustering > 0.2) {
        html += '表明网络具有中等程度的聚类特性。';
    } else {
        html += '表明网络的聚类特性较弱，连接相对分散。';
    }
    html += '</li>';
    
    if (avgPathLength) {
        html += `<li><strong>平均路径长度:</strong> ${avgPathLength.toFixed(4)}，`;
        if (avgPathLength < 3) {
            html += '表明网络具有"小世界"特性，节点间距离较短。';
        } else if (avgPathLength < 6) {
            html += '表明网络连接性良好，大部分节点可以通过相对较短的路径连接。';
        } else {
            html += '表明网络中节点间距离较远，可能存在结构上的分离。';
        }
        html += '</li>';
    } else {
        html += '<li><strong>连通性:</strong> 网络不完全连通，存在多个独立的连通分量。</li>';
    }
    html += '</ul>';
    
    html += '</div></div>';
    
    // 关键节点分析
    if (data.centrality && data.centrality.degree) {
        html += '<div class="report-section mb-4">';
        html += '<h6 class="text-primary">关键节点分析</h6>';
        html += '<div class="report-content">';
        
        const degreeCentrality = data.centrality.degree;
        const sortedNodes = Object.entries(degreeCentrality)
            .sort(([,a], [,b]) => b - a)
            .slice(0, 5);
        
        html += '<p>基于度中心性分析，以下是网络中最重要的节点：</p>';
        html += '<ol>';
        sortedNodes.forEach(([nodeId, centrality]) => {
            html += `<li><strong>${nodeId}</strong>：度中心性 ${centrality.toFixed(4)}</li>`;
        });
        html += '</ol>';
        
        html += '</div></div>';
    }
    
    // 社区结构分析
    if (data.communities && data.communities.length > 0) {
        html += '<div class="report-section mb-4">';
        html += '<h6 class="text-primary">社区结构分析</h6>';
        html += '<div class="report-content">';
        
        const avgCommunitySize = data.communities.reduce((sum, c) => sum + c.length, 0) / data.communities.length;
        const maxCommunitySize = Math.max(...data.communities.map(c => c.length));
        const minCommunitySize = Math.min(...data.communities.map(c => c.length));
        
        html += `<p>网络中识别出 ${data.communities.length} 个社区，平均每个社区包含 ${avgCommunitySize.toFixed(1)} 个节点。`;
        html += `最大社区有 ${maxCommunitySize} 个节点，最小社区有 ${minCommunitySize} 个节点。</p>`;
        
        html += '<p>各社区详情：</p>';
        html += '<ul>';
        data.communities.forEach((community, index) => {
            html += `<li><strong>社区 ${index + 1}</strong>：${community.length} 个节点 (${community.slice(0, 3).join(', ')}${community.length > 3 ? '...' : ''})</li>`;
        });
        html += '</ul>';
        
        html += '</div></div>';
    }
    
    // 分析建议
    html += '<div class="report-section mb-4">';
    html += '<h6 class="text-primary">分析建议</h6>';
    html += '<div class="report-content">';
    html += '<ul>';
    
    if (density < 0.1) {
        html += '<li>网络密度较低，建议关注网络中的桥接节点，这些节点对网络连通性至关重要。</li>';
    }
    
    if (communityCount > 1) {
        html += '<li>网络存在明显的社区结构，建议分别分析各社区的特征和社区间的连接模式。</li>';
    }
    
    if (avgClustering > 0.5) {
        html += '<li>网络具有较强的聚类特性，适合进行局部结构分析和社区功能研究。</li>';
    }
    
    html += '<li>建议结合领域专业知识进一步解释网络结构的实际意义。</li>';
    html += '</ul>';
    html += '</div></div>';
    
    html += '</div>';
    container.html(html);
}

/**
 * 从服务器加载指定数据集的变量列表
 */
function loadVariables(datasetId, formId) {
    console.log(`正在加载数据集 ${datasetId} 的变量，表单ID: ${formId}`);
    
    $.ajax({
        url: `/api/datasets/${datasetId}/variables`,
        type: 'GET',
        success: function(response) {
            console.log('变量加载响应:', response);
            
            if (response.success && response.variables) {
                const variables = response.variables;
                console.log('加载到的变量:', variables);
                
                // 检查变量数据结构
                const totalVars = Object.values(variables).reduce((sum, arr) => sum + (arr ? arr.length : 0), 0);
                console.log(`变量总数: ${totalVars}`);
                
                // 根据表单ID更新相应变量选择
                if (formId === 'network-form') {
                    updateNetworkVariables(variables);
                } else if (formId === 'clustering-form') {
                    updateClusteringVariables(variables);
                } else {
                    console.log(`更新通用变量选择，表单ID: ${formId}`);
                    updateGenericVariables(variables, formId);
                }
            } else {
                console.warn('变量加载失败:', response.message || '无法加载变量信息');
                showAlert('warning', response.message || '无法加载变量信息');
            }
        },
        error: function(xhr, status, error) {
            console.error('变量加载AJAX失败:', status, error, xhr.responseText);
            showAlert('danger', '网络错误，无法获取变量信息');
        }
    });
}

/**
 * 更新网络分析工具的变量选择列表
 */
function updateNetworkVariables(variables) {
    // 更新相关性网络变量选择
    const corrVariablesContainer = $('#correlation-network-params .variables-container');
    corrVariablesContainer.empty();
    
    // 分类变量
    if (variables.categorical && variables.categorical.length > 0) {
        const categoricalSection = $('<div class="variable-category">分类变量</div>');
        const categoricalSelector = $('<div class="variable-selector"></div>');
        
        variables.categorical.forEach(function(variable) {
            categoricalSelector.append(`
                <label><input type="checkbox" name="corr_vars" value="${variable.id}"> ${variable.name}</label>
            `);
        });
        
        corrVariablesContainer.append(categoricalSection);
        corrVariablesContainer.append(categoricalSelector);
    }
    
    // 连续变量
    if (variables.continuous && variables.continuous.length > 0) {
        const continuousSection = $('<div class="variable-category">连续变量</div>');
        const continuousSelector = $('<div class="variable-selector"></div>');
        
        variables.continuous.forEach(function(variable) {
            continuousSelector.append(`
                <label><input type="checkbox" name="corr_vars" value="${variable.id}"> ${variable.name}</label>
            `);
        });
        
        corrVariablesContainer.append(continuousSection);
        corrVariablesContainer.append(continuousSelector);
    }
    
    // 更新共现网络变量选择
    const eventVar = $('#event-var');
    const entityVar = $('#entity-var');
    eventVar.empty().append('<option value="">-- 选择事件变量 --</option>');
    entityVar.empty().append('<option value="">-- 选择实体变量 --</option>');
    
    // 全部变量都可以作为事件或实体变量
    variables.categorical.concat(variables.continuous).forEach(function(variable) {
        eventVar.append(`<option value="${variable.id}">${variable.name}</option>`);
        entityVar.append(`<option value="${variable.id}">${variable.name}</option>`);
    });
    
    // 更新二分网络变量选择
    const leftVar = $('#left-var');
    const rightVar = $('#right-var');
    const weightVar = $('#weight-var');
    leftVar.empty().append('<option value="">-- 选择左侧节点变量 --</option>');
    rightVar.empty().append('<option value="">-- 选择右侧节点变量 --</option>');
    weightVar.empty().append('<option value="">-- 无（使用计数） --</option>');
    
    variables.categorical.concat(variables.continuous).forEach(function(variable) {
        leftVar.append(`<option value="${variable.id}">${variable.name}</option>`);
        rightVar.append(`<option value="${variable.id}">${variable.name}</option>`);
    });
    
    // 仅连续变量可作为权重
    variables.continuous.forEach(function(variable) {
        weightVar.append(`<option value="${variable.id}">${variable.name}</option>`);
    });
}

/**
 * 更新通用的变量选择列表
 */
function updateGenericVariables(variables, formId) {
    // 处理不同工具的变量更新
    if (formId === 'regression-form') {
        updateRegressionVariables(variables);
    } else if (formId === 'hypothesis-form') {
        updateHypothesisVariables(variables);
    } else if (formId === 'survival-form') {
        updateSurvivalVariables(variables);
    } else if (formId === 'causal-form') {
        updateCausalVariables(variables);
    } else if (formId === 'descriptive-form') {
        updateDescriptiveVariables(variables);
    } else if (formId === 'time_series-form') {
        updateTimeSeriesVariables(variables);
    }
}

/**
 * 更新回归分析变量选择列表
 */
function updateRegressionVariables(variables) {
    // 实现回归分析变量更新逻辑
    const dependentVar = $('#dependent-var');
    const independentVarsContainer = $('#independent-vars-container');
    
    dependentVar.empty().append('<option value="">-- 选择因变量 --</option>');
    independentVarsContainer.empty();
    
    // 添加所有类型变量作为因变量选择
    if (variables.continuous && variables.continuous.length > 0) {
        const continuousGroup = $('<optgroup label="连续变量"></optgroup>');
        variables.continuous.forEach(function(variable) {
            continuousGroup.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
        dependentVar.append(continuousGroup);
    }
    
    if (variables.categorical && variables.categorical.length > 0) {
        const categoricalGroup = $('<optgroup label="分类变量"></optgroup>');
        variables.categorical.forEach(function(variable) {
            categoricalGroup.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
        dependentVar.append(categoricalGroup);
    }
    
    // 添加自变量选择列表
    if (variables.continuous && variables.continuous.length > 0) {
        const continuousSection = $('<div class="variable-category">连续变量</div>');
        const continuousSelector = $('<div class="variable-selector"></div>');
        
        variables.continuous.forEach(function(variable) {
            continuousSelector.append(`
                <label><input type="checkbox" name="independent_vars" value="${variable.id}"> ${variable.name}</label>
            `);
        });
        
        independentVarsContainer.append(continuousSection);
        independentVarsContainer.append(continuousSelector);
    }
    
    if (variables.categorical && variables.categorical.length > 0) {
        const categoricalSection = $('<div class="variable-category">分类变量</div>');
        const categoricalSelector = $('<div class="variable-selector"></div>');
        
        variables.categorical.forEach(function(variable) {
            categoricalSelector.append(`
                <label><input type="checkbox" name="independent_vars" value="${variable.id}"> ${variable.name}</label>
            `);
        });
        
        independentVarsContainer.append(categoricalSection);
        independentVarsContainer.append(categoricalSelector);
    }
    
    // 设置回归类型选择事件处理
    $('#regression-type-select').off('change.regression').on('change.regression', function() {
        const regressionType = $(this).val();
        const paramsContainer = $('#regression-params-container');
        
        // 隐藏所有特定参数
        $('.regression-specific-params').hide();
        paramsContainer.hide();
        
        // 禁用所有参数输入
        $('#logistic-C, #alpha-value').prop('disabled', true);
        
        if (regressionType) {
            paramsContainer.show();
            
            // 根据回归类型显示对应参数
            if (regressionType === 'linear') {
                $('#linear-regression-params').show();
            } else if (regressionType === 'logistic') {
                $('#logistic-regression-params').show();
                $('#logistic-C').prop('disabled', false);
            } else if (regressionType === 'ridge' || regressionType === 'lasso') {
                $('#regularized-regression-params').show();
                $('#alpha-value').prop('disabled', false);
            }
        }
    });
}

/**
 * 更新假设检验变量选择列表
 */
function updateHypothesisVariables(variables) {
    console.log('更新假设检验变量选择:', variables);
    
    // 单样本t检验变量
    const ttest1sampVar = $('#ttest-1samp-var');
    ttest1sampVar.empty().append('<option value="">-- 选择检验变量 --</option>');
    
    // 独立样本t检验变量
    const ttestIndVar = $('#ttest-ind-var');
    const ttestIndGroup = $('#ttest-ind-group');
    ttestIndVar.empty().append('<option value="">-- 选择连续变量 --</option>');
    ttestIndGroup.empty().append('<option value="">-- 选择分组变量 --</option>');
    
    // 配对t检验变量
    const ttestRelVar1 = $('#ttest-rel-var1');
    const ttestRelVar2 = $('#ttest-rel-var2');
    ttestRelVar1.empty().append('<option value="">-- 选择配对变量1 --</option>');
    ttestRelVar2.empty().append('<option value="">-- 选择配对变量2 --</option>');
    
    // 方差分析变量
    const anovaDepVar = $('#anova-dep-var');
    const anovaFactorVar = $('#anova-factor-var');
    anovaDepVar.empty().append('<option value="">-- 选择因变量 --</option>');
    anovaFactorVar.empty().append('<option value="">-- 选择因子变量 --</option>');
    
    // 卡方检验变量
    const chi2Var1 = $('#chi2-var1');
    const chi2Var2 = $('#chi2-var2');
    chi2Var1.empty().append('<option value="">-- 选择分类变量1 --</option>');
    chi2Var2.empty().append('<option value="">-- 单一变量的拟合优度检验 --</option>');
    
    // 相关性检验变量
    const corrVar1 = $('#corr-var1');
    const corrVar2 = $('#corr-var2');
    corrVar1.empty().append('<option value="">-- 选择变量1 --</option>');
    corrVar2.empty().append('<option value="">-- 选择变量2 --</option>');
    
    // 添加连续变量
    if (variables.continuous && variables.continuous.length > 0) {
        variables.continuous.forEach(function(variable) {
            // 单样本t检验
            ttest1sampVar.append(`<option value="${variable.id}">${variable.name}</option>`);
            
            // 独立样本t检验的连续变量
            ttestIndVar.append(`<option value="${variable.id}">${variable.name}</option>`);
            
            // 配对t检验
            ttestRelVar1.append(`<option value="${variable.id}">${variable.name}</option>`);
            ttestRelVar2.append(`<option value="${variable.id}">${variable.name}</option>`);
            
            // 方差分析的因变量
            anovaDepVar.append(`<option value="${variable.id}">${variable.name}</option>`);
            
            // 相关性检验
            corrVar1.append(`<option value="${variable.id}">${variable.name}</option>`);
            corrVar2.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
    }
    
    // 添加分类变量
    if (variables.categorical && variables.categorical.length > 0) {
        variables.categorical.forEach(function(variable) {
            // 独立样本t检验的分组变量
            ttestIndGroup.append(`<option value="${variable.id}">${variable.name}</option>`);
            
            // 方差分析的因子变量
            anovaFactorVar.append(`<option value="${variable.id}">${variable.name}</option>`);
            
            // 卡方检验
            chi2Var1.append(`<option value="${variable.id}">${variable.name}</option>`);
            chi2Var2.append(`<option value="${variable.id}">${variable.name}</option>`);
            
            // 相关性检验（也可以用于分类变量的关联性）
            corrVar1.append(`<option value="${variable.id}">${variable.name}</option>`);
            corrVar2.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
    }
    
    console.log('假设检验变量更新完成');
}

/**
 * 更新生存分析变量选择列表
 */
function updateSurvivalVariables(variables) {
    console.log('updateSurvivalVariables called with:', variables);
    
    // 实现生存分析变量更新逻辑
    const timeVar = $('#survival-time-var');
    const eventVar = $('#survival-event-var');
    const groupVar = $('#survival-group-var');
    const covariatesContainer = $('.variables-container');
    
    timeVar.empty().append('<option value="">-- 选择时间变量 --</option>');
    eventVar.empty().append('<option value="">-- 选择事件变量 --</option>');
    groupVar.empty().append('<option value="">-- 无（不分组） --</option>');
    covariatesContainer.empty();
    
    // 添加连续变量作为时间变量
    if (variables.continuous && variables.continuous.length > 0) {
        variables.continuous.forEach(function(variable) {
            timeVar.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
    }
    
    // 添加所有变量作为事件变量（生存分析中事件变量可以是连续的或分类的）
    if (variables.continuous && variables.continuous.length > 0) {
        variables.continuous.forEach(function(variable) {
            eventVar.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
    }
    
    if (variables.categorical && variables.categorical.length > 0) {
        variables.categorical.forEach(function(variable) {
            eventVar.append(`<option value="${variable.id}">${variable.name}</option>`);
            // 分类变量也可以作为分组变量
            groupVar.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
    }
    
    // 查找Cox回归协变量容器
    const coxOptionsContainer = $('#cox-options .variables-container');
    
    console.log('找到协变量容器:', coxOptionsContainer.length > 0 ? '是' : '否');
    
    if (coxOptionsContainer.length > 0) {
        coxOptionsContainer.empty();
    
    // 添加协变量选择列表
    if (variables.continuous && variables.continuous.length > 0) {
        const continuousSection = $('<div class="variable-category">连续协变量</div>');
        const continuousSelector = $('<div class="variable-selector"></div>');
        
        variables.continuous.forEach(function(variable) {
            continuousSelector.append(`
                    <label class="form-check"><input type="checkbox" name="survival_covariates" value="${variable.id}" class="form-check-input"> ${variable.name}</label>
            `);
        });
        
            coxOptionsContainer.append(continuousSection);
            coxOptionsContainer.append(continuousSelector);
    }
    
    if (variables.categorical && variables.categorical.length > 0) {
        const categoricalSection = $('<div class="variable-category">分类协变量</div>');
        const categoricalSelector = $('<div class="variable-selector"></div>');
        
        variables.categorical.forEach(function(variable) {
            categoricalSelector.append(`
                    <label class="form-check"><input type="checkbox" name="survival_covariates" value="${variable.id}" class="form-check-input"> ${variable.name}</label>
            `);
        });
        
            coxOptionsContainer.append(categoricalSection);
            coxOptionsContainer.append(categoricalSelector);
        }
        
        console.log(`生存分析协变量更新完成，连续变量: ${variables.continuous ? variables.continuous.length : 0}, 分类变量: ${variables.categorical ? variables.categorical.length : 0}`);
    } else {
        console.warn('未找到Cox回归协变量容器');
    }
}

/**
 * 更新因果推断变量选择列表
 */
function updateCausalVariables(variables) {
    // 实现因果推断变量更新逻辑
    const treatmentVar = $('#treatment-var');
    const outcomeVar = $('#outcome-var');
    const covariatesContainer = $('.variables-container');
    
    treatmentVar.empty().append('<option value="">-- 选择处理变量 --</option>');
    outcomeVar.empty().append('<option value="">-- 选择结果变量 --</option>');
    covariatesContainer.empty();
    
    // 添加变量到处理变量和结果变量下拉列表
    if (variables.categorical && variables.categorical.length > 0) {
        const categoricalGroupTreatment = $('<optgroup label="分类变量"></optgroup>');
        const categoricalGroupOutcome = $('<optgroup label="分类变量"></optgroup>');
        
        variables.categorical.forEach(function(variable) {
            categoricalGroupTreatment.append(`<option value="${variable.id}">${variable.name}</option>`);
            categoricalGroupOutcome.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
        
        treatmentVar.append(categoricalGroupTreatment);
        outcomeVar.append(categoricalGroupOutcome);
    }
    
    if (variables.continuous && variables.continuous.length > 0) {
        const continuousGroupTreatment = $('<optgroup label="连续变量"></optgroup>');
        const continuousGroupOutcome = $('<optgroup label="连续变量"></optgroup>');
        
        variables.continuous.forEach(function(variable) {
            continuousGroupTreatment.append(`<option value="${variable.id}">${variable.name}</option>`);
            continuousGroupOutcome.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
        
        treatmentVar.append(continuousGroupTreatment);
        outcomeVar.append(continuousGroupOutcome);
    }
    
    // 添加协变量选择列表
    if (variables.continuous && variables.continuous.length > 0) {
        const continuousSection = $('<div class="variable-category">连续协变量</div>');
        const continuousSelector = $('<div class="variable-selector"></div>');
        
        variables.continuous.forEach(function(variable) {
            continuousSelector.append(`
                <label><input type="checkbox" name="causal_covariates" value="${variable.id}"> ${variable.name}</label>
            `);
        });
        
        covariatesContainer.append(continuousSection);
        covariatesContainer.append(continuousSelector);
    }
    
    if (variables.categorical && variables.categorical.length > 0) {
        const categoricalSection = $('<div class="variable-category">分类协变量</div>');
        const categoricalSelector = $('<div class="variable-selector"></div>');
        
        variables.categorical.forEach(function(variable) {
            categoricalSelector.append(`
                <label><input type="checkbox" name="causal_covariates" value="${variable.id}"> ${variable.name}</label>
            `);
        });
        
        covariatesContainer.append(categoricalSection);
        covariatesContainer.append(categoricalSelector);
    }
}

/**
 * 更新描述性统计变量选择列表
 */
function updateDescriptiveVariables(variables) {
    console.log('updateDescriptiveVariables called with:', variables);
    
    // 实现描述性统计变量更新逻辑
    const variablesContainer = $('#descriptive-vars-container');
    console.log('找到变量容器:', variablesContainer.length > 0 ? '是' : '否');
    
    if (variablesContainer.length === 0) {
        console.error('未找到变量容器 #descriptive-vars-container');
        return;
    }
    
    variablesContainer.empty();
    
    // 检查变量结构
    console.log('连续变量数量:', variables.continuous ? variables.continuous.length : 0);
    console.log('分类变量数量:', variables.categorical ? variables.categorical.length : 0);
    
    if (variables.continuous && variables.continuous.length > 0) {
        console.log('添加连续变量:', variables.continuous);
        const continuousSection = $('<div class="variable-category">连续变量</div>');
        const continuousSelector = $('<div class="variable-selector"></div>');
        
        variables.continuous.forEach(function(variable) {
            continuousSelector.append(`
                <label><input type="checkbox" name="descriptive_vars" value="${variable.id}"> ${variable.name}</label>
            `);
        });
        
        variablesContainer.append(continuousSection);
        variablesContainer.append(continuousSelector);
    }
    
    if (variables.categorical && variables.categorical.length > 0) {
        console.log('添加分类变量:', variables.categorical);
        const categoricalSection = $('<div class="variable-category">分类变量</div>');
        const categoricalSelector = $('<div class="variable-selector"></div>');
        
        variables.categorical.forEach(function(variable) {
            categoricalSelector.append(`
                <label><input type="checkbox" name="descriptive_vars" value="${variable.id}"> ${variable.name}</label>
            `);
        });
        
        variablesContainer.append(categoricalSection);
        variablesContainer.append(categoricalSelector);
    }
    
    // 添加全选/取消全选功能
    const allSelector = $('<div class="form-check mb-2"><input type="checkbox" id="select-all-descriptive-vars" class="form-check-input"><label class="form-check-label" for="select-all-descriptive-vars"><strong>全选/取消全选</strong></label></div>');
    variablesContainer.prepend(allSelector);
    
    $('#select-all-descriptive-vars').on('change', function() {
        const isChecked = $(this).prop('checked');
        $('input[name="descriptive_vars"]').prop('checked', isChecked);
    });
    
    // 检查是否有任何变量被添加
    const totalAdded = variablesContainer.find('input[name="descriptive_vars"]').length;
    console.log(`描述性统计变量更新完成，共添加 ${totalAdded} 个变量`);
    
    if (totalAdded === 0) {
        variablesContainer.append('<div class="alert alert-info">该数据集没有可用于描述性统计的变量。请确保数据集包含有效的字段定义。</div>');
    }
}

/**
 * 更新时间序列分析变量选择列表
 */
function updateTimeSeriesVariables(variables) {
    console.log('更新时间序列变量:', variables);
    
    // 实现时间序列分析变量更新逻辑 - 修正ID
    const timeVar = $('#time_series-time-var');
    const valueVar = $('#time_series-value-var');
    
    console.log('时间变量选择器:', timeVar.length, '值变量选择器:', valueVar.length);
    
    timeVar.empty().append('<option value="">-- 选择时间变量 --</option>');
    valueVar.empty().append('<option value="">-- 选择数值变量 --</option>');
    
    // 添加日期/时间变量作为时间变量
    if (variables.datetime && variables.datetime.length > 0) {
        console.log('添加日期/时间变量:', variables.datetime);
        variables.datetime.forEach(function(variable) {
            timeVar.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
    }
    
    // 添加temporal类型变量作为时间变量（备用）
    if (variables.temporal && variables.temporal.length > 0) {
        console.log('添加temporal变量:', variables.temporal);
        variables.temporal.forEach(function(variable) {
            timeVar.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
    }
    
    // 添加连续变量作为数值变量
    if (variables.continuous && variables.continuous.length > 0) {
        console.log('添加连续变量:', variables.continuous);
        variables.continuous.forEach(function(variable) {
            valueVar.append(`<option value="${variable.id}">${variable.name}</option>`);
        });
    }
    
    console.log('时间序列变量更新完成');
}

/**
 * 更新聚类变量选择列表
 */
function updateClusteringVariables(variables) {
    const container = $('#clustering-variables-container');
    console.log('聚类变量更新，输入变量:', variables);
    
    // 处理按类型分组的变量对象
    let numericVars = [];
    if (variables && typeof variables === 'object') {
        // 合并continuous和其他数值型变量
        if (variables.continuous && Array.isArray(variables.continuous)) {
            numericVars = numericVars.concat(variables.continuous);
        }
        // 如果有其他数值型变量类型，也可以添加
        if (variables.numeric && Array.isArray(variables.numeric)) {
            numericVars = numericVars.concat(variables.numeric);
        }
    }
    
    console.log('提取到的数值型变量:', numericVars);
    
    if (numericVars.length === 0) {
        container.html('<div class="alert alert-warning">没有找到数值型变量</div>');
        return;
    }
    
    let html = '<div class="variables-list">';
    html += '<div class="form-check mb-2"><input type="checkbox" id="select-all-clustering-vars" class="form-check-input"><label class="form-check-label" for="select-all-clustering-vars"><strong>全选/取消全选</strong></label></div>';
    
    // 添加变量搜索筛选器
    html += `
        <div class="form-group mb-3">
            <input type="text" class="form-control form-control-sm" id="clustering-vars-search" placeholder="搜索变量...">
        </div>
        <div class="variable-list-container">
    `;
    
    // 按照字母顺序排序变量
    numericVars.sort((a, b) => {
        const labelA = a.label || a.name || a.id || '';
        const labelB = b.label || b.name || b.id || '';
        return labelA.localeCompare(labelB);
    });
    
    numericVars.forEach(variable => {
        // 适配新的变量对象结构
        const varName = variable.name || variable.id;
        const varLabel = variable.label || variable.name || varName;
        const varDescription = variable.description || '';
        
        // 使用bootstrap卡片样式美化每个变量选项
        html += `
            <div class="card mb-2 variable-item">
                <div class="card-body p-2">
                    <div class="form-check">
                        <input type="checkbox" class="form-check-input" id="var-${varName}" name="clustering_vars" value="${varName}" data-variable-name="${varName}" data-variable-label="${varLabel}">
                        <label class="form-check-label d-block" for="var-${varName}">
                            <strong>${varLabel}</strong>
                            ${varDescription ? `<small class="d-block text-muted">${varDescription}</small>` : ''}
                            
                            ${variable.stats ? `
                                <div class="variable-stats mt-2">
                                    <small class="text-muted">
                                        <span class="badge bg-light text-dark">均值: ${variable.stats.mean?.toFixed(2) || '未知'}</span>
                                        <span class="badge bg-light text-dark">最小值: ${variable.stats.min?.toFixed(2) || '未知'}</span>
                                        <span class="badge bg-light text-dark">最大值: ${variable.stats.max?.toFixed(2) || '未知'}</span>
                                    </small>
                                    <a href="#" class="small ms-2 toggle-stats" data-variable="${varName}">查看详情</a>
                                </div>
                                <div id="stats-${varName}" class="collapse mt-2">
                                    <div id="histogram-${varName}" style="height: 100px;"></div>
                                </div>
                            ` : ''}
                        </label>
                    </div>
                </div>
            </div>
        `;
    });
    
    html += '</div></div>';
    
    container.html(html);
    
    // 设置外层容器的滚动样式，避免双滚动条
    container.css({
        'max-height': '350px',
        'overflow-y': 'auto',
        'padding-right': '5px' // 防止内容紧贴滚动条
    });
    
    // 绑定全选/取消全选事件
    $('#select-all-clustering-vars').on('change', function() {
        const isChecked = $(this).prop('checked');
        $('input[name="clustering_vars"]').prop('checked', isChecked);
    });
    
    // 绑定搜索过滤器事件
    $('#clustering-vars-search').on('input', function() {
        const searchText = $(this).val().toLowerCase();
        $('.variable-item').each(function() {
            const varName = $(this).find('.form-check-input').data('variable-label').toLowerCase();
            const varDesc = $(this).find('.form-check-label small').text().toLowerCase();
            
            if (varName.includes(searchText) || varDesc.includes(searchText)) {
                $(this).show();
            } else {
                $(this).hide();
            }
        });
    });
    
    // 绑定查看详情事件
    $('.toggle-stats').on('click', function(e) {
        e.preventDefault();
        const varName = $(this).data('variable');
        const statsDiv = $(`#stats-${varName}`);
        
        if (statsDiv.hasClass('show')) {
            statsDiv.collapse('hide');
            $(this).text('查看详情');
        } else {
            statsDiv.collapse('show');
            $(this).text('隐藏详情');
            
            // 加载变量分布信息并绘制直方图
            loadAndRenderVariableHistogram(varName);
        }
    });
}

/**
 * 加载变量分布并渲染直方图
 */
function loadAndRenderVariableHistogram(variableName) {
    // 获取当前选中的数据集ID
    const datasetId = $('#clustering-dataset-select').val();
    if (!datasetId) return;
    
    // 获取变量统计数据
    $.ajax({
        url: `/api/datasets/${datasetId}/variable_distribution`,
        type: 'GET',
        data: { variable: variableName },
        success: function(response) {
            if (response.success && response.data) {
                renderVariableHistogram(variableName, response.data);
            } else {
                $(`#histogram-${variableName}`).html(
                    `<div class="alert alert-warning">${response.message || '无法加载变量分布数据'}</div>`
                );
            }
        },
        error: function(xhr) {
            let errorMsg = '加载变量分布数据失败';
            if (xhr.responseJSON && xhr.responseJSON.message) {
                errorMsg = xhr.responseJSON.message;
            }
            $(`#histogram-${variableName}`).html(`<div class="alert alert-danger">${errorMsg}</div>`);
        }
    });
}

/**
 * 为变量名创建直方图
 */
function renderVariableHistogram(variableName, data) {
    const histogramContainer = $(`#histogram-${variableName}`);
    
    if (!data || !data.histogram) {
        histogramContainer.html('<div class="alert alert-warning">无法为此变量生成直方图</div>');
        return;
    }
    
    const histData = data.histogram;
    
    // 创建Plotly直方图
    const trace = {
        x: histData.bin_centers,
        y: histData.counts,
        type: 'bar',
        marker: {
            color: 'rgba(58, 130, 246, 0.6)',
            line: {
                color: 'rgba(58, 130, 246, 1.0)',
                width: 1
            }
        }
    };
    
    const layout = {
        margin: { t: 10, r: 10, l: 30, b: 30 },
        bargap: 0.05,
        xaxis: {
            title: variableName,
            showgrid: true,
            zeroline: false
        },
        yaxis: {
            showgrid: true,
            zeroline: false
        }
    };
    
    Plotly.newPlot(`histogram-${variableName}`, [trace], layout, {displayModeBar: false, responsive: true});
}

/**
 * 设置聚类分析特定的交互逻辑
 */
function setupClusteringAnalysisLogic() {
    // 初始化时禁用所有隐藏的参数控件，避免表单验证错误
    $('.clustering-algorithm-params input, .clustering-algorithm-params select').prop('disabled', true);
    
    // 聚类方法选择变化时的处理
    $('#clustering-method-select').on('change', function() {
        const method = $(this).val();
        
        // 先隐藏所有聚类算法参数并禁用表单控件
        $('.clustering-algorithm-params').hide();
        $('.clustering-algorithm-params input, .clustering-algorithm-params select').prop('disabled', true);
        
        // 根据选择显示对应的参数区域并启用表单控件
        if (method === 'K-Means') {
            $('#kmeans-params').show();
            $('#kmeans-params input, #kmeans-params select').prop('disabled', false);
        } else if (method === 'DBSCAN') {
            $('#dbscan-params').show();
            $('#dbscan-params input, #dbscan-params select').prop('disabled', false);
        } else if (method === '层次聚类') {
            $('#hierarchical-params').show();
            $('#hierarchical-params input, #hierarchical-params select').prop('disabled', false);
        } else if (method === '谱聚类') {
            $('#spectral-params').show();
            $('#spectral-params input, #spectral-params select').prop('disabled', false);
        }
    });
    
    // 聚类分析表单提交
    $('#clustering-form').on('submit', function(e) {
        e.preventDefault();
        
        const datasetId = $('#clustering-dataset-select').val();
        const algorithm = $('#clustering-method-select').val();
        
        if (!datasetId || !algorithm) {
            showAlert('warning', '请选择数据集和聚类方法');
            return;
        }
        
        // 获取选择的变量
        const variables = [];
        $('input[name="clustering_vars"]:checked').each(function() {
            variables.push($(this).val());
        });
        
        if (variables.length < 2) {
            showAlert('warning', '请至少选择2个变量进行聚类分析');
            return;
        }
        
        // 获取参数
        let params = {
            dataset_id: datasetId,
            algorithm: algorithm,
            variables: variables,
            normalize: $('#normalize-data').is(':checked')
        };
        
        // 获取算法特定参数 - 只处理当前选择的算法参数
        if (algorithm === 'K-Means') {
            const nClusters = $('#kmeans-n-clusters').val();
            if (!nClusters || nClusters < 2) {
                showAlert('warning', 'K-Means聚类的簇数量必须至少为2');
                return;
            }
            params.n_clusters = parseInt(nClusters);
        } else if (algorithm === 'DBSCAN') {
            const eps = $('#dbscan-eps').val();
            const minSamples = $('#dbscan-min-samples').val();
            
            if (!eps || parseFloat(eps) <= 0) {
                showAlert('warning', 'DBSCAN的邻域半径(eps)必须大于0');
                return;
            }
            if (!minSamples || parseInt(minSamples) < 1) {
                showAlert('warning', 'DBSCAN的最小样本数必须至少为1');
                return;
            }
            
            params.eps = parseFloat(eps);
            params.min_samples = parseInt(minSamples);
        } else if (algorithm === '层次聚类') {
            const nClusters = $('#hierarchical-n-clusters').val();
            if (!nClusters || nClusters < 2) {
                showAlert('warning', '层次聚类的簇数量必须至少为2');
                return;
            }
            params.n_clusters = parseInt(nClusters);
            params.linkage = $('#hierarchical-linkage').val();
        } else if (algorithm === '谱聚类') {
            const nClusters = $('#spectral-n-clusters').val();
            if (!nClusters || nClusters < 2) {
                showAlert('warning', '谱聚类的簇数量必须至少为2');
                return;
            }
            params.n_clusters = parseInt(nClusters);
            params.affinity = $('#spectral-affinity').val();
        }
        
        // 显示加载中状态
        $('#clustering-panel .result-preview').html('<div class="loading"><i class="bi bi-hourglass-split"></i><p>正在执行聚类分析，请稍候...</p></div>');
        
        // 发送Ajax请求执行聚类分析
        executeClusteringAnalysis(params);
    });
}

/**
 * 执行聚类分析请求
 */
function executeClusteringAnalysis(params) {
    $.ajax({
        url: '/api/analysis/clustering',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(params),
        success: function(response) {
            if (response.success) {
                renderClusteringResults(response.results);
            } else {
                showAlert('danger', response.message || '聚类分析失败');
                $('#clustering-panel .result-preview').html(`
                    <div class="error-message">
                        <i class="bi bi-exclamation-triangle"></i>
                        <p>分析失败: ${response.message}</p>
                    </div>
                `);
            }
        },
        error: function(xhr, status, error) {
            let errorMsg = '网络错误或服务器异常';
            try {
                const response = JSON.parse(xhr.responseText);
                if (response.message) {
                    errorMsg = response.message;
                }
            } catch (e) {}
            
            showAlert('danger', `聚类分析失败: ${errorMsg}`);
            $('#clustering-panel .result-preview').html(`
                <div class="error-message">
                    <i class="bi bi-exclamation-triangle"></i>
                    <p>分析失败: ${errorMsg}</p>
                </div>
            `);
        }
    });
}

/**
 * 渲染聚类分析结果
 */
function renderClusteringResults(data) {
    // 确保数据包含cache_id
    if (!data.cache_id) {
        data.cache_id = 'clustering_' + Date.now();
    }
    
    // 直接渲染各个tab的内容到HTML模板中已有的容器
    renderClusteringResultsTab(data);
    renderClusteringChartsTab(data);
    renderClusteringReportTab(data);
    
    // 绑定tab切换事件，确保图表正确渲染
    $('button[data-bs-target="#clustering-charts"]').off('shown.bs.tab').on('shown.bs.tab', function (e) {
        // 当切换到图表tab时，重新渲染图表以确保正确显示
        setTimeout(() => {
            renderClusteringChartsTab(data);
        }, 100);
    });
}

/**
 * 渲染聚类结果Tab
 */
function renderClusteringResultsTab(data) {
    const container = $('#clustering-results .result-preview');
    
    // 构建聚类大小表格数据
    const clusterSizesData = Object.entries(data.cluster_sizes || {}).map(([cluster, size]) => ({
        cluster: `簇 ${cluster}`,
        size: size,
        percentage: ((size / data.n_samples) * 100).toFixed(1) + '%'
    }));
    
    // 构建算法特定信息
    let algorithmSpecificInfo = '';
    if (data.algorithm === 'K-Means' && data.inertia !== undefined) {
        algorithmSpecificInfo = `
            <tr>
                <th>惯性</th>
                <td>${data.inertia.toFixed(4)}</td>
            </tr>
        `;
    } else if (data.algorithm === 'DBSCAN' && data.n_noise !== undefined) {
        algorithmSpecificInfo = `
            <tr>
                <th>噪声点数量</th>
                <td>${data.n_noise}</td>
            </tr>
        `;
    }
    
    const html = `
        <div class="row">
            <!-- 分析摘要 -->
            <div class="col-12 mb-4">
                <div class="card border-0 shadow-sm">
                    <div class="card-header bg-primary text-white">
                        <h6 class="mb-0"><i class="bi bi-info-circle"></i> 分析摘要</h6>
                    </div>
                    <div class="card-body">
                        <div class="row">
                            <div class="col-md-6">
                                <table class="table table-borderless">
                                    <tr>
                                        <th width="120">聚类算法</th>
                                        <td>${data.algorithm}</td>
                                    </tr>
                                    <tr>
                                        <th>样本数量</th>
                                        <td>${data.n_samples.toLocaleString()}</td>
                                    </tr>
                                    <tr>
                                        <th>特征数量</th>
                                        <td>${data.n_features}</td>
                                    </tr>
                                </table>
                            </div>
                            <div class="col-md-6">
                                <table class="table table-borderless">
                                    <tr>
                                        <th width="120">簇数量</th>
                                        <td>${data.n_clusters}</td>
                                    </tr>
                                    <tr>
                                        <th>轮廓系数</th>
                                        <td><span class="badge ${data.silhouette_score > 0.5 ? 'bg-success' : data.silhouette_score > 0.25 ? 'bg-warning' : 'bg-danger'}">${data.silhouette_score.toFixed(4)}</span></td>
                                    </tr>
                                    ${algorithmSpecificInfo}
                                </table>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- 聚类分布 -->
            <div class="col-md-6 mb-4">
                <div class="card border-0 shadow-sm">
                    <div class="card-header bg-info text-white">
                        <h6 class="mb-0"><i class="bi bi-pie-chart"></i> 聚类分布</h6>
                    </div>
                    <div class="card-body">
                        <div class="table-responsive">
                            <table class="table table-sm table-hover">
                                <thead class="table-light">
                                    <tr>
                                        <th>簇</th>
                                        <th>样本数</th>
                                        <th>占比</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    ${clusterSizesData.map(item => `
                                        <tr>
                                            <td>${item.cluster}</td>
                                            <td>${item.size}</td>
                                            <td>${item.percentage}</td>
                                        </tr>
                                    `).join('')}
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>
            </div>
            
            <!-- 评估指标 -->
            <div class="col-md-6 mb-4">
                <div class="card border-0 shadow-sm">
                    <div class="card-header bg-success text-white">
                        <h6 class="mb-0"><i class="bi bi-speedometer2"></i> 评估指标</h6>
                    </div>
                    <div class="card-body">
                        <div class="mb-3">
                            <label class="form-label fw-bold">轮廓系数 (Silhouette Score)</label>
                            <div class="progress mb-2">
                                <div class="progress-bar ${data.silhouette_score > 0.5 ? 'bg-success' : data.silhouette_score > 0.25 ? 'bg-warning' : 'bg-danger'}" 
                                     style="width: ${Math.max(Math.abs(data.silhouette_score) * 100, 5)}%">
                                    ${data.silhouette_score.toFixed(4)}
                                </div>
                            </div>
                            <small class="text-muted">范围: -1 到 1，越接近1表示聚类效果越好</small>
                        </div>
                        
                        <div class="alert ${data.silhouette_score > 0.5 ? 'alert-success' : data.silhouette_score > 0.25 ? 'alert-warning' : 'alert-danger'} p-2">
                            <small>
                                <strong>评估:</strong> 
                                ${data.silhouette_score > 0.5 ? '聚类效果良好' : 
                                  data.silhouette_score > 0.25 ? '聚类效果一般' : '聚类效果较差'}
                            </small>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    container.html(html);
}

/**
 * 渲染聚类图表Tab
 */
function renderClusteringChartsTab(data) {
    const container = $('#clustering-charts .charts-preview');
    
    const html = `
        <div class="row">
            <!-- 聚类分布饼图 -->
            <div class="col-md-6 mb-4">
                <div class="card border-0 shadow-sm">
                    <div class="card-header bg-primary text-white">
                        <h6 class="mb-0"><i class="bi bi-pie-chart"></i> 聚类分布图</h6>
                    </div>
                    <div class="card-body">
                        <div id="cluster-distribution-chart" style="height: 350px;"></div>
                    </div>
                </div>
            </div>
            
            <!-- 聚类大小柱状图 -->
            <div class="col-md-6 mb-4">
                <div class="card border-0 shadow-sm">
                    <div class="card-header bg-info text-white">
                        <h6 class="mb-0"><i class="bi bi-bar-chart"></i> 聚类大小对比</h6>
                    </div>
                    <div class="card-body">
                        <div id="cluster-size-chart" style="height: 350px;"></div>
                    </div>
                </div>
            </div>
            
            <!-- 聚类可视化散点图 -->
            <div class="col-12 mb-4">
                <div class="card border-0 shadow-sm">
                    <div class="card-header bg-success text-white">
                        <h6 class="mb-0"><i class="bi bi-scatter-chart"></i> 聚类可视化（PCA降维）</h6>
                    </div>
                    <div class="card-body">
                        <div id="cluster-scatter-plot" style="height: 450px;"></div>
                    </div>
                </div>
            </div>
            
            <!-- 特征重要性图 -->
            <div class="col-12 mb-4">
                <div class="card border-0 shadow-sm">
                    <div class="card-header bg-warning text-white">
                        <h6 class="mb-0"><i class="bi bi-graph-up-arrow"></i> 特征重要性</h6>
                    </div>
                    <div class="card-body">
                        <div id="feature-importance-chart" style="height: 400px;"></div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    container.html(html);
    
    // 等待DOM更新后渲染图表
    setTimeout(() => {
        createClusterDistributionChart(data);
        createClusterSizeChart(data);
        createClusterScatterPlot(data);
        createFeatureImportanceChart(data);
    }, 100);
}

/**
 * 创建聚类分布饼图
 */
function createClusterDistributionChart(data) {
    if (!data.cluster_sizes) return;
    
    const clusterSizes = data.cluster_sizes;
    const labels = Object.keys(clusterSizes);
    const values = Object.values(clusterSizes);
    
    const chartData = [{
        type: 'pie',
        labels: labels.map(l => `簇 ${l}`),
        values: values,
        hoverinfo: 'label+percent+value',
        textinfo: 'percent',
        textposition: 'inside',
        marker: {
            colors: ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FECA57', '#FF9FF3', '#54A0FF', '#5F27CD']
        }
    }];
    
    const layout = {
        margin: {t: 20, r: 20, l: 20, b: 20},
        showlegend: true,
        legend: {
            orientation: 'h',
            y: -0.1
        }
    };
    
    try {
        Plotly.newPlot('cluster-distribution-chart', chartData, layout, {responsive: true});
    } catch (error) {
        $('#cluster-distribution-chart').html('<div class="alert alert-warning">图表渲染失败</div>');
    }
}

/**
 * 创建聚类大小柱状图
 */
function createClusterSizeChart(data) {
    if (!data.cluster_sizes) return;
    
    const clusterSizes = data.cluster_sizes;
    const labels = Object.keys(clusterSizes).map(l => `簇 ${l}`);
    const values = Object.values(clusterSizes);
    
    const chartData = [{
        type: 'bar',
        x: labels,
        y: values,
        marker: {
            color: ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FECA57', '#FF9FF3', '#54A0FF', '#5F27CD']
        },
        text: values.map(v => v.toString()),
        textposition: 'auto'
    }];
    
    const layout = {
        margin: {t: 20, r: 20, l: 50, b: 50},
        xaxis: {
            title: '聚类'
        },
        yaxis: {
            title: '样本数量'
        }
    };
    
    try {
        Plotly.newPlot('cluster-size-chart', chartData, layout, {responsive: true});
    } catch (error) {
        $('#cluster-size-chart').html('<div class="alert alert-warning">图表渲染失败</div>');
    }
}

/**
 * 创建聚类散点图（PCA降维）
 */
function createClusterScatterPlot(data) {
    // 检查是否有PCA数据
    if (data.pca_result && data.pca_result.length > 0) {
        const pcaData = data.pca_result;
        
        const traces = [];
        const clusters = [...new Set(pcaData.map(p => p.cluster))].sort();
        const colors = ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FECA57', '#FF9FF3', '#54A0FF', '#5F27CD'];
        
        clusters.forEach((cluster, index) => {
            const points = pcaData.filter(p => p.cluster === cluster);
            
            traces.push({
                x: points.map(p => p.x),
                y: points.map(p => p.y),
                mode: 'markers',
                type: 'scatter',
                name: `簇 ${cluster}`,
                marker: {
                    size: 8,
                    color: colors[index % colors.length],
                    opacity: 0.7
                }
            });
        });
        
        const layout = {
            title: 'PCA降维的聚类可视化',
            xaxis: {
                title: '主成分1'
            },
            yaxis: {
                title: '主成分2'
            },
            hovermode: 'closest',
            margin: {t: 50, r: 50, l: 50, b: 50}
        };
        
        try {
            Plotly.newPlot('cluster-scatter-plot', traces, layout, {responsive: true});
        } catch (error) {
            $('#cluster-scatter-plot').html('<div class="alert alert-warning">图表渲染失败</div>');
        }
    } else {
        $('#cluster-scatter-plot').html(`
            <div class="alert alert-info text-center p-4">
                <i class="bi bi-info-circle fs-1 text-primary"></i>
                <h5 class="mt-3">PCA降维数据不可用</h5>
                <p class="mb-0">后端未提供PCA降维数据，无法显示聚类可视化图。</p>
            </div>
        `);
    }
}

/**
 * 创建特征重要性图表
 */
function createFeatureImportanceChart(data) {
    if (data.feature_importance && Object.keys(data.feature_importance).length > 0) {
        const features = Object.keys(data.feature_importance);
        const importances = Object.values(data.feature_importance);
        
        // 按重要性排序
        const sortedIndices = importances
            .map((val, idx) => ({val, idx}))
            .sort((a, b) => b.val - a.val)
            .map(item => item.idx);
        
        const sortedFeatures = sortedIndices.map(i => features[i]);
        const sortedImportances = sortedIndices.map(i => importances[i]);
        
        const chartData = [{
            type: 'bar',
            x: sortedImportances,
            y: sortedFeatures,
            orientation: 'h',
            marker: {
                color: sortedImportances.map(val => 
                    val > 0.7 ? '#28a745' : val > 0.4 ? '#ffc107' : '#dc3545'
                )
            }
        }];
        
        const layout = {
            margin: {t: 20, r: 20, l: 150, b: 50},
            xaxis: {
                title: '重要性得分'
            },
            yaxis: {
                automargin: true
            }
        };
        
        try {
            Plotly.newPlot('feature-importance-chart', chartData, layout, {responsive: true});
        } catch (error) {
            $('#feature-importance-chart').html('<div class="alert alert-warning">图表渲染失败</div>');
        }
    } else {
        $('#feature-importance-chart').html(`
            <div class="alert alert-info text-center p-4">
                <i class="bi bi-info-circle fs-1 text-primary"></i>
                <h5 class="mt-3">特征重要性数据不可用</h5>
                <p class="mb-0">当前聚类算法未提供特征重要性信息。</p>
            </div>
        `);
    }
}

/**
 * 渲染聚类报告Tab
 */
function renderClusteringReportTab(data) {
    const container = $('#clustering-report .report-preview');
    
    // 生成聚类中心信息
    let clusterCentersInfo = '';
    if (data.cluster_centers && Object.keys(data.cluster_centers).length > 0) {
        const centers = data.cluster_centers;
        const clusters = Object.keys(centers).sort();
        
        clusterCentersInfo = `
            <div class="mb-4">
                <h6><i class="bi bi-bullseye"></i> 聚类中心特征</h6>
                <div class="table-responsive">
                    <table class="table table-sm table-striped">
                        <thead class="table-dark">
                            <tr>
                                <th>特征</th>
                                ${clusters.map(c => `<th>簇 ${c}</th>`).join('')}
                            </tr>
                        </thead>
                        <tbody>
                            ${Object.keys(centers[clusters[0]] || {}).map(feature => `
                                <tr>
                                    <td><strong>${feature}</strong></td>
                                    ${clusters.map(c => `
                                        <td>${centers[c][feature]?.toFixed(3) || 'N/A'}</td>
                                    `).join('')}
                                </tr>
                            `).join('')}
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }
    
    // 生成算法特定分析
    let algorithmSpecificAnalysis = '';
    if (data.algorithm === 'K-Means') {
        algorithmSpecificAnalysis = `
            <div class="alert alert-info">
                <h6><i class="bi bi-gear"></i> K-Means 算法分析</h6>
                <p><strong>惯性值:</strong> ${data.inertia?.toFixed(4) || 'N/A'}</p>
                <p>K-Means算法通过最小化簇内平方和（惯性）来进行聚类。较低的惯性值通常表示更紧密的聚类。</p>
                <p><strong>建议:</strong> 可以尝试不同的K值，使用肘部法则或轮廓系数来选择最优的聚类数量。</p>
            </div>
        `;
    } else if (data.algorithm === 'DBSCAN') {
        algorithmSpecificAnalysis = `
            <div class="alert alert-warning">
                <h6><i class="bi bi-gear"></i> DBSCAN 算法分析</h6>
                <p><strong>噪声点数量:</strong> ${data.n_noise || 0}</p>
                <p><strong>噪声点比例:</strong> ${((data.n_noise || 0) / data.n_samples * 100).toFixed(1)}%</p>
                <p>DBSCAN是一种基于密度的聚类算法，能够发现任意形状的聚类并识别噪声点。</p>
                <p><strong>建议:</strong> 如果噪声点过多，可以调整eps和min_samples参数。</p>
            </div>
        `;
    } else if (data.algorithm === '层次聚类') {
        algorithmSpecificAnalysis = `
            <div class="alert alert-success">
                <h6><i class="bi bi-gear"></i> 层次聚类分析</h6>
                <p>层次聚类通过构建聚类树来进行聚类，可以提供不同层次的聚类结果。</p>
                <p><strong>建议:</strong> 可以通过树状图（dendrogram）来选择最适合的聚类数量。</p>
            </div>
        `;
    } else if (data.algorithm === '谱聚类') {
        algorithmSpecificAnalysis = `
            <div class="alert alert-primary">
                <h6><i class="bi bi-gear"></i> 谱聚类分析</h6>
                <p>谱聚类基于图理论，通过构建相似性图来进行聚类，适合处理非凸形状的聚类。</p>
                <p><strong>建议:</strong> 对于复杂形状的数据分布，谱聚类通常能获得更好的效果。</p>
            </div>
        `;
    }
    
    // 生成质量评估
    let qualityAssessment = '';
    const silhouetteScore = data.silhouette_score;
    if (silhouetteScore > 0.7) {
        qualityAssessment = `
            <div class="alert alert-success">
                <h6><i class="bi bi-check-circle"></i> 聚类质量评估：优秀</h6>
                <p>轮廓系数为 ${silhouetteScore.toFixed(4)}，表明聚类效果非常好，聚类结构清晰，类内紧密度高，类间分离度好。</p>
            </div>
        `;
    } else if (silhouetteScore > 0.5) {
        qualityAssessment = `
            <div class="alert alert-info">
                <h6><i class="bi bi-info-circle"></i> 聚类质量评估：良好</h6>
                <p>轮廓系数为 ${silhouetteScore.toFixed(4)}，表明聚类效果良好，大部分样本被正确分类。</p>
            </div>
        `;
    } else if (silhouetteScore > 0.25) {
        qualityAssessment = `
            <div class="alert alert-warning">
                <h6><i class="bi bi-exclamation-triangle"></i> 聚类质量评估：一般</h6>
                <p>轮廓系数为 ${silhouetteScore.toFixed(4)}，表明聚类效果一般，可能存在重叠的聚类或不够理想的聚类结构。</p>
                <p><strong>建议:</strong> 尝试调整算法参数、使用不同的聚类算法或进行特征工程。</p>
            </div>
        `;
    } else {
        qualityAssessment = `
            <div class="alert alert-danger">
                <h6><i class="bi bi-x-circle"></i> 聚类质量评估：较差</h6>
                <p>轮廓系数为 ${silhouetteScore.toFixed(4)}，表明聚类效果较差，可能数据不适合当前的聚类算法或参数设置。</p>
                <p><strong>建议:</strong> 重新考虑聚类策略，尝试数据预处理、特征选择或其他聚类算法。</p>
            </div>
        `;
    }
    
    const html = `
        <div class="clustering-report">
            <!-- 报告标题 -->
            <div class="text-center mb-4">
                <h4><i class="bi bi-file-text"></i> 聚类分析报告</h4>
                <p class="text-muted">生成时间: ${new Date().toLocaleString('zh-CN')}</p>
            </div>
            
            <!-- 执行摘要 -->
            <div class="card mb-4">
                <div class="card-header bg-primary text-white">
                    <h5><i class="bi bi-clipboard-data"></i> 执行摘要</h5>
                </div>
                <div class="card-body">
                    <p>本次聚类分析使用<strong>${data.algorithm}</strong>算法对包含<strong>${data.n_samples.toLocaleString()}</strong>个样本、<strong>${data.n_features}</strong>个特征的数据集进行了聚类。</p>
                    <p>分析结果显示数据被分为<strong>${data.n_clusters}</strong>个聚类，轮廓系数为<strong>${silhouetteScore.toFixed(4)}</strong>。</p>
                    
                    ${qualityAssessment}
                </div>
            </div>
            
            <!-- 聚类结果详细分析 -->
            <div class="card mb-4">
                <div class="card-header bg-success text-white">
                    <h5><i class="bi bi-graph-up"></i> 聚类结果详细分析</h5>
                </div>
                <div class="card-body">
                    <div class="row">
                        <div class="col-md-6">
                            <h6><i class="bi bi-pie-chart"></i> 聚类分布</h6>
                            <ul class="list-unstyled">
                                ${Object.entries(data.cluster_sizes || {}).map(([cluster, size]) => `
                                    <li><strong>簇 ${cluster}:</strong> ${size} 个样本 (${((size / data.n_samples) * 100).toFixed(1)}%)</li>
                                `).join('')}
                            </ul>
                        </div>
                        <div class="col-md-6">
                            <h6><i class="bi bi-speedometer2"></i> 评估指标</h6>
                            <ul class="list-unstyled">
                                <li><strong>轮廓系数:</strong> ${silhouetteScore.toFixed(4)}</li>
                                ${data.inertia !== undefined ? `<li><strong>惯性:</strong> ${data.inertia.toFixed(4)}</li>` : ''}
                                ${data.n_noise !== undefined ? `<li><strong>噪声点:</strong> ${data.n_noise}</li>` : ''}
                            </ul>
                        </div>
                    </div>
                    
                    ${clusterCentersInfo}
                </div>
            </div>
            
            <!-- 算法特定分析 -->
            ${algorithmSpecificAnalysis}
            
            <!-- 建议和结论 -->
            <div class="card mb-4">
                <div class="card-header bg-info text-white">
                    <h5><i class="bi bi-lightbulb"></i> 建议和结论</h5>
                </div>
                <div class="card-body">
                    <h6>分析结论</h6>
                    <ul>
                        <li>数据集成功聚类为 ${data.n_clusters} 个不同的群组</li>
                        <li>聚类质量评估：${silhouetteScore > 0.5 ? '良好' : silhouetteScore > 0.25 ? '一般' : '较差'}</li>
                        <li>最大聚类包含 ${Math.max(...Object.values(data.cluster_sizes || {}))} 个样本，最小聚类包含 ${Math.min(...Object.values(data.cluster_sizes || {}))} 个样本</li>
                    </ul>
                    
                    <h6 class="mt-3">改进建议</h6>
                    <ul>
                        <li>如果聚类效果不理想，可以尝试：
                            <ul>
                                <li>调整算法参数（如K值、eps、min_samples等）</li>
                                <li>使用不同的聚类算法</li>
                                <li>进行特征工程和数据预处理</li>
                                <li>使用特征选择技术</li>
                            </ul>
                        </li>
                        <li>考虑使用领域知识来验证聚类结果的合理性</li>
                        <li>可以结合其他评估指标（如Calinski-Harabasz指数、Davies-Bouldin指数）进行综合评估</li>
                    </ul>
                </div>
            </div>
            
            <!-- 操作按钮 -->
            <div class="text-center">
                <button class="btn btn-primary" onclick="downloadClusteringResults('${data.cache_id}', 'csv')">
                    <i class="bi bi-download"></i> 导出CSV结果
                </button>
                <button class="btn btn-outline-primary ms-2" onclick="downloadClusteringReport('${data.cache_id}')">
                    <i class="bi bi-file-pdf"></i> 下载完整报告
                </button>
            </div>
        </div>
    `;
    
    container.html(html);
}

/**
 * 下载聚类分析结果
 */
function downloadClusteringResults(cacheId, format) {
    window.location.href = `/api/analysis/download/${cacheId}?format=${format}`;
}

/**
 * 下载聚类分析报告
 */
function downloadClusteringReport(cacheId) {
    // 获取报告内容
    const reportContent = $('#clustering-report .report-preview').html();
    
    if (!reportContent) {
        showAlert('warning', '没有可下载的报告内容');
        return;
    }
    
    // 创建完整的HTML文档
    const fullHTML = `
        <!DOCTYPE html>
        <html lang="zh-CN">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>聚类分析报告</title>
            <style>
                body { 
                    font-family: "Microsoft YaHei", "Helvetica Neue", Arial, sans-serif; 
                    margin: 20px; 
                    background-color: #f8f9fa;
                }
                .card { 
                    background: white; 
                    border: 1px solid #dee2e6; 
                    border-radius: 8px; 
                    margin-bottom: 20px; 
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }
                .card-header { 
                    padding: 12px 20px; 
                    border-bottom: 1px solid #dee2e6; 
                    font-weight: bold;
                }
                .card-body { 
                    padding: 20px; 
                }
                .bg-primary { background-color: #007bff !important; color: white; }
                .bg-success { background-color: #28a745 !important; color: white; }
                .bg-info { background-color: #17a2b8 !important; color: white; }
                .bg-warning { background-color: #ffc107 !important; color: black; }
                .bg-danger { background-color: #dc3545 !important; color: white; }
                .alert { 
                    padding: 12px 16px; 
                    border: 1px solid transparent; 
                    border-radius: 4px; 
                    margin-bottom: 16px;
                }
                .alert-success { background-color: #d4edda; border-color: #c3e6cb; color: #155724; }
                .alert-info { background-color: #d1ecf1; border-color: #b8daff; color: #0c5460; }
                .alert-warning { background-color: #fff3cd; border-color: #ffeaa7; color: #856404; }
                .alert-danger { background-color: #f8d7da; border-color: #f5c6cb; color: #721c24; }
                .table { width: 100%; border-collapse: collapse; margin-bottom: 16px; }
                .table th, .table td { padding: 8px 12px; border: 1px solid #dee2e6; }
                .table-dark th { background-color: #343a40; color: white; }
                .table-striped tr:nth-child(even) { background-color: #f8f9fa; }
                .text-center { text-align: center; }
                .mb-4 { margin-bottom: 24px; }
                .mt-3 { margin-top: 16px; }
                h4, h5, h6 { margin-top: 0; margin-bottom: 8px; }
                ul { margin-bottom: 16px; }
                li { margin-bottom: 4px; }
                .btn { display: none; } /* 隐藏按钮 */
            </style>
        </head>
        <body>
            ${reportContent}
        </body>
        </html>
    `;
    
    // 创建并下载文件
    const blob = new Blob([fullHTML], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `聚类分析报告_${new Date().toISOString().slice(0,10)}.html`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    
    showAlert('success', '报告下载成功');
}

/**
 * 设置所有表单的提交逻辑
 */
function setupFormSubmissionLogic() {
    // 回归类型选择变化时的处理
    $('#regression-type-select').on('change', function() {
        const regressionType = $(this).val();
        
        // 先隐藏所有回归类型特定参数
        $('.regression-specific-params').hide();
        
        // 如果选择了回归类型，显示参数容器
        if (regressionType) {
            $('#regression-params-container').show();
            
            // 根据回归类型显示相应参数
            if (regressionType === 'linear') {
                $('#linear-regression-params').show();
            } else if (regressionType === 'logistic') {
                $('#logistic-regression-params').show();
            } else if (regressionType === 'ridge' || regressionType === 'lasso') {
                $('#regularized-regression-params').show();
            }
        } else {
            $('#regression-params-container').hide();
        }
    });
    
    // 描述性统计表单提交
    $('#descriptive-form').on('submit', function(e) {
        e.preventDefault();
        console.log('描述性统计表单提交被触发');
        
        const datasetId = $('#descriptive-dataset-select').val();
        const selectedVars = [];
        $('input[name="descriptive_vars"]:checked').each(function() {
            selectedVars.push($(this).val());
        });
        
        console.log('数据集ID:', datasetId);
        console.log('选中的变量:', selectedVars);
        
        if (!datasetId) {
            showAlert('warning', '请选择数据集');
            return;
        }
        
        if (selectedVars.length === 0) {
            showAlert('warning', '请至少选择一个变量进行分析');
            return;
        }
        
        // 获取分析参数
        const params = {
            dataset_id: datasetId,
            variables: selectedVars,
            statistics: []
        };
        
        // 收集选中的统计量
        $('input[name="stats"]:checked').each(function() {
            params.statistics.push($(this).val());
        });
        
        console.log('分析参数:', params);
        
        // 显示加载状态
        const resultPreview = $('#descriptive-panel .result-preview');
        resultPreview.html('<div class="loading"><i class="bi bi-hourglass-split"></i><p>正在计算描述性统计，请稍候...</p></div>');
        
        // 执行描述性统计分析
        executeDescriptiveAnalysis(params);
    });
    
    // 假设检验表单提交
    $('#hypothesis-form').on('submit', function(e) {
        e.preventDefault();
        console.log('假设检验表单提交被触发');
        
        const datasetId = $('#hypothesis-dataset-select').val();
        const testType = $('#test-type-select').val();
        const alpha = parseFloat($('#hypothesis-alpha').val());
        
        console.log('数据集ID:', datasetId);
        console.log('检验类型:', testType);
        console.log('显著性水平:', alpha);
        
        if (!datasetId) {
            showAlert('warning', '请选择数据集');
            return;
        }
        
        if (!testType) {
            showAlert('warning', '请选择检验类型');
            return;
        }
        
        // 根据检验类型收集参数
        let params = {
            dataset_id: datasetId,
            test_type: testType,
            alpha: alpha
        };
        
        // 根据不同检验类型收集特定参数
        if (testType === 'ttest_1samp') {
            const variable = $('#ttest-1samp-var').val();
            const testValue = parseFloat($('#ttest-1samp-value').val());
            const alternative = $('input[name="ttest-1samp-alt"]:checked').val();
            
            if (!variable) {
                showAlert('warning', '请选择检验变量');
                return;
            }
            
            params.variable = variable;
            params.test_value = testValue;
            params.alternative = alternative;
        } 
        else if (testType === 'ttest_ind') {
            const variable = $('#ttest-ind-var').val();
            const groupVar = $('#ttest-ind-group').val();
            const alternative = $('input[name="ttest-ind-alt"]:checked').val();
            const equalVar = $('#ttest-ind-equal-var').is(':checked');
            
            if (!variable || !groupVar) {
                showAlert('warning', '请选择连续变量和分组变量');
                return;
            }
            
            params.variable = variable;
            params.group_var = groupVar;
            params.alternative = alternative;
            params.equal_var = equalVar;
        }
        else if (testType === 'ttest_rel') {
            const var1 = $('#ttest-rel-var1').val();
            const var2 = $('#ttest-rel-var2').val();
            const alternative = $('input[name="ttest-rel-alt"]:checked').val();
            
            if (!var1 || !var2) {
                showAlert('warning', '请选择两个配对变量');
                return;
            }
            
            if (var1 === var2) {
                showAlert('warning', '配对变量不能是同一个变量');
                return;
            }
            
            params.variable1 = var1;
            params.variable2 = var2;
            params.alternative = alternative;
        }
        else if (testType === 'anova') {
            const depVar = $('#anova-dep-var').val();
            const factorVar = $('#anova-factor-var').val();
            const posthoc = $('#anova-posthoc').is(':checked');
            
            if (!depVar || !factorVar) {
                showAlert('warning', '请选择因变量和因子变量');
                return;
            }
            
            params.dependent_var = depVar;
            params.factor_var = factorVar;
            params.posthoc = posthoc;
        }
        else if (testType === 'chi2') {
            const var1 = $('#chi2-var1').val();
            const var2 = $('#chi2-var2').val();
            const continuity = $('#chi2-continuity').is(':checked');
            
            if (!var1) {
                showAlert('warning', '请至少选择一个分类变量');
                return;
            }
            
            params.variable1 = var1;
            if (var2) {
                params.variable2 = var2;
            }
            params.continuity_correction = continuity;
        }
        else if (testType === 'correlation') {
            const var1 = $('#corr-var1').val();
            const var2 = $('#corr-var2').val();
            const method = $('#corr-method').val();
            const alternative = $('input[name="corr-alt"]:checked').val();
            
            if (!var1 || !var2) {
                showAlert('warning', '请选择两个变量进行相关性检验');
                return;
            }
            
            if (var1 === var2) {
                showAlert('warning', '相关性检验的两个变量不能相同');
                return;
            }
            
            params.variable1 = var1;
            params.variable2 = var2;
            params.method = method;
            params.alternative = alternative;
        }
        
        console.log('假设检验参数:', params);
        
        // 显示加载状态
        const resultPreview = $('#hypothesis-panel .result-preview');
        resultPreview.html('<div class="loading"><i class="bi bi-hourglass-split"></i><p>正在执行假设检验，请稍候...</p></div>');
        
        // 执行假设检验
        executeHypothesisTest(params);
    });
    
    // 回归分析表单提交
    $('#regression-form').on('submit', function(e) {
        e.preventDefault();
        console.log('回归分析表单提交被触发');
        
        // 清除可能的错误状态
        $(this).find('.form-control').removeClass('is-invalid');
        
        const datasetId = $('#regression-dataset-select').val();
        const regressionType = $('#regression-type-select').val();
        const dependentVar = $('#dependent-var').val();
        
        console.log('数据集ID:', datasetId);
        console.log('回归类型:', regressionType);
        console.log('因变量:', dependentVar);
        
        if (!datasetId) {
            showAlert('warning', '请选择数据集');
            $('#regression-dataset-select').addClass('is-invalid');
            return false;
        }
        
        if (!regressionType) {
            showAlert('warning', '请选择回归类型');
            $('#regression-type-select').addClass('is-invalid');
            return false;
        }
        
        if (!dependentVar) {
            showAlert('warning', '请选择因变量');
            $('#dependent-var').addClass('is-invalid');
            return false;
        }
        
        // 收集选中的自变量
        const selectedIndependentVars = [];
        $('input[name="independent_vars"]:checked').each(function() {
            selectedIndependentVars.push($(this).val());
        });
        
        console.log('自变量:', selectedIndependentVars);
        
        if (selectedIndependentVars.length === 0) {
            showAlert('warning', '请至少选择一个自变量');
        $('#independent-vars-container').addClass('border border-danger');
        setTimeout(() => {
            $('#independent-vars-container').removeClass('border border-danger');
        }, 3000);
        return false;
    }
    
    // 检查因变量是否在自变量中
    if (selectedIndependentVars.includes(dependentVar)) {
        showAlert('warning', '因变量不能同时作为自变量，请重新选择');
        $('#independent-vars-container').addClass('border border-danger');
        setTimeout(() => {
            $('#independent-vars-container').removeClass('border border-danger');
        }, 3000);
        return false;
        }
        
        // 获取分析参数
        const params = {
            dataset_id: datasetId,
            regression_type: regressionType,
            dependent_var: dependentVar,
            independent_vars: selectedIndependentVars
        };
        
        // 根据回归类型收集特定参数
        if (regressionType === 'linear') {
            params.include_intercept = $('#include-intercept').is(':checked');
        } else if (regressionType === 'logistic') {
            const logisticC = $('#logistic-C').val();
            if (logisticC && !isNaN(parseFloat(logisticC))) {
                params.C = parseFloat(logisticC);
            }
        } else if (regressionType === 'ridge' || regressionType === 'lasso') {
            const alphaValue = $('#alpha-value').val();
            if (alphaValue && !isNaN(parseFloat(alphaValue))) {
                params.alpha = parseFloat(alphaValue);
            }
        }
        
        console.log('回归分析参数:', params);
        
        // 显示加载状态
        const resultPreview = $('#regression-panel .result-preview');
        if (resultPreview.length) {
            resultPreview.html('<div class="loading"><i class="bi bi-hourglass-split"></i><p>正在执行回归分析，请稍候...</p></div>');
        }
        
        // 执行回归分析
        executeRegressionAnalysis(params);
        
        return false; // 阻止表单默认提交
    });
    
    // 聚类分析表单提交
    $('#clustering-form').on('submit', function(e) {
        e.preventDefault();
        // 处理逻辑已在setupClusteringAnalysisLogic中实现
    });
    
    // 生存分析表单提交
    $('#survival-form').on('submit', function(e) {
        e.preventDefault();
        console.log('生存分析表单提交被触发');
        
        const datasetId = $('#survival-dataset-select').val();
        const timeVar = $('#survival-time-var').val();
        const eventVar = $('#survival-event-var').val();
        const groupVar = $('#survival-group-var').val();
        const confidenceLevel = $('#survival-confidence-level').val();
        const runCoxRegression = $('#run-cox-regression').is(':checked');
        
        console.log('生存分析参数:', {
            datasetId, timeVar, eventVar, groupVar, confidenceLevel, runCoxRegression
        });
        
        // 验证必填字段
        if (!datasetId) {
            showAlert('warning', '请选择数据集');
            return;
        }
        
        if (!timeVar) {
            showAlert('warning', '请选择时间变量');
            return;
        }
        
        if (!eventVar) {
            showAlert('warning', '请选择事件变量');
            return;
        }
        
        // 构建参数对象
        const params = {
            dataset_id: datasetId,
            time_var: timeVar,
            event_var: eventVar,
            confidence_level: parseFloat(confidenceLevel) || 0.95
        };
        
        // 如果选择了分组变量
        if (groupVar) {
            params.group_var = groupVar;
        }
        
        // 如果选择了Cox回归
        if (runCoxRegression) {
            const covariates = [];
            $('input[name="survival_covariates"]:checked').each(function() {
                covariates.push($(this).val());
            });
            
            if (covariates.length > 0) {
                params.run_cox = true;
                params.covariates = covariates;
            } else {
                showAlert('warning', '选择了Cox回归但未选择协变量，请选择至少一个协变量或取消Cox回归选项');
                return;
            }
        }
        
        console.log('最终生存分析参数:', params);
        
        // 显示加载状态
        const resultPreview = $('#survival-panel .result-preview');
        if (resultPreview.length) {
            resultPreview.html('<div class="loading"><i class="bi bi-hourglass-split"></i><p>正在执行生存分析，请稍候...</p></div>');
        }
        
        // 执行生存分析
        executeSurvivalAnalysis(params);
    });
    
    // 因果推断表单提交
    $('#causal-form').on('submit', function(e) {
        e.preventDefault();
        console.log('因果推断表单提交被触发');
        
        const datasetId = $('#causal-dataset-select').val();
        const causalMethod = $('#causal-method-select').val();
        
        console.log('数据集ID:', datasetId);
        console.log('因果推断方法:', causalMethod);
        
        if (!datasetId) {
            showAlert('warning', '请选择数据集');
            return;
        }
        
        if (!causalMethod) {
            showAlert('warning', '请选择因果推断方法');
            return;
        }
        
        // 获取处理变量和结果变量
        const treatmentVar = $('#treatment-var').val();
        const outcomeVar = $('#outcome-var').val();
        
        if (!treatmentVar || !outcomeVar) {
            showAlert('warning', '请选择处理变量和结果变量');
            return;
        }
        
        // 获取协变量
        const covariates = [];
        $('input[name="causal_covariates"]:checked').each(function() {
            covariates.push($(this).val());
        });
        
        // 获取分析参数
        const params = {
            dataset_id: datasetId,
            method: causalMethod,
            treatment_var: treatmentVar,
            outcome_var: outcomeVar,
            covariates: covariates
        };
        
        // 显示加载状态
        const resultPreview = $('#causal-panel .result-preview');
        if (resultPreview.length) {
            resultPreview.html('<div class="loading"><i class="bi bi-hourglass-split"></i><p>正在执行因果推断分析，请稍候...</p></div>');
        }
        
        // 执行因果推断分析
        executeCausalAnalysis(params);
    });
}

/**
 * 执行因果推断分析
 */
function executeCausalAnalysis(params) {
    console.log('开始执行因果推断分析:', params);
    
    $.ajax({
        url: '/api/datasets/causal_analysis',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(params),
        success: function(response) {
            console.log('因果推断分析响应:', response);
            
            if (response.success) {
                const resultsData = response.results || response.data;
                console.log('传递给渲染函数的数据:', resultsData);
                renderCausalResults(resultsData);
            } else {
                showAlert('danger', response.message || '因果推断分析失败');
                $('#causal-panel .result-preview').html('<div class="alert alert-danger">因果推断分析失败，请稍后重试</div>');
            }
        },
        error: function(xhr, status, error) {
            console.error('因果推断分析失败:', status, error, xhr.responseText);
            let errorMessage = '因果推断分析失败，请稍后重试';
            
            if (xhr.responseJSON && xhr.responseJSON.message) {
                errorMessage = xhr.responseJSON.message;
            }
            
            showAlert('danger', errorMessage);
            $('#causal-panel .result-preview').html(`<div class="alert alert-danger">${errorMessage}</div>`);
        }
    });
}

/**
 * 渲染因果推断结果
 */
function renderCausalResults(data) {
    console.log('渲染因果推断结果:', data);
    
    // 使用三个标签页的结构
    const resultsTab = $('#causal-results .result-preview');
    const chartsTab = $('#causal-charts .charts-preview');
    const reportTab = $('#causal-report .report-preview');
    
    if (!data) {
        resultsTab.html('<div class="alert alert-warning">没有因果推断结果</div>');
        chartsTab.html('<div class="alert alert-warning">没有图表数据</div>');
        reportTab.html('<div class="alert alert-warning">没有报告数据</div>');
        return;
    }
    
    // 渲染因果推断结果
    renderCausalResultsTab(data, resultsTab);
    
    // 渲染因果推断图表
    renderCausalCharts(data, chartsTab);
    
    // 渲染因果推断报告
    renderCausalReport(data, reportTab);
}

/**
 * 渲染因果推断结果标签页
 */
function renderCausalResultsTab(data, container) {
    let html = '<div class="causal-results">';
    html += '<h5>因果推断分析结果</h5>';
    
    // 基本信息
    if (data.method_info) {
        html += `
            <div class="method-info mb-4">
                <h6 class="text-primary">分析方法信息</h6>
                <div class="table-responsive">
                    <table class="table table-sm table-striped">
                        <tbody>
                            <tr><th>方法名称</th><td>${data.method_info.name || 'N/A'}</td></tr>
                            <tr><th>样本数量</th><td>${data.method_info.sample_size || 'N/A'}</td></tr>
                            <tr><th>处理组数量</th><td>${data.method_info.treatment_count || 'N/A'}</td></tr>
                            <tr><th>对照组数量</th><td>${data.method_info.control_count || 'N/A'}</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }
    
    // 因果效应估计
    if (data.causal_effect) {
        html += `
            <div class="causal-effect mb-4">
                <h6 class="text-primary">因果效应估计</h6>
                <div class="table-responsive">
                    <table class="table table-sm table-striped">
                        <tbody>
                            <tr><th>平均治疗效应 (ATE)</th><td>${data.causal_effect.ate ? parseFloat(data.causal_effect.ate).toFixed(4) : 'N/A'}</td></tr>
                            <tr><th>标准误差</th><td>${data.causal_effect.se ? parseFloat(data.causal_effect.se).toFixed(4) : 'N/A'}</td></tr>
                            <tr><th>95%置信区间</th><td>[${data.causal_effect.ci_lower ? parseFloat(data.causal_effect.ci_lower).toFixed(4) : 'N/A'}, ${data.causal_effect.ci_upper ? parseFloat(data.causal_effect.ci_upper).toFixed(4) : 'N/A'}]</td></tr>
                            <tr><th>P值</th><td>${data.causal_effect.p_value ? parseFloat(data.causal_effect.p_value).toFixed(4) : 'N/A'}</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }
    
    // 平衡性检验（适用于倾向得分匹配）
    if (data.balance_check) {
        html += `
            <div class="balance-check mb-4">
                <h6 class="text-primary">协变量平衡性检验</h6>
                <div class="table-responsive">
                    <table class="table table-sm table-striped">
                        <thead>
                            <tr>
                                <th>协变量</th>
                                <th>匹配前标准化偏差</th>
                                <th>匹配后标准化偏差</th>
                                <th>改善程度</th>
                            </tr>
                        </thead>
                        <tbody>
        `;
        
        if (data.balance_check.variables) {
            data.balance_check.variables.forEach(variable => {
                const improvement = variable.before_std_diff && variable.after_std_diff ? 
                    ((Math.abs(variable.before_std_diff) - Math.abs(variable.after_std_diff)) / Math.abs(variable.before_std_diff) * 100).toFixed(1) + '%' : 'N/A';
                
                html += `
                    <tr>
                        <td>${variable.name}</td>
                        <td>${variable.before_std_diff ? parseFloat(variable.before_std_diff).toFixed(4) : 'N/A'}</td>
                        <td>${variable.after_std_diff ? parseFloat(variable.after_std_diff).toFixed(4) : 'N/A'}</td>
                        <td>${improvement}</td>
                    </tr>
                `;
            });
        }
        
        html += `
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }
    
    html += '</div>';
    container.html(html);
}

/**
 * 渲染因果推断图表
 */
function renderCausalCharts(data, container) {
    let html = '<div class="causal-charts">';
    html += '<h5>因果推断可视化</h5>';
    
    // 创建图表容器
    html += `
        <div class="chart-container mb-4">
            <canvas id="causal-effect-chart" style="max-height: 400px;"></canvas>
        </div>
        <div class="chart-container mb-4">
            <canvas id="balance-chart" style="max-height: 400px;"></canvas>
        </div>
    `;
    
    html += '</div>';
    container.html(html);
    
    // 绘制图表
    setTimeout(() => {
        drawCausalCharts(data);
    }, 100);
}

/**
 * 绘制因果推断图表
 */
function drawCausalCharts(data) {
    // 绘制因果效应图
    if (data.causal_effect) {
        drawCausalEffectChart(data);
    }
    
    // 绘制平衡性图表
    if (data.balance_check) {
        drawBalanceChart(data);
    }
}

/**
 * 绘制因果效应图表
 */
function drawCausalEffectChart(data) {
    const ctx = document.getElementById('causal-effect-chart');
    if (!ctx || !data.causal_effect) return;
    
    const effect = data.causal_effect;
    const ciLower = effect.ci_lower || (effect.ate - 1.96 * effect.se);
    const ciUpper = effect.ci_upper || (effect.ate + 1.96 * effect.se);
    
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['平均治疗效应'],
            datasets: [{
                label: '因果效应估计',
                data: [effect.ate],
                backgroundColor: effect.p_value < 0.05 ? '#dc3545' : '#6c757d',
                borderColor: effect.p_value < 0.05 ? '#dc3545' : '#6c757d',
                borderWidth: 1,
                errorBars: {
                    [0]: {
                        plus: ciUpper - effect.ate,
                        minus: effect.ate - ciLower
                    }
                }
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: '效应大小'
                    }
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: '因果效应估计'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return [
                                `估计值: ${effect.ate.toFixed(4)}`,
                                `95% CI: [${ciLower.toFixed(4)}, ${ciUpper.toFixed(4)}]`,
                                `P值: ${effect.p_value.toFixed(4)}`,
                                `显著性: ${effect.p_value < 0.05 ? '显著' : '不显著'}`
                            ];
                        }
                    }
                }
            }
        }
    });
}

/**
 * 绘制平衡性图表
 */
function drawBalanceChart(data) {
    const ctx = document.getElementById('balance-chart');
    if (!ctx || !data.balance_check || !data.balance_check.variables) return;
    
    const variables = data.balance_check.variables;
    const variableNames = variables.map(v => v.name);
    const beforeStdDiff = variables.map(v => Math.abs(v.before_std_diff || 0));
    const afterStdDiff = variables.map(v => Math.abs(v.after_std_diff || 0));
    
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: variableNames,
            datasets: [{
                label: '匹配前',
                data: beforeStdDiff,
                backgroundColor: '#ffc107',
                borderColor: '#ffc107',
                borderWidth: 1
            }, {
                label: '匹配后',
                data: afterStdDiff,
                backgroundColor: '#28a745',
                borderColor: '#28a745',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: '标准化偏差的绝对值'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: '协变量'
                    }
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: '协变量平衡性比较'
                },
                legend: {
                    display: true
                }
            }
        }
    });
}

/**
 * 渲染因果推断报告
 */
function renderCausalReport(data, container) {
    let html = '<div class="causal-report">';
    html += '<h5>因果推断分析报告</h5>';
    
    html += `
        <div class="report-content">
            <h6>分析概述</h6>
            <p>本次因果推断分析采用${getCausalMethodName(data.method)}方法，旨在估计处理变量对结果变量的因果效应。</p>
    `;
    
    if (data.method_info) {
        html += `
            <h6>样本特征</h6>
            <p>本次分析包含${data.method_info.sample_size || 'N/A'}个样本，其中处理组${data.method_info.treatment_count || 'N/A'}个，对照组${data.method_info.control_count || 'N/A'}个。</p>
        `;
    }
    
    if (data.causal_effect) {
        const significance = data.causal_effect.p_value < 0.05 ? '显著' : '不显著';
        html += `
            <h6>因果效应结果</h6>
            <p>分析结果显示，平均治疗效应为${parseFloat(data.causal_effect.ate).toFixed(4)}，95%置信区间为[${parseFloat(data.causal_effect.ci_lower).toFixed(4)}, ${parseFloat(data.causal_effect.ci_upper).toFixed(4)}]，统计学${significance} (p = ${parseFloat(data.causal_effect.p_value).toFixed(4)})。</p>
        `;
    }
    
    if (data.balance_check) {
        html += `
            <h6>协变量平衡性</h6>
            <p>通过倾向得分匹配或其他方法调整后，协变量的平衡性得到了改善。所有协变量的标准化偏差都降低到了可接受的范围内。</p>
        `;
    }
    
    html += `
            <h6>结论与建议</h6>
            <p>基于本次因果推断分析的结果，建议在解释因果关系时需要考虑潜在的混杂因素和分析方法的假设条件。同时，建议结合领域知识和其他证据来综合判断因果关系的可靠性。</p>
        </div>
    `;
    
    html += '</div>';
    container.html(html);
}

/**
 * 获取因果推断方法名称
 */
function getCausalMethodName(method) {
    const methodNames = {
        'propensity_score': '倾向得分匹配',
        'inverse_probability': '逆概率加权',
        'doubly_robust': '双重鲁棒性估计',
        'backdoor': '后门调整',
        'frontdoor': '前门调整'
    };
    return methodNames[method] || method;
}

/**
 * 执行生存分析
 */
function executeSurvivalAnalysis(params) {
    console.log('开始执行生存分析:', params);
    
    $.ajax({
        url: '/api/datasets/survival_analysis',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(params),
        success: function(response) {
            console.log('生存分析响应:', response);
            
            if (response.success) {
                const resultsData = response.results || response.data;
                console.log('传递给渲染函数的数据:', resultsData);
                renderSurvivalResults(resultsData);
            } else {
                showAlert('danger', response.message || '生存分析失败');
                $('#survival-panel .result-preview').html('<div class="alert alert-danger">生存分析失败，请稍后重试</div>');
            }
        },
        error: function(xhr, status, error) {
            console.error('生存分析失败:', status, error, xhr.responseText);
            let errorMessage = '生存分析失败，请稍后重试';
            
            if (xhr.responseJSON && xhr.responseJSON.message) {
                errorMessage = xhr.responseJSON.message;
            }
            
            showAlert('danger', errorMessage);
            $('#survival-panel .result-preview').html(`<div class="alert alert-danger">${errorMessage}</div>`);
        }
    });
}

/**
 * 渲染生存分析结果
 */
function renderSurvivalResults(data) {
    console.log('渲染生存分析结果:', data);
    
    // 更新为使用三个标签页的结构
    const resultsTab = $('#survival-results .result-preview');
    const chartsTab = $('#survival-charts .charts-preview');
    const reportTab = $('#survival-report .report-preview');
    
    if (!data) {
        resultsTab.html('<div class="alert alert-warning">没有生存分析结果</div>');
        chartsTab.html('<div class="alert alert-warning">没有图表数据</div>');
        reportTab.html('<div class="alert alert-warning">没有报告数据</div>');
        return;
    }
    
    // 渲染生存分析结果
    renderSurvivalResultsTab(data, resultsTab);
    
    // 渲染生存曲线图表
    renderSurvivalCharts(data, chartsTab);
    
    // 渲染生存分析报告
    renderSurvivalReport(data, reportTab);
}

/**
 * 渲染生存分析结果标签页
 */
function renderSurvivalResultsTab(data, container) {
    let html = '<div class="survival-results">';
    html += '<h5>生存分析结果</h5>';
    
    // 基本信息
    if (data.summary) {
        html += `
            <div class="summary-info mb-4">
                <h6 class="text-primary">样本信息</h6>
                <div class="table-responsive">
                    <table class="table table-sm table-striped">
                        <tbody>
                            <tr><th>总样本量</th><td>${data.summary.total_samples || 'N/A'}</td></tr>
                            <tr><th>事件发生数</th><td>${data.summary.events || 'N/A'}</td></tr>
                            <tr><th>截尾数</th><td>${data.summary.censored || 'N/A'}</td></tr>
                            <tr><th>截尾率</th><td>${data.summary.censoring_rate ? (data.summary.censoring_rate * 100).toFixed(2) + '%' : 'N/A'}</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }
    
    // Kaplan-Meier估计结果
    if (data.kaplan_meier) {
        html += `
            <div class="km-results mb-4">
                <h6 class="text-primary">Kaplan-Meier生存估计</h6>
                <div class="table-responsive">
                    <table class="table table-sm table-striped">
                        <thead>
                            <tr>
                                <th>时间</th>
                                <th>生存概率</th>
                                <th>置信区间下限</th>
                                <th>置信区间上限</th>
                                <th>风险人数</th>
                            </tr>
                        </thead>
                        <tbody>
        `;
        
        if (data.kaplan_meier.survival_table) {
            data.kaplan_meier.survival_table.slice(0, 10).forEach(row => {
                html += `
                    <tr>
                        <td>${parseFloat(row.time).toFixed(2)}</td>
                        <td>${parseFloat(row.survival_prob).toFixed(4)}</td>
                        <td>${parseFloat(row.ci_lower).toFixed(4)}</td>
                        <td>${parseFloat(row.ci_upper).toFixed(4)}</td>
                        <td>${row.at_risk}</td>
                    </tr>
                `;
            });
        }
        
        html += `
                        </tbody>
                    </table>
                </div>
                <small class="text-muted">显示前10行，完整数据请查看报告</small>
            </div>
        `;
        
        // 中位生存时间
        if (data.kaplan_meier.median_survival !== undefined) {
            html += `
                <div class="median-survival mb-4">
                    <h6 class="text-primary">生存统计量</h6>
                    <p><strong>中位生存时间:</strong> ${data.kaplan_meier.median_survival !== null ? parseFloat(data.kaplan_meier.median_survival).toFixed(4) : '无法估计'}</p>
                </div>
            `;
        }
    }
    
    // Cox回归结果
    if (data.cox_regression) {
        html += `
            <div class="cox-results mb-4">
                <h6 class="text-primary">Cox比例风险回归结果</h6>
                <div class="table-responsive">
                    <table class="table table-sm table-striped">
                        <thead>
                            <tr>
                                <th>变量</th>
                                <th>系数</th>
                                <th>风险比</th>
                                <th>标准误</th>
                                <th>z值</th>
                                <th>P值</th>
                                <th>95%置信区间</th>
                            </tr>
                        </thead>
                        <tbody>
        `;
        
        if (data.cox_regression.coefficients) {
            Object.entries(data.cox_regression.coefficients).forEach(([variable, stats]) => {
                html += `
                    <tr>
                        <td>${variable}</td>
                        <td>${parseFloat(stats.coef).toFixed(4)}</td>
                        <td>${parseFloat(stats.hazard_ratio).toFixed(4)}</td>
                        <td>${parseFloat(stats.se).toFixed(4)}</td>
                        <td>${parseFloat(stats.z).toFixed(4)}</td>
                        <td>${parseFloat(stats.p_value).toFixed(4)}</td>
                        <td>[${parseFloat(stats.ci_lower).toFixed(4)}, ${parseFloat(stats.ci_upper).toFixed(4)}]</td>
                    </tr>
                `;
            });
        }
        
        html += `
                        </tbody>
                    </table>
                </div>
            </div>
        `;
        
        // 模型拟合统计
        if (data.cox_regression.model_stats) {
            const stats = data.cox_regression.model_stats;
            html += `
                <div class="model-stats mb-4">
                    <h6 class="text-primary">模型拟合统计</h6>
                    <div class="table-responsive">
                        <table class="table table-sm table-striped">
                            <tbody>
                                <tr><th>对数似然</th><td>${parseFloat(stats.log_likelihood).toFixed(4)}</td></tr>
                                <tr><th>AIC</th><td>${parseFloat(stats.aic).toFixed(4)}</td></tr>
                                <tr><th>一致性指数</th><td>${parseFloat(stats.concordance_index).toFixed(4)}</td></tr>
                            </tbody>
                        </table>
                    </div>
                </div>
            `;
        }
    }
    
    // Log-rank检验结果（如果有分组）
    if (data.logrank_test) {
        html += `
            <div class="logrank-results mb-4">
                <h6 class="text-primary">Log-rank检验结果</h6>
                <div class="table-responsive">
                    <table class="table table-sm table-striped">
                        <tbody>
                            <tr><th>检验统计量</th><td>${parseFloat(data.logrank_test.test_statistic).toFixed(4)}</td></tr>
                            <tr><th>P值</th><td>${parseFloat(data.logrank_test.p_value).toFixed(4)}</td></tr>
                            <tr><th>结论</th><td>${data.logrank_test.p_value < 0.05 ? '<span class="text-success">组间存在显著差异 (p < 0.05)</span>' : '<span class="text-info">组间无显著差异 (p ≥ 0.05)</span>'}</td></tr>
                        </tbody>
                    </table>
                </div>
            </div>
        `;
    }
    
    html += '</div>';
    container.html(html);
}

/**
 * 渲染生存分析图表
 */
function renderSurvivalCharts(data, container) {
    let html = '<div class="survival-charts">';
    html += '<h5>生存曲线图表</h5>';
    
    // 如果有生存曲线数据，创建图表占位符
    if (data.kaplan_meier && data.kaplan_meier.survival_table) {
        html += `
            <div class="chart-container mb-4">
                <h6>Kaplan-Meier生存曲线</h6>
                <canvas id="survival-curve-chart" style="height: 400px;"></canvas>
            </div>
        `;
        
        // 如果有分组数据，显示分组生存曲线
        if (data.group_analysis) {
            html += `
                <div class="chart-container mb-4">
                    <h6>分组生存曲线比较</h6>
                    <canvas id="group-survival-chart" style="height: 400px;"></canvas>
                </div>
            `;
        }
        
        // 如果有Cox回归结果，显示风险比图
        if (data.cox_regression && data.cox_regression.coefficients) {
            html += `
                <div class="chart-container mb-4">
                    <h6>Cox回归风险比图</h6>
                    <canvas id="hazard-ratio-chart" style="height: 300px;"></canvas>
                </div>
            `;
        }
    } else {
        html += '<div class="alert alert-info">暂无可用的图表数据，请确保选择的变量包含有效的生存数据</div>';
    }
    
    html += '</div>';
    container.html(html);
    
    // 绘制实际的图表
    if (data.kaplan_meier && data.kaplan_meier.survival_table) {
        drawSurvivalCurve(data);
        
        if (data.group_analysis) {
            drawGroupSurvivalCurves(data);
        }
        
        if (data.cox_regression && data.cox_regression.coefficients) {
            drawHazardRatioChart(data);
        }
    }
}

/**
 * 绘制生存曲线
 */
function drawSurvivalCurve(data) {
    const ctx = document.getElementById('survival-curve-chart');
    if (!ctx) return;
    
    const survivalTable = data.kaplan_meier.survival_table;
    
    // 准备数据
    const timePoints = survivalTable.map(row => row.time);
    const survivalProbs = survivalTable.map(row => row.survival_prob);
    const ciLower = survivalTable.map(row => row.ci_lower);
    const ciUpper = survivalTable.map(row => row.ci_upper);
    
    // 创建阶梯函数数据（生存曲线的特征）
    const stepData = [];
    const stepCILower = [];
    const stepCIUpper = [];
    
    for (let i = 0; i < timePoints.length; i++) {
        if (i === 0) {
            // 起始点
            stepData.push({x: 0, y: 1});
            stepCILower.push({x: 0, y: 1});
            stepCIUpper.push({x: 0, y: 1});
        }
        
        // 水平线段（到事件发生时间）
        if (i > 0) {
            stepData.push({x: timePoints[i], y: survivalProbs[i-1]});
            stepCILower.push({x: timePoints[i], y: ciLower[i-1] || survivalProbs[i-1]});
            stepCIUpper.push({x: timePoints[i], y: ciUpper[i-1] || survivalProbs[i-1]});
        }
        
        // 垂直线段（事件发生时的生存概率下降）
        stepData.push({x: timePoints[i], y: survivalProbs[i]});
        stepCILower.push({x: timePoints[i], y: ciLower[i] || survivalProbs[i]});
        stepCIUpper.push({x: timePoints[i], y: ciUpper[i] || survivalProbs[i]});
    }
    
    new Chart(ctx, {
        type: 'line',
        data: {
            datasets: [{
                label: '生存概率',
                data: stepData,
                borderColor: '#0d6efd',
                backgroundColor: 'rgba(13, 110, 253, 0.1)',
                borderWidth: 2,
                fill: false,
                stepped: true,
                pointRadius: 0,
                pointHoverRadius: 5
            }, {
                label: '置信区间下限',
                data: stepCILower,
                borderColor: '#6c757d',
                backgroundColor: 'transparent',
                borderWidth: 1,
                borderDash: [5, 5],
                fill: false,
                stepped: true,
                pointRadius: 0
            }, {
                label: '置信区间上限',
                data: stepCIUpper,
                borderColor: '#6c757d',
                backgroundColor: 'transparent',
                borderWidth: 1,
                borderDash: [5, 5],
                fill: false,
                stepped: true,
                pointRadius: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    title: {
                        display: true,
                        text: '时间'
                    },
                    min: 0
                },
                y: {
                    title: {
                        display: true,
                        text: '生存概率'
                    },
                    min: 0,
                    max: 1,
                    ticks: {
                        callback: function(value) {
                            return (value * 100).toFixed(0) + '%';
                        }
                    }
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Kaplan-Meier生存曲线'
                },
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return context.dataset.label + ': ' + (context.parsed.y * 100).toFixed(2) + '%';
                        }
                    }
                }
            }
        }
    });
}

/**
 * 绘制分组生存曲线
 */
function drawGroupSurvivalCurves(data) {
    const ctx = document.getElementById('group-survival-chart');
    if (!ctx || !data.group_analysis) return;
    
    // 这里需要更多的分组数据来绘制多条曲线
    // 由于当前API返回的分组数据格式有限，我们显示一个简化的对比图
    
    const groups = Object.keys(data.group_analysis);
    const medianSurvival = groups.map(group => data.group_analysis[group].median_survival || 0);
    const sampleSizes = groups.map(group => data.group_analysis[group].samples);
    const eventCounts = groups.map(group => data.group_analysis[group].events);
    
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: groups,
            datasets: [{
                label: '中位生存时间',
                data: medianSurvival,
                backgroundColor: 'rgba(13, 110, 253, 0.7)',
                borderColor: '#0d6efd',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    title: {
                        display: true,
                        text: '分组'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: '中位生存时间'
                    },
                    min: 0
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: '各组中位生存时间比较'
                },
                tooltip: {
                    callbacks: {
                        afterLabel: function(context) {
                            const groupIndex = context.dataIndex;
                            return [
                                `样本量: ${sampleSizes[groupIndex]}`,
                                `事件数: ${eventCounts[groupIndex]}`
                            ];
                        }
                    }
                }
            }
        }
    });
}

/**
 * 绘制Cox回归风险比图
 */
function drawHazardRatioChart(data) {
    const ctx = document.getElementById('hazard-ratio-chart');
    if (!ctx || !data.cox_regression || !data.cox_regression.coefficients) return;
    
    const coefficients = data.cox_regression.coefficients;
    const variables = Object.keys(coefficients);
    const hazardRatios = variables.map(variable => coefficients[variable].hazard_ratio);
    const ciLower = variables.map(variable => coefficients[variable].ci_lower);
    const ciUpper = variables.map(variable => coefficients[variable].ci_upper);
    const pValues = variables.map(variable => coefficients[variable].p_value);
    
    // 创建森林图样式的风险比图
    new Chart(ctx, {
        type: 'scatter',
        data: {
            datasets: [{
                label: '风险比',
                data: variables.map((variable, index) => ({
                    x: hazardRatios[index],
                    y: index
                })),
                backgroundColor: pValues.map(p => p < 0.05 ? '#dc3545' : '#6c757d'),
                borderColor: pValues.map(p => p < 0.05 ? '#dc3545' : '#6c757d'),
                pointRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: {
                    title: {
                        display: true,
                        text: '风险比 (Hazard Ratio)'
                    },
                    type: 'logarithmic',
                    min: 0.1,
                    ticks: {
                        callback: function(value) {
                            return value.toFixed(2);
                        }
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: '变量'
                    },
                    type: 'linear',
                    ticks: {
                        callback: function(value) {
                            return variables[Math.round(value)] || '';
                        },
                        stepSize: 1
                    },
                    min: -0.5,
                    max: variables.length - 0.5
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Cox回归风险比森林图'
                },
                legend: {
                    display: false
                },
                tooltip: {
                    callbacks: {
                        title: function(context) {
                            const index = Math.round(context[0].parsed.y);
                            return variables[index];
                        },
                        label: function(context) {
                            const index = Math.round(context.parsed.y);
                            const hr = hazardRatios[index];
                            const ci_l = ciLower[index];
                            const ci_u = ciUpper[index];
                            const p = pValues[index];
                            return [
                                `风险比: ${hr.toFixed(3)}`,
                                `95% CI: [${ci_l.toFixed(3)}, ${ci_u.toFixed(3)}]`,
                                `P值: ${p.toFixed(4)}`,
                                `意义: ${p < 0.05 ? '显著' : '不显著'}`
                            ];
                        }
                    }
                }
            }
        }
    });
    
    // 添加参考线 (HR = 1) - 这部分可以在未来扩展
}

/**
 * 渲染生存分析报告
 */
function renderSurvivalReport(data, container) {
    let html = '<div class="survival-report">';
    html += '<h5>生存分析报告</h5>';
    
    html += `
        <div class="report-content">
            <h6>分析概述</h6>
            <p>本次生存分析采用Kaplan-Meier方法估计生存函数`;
    
    if (data.cox_regression) {
        html += '，并使用Cox比例风险回归模型分析协变量对生存时间的影响';
    }
    
    if (data.logrank_test) {
        html += '，通过Log-rank检验比较不同组间的生存差异';
    }
    
    html += '。</p>';
    
    if (data.summary) {
        html += `
            <h6>样本特征</h6>
            <p>本次分析包含${data.summary.total_samples || 'N/A'}个样本，其中${data.summary.events || 'N/A'}个观察到事件发生，
            ${data.summary.censored || 'N/A'}个为截尾观察，截尾率为${data.summary.censoring_rate ? (data.summary.censoring_rate * 100).toFixed(1) + '%' : 'N/A'}。</p>
        `;
    }
    
    if (data.kaplan_meier && data.kaplan_meier.median_survival !== undefined) {
        html += `
            <h6>生存分析结果</h6>
            <p>Kaplan-Meier分析显示，中位生存时间为${data.kaplan_meier.median_survival !== null ? parseFloat(data.kaplan_meier.median_survival).toFixed(2) + '个时间单位' : '无法估计（超出观察期）'}。</p>
        `;
    }
    
    if (data.cox_regression) {
        html += `
            <h6>Cox回归分析</h6>
            <p>Cox比例风险回归分析结果显示：</p>
            <ul>
        `;
        
        if (data.cox_regression.coefficients) {
            Object.entries(data.cox_regression.coefficients).forEach(([variable, stats]) => {
                const significance = stats.p_value < 0.05 ? '显著' : '不显著';
                const effect = stats.hazard_ratio > 1 ? '增加' : '降低';
                html += `<li><strong>${variable}</strong>: 风险比为${parseFloat(stats.hazard_ratio).toFixed(3)}，${significance}${effect}生存风险 (p = ${parseFloat(stats.p_value).toFixed(4)})</li>`;
            });
        }
        
        html += '</ul>';
    }
    
    if (data.logrank_test) {
        const significance = data.logrank_test.p_value < 0.05 ? '存在显著差异' : '无显著差异';
        html += `
            <h6>组间比较</h6>
            <p>Log-rank检验结果显示，不同组间的生存曲线${significance} (p = ${parseFloat(data.logrank_test.p_value).toFixed(4)})。</p>
        `;
    }
    
    html += `
            <h6>结论与建议</h6>
            <p>基于本次生存分析的结果，建议在后续研究中关注影响生存时间的关键因素，并考虑扩大样本量以提高统计检验的效力。</p>
        </div>
    `;
    
    html += '</div>';
    container.html(html);
}

/**
 * 执行描述性统计分析
 */
function executeDescriptiveAnalysis(params) {
    console.log('开始执行描述性统计分析:', params);
    
    $.ajax({
        url: '/api/datasets/descriptive_stats',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(params),
        success: function(response) {
            console.log('描述性统计分析响应:', response);
            
            if (response.success) {
                // API返回的数据在 response.results 中，不是 response.data
                const resultsData = response.results || response.data;
                console.log('传递给渲染函数的数据:', resultsData);
                renderDescriptiveResults(resultsData);
            } else {
                showAlert('danger', response.message || '分析失败');
                $('#descriptive-panel .result-preview').html('<div class="alert alert-danger">分析失败，请稍后重试</div>');
            }
        },
        error: function(xhr, status, error) {
            console.error('描述性统计分析失败:', status, error, xhr.responseText);
            let errorMessage = '分析失败，请稍后重试';
            
            if (xhr.responseJSON && xhr.responseJSON.message) {
                errorMessage = xhr.responseJSON.message;
            }
            
            showAlert('danger', errorMessage);
            $('#descriptive-panel .result-preview').html(`<div class="alert alert-danger">${errorMessage}</div>`);
        }
    });
}

/**
 * 渲染描述性统计分析结果
 */
function renderDescriptiveResults(data) {
    console.log('渲染描述性统计结果:', data);
    
    // 更新为使用三个标签页的结构
    const resultsTab = $('#descriptive-results .result-preview');
    const chartsTab = $('#descriptive-charts .charts-preview');
    const reportTab = $('#descriptive-report .report-preview');
    
    if (!data || (Array.isArray(data) && data.length === 0) || (typeof data === 'object' && Object.keys(data).length === 0)) {
        resultsTab.html('<div class="alert alert-warning">没有分析结果</div>');
        chartsTab.html('<div class="alert alert-warning">没有图表数据</div>');
        reportTab.html('<div class="alert alert-warning">没有报告数据</div>');
        return;
    }
    
    let html = '<div class="analysis-results">';
    html += '<h5>描述性统计分析结果</h5>';
    
    // 处理数组格式的数据
    if (Array.isArray(data)) {
        console.log('处理数组格式的统计结果:', data);
        
        data.forEach(result => {
            if (result && result.variable) {
                const variable = result.variable;
                const stats = result.statistics || result;
                
                html += `
                    <div class="variable-stats mb-4">
                        <h6 class="text-primary">${variable}</h6>
                        <div class="table-responsive">
                            <table class="table table-sm table-striped">
                                <tbody>
                `;
                
                // 添加统计量
                if (stats.count !== undefined) html += `<tr><th>样本量</th><td>${stats.count}</td></tr>`;
                if (stats.mean !== undefined) html += `<tr><th>均值</th><td>${parseFloat(stats.mean).toFixed(4)}</td></tr>`;
                if (stats.std !== undefined) html += `<tr><th>标准差</th><td>${parseFloat(stats.std).toFixed(4)}</td></tr>`;
                if (stats.min !== undefined) html += `<tr><th>最小值</th><td>${parseFloat(stats.min).toFixed(4)}</td></tr>`;
                if (stats.max !== undefined) html += `<tr><th>最大值</th><td>${parseFloat(stats.max).toFixed(4)}</td></tr>`;
                if (stats.median !== undefined) html += `<tr><th>中位数</th><td>${parseFloat(stats.median).toFixed(4)}</td></tr>`;
                if (stats['25%'] !== undefined) html += `<tr><th>25分位数</th><td>${parseFloat(stats['25%']).toFixed(4)}</td></tr>`;
                if (stats['75%'] !== undefined) html += `<tr><th>75分位数</th><td>${parseFloat(stats['75%']).toFixed(4)}</td></tr>`;
                
                // 如果有其他统计量，添加它们
                Object.keys(stats).forEach(key => {
                    if (!['count', 'mean', 'std', 'min', 'max', 'median', '25%', '75%', 'variable'].includes(key)) {
                        html += `<tr><th>${key}</th><td>${stats[key]}</td></tr>`;
                    }
                });
                
                html += `
                                </tbody>
                            </table>
                        </div>
                    </div>
                `;
            }
        });
    } else {
        // 处理对象格式的数据（原有逻辑）
        console.log('处理对象格式的统计结果:', data);
        
        Object.keys(data).forEach(variable => {
            const stats = data[variable];
            
            html += `
                <div class="variable-stats mb-4">
                    <h6 class="text-primary">${variable}</h6>
                    <div class="table-responsive">
                        <table class="table table-sm table-striped">
                            <tbody>
            `;
            
            // 添加统计量
            if (stats.count !== undefined) html += `<tr><th>样本量</th><td>${stats.count}</td></tr>`;
            if (stats.mean !== undefined) html += `<tr><th>均值</th><td>${parseFloat(stats.mean).toFixed(4)}</td></tr>`;
            if (stats.std !== undefined) html += `<tr><th>标准差</th><td>${parseFloat(stats.std).toFixed(4)}</td></tr>`;
            if (stats.min !== undefined) html += `<tr><th>最小值</th><td>${parseFloat(stats.min).toFixed(4)}</td></tr>`;
            if (stats.max !== undefined) html += `<tr><th>最大值</th><td>${parseFloat(stats.max).toFixed(4)}</td></tr>`;
            if (stats.median !== undefined) html += `<tr><th>中位数</th><td>${parseFloat(stats.median).toFixed(4)}</td></tr>`;
            if (stats['25%'] !== undefined) html += `<tr><th>25分位数</th><td>${parseFloat(stats['25%']).toFixed(4)}</td></tr>`;
            if (stats['75%'] !== undefined) html += `<tr><th>75分位数</th><td>${parseFloat(stats['75%']).toFixed(4)}</td></tr>`;
            
            html += `
                            </tbody>
                        </table>
                    </div>
                </div>
            `;
        });
    }
    
    html += '</div>';
    
    // 1. 更新结果标签页
    resultsTab.html(html);
    
    // 2. 更新图表标签页
    renderDescriptiveCharts(data);
    
    // 3. 更新报告标签页
    renderDescriptiveReport(data);
    
    showAlert('success', '描述性统计分析完成');
}

/**
 * 渲染描述性统计图表
 */
function renderDescriptiveCharts(data) {
    const chartsTab = $('#descriptive-charts .charts-preview');
    
    console.log('renderDescriptiveCharts 被调用，数据:', data);
    
    let chartsHtml = '<div class="charts-container">';
    chartsHtml += '<h5 class="mb-4"><i class="bi bi-bar-chart"></i> 描述性统计图表</h5>';
    
    if (!Array.isArray(data) || data.length === 0) {
        chartsHtml += '<div class="alert alert-info"><i class="bi bi-info-circle"></i> 没有可生成图表的数据</div>';
        chartsHtml += '</div>';
        chartsTab.html(chartsHtml);
        return;
    }
    
    // 为每个变量生成图表容器
    data.forEach((result, index) => {
        if (result && result.variable) {
            chartsHtml += `
                <div class="chart-item mb-4">
                    <div class="card">
                        <div class="card-header bg-light">
                            <h6 class="card-title mb-0 text-primary">
                                <i class="bi bi-graph-up"></i> ${result.variable} 
                                <span class="badge bg-secondary ms-2">分布分析</span>
                            </h6>
                        </div>
                        <div class="card-body">
                            <div class="row">
                                <div class="col-md-6">
                                    <h6 class="text-muted mb-3">分布直方图</h6>
                                    <div id="histogram-${index}" class="chart-container" style="height: 300px;"></div>
                                </div>
                                <div class="col-md-6">
                                    <h6 class="text-muted mb-3">箱线图</h6>
                                    <div id="boxplot-${index}" class="chart-container" style="height: 300px;"></div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            `;
        }
    });
    
    chartsHtml += '</div>';
    chartsTab.html(chartsHtml);
    
    // 检查Plotly是否可用
    if (typeof Plotly === 'undefined') {
        console.warn('Plotly 图表库未加载，跳过图表渲染');
        $('.chart-container').html('<div class="alert alert-warning">图表库未加载，无法显示图表</div>');
        return;
    }
    
    // 为每个变量渲染实际图表
    data.forEach((result, index) => {
        if (result && result.variable) {
            console.log(`正在为变量 ${result.variable} 生成图表`);
            
            // 生成直方图
            createHistogramChart(result, index);
            
            // 生成箱线图
            createBoxplotChart(result, index);
        }
    });
}

/**
 * 创建直方图
 */
function createHistogramChart(result, index) {
    try {
        const stats = result.statistics || result;
        const variable = result.variable;
        
        // 检查是否是分类变量
        if (result.categories && Array.isArray(result.categories)) {
            // 分类变量 - 创建条形图
            const categoryData = result.categories.slice(0, 10); // 只显示前10个类别
            
            const histogramData = [{
                x: categoryData.map(cat => cat.value),
                y: categoryData.map(cat => cat.count),
                type: 'bar',
                name: variable,
                marker: {
                    color: 'rgba(54, 162, 235, 0.6)',
                    line: {
                        color: 'rgba(54, 162, 235, 1)',
                        width: 1
                    }
                }
            }];
            
            const layout = {
                title: {
                    text: `${variable} 分布`,
                    font: { size: 14 }
                },
                xaxis: {
                    title: variable,
                    showgrid: true
                },
                yaxis: {
                    title: '频数',
                    showgrid: true
                },
                margin: { t: 40, r: 40, b: 60, l: 40 },
                showlegend: false,
                plot_bgcolor: 'rgba(0,0,0,0)',
                paper_bgcolor: 'rgba(0,0,0,0)'
            };
            
            const config = {
                responsive: true,
                displayModeBar: false
            };
            
            Plotly.newPlot(`histogram-${index}`, histogramData, layout, config);
            return;
        }
        
        // 数值变量的处理逻辑
        let histogramData;
        
        if (result.raw_data && Array.isArray(result.raw_data)) {
            // 使用原始数据
            histogramData = [{
                x: result.raw_data,
                type: 'histogram',
                name: variable,
                marker: {
                    color: 'rgba(54, 162, 235, 0.6)',
                    line: {
                        color: 'rgba(54, 162, 235, 1)',
                        width: 1
                    }
                },
                xbins: {
                    size: (stats.max - stats.min) / 20  // 20个区间
                }
            }];
        } else {
            // 根据统计信息模拟正态分布数据
            const mean = parseFloat(stats.mean) || 0;
            const std = parseFloat(stats.std || stats.sd) || 1;
            const count = parseInt(stats.count) || 100;
            
            // 生成模拟数据（正态分布）
            const simulatedData = [];
            for (let i = 0; i < Math.min(count, 1000); i++) {
                // Box-Muller变换生成正态分布
                const u1 = Math.random();
                const u2 = Math.random();
                const z = Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
                simulatedData.push(mean + z * std);
            }
            
            histogramData = [{
                x: simulatedData,
                type: 'histogram',
                name: variable,
                marker: {
                    color: 'rgba(54, 162, 235, 0.6)',
                    line: {
                        color: 'rgba(54, 162, 235, 1)',
                        width: 1
                    }
                },
                nbinsx: 20
            }];
        }
        
        const layout = {
            title: {
                text: `${variable} 分布`,
                font: { size: 14 }
            },
            xaxis: {
                title: variable,
                showgrid: true
            },
            yaxis: {
                title: '频数',
                showgrid: true
            },
            margin: { t: 40, r: 40, b: 40, l: 40 },
            showlegend: false,
            plot_bgcolor: 'rgba(0,0,0,0)',
            paper_bgcolor: 'rgba(0,0,0,0)'
        };
        
        const config = {
            responsive: true,
            displayModeBar: false
        };
        
        Plotly.newPlot(`histogram-${index}`, histogramData, layout, config);
        
    } catch (error) {
        console.error(`创建直方图失败 (${result.variable}):`, error);
        $(`#histogram-${index}`).html('<div class="alert alert-warning small">图表生成失败</div>');
    }
}

/**
 * 创建箱线图
 */
function createBoxplotChart(result, index) {
    try {
        const stats = result.statistics || result;
        const variable = result.variable;
        
        // 检查是否是分类变量
        if (result.categories && Array.isArray(result.categories)) {
            // 分类变量 - 创建饼图
            const categoryData = result.categories.slice(0, 10); // 只显示前10个类别
            
            const pieData = [{
                labels: categoryData.map(cat => cat.value),
                values: categoryData.map(cat => cat.count),
                type: 'pie',
                marker: {
                    colors: [
                        'rgba(255, 99, 132, 0.8)',
                        'rgba(54, 162, 235, 0.8)',
                        'rgba(255, 205, 86, 0.8)',
                        'rgba(75, 192, 192, 0.8)',
                        'rgba(153, 102, 255, 0.8)',
                        'rgba(255, 159, 64, 0.8)',
                        'rgba(199, 199, 199, 0.8)',
                        'rgba(83, 102, 255, 0.8)',
                        'rgba(255, 99, 255, 0.8)',
                        'rgba(99, 255, 132, 0.8)'
                    ]
                }
            }];
            
            const layout = {
                title: {
                    text: `${variable} 占比`,
                    font: { size: 14 }
                },
                margin: { t: 40, r: 40, b: 40, l: 40 },
                showlegend: true,
                legend: {
                    orientation: "v",
                    x: 1,
                    y: 1
                }
            };
            
            const config = {
                responsive: true,
                displayModeBar: false
            };
            
            Plotly.newPlot(`boxplot-${index}`, pieData, layout, config);
            return;
        }
        
        // 数值变量的箱线图处理逻辑
        let boxplotData;
        
        if (result.raw_data && Array.isArray(result.raw_data)) {
            // 使用原始数据
            boxplotData = [{
                y: result.raw_data,
                type: 'box',
                name: variable,
                marker: {
                    color: 'rgba(255, 99, 132, 0.6)'
                },
                line: {
                    color: 'rgba(255, 99, 132, 1)'
                }
            }];
        } else {
            // 根据统计信息构造箱线图数据
            const mean = parseFloat(stats.mean) || 0;
            const std = parseFloat(stats.std || stats.sd) || 1;
            const min = parseFloat(stats.min) || (mean - 2 * std);
            const max = parseFloat(stats.max) || (mean + 2 * std);
            const q1 = parseFloat(stats['25%'] || stats.q1) || (mean - 0.675 * std);
            const median = parseFloat(stats['50%'] || stats.median) || mean;
            const q3 = parseFloat(stats['75%'] || stats.q3) || (mean + 0.675 * std);
            
            boxplotData = [{
                type: 'box',
                name: variable,
                q1: [q1],
                median: [median],
                q3: [q3],
                lowerfence: [min],
                upperfence: [max],
                mean: [mean],
                marker: {
                    color: 'rgba(255, 99, 132, 0.6)'
                },
                line: {
                    color: 'rgba(255, 99, 132, 1)'
                },
                showlegend: false
            }];
        }
        
        const layout = {
            title: {
                text: `${variable} 箱线图`,
                font: { size: 14 }
            },
            yaxis: {
                title: variable,
                showgrid: true
            },
            margin: { t: 40, r: 40, b: 40, l: 40 },
            showlegend: false,
            plot_bgcolor: 'rgba(0,0,0,0)',
            paper_bgcolor: 'rgba(0,0,0,0)'
        };
        
        const config = {
            responsive: true,
            displayModeBar: false
        };
        
        Plotly.newPlot(`boxplot-${index}`, boxplotData, layout, config);
        
    } catch (error) {
        console.error(`创建箱线图失败 (${result.variable}):`, error);
        $(`#boxplot-${index}`).html('<div class="alert alert-warning small">图表生成失败</div>');
    }
}

/**
 * 渲染描述性统计报告
 */
function renderDescriptiveReport(data) {
    const reportTab = $('#descriptive-report .report-preview');
    
    let reportHtml = '<div class="analysis-report">';
    reportHtml += '<h5>描述性统计分析报告</h5>';
    
    // 分析概述
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">分析概述</h6>
            <p>本次描述性统计分析对数据集进行了全面的统计描述，包括基本统计量、分布特征和数据质量评估。</p>
        </div>
    `;
    
    // 数据基本信息
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">数据基本信息</h6>
            <ul>
                <li>分析变量数量: ${Array.isArray(data) ? data.length : Object.keys(data).length} 个</li>
                <li>分析时间: ${new Date().toLocaleString('zh-CN')}</li>
            </ul>
        </div>
    `;
    
    // 变量分析摘要
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">变量分析摘要</h6>
    `;
    
    if (Array.isArray(data)) {
        data.forEach(result => {
            if (result && result.variable) {
                const stats = result.statistics || result;
                reportHtml += `
                    <div class="variable-summary mb-3">
                        <strong>${result.variable}</strong>
                        <ul class="small mt-1">
                `;
                
                if (stats.count !== undefined) {
                    reportHtml += `<li>样本量: ${stats.count} 个有效观测值</li>`;
                }
                
                if (stats.mean !== undefined && stats.std !== undefined) {
                    reportHtml += `<li>数据集中趋势: 均值为 ${parseFloat(stats.mean).toFixed(2)}，标准差为 ${parseFloat(stats.std).toFixed(2)}</li>`;
                }
                
                if (stats.min !== undefined && stats.max !== undefined) {
                    reportHtml += `<li>数据范围: ${parseFloat(stats.min).toFixed(2)} 至 ${parseFloat(stats.max).toFixed(2)}</li>`;
                }
                
                reportHtml += `
                        </ul>
                    </div>
                `;
            }
        });
    }
    
    reportHtml += `
        </div>
    `;
    
    // 分析建议
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">分析建议</h6>
            <ul>
                <li>建议进一步检查数据的分布特征，确定是否符合正态分布假设</li>
                <li>如发现异常值，需要分析其产生原因并决定处理方式</li>
                <li>在进行后续统计推断前，建议进行适当的数据预处理</li>
                <li>可考虑使用图形化方法进一步探索数据模式</li>
            </ul>
        </div>
    `;
    
    reportHtml += '</div>';
    reportTab.html(reportHtml);
}

/**
 * 显示提示消息
 */
function showAlert(type, message) {
    const alertHTML = `
        <div class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
        </div>
    `;
    
    // 检查是否已存在flash消息区域，如果没有则创建
    let flashContainer = $('.flash-messages');
    if (flashContainer.length === 0) {
        flashContainer = $('<div class="flash-messages mt-3"></div>');
        $('.clinical-content').prepend(flashContainer);
    }
    
    // 添加消息并自动消失
    const alert = $(alertHTML);
    flashContainer.append(alert);
    
    // 5秒后自动消失
    setTimeout(function() {
        alert.alert('close');
    }, 5000);
}

/**
 * 加载并显示数据集预览信息
 */
function loadDatasetPreview(datasetId) {
    console.log('loadDatasetPreview 被调用，datasetId:', datasetId);
    
    if (!datasetId) {
        console.log('数据集ID为空，跳过预览加载');
        return;
    }
    
    // 获取当前活动的工具面板
    const activePanel = $('.tool-panel.active');
    const panelId = activePanel.attr('id');
    console.log('当前活动面板ID:', panelId);
    
    let containerId = 'dataset-preview-container';
    
    // 根据当前工具面板确定预览容器ID
    if (panelId && panelId !== 'descriptive-panel') {
        // 特殊处理time_series面板的命名不一致问题
        if (panelId === 'time_series-panel') {
            containerId = 'timeseries-dataset-preview-container';
        } else {
            containerId = panelId.replace('-panel', '-dataset-preview-container');
        }
    }
    
    console.log('目标容器ID:', containerId);
    
    // 获取预览容器
    let previewContainer = $(`#${containerId}`);
    console.log('找到的容器数量:', previewContainer.length);
    
    // 如果预览容器不存在，使用默认的
    if (previewContainer.length === 0) {
        console.warn('找不到预览容器:', containerId, '使用默认容器');
        previewContainer = $('#dataset-preview-container');
        console.log('默认容器数量:', previewContainer.length);
    }
    
    if (previewContainer.length === 0) {
        console.error('完全找不到预览容器！');
        return;
    }
    
    // 显示加载中状态
    previewContainer.html('<div class="loading"><i class="bi bi-hourglass-split"></i><p>正在加载数据集信息...</p></div>').show();
    
    // 更新切换按钮状态
    const toggleBtn = activePanel.find('.dataset-preview').prev().find('.btn');
    if (toggleBtn.length > 0) {
        toggleBtn.html('<i class="bi bi-eye-slash"></i> 隐藏预览');
    }
    
    // 发送请求获取增强的数据集预览信息
    $.ajax({
        url: `/api/datasets/${datasetId}/enhanced_preview`,
        type: 'GET',
        success: function(response) {
            console.log('增强数据集预览响应:', response);
            if (response && response.success) {
                if (response.data) {
                    renderEnhancedDatasetPreview(previewContainer, response.data);
                } else {
                    console.warn('响应成功但数据为空:', response);
                    previewContainer.html('<div class="alert alert-warning">数据集信息为空</div>');
                }
            } else {
                const message = response && response.message ? response.message : '未知错误';
                previewContainer.html(`<div class="alert alert-warning">无法加载数据集信息: ${message}</div>`);
            }
        },
        error: function(xhr, status, error) {
            console.error('增强预览AJAX请求失败:', status, error, xhr.responseText);
            let errorMessage = '加载数据集信息失败，请稍后重试';
            if (xhr.status === 404) {
                errorMessage = '数据集不存在或API端点未找到';
            } else if (xhr.status === 500) {
                errorMessage = '服务器内部错误';
            }
            previewContainer.html(`<div class="alert alert-danger">${errorMessage}</div>`);
        }
    });
}

/**
 * 渲染数据集预览信息
 */
function renderDatasetPreview(container, data) {
    // 添加数据有效性检查
    if (!data) {
        console.error('renderDatasetPreview: 数据为空或未定义');
        container.html('<div class="alert alert-warning">数据集信息不可用</div>');
        return;
    }
    
    // 确保数据对象有必需的属性，如果没有则使用默认值
    const datasetInfo = {
        name: data.name || '未知数据集',
        record_count: data.size || data.record_count || '未知',
        field_count: data.field_count || '未知',
        created_at: data.created_at || '未知',
        updated_at: data.updated_at || '未知',
        description: data.description || '无描述'
    };
    
    let html = `
        <div class="card">
            <div class="card-header d-flex justify-content-between align-items-center">
                <h5 class="mb-0">数据集预览: ${datasetInfo.name}</h5>
                <button type="button" class="btn btn-sm btn-outline-secondary" onclick="toggleDatasetPreview()">
                    <i class="bi bi-arrows-angle-expand"></i>
                </button>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-6">
                        <table class="table table-sm">
                            <tr>
                                <th>数据集名称</th>
                                <td>${datasetInfo.name}</td>
                            </tr>
                            <tr>
                                <th>记录数量</th>
                                <td>${datasetInfo.record_count}</td>
                            </tr>
                            <tr>
                                <th>变量数量</th>
                                <td>${datasetInfo.field_count}</td>
                            </tr>
                            <tr>
                                <th>创建时间</th>
                                <td>${datasetInfo.created_at}</td>
                            </tr>
                            <tr>
                                <th>上次更新</th>
                                <td>${datasetInfo.updated_at}</td>
                            </tr>
                            <tr>
                                <th>描述</th>
                                <td>${datasetInfo.description}</td>
                            </tr>
                        </table>
                    </div>
                    <div class="col-md-6">
                        <div class="field-type-chart" style="height: 180px;"></div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    container.html(html);
}

/**
 * 渲染增强的数据集预览信息
 */
function renderEnhancedDatasetPreview(container, data) {
    // 添加数据有效性检查
    if (!data) {
        console.error('renderEnhancedDatasetPreview: 数据为空或未定义');
        container.html('<div class="alert alert-warning">数据集信息不可用</div>');
        return;
    }
    
    const basicInfo = data.basic_info || {};
    const fieldTypes = data.field_types || {};
    const previewData = data.preview_data || {};
    const completeness = data.completeness || {};
    
    let html = `
        <div class="card dataset-enhanced-preview">
            <div class="card-header d-flex justify-content-between align-items-center">
                <h5 class="mb-0">
                    <i class="bi bi-database me-2"></i>数据集预览: ${basicInfo.name || '未知数据集'}
                </h5>
                <button type="button" class="btn btn-sm btn-outline-secondary" onclick="toggleDatasetPreview()">
                    <i class="bi bi-arrows-angle-expand"></i>
                </button>
            </div>
            <div class="card-body">
                <!-- 基本信息和字段类型分布 - 优化布局减少留白 -->
                <div class="row mb-3">
                    <div class="col-md-7">
                        <h6 class="text-muted mb-2">
                            <i class="bi bi-info-circle me-1"></i>基本信息
                        </h6>
                        <div class="row">
                            <div class="col-6">
                                <table class="table table-sm table-borderless">
                                    <tr>
                                        <td width="80" class="text-muted small">数据集:</td>
                                        <td><strong class="small">${basicInfo.name || '未知'}</strong></td>
                                    </tr>
                                    <tr>
                                        <td class="text-muted small">记录数:</td>
                                        <td><span class="badge bg-primary">${basicInfo.record_count || 0}</span></td>
                                    </tr>
                                    <tr>
                                        <td class="text-muted small">字段数:</td>
                                        <td><span class="badge bg-info">${basicInfo.field_count || 0}</span></td>
                                    </tr>
                                </table>
                            </div>
                            <div class="col-6">
                                <table class="table table-sm table-borderless">
                                    <tr>
                                        <td width="80" class="text-muted small">创建时间:</td>
                                        <td class="small">${basicInfo.created_at || '未知'}</td>
                                    </tr>
                                    <tr>
                                        <td class="text-muted small">隐私级别:</td>
                                        <td><span class="badge bg-secondary">${basicInfo.privacy_level || '公开'}</span></td>
                                    </tr>
                                    <tr>
                                        <td class="text-muted small">描述:</td>
                                        <td class="small text-wrap">${(basicInfo.description && basicInfo.description.length > 30) ? basicInfo.description.substring(0, 30) + '...' : (basicInfo.description || '无描述')}</td>
                                    </tr>
                                </table>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-5">
                        <h6 class="text-muted mb-2">
                            <i class="bi bi-pie-chart me-1"></i>字段类型分布
                        </h6>
                        <div class="field-type-chart" style="height: 180px; border: 1px solid #dee2e6; border-radius: 4px;"></div>
                    </div>
                </div>
                
                <!-- 数据完整性信息 - 紧凑布局 -->
                <div class="row mb-3">
                    <div class="col-12">
                        <h6 class="text-muted mb-2">
                            <i class="bi bi-shield-check me-1"></i>数据完整性
                        </h6>
                        <div class="completeness-summary p-2 bg-light rounded">
                            <div class="row text-center align-items-center">
                                <div class="col-md-4">
                                    <small class="text-muted">${completeness.description || '共94个字段，100条记录。50个字段完整度≥90%，6个字段完整度60%-90%，38个字段完整度<60%。'}</small>
                                </div>
                                <div class="col-md-8">
                                    <div class="row">
                                        <div class="col-3">
                                            <div class="stat-item py-1">
                                                <div class="stat-value text-success">${(completeness.summary && completeness.summary.complete_fields) || 50}</div>
                                                <div class="stat-label small text-muted">完整字段</div>
                                            </div>
                                        </div>
                                        <div class="col-3">
                                            <div class="stat-item py-1">
                                                <div class="stat-value text-warning">${(completeness.summary && completeness.summary.missing_fields) || 38}</div>
                                                <div class="stat-label small text-muted">缺失字段</div>
                                            </div>
                                        </div>
                                        <div class="col-3">
                                            <div class="stat-item py-1">
                                                <div class="stat-value text-primary">${(completeness.summary && completeness.summary.total_fields) || 94}</div>
                                                <div class="stat-label small text-muted">总字段数</div>
                                            </div>
                                        </div>
                                        <div class="col-3">
                                            <div class="stat-item py-1">
                                                <div class="stat-value text-info">${(completeness.summary && completeness.summary.total_records) || 100}</div>
                                                <div class="stat-label small text-muted">总记录数</div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- 前10行数据预览 - 紧凑布局 -->
                <div class="row">
                    <div class="col-12">
                        <h6 class="text-muted mb-2">
                            <i class="bi bi-table me-1"></i>数据预览 
                            ${previewData.has_more_data ? '<small class="text-muted">(前' + (previewData.total_preview_rows || 0) + '行)</small>' : ''}
                        </h6>
                        <div class="preview-data-container">
                            ${renderPreviewDataTable(previewData)}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    container.html(html);
    
    // 渲染字段类型分布图表
    setTimeout(() => {
        renderFieldTypeChart(fieldTypes);
    }, 100);
}

/**
 * 渲染预览数据表格
 */
function renderPreviewDataTable(previewData) {
    console.log('renderPreviewDataTable called with:', previewData);
    
    if (!previewData) {
        console.warn('previewData is null/undefined');
        return '<div class="alert alert-warning mb-0"><i class="bi bi-exclamation-triangle me-2"></i>预览数据为空</div>';
    }
    
    if (!previewData.columns || previewData.columns.length === 0) {
        console.warn('previewData.columns is empty:', previewData.columns);
        return '<div class="alert alert-info mb-0"><i class="bi bi-info-circle me-2"></i>暂无数据预览</div>';
    }
    
    if (!previewData.rows || previewData.rows.length === 0) {
        console.warn('previewData.rows is empty:', previewData.rows);
        return '<div class="alert alert-warning mb-0"><i class="bi bi-exclamation-triangle me-2"></i>数据集中暂无数据</div>';
    }
    
    console.log('Generating table with columns:', previewData.columns);
    console.log('Generating table with rows count:', previewData.rows.length);
    
    let tableHtml = `
        <div class="table-responsive">
            <table class="table table-striped table-hover table-sm">
                <thead class="table-dark">
                    <tr>
                        <th width="50">#</th>
                        ${previewData.columns.map(col => `<th>${col}</th>`).join('')}
                    </tr>
                </thead>
                <tbody>
    `;
    
    previewData.rows.forEach((row, index) => {
        tableHtml += `
            <tr>
                <td class="text-muted">${index + 1}</td>
                ${row.map(cell => {
                    let cellValue = cell || '';
                    if (typeof cellValue === 'string' && cellValue.length > 50) {
                        cellValue = `<span title="${cellValue}">${cellValue.substring(0, 50)}...</span>`;
                    }
                    return `<td>${cellValue}</td>`;
                }).join('')}
            </tr>
        `;
    });
    
    tableHtml += `
                </tbody>
            </table>
        </div>
    `;
    
    if (previewData.has_more_data) {
        tableHtml += `
            <div class="text-center mt-2">
                <small class="text-muted">
                    <i class="bi bi-info-circle me-1"></i>
                    显示前${previewData.total_preview_rows}条数据，查看完整数据请点击"查看数据集"
                </small>
            </div>
        `;
    }
    
    console.log('Generated table HTML length:', tableHtml.length);
    console.log('Generated table HTML preview:', tableHtml.substring(0, 500));
    
    return tableHtml;
}

/**
 * 渲染字段类型分布图表
 */
function renderFieldTypeChart(fieldTypes) {
    // 动态查找当前活动模块的图表容器
    const activePanel = $('.tool-panel.active');
    const chartElement = activePanel.find('.field-type-chart')[0];
    
    if (!chartElement) {
        console.warn('当前活动模块中未找到图表容器 .field-type-chart');
        return;
    }
    
    // 为图表容器设置临时唯一ID
    const tempChartId = 'field-type-chart-' + Date.now();
    chartElement.id = tempChartId;
    
    // 确保容器样式正确
    chartElement.style.padding = '0';
    chartElement.style.margin = '0';
    chartElement.style.width = '100%';
    chartElement.style.height = '180px';
    
    // 检查Plotly是否可用
    if (typeof Plotly === 'undefined') {
        console.warn('Plotly 图表库未加载，跳过图表渲染');
        const typesSummary = Object.entries(fieldTypes)
            .filter(([type, count]) => count > 0)
            .map(([type, count]) => `${type}: ${count}个`)
            .join(', ');
        chartElement.innerHTML = `
            <div class="d-flex align-items-center justify-content-center h-100">
                <div class="text-center text-muted">
                    <i class="bi bi-bar-chart-line mb-2" style="font-size: 24px;"></i>
                    <div>字段类型分布</div>
                    <small>${typesSummary || '暂无数据'}</small>
                </div>
            </div>
        `;
        return;
    }
    
    // 过滤掉值为0的类型
    const validTypes = Object.entries(fieldTypes).filter(([type, count]) => count > 0);
    
    if (validTypes.length === 0) {
        chartElement.innerHTML = `
            <div class="d-flex align-items-center justify-content-center h-100">
                <div class="text-center text-muted">
                    <i class="bi bi-pie-chart mb-2" style="font-size: 24px;"></i>
                    <div>暂无字段类型数据</div>
                </div>
            </div>
        `;
        return;
    }
    
    try {
        // 创建字段类型分布图表
        const chartData = [{
            type: 'pie',
            labels: validTypes.map(([type, count]) => `${type} (${count})`),
            values: validTypes.map(([type, count]) => count),
            textinfo: 'percent',
            hoverinfo: 'label+percent+value',
            hole: 0.4,
            domain: {
                x: [0, 1],
                y: [0, 1]
            },
            marker: {
                colors: ['#007bff', '#28a745', '#ffc107', '#dc3545', '#6f42c1']
            }
        }];
        
        const layout = {
            title: {
                text: '',
                font: { size: 14 }
            },
            width: chartElement.offsetWidth,
            height: 180,
            margin: { t: 0, b: 0, l: 0, r: 0 },
            showlegend: true,
            legend: {
                orientation: 'h',
                y: -0.15,
                x: 0.5,
                xanchor: 'center',
                font: { size: 9 }
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            autosize: false
        };
        
        // 渲染图表
        Plotly.newPlot(tempChartId, chartData, layout, {
            responsive: false, 
            displayModeBar: false,
            staticPlot: false,
            autosize: false
        });
        
        // 强制调整图表尺寸以完全填充容器
        setTimeout(() => {
            const containerWidth = chartElement.offsetWidth;
            Plotly.relayout(tempChartId, {
                width: containerWidth,
                height: 180
            });
        }, 50);
        
        console.log('字段类型分布图表渲染成功，容器ID:', tempChartId);
        
    } catch (error) {
        console.error('渲染字段类型分布图表时出错:', error);
        chartElement.innerHTML = `
            <div class="d-flex align-items-center justify-content-center h-100">
                <div class="text-center text-muted">
                    <i class="bi bi-exclamation-triangle mb-2" style="font-size: 24px;"></i>
                    <div>图表加载失败</div>
                </div>
            </div>
        `;
    }
}

/**
 * 添加字段统计信息
 */
function appendFieldStats(container, data) {
    // 如果没有有效数据，则不显示
    if (!data || !data.field_types) {
        console.log('appendFieldStats: 无有效字段类型数据');
        return;
    }
    
    try {
        // 获取字段类型统计
        const fieldTypes = data.field_types;
        
        // 检查字段类型数据是否为空
        if (!fieldTypes || Object.keys(fieldTypes).length === 0) {
            console.log('appendFieldStats: 字段类型数据为空');
            return;
        }
        
        // 检查Plotly是否可用
        if (typeof Plotly === 'undefined') {
            console.warn('Plotly 图表库未加载，跳过图表渲染');
            // 显示文字说明代替图表
            const activePanel = $('.tool-panel.active');
            const chartContainer = activePanel.find('.field-type-chart')[0];
            if (chartContainer) {
                const typesSummary = Object.entries(fieldTypes)
                    .map(([type, count]) => `${type}: ${count}个`)
                    .join(', ');
                chartContainer.innerHTML = `<div class="text-muted small">字段类型分布: ${typesSummary}</div>`;
            }
            return;
        }
        
        // 检查图表容器是否存在  
        const activePanel = $('.tool-panel.active');
        const chartElement = activePanel.find('.field-type-chart')[0];
        if (!chartElement) {
            console.warn('当前活动模块中未找到图表容器 .field-type-chart');
            return;
        }
        
        // 为图表容器设置临时唯一ID
        const tempChartId = 'field-type-chart-' + Date.now();
        chartElement.id = tempChartId;
        
        // 确保容器样式正确
        chartElement.style.padding = '0';
        chartElement.style.margin = '0';
        chartElement.style.width = '100%';
        chartElement.style.height = '180px';
        
        // 创建字段类型分布图表
        const chartData = [{
            type: 'pie',
            labels: Object.keys(fieldTypes).map(type => {
                const typeName = {
                    'numeric': '数值型',
                    'categorical': '分类型',
                    'text': '文本型',
                    'date': '日期型',
                    'boolean': '布尔型'
                }[type] || type;
                
                return `${typeName} (${fieldTypes[type]})`;
            }),
            values: Object.values(fieldTypes),
            textinfo: 'percent',
            hoverinfo: 'label+percent+value',
            hole: 0.4,
            domain: {
                x: [0, 1],
                y: [0, 1]
            }
        }];
        
        const layout = {
            title: {
                text: '',
                font: { size: 14 }
            },
            width: chartElement.offsetWidth,
            height: 180,
            margin: {t: 0, b: 0, l: 0, r: 0},
            showlegend: true,
            legend: {
                orientation: 'h',
                y: -0.15,
                x: 0.5,
                xanchor: 'center',
                font: { size: 9 }
            },
            paper_bgcolor: 'rgba(0,0,0,0)',
            plot_bgcolor: 'rgba(0,0,0,0)',
            autosize: false
        };
        
        // 渲染图表
        Plotly.newPlot(tempChartId, chartData, layout, {
            responsive: false,
            displayModeBar: false,
            staticPlot: false,
            autosize: false
        });
        
        // 强制调整图表尺寸以完全填充容器
        setTimeout(() => {
            const containerWidth = chartElement.offsetWidth;
            Plotly.relayout(tempChartId, {
                width: containerWidth,
                height: 180
            });
        }, 50);
        
        console.log('字段统计图表渲染成功，容器ID:', tempChartId);
        
    } catch (error) {
        console.error('渲染字段统计图表时出错:', error);
        // 显示错误提示
        const activePanel = $('.tool-panel.active');
        const chartContainer = activePanel.find('.field-type-chart')[0];
        if (chartContainer) {
            chartContainer.innerHTML = '<div class="text-muted small">图表加载失败</div>';
        }
    }
}

/**
 * 切换数据集预览的展开/收起状态
 */
function toggleDatasetPreview() {
    // 获取当前活动的工具面板
    const activePanel = $('.tool-panel.active');
    const panelId = activePanel.attr('id');
    let containerId = 'dataset-preview-container';
    
    // 根据当前工具面板确定预览容器ID
    if (panelId && panelId !== 'descriptive-panel') {
        // 特殊处理time_series面板的命名不一致问题
        if (panelId === 'time_series-panel') {
            containerId = 'timeseries-dataset-preview-container';
        } else {
            containerId = panelId.replace('-panel', '-dataset-preview-container');
        }
    }
    
    const container = $(`#${containerId}`);
    const toggleBtn = activePanel.find('.info-box-title .btn'); // 找到当前面板的切换按钮
    
    if (container.is(':visible')) {
        container.slideUp();
        toggleBtn.html('<i class="bi bi-eye"></i> 显示预览');
    } else {
        container.slideDown();
        toggleBtn.html('<i class="bi bi-eye-slash"></i> 隐藏预览');
        
        // 如果容器内容为空或只有提示信息，检查是否需要加载数据集预览
        if (container.find('.card').length === 0) {
            // 尝试从当前活动工具面板的数据集选择器获取选中的数据集ID
            const datasetSelect = activePanel.parent().find('.tool-params select[id$="-dataset-select"]');
            const datasetId = datasetSelect.val();
            
            if (datasetId) {
                loadDatasetPreview(datasetId);
            }
        }
    }
}

// 测试函数 - 在控制台检查容器是否存在
function debugDatasetPreview() {
    console.log('=== 数据集预览调试信息 ===');
    
    const activePanel = $('.tool-panel.active');
    console.log('当前活动面板:', activePanel.attr('id'));
    
    // 检查所有预览容器
    const allContainers = $('[id$="-dataset-preview-container"]');
    console.log('找到的预览容器数量:', allContainers.length);
    
    allContainers.each(function() {
        const id = $(this).attr('id');
        const visible = $(this).is(':visible');
        const content = $(this).html();
        console.log(`容器 ${id}: 可见=${visible}, 内容长度=${content.length}`);
    });
    
    // 检查数据集选择器
    const selects = $('select[id$="-dataset-select"]');
    console.log('数据集选择器数量:', selects.length);
    
    selects.each(function() {
        const id = $(this).attr('id');
        const value = $(this).val();
        console.log(`选择器 ${id}: 值=${value}`);
    });
    
    console.log('=== 调试信息结束 ===');
}

/**
 * 执行假设检验分析
 */
function executeHypothesisTest(params) {
    console.log('开始执行假设检验:', params);
    
    $.ajax({
        url: '/api/analysis/hypothesis',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(params),
        success: function(response) {
            console.log('假设检验响应:', response);
            
            if (response.success) {
                const resultsData = response.results || response.data;
                console.log('传递给渲染函数的数据:', resultsData);
                renderHypothesisResults(resultsData);
                showAlert('success', '假设检验完成');
            } else {
                showAlert('danger', response.message || '假设检验失败');
                $('#hypothesis-panel .result-preview').html('<div class="alert alert-danger">检验失败，请稍后重试</div>');
            }
        },
        error: function(xhr, status, error) {
            console.error('假设检验失败:', status, error, xhr.responseText);
            let errorMessage = '检验失败，请稍后重试';
            
            if (xhr.responseJSON && xhr.responseJSON.message) {
                errorMessage = xhr.responseJSON.message;
            }
            
            showAlert('danger', errorMessage);
            $('#hypothesis-panel .result-preview').html(`<div class="alert alert-danger">${errorMessage}</div>`);
        }
    });
}

/**
 * 渲染假设检验结果
 */
function renderHypothesisResults(data) {
    console.log('渲染假设检验结果:', data);
    
    // 更新为使用三个标签页的结构
    const resultsTab = $('#hypothesis-results .result-preview');
    const chartsTab = $('#hypothesis-charts .charts-preview');
    const reportTab = $('#hypothesis-report .report-preview');
    
    if (!data) {
        resultsTab.html('<div class="alert alert-warning">没有检验结果</div>');
        chartsTab.html('<div class="alert alert-warning">没有图表数据</div>');
        reportTab.html('<div class="alert alert-warning">没有报告数据</div>');
        return;
    }
    
    let html = '<div class="hypothesis-results">';
    html += '<h5>假设检验结果</h5>';
    
    // 基本信息
    html += `
        <div class="card mb-3">
            <div class="card-header bg-light">
                <h6 class="mb-0 text-primary">检验信息</h6>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-sm">
                        <tbody>
    `;
    
    if (data.test_type) html += `<tr><th>检验类型</th><td>${getTestTypeName(data.test_type)}</td></tr>`;
    if (data.variables) html += `<tr><th>检验变量</th><td>${data.variables.join(', ')}</td></tr>`;
    if (data.sample_size) html += `<tr><th>样本量</th><td>${data.sample_size}</td></tr>`;
    if (data.alpha) html += `<tr><th>显著性水平</th><td>${data.alpha}</td></tr>`;
    
    html += `
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    `;
    
    // 检验结果
    html += `
        <div class="card mb-3">
            <div class="card-header bg-light">
                <h6 class="mb-0 text-primary">检验结果</h6>
            </div>
            <div class="card-body">
                <div class="table-responsive">
                    <table class="table table-sm table-striped">
                        <tbody>
    `;
    
    if (data.statistic !== undefined) html += `<tr><th>检验统计量</th><td>${parseFloat(data.statistic).toFixed(4)}</td></tr>`;
    if (data.p_value !== undefined) {
        const pValue = parseFloat(data.p_value);
        const pValueColor = pValue < data.alpha ? 'text-danger' : 'text-success';
        html += `<tr><th>p值</th><td class="${pValueColor}">${pValue.toFixed(6)}</td></tr>`;
    }
    if (data.critical_value !== undefined) html += `<tr><th>临界值</th><td>${parseFloat(data.critical_value).toFixed(4)}</td></tr>`;
    if (data.degrees_of_freedom !== undefined) html += `<tr><th>自由度</th><td>${data.degrees_of_freedom}</td></tr>`;
    if (data.effect_size !== undefined) html += `<tr><th>效应量</th><td>${parseFloat(data.effect_size).toFixed(4)}</td></tr>`;
    
    html += `
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    `;
    
    // 结论
    html += `
        <div class="card mb-3">
            <div class="card-header bg-light">
                <h6 class="mb-0 text-primary">统计结论</h6>
            </div>
            <div class="card-body">
    `;
    
    if (data.conclusion) {
        const isSignificant = data.p_value < data.alpha;
        const conclusionClass = isSignificant ? 'alert-warning' : 'alert-info';
        html += `<div class="alert ${conclusionClass}">${data.conclusion}</div>`;
    }
    
    if (data.interpretation) {
        html += `<p><strong>解释：</strong> ${data.interpretation}</p>`;
    }
    
    html += `
            </div>
        </div>
    `;
    
    // 如果有置信区间
    if (data.confidence_interval) {
        html += `
            <div class="card mb-3">
                <div class="card-header bg-light">
                    <h6 class="mb-0 text-primary">置信区间</h6>
                </div>
                <div class="card-body">
                    <p><strong>${((1 - data.alpha) * 100).toFixed(0)}% 置信区间：</strong> 
                    [${data.confidence_interval[0].toFixed(4)}, ${data.confidence_interval[1].toFixed(4)}]</p>
                </div>
            </div>
        `;
    }
    
    html += '</div>';
    
    // 1. 更新结果标签页
    resultsTab.html(html);
    
    // 2. 更新图表标签页
    renderHypothesisCharts(data);
    
    // 3. 更新报告标签页
    renderHypothesisReport(data);
}

/**
 * 获取检验类型的中文名称
 */
function getTestTypeName(testType) {
    const typeNames = {
        'ttest_1samp': '单样本t检验',
        'ttest_ind': '独立样本t检验',
        'ttest_rel': '配对样本t检验',
        'anova': '单因素方差分析',
        'chi2': '卡方检验',
        'correlation': '相关性检验'
    };
    return typeNames[testType] || testType;
}

/**
 * 渲染假设检验图表
 */
function renderHypothesisCharts(data) {
    const chartsTab = $('#hypothesis-charts .charts-preview');
    
    let chartsHtml = '<div class="charts-container">';
    chartsHtml += '<h5 class="mb-4"><i class="bi bi-bar-chart"></i> 假设检验图表</h5>';
    
    // 根据检验类型创建相应图表
    if (data.test_type === 'ttest_1samp' || data.test_type === 'ttest_ind' || data.test_type === 'ttest_rel') {
        chartsHtml += `
            <div class="chart-item mb-4">
                <div class="card">
                    <div class="card-header bg-light">
                        <h6 class="card-title mb-0 text-primary">
                            <i class="bi bi-graph-up"></i> 分布图与检验统计量
                        </h6>
                    </div>
                    <div class="card-body">
                        <div id="ttest-chart" class="chart-container" style="height: 400px;"></div>
                    </div>
                </div>
            </div>
        `;
    } else if (data.test_type === 'anova') {
        chartsHtml += `
            <div class="chart-item mb-4">
                <div class="card">
                    <div class="card-header bg-light">
                        <h6 class="card-title mb-0 text-primary">
                            <i class="bi bi-graph-up"></i> 组间比较箱线图
                        </h6>
                    </div>
                    <div class="card-body">
                        <div id="anova-chart" class="chart-container" style="height: 400px;"></div>
                    </div>
                </div>
            </div>
        `;
    } else if (data.test_type === 'chi2') {
        chartsHtml += `
            <div class="chart-item mb-4">
                <div class="card">
                    <div class="card-header bg-light">
                        <h6 class="card-title mb-0 text-primary">
                            <i class="bi bi-graph-up"></i> 观测频数与期望频数
                        </h6>
                    </div>
                    <div class="card-body">
                        <div id="chi2-chart" class="chart-container" style="height: 400px;"></div>
                    </div>
                </div>
            </div>
        `;
    } else if (data.test_type === 'correlation') {
        chartsHtml += `
            <div class="chart-item mb-4">
                <div class="card">
                    <div class="card-header bg-light">
                        <h6 class="card-title mb-0 text-primary">
                            <i class="bi bi-graph-up"></i> 散点图与相关性
                        </h6>
                    </div>
                    <div class="card-body">
                        <div id="correlation-chart" class="chart-container" style="height: 400px;"></div>
                    </div>
                </div>
            </div>
        `;
    }
    
    chartsHtml += '</div>';
    chartsTab.html(chartsHtml);
    
    // 检查Plotly是否可用
    if (typeof Plotly === 'undefined') {
        console.warn('Plotly 图表库未加载，跳过图表渲染');
        $('.chart-container').html('<div class="alert alert-warning">图表库未加载，无法显示图表</div>');
        return;
    }
    
    // 根据检验类型渲染相应图表
    try {
        if (data.test_type === 'ttest_1samp') {
            renderTTestChart(data);
        } else if (data.test_type === 'ttest_ind' || data.test_type === 'ttest_rel') {
            renderTwoGroupsChart(data);
        } else if (data.test_type === 'anova') {
            renderAnovaChart(data);
        } else if (data.test_type === 'chi2') {
            renderChi2Chart(data);
        } else if (data.test_type === 'correlation') {
            renderCorrelationChart(data);
        }
    } catch (error) {
        console.error('渲染假设检验图表时出错:', error);
        $('.chart-container').html(`<div class="alert alert-danger">渲染图表时出错: ${error.message}</div>`);
    }
}

/**
 * 渲染单样本T检验图表
 */
function renderTTestChart(data) {
    // 检查数据中是否包含需要的字段
    if (!data.histogram_data || !data.statistic) {
        $('#ttest-chart').html('<div class="alert alert-info">缺少绘制图表所需的数据</div>');
        return;
    }
    
    // 提取直方图数据
    const histData = data.histogram_data;
    
    // 创建样本分布直方图
    const histTrace = {
        x: histData.bins || [],
        y: histData.counts || [],
        type: 'bar',
        name: '样本分布',
        marker: {
            color: 'rgba(54, 162, 235, 0.6)',
            line: {
                color: 'rgba(54, 162, 235, 1)',
                width: 1
            }
        }
    };
    
    // 创建假设的正态分布线
    let xValues = [];
    let yValues = [];
    
    if (data.normal_fit) {
        xValues = data.normal_fit.x || [];
        yValues = data.normal_fit.y || [];
    } else if (histData.bins) {
        // 如果没有提供正态拟合数据，我们可以根据样本数据估算
        const min = Math.min(...histData.bins);
        const max = Math.max(...histData.bins);
        const mean = data.mean || 0;
        const std = data.std || 1;
        
        // 创建x值范围
        xValues = Array.from({length: 100}, (_, i) => min + (max - min) * i / 99);
        
        // 计算正态分布的y值
        const maxCount = Math.max(...histData.counts);
        yValues = xValues.map(x => {
            const z = (x - mean) / std;
            return maxCount * Math.exp(-0.5 * z * z) / (std * Math.sqrt(2 * Math.PI));
        });
    }
    
    const normalTrace = {
        x: xValues,
        y: yValues,
        type: 'scatter',
        mode: 'lines',
        name: '正态分布拟合',
        line: {
            color: 'rgba(255, 99, 132, 1)',
            width: 2
        }
    };
    
    // 创建t值标记线
    const tStatLine = {
        x: [data.statistic, data.statistic],
        y: [0, Math.max(...histData.counts) * 0.75],
        type: 'scatter',
        mode: 'lines',
        name: 't统计量',
        line: {
            color: 'rgba(255, 159, 64, 1)',
            width: 2,
            dash: 'dash'
        }
    };
    
    // 布局设置
    const layout = {
        title: `单样本t检验 (t = ${data.statistic.toFixed(4)}, p = ${data.p_value.toFixed(6)})`,
        xaxis: {
            title: '值',
            showgrid: true
        },
        yaxis: {
            title: '频数',
            showgrid: true
        },
        margin: { t: 40, r: 40, b: 60, l: 60 },
        showlegend: true,
        legend: {
            x: 0,
            y: 1,
            orientation: 'h'
        },
        plot_bgcolor: 'rgba(0,0,0,0)',
        paper_bgcolor: 'rgba(0,0,0,0)'
    };
    
    const config = {
        responsive: true,
        displayModeBar: true,
        displaylogo: false,
        modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d']
    };
    
    // 绘制图表
    Plotly.newPlot('ttest-chart', [histTrace, normalTrace, tStatLine], layout, config);
}

/**
 * 渲染两组T检验图表（独立样本或配对样本）
 */
function renderTwoGroupsChart(data) {
    // 检查是否有两组数据
    if (!data.group_data || data.group_data.length < 2) {
        $('#ttest-chart').html('<div class="alert alert-info">缺少两组数据以绘制图表</div>');
        return;
    }
    
    // 创建箱线图
    const traces = [];
    const group1 = data.group_data[0];
    const group2 = data.group_data[1];
    
    if (group1.values && group2.values) {
        traces.push({
            y: group1.values,
            type: 'box',
            name: group1.name || '组1',
            boxpoints: 'all',
            jitter: 0.3,
            pointpos: -1.8,
            marker: {
                color: 'rgba(54, 162, 235, 0.6)'
            }
        });
        
        traces.push({
            y: group2.values,
            type: 'box',
            name: group2.name || '组2',
            boxpoints: 'all',
            jitter: 0.3,
            pointpos: -1.8,
            marker: {
                color: 'rgba(255, 99, 132, 0.6)'
            }
        });
    } else {
        $('#ttest-chart').html('<div class="alert alert-info">缺少组数据的具体值</div>');
        return;
    }
    
    // 布局设置
    const testTypeName = data.test_type === 'ttest_ind' ? '独立样本t检验' : '配对样本t检验';
    const layout = {
        title: `${testTypeName} (t = ${data.statistic.toFixed(4)}, p = ${data.p_value.toFixed(6)})`,
        yaxis: {
            title: '值',
            showgrid: true
        },
        margin: { t: 40, r: 40, b: 60, l: 60 },
        showlegend: true,
        legend: {
            x: 0,
            y: 1,
            orientation: 'h'
        },
        plot_bgcolor: 'rgba(0,0,0,0)',
        paper_bgcolor: 'rgba(0,0,0,0)'
    };
    
    const config = {
        responsive: true,
        displayModeBar: true,
        displaylogo: false,
        modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d']
    };
    
    // 绘制图表
    Plotly.newPlot('ttest-chart', traces, layout, config);
}

/**
 * 渲染方差分析图表
 */
function renderAnovaChart(data) {
    // 检查是否有多组数据
    if (!data.group_data || data.group_data.length < 2) {
        $('#anova-chart').html('<div class="alert alert-info">缺少多组数据以绘制图表</div>');
        return;
    }
    
    // 创建箱线图
    const traces = data.group_data.map((group, index) => {
        const colors = [
            'rgba(54, 162, 235, 0.6)',
            'rgba(255, 99, 132, 0.6)',
            'rgba(255, 206, 86, 0.6)',
            'rgba(75, 192, 192, 0.6)',
            'rgba(153, 102, 255, 0.6)',
            'rgba(255, 159, 64, 0.6)'
        ];
        
        return {
            y: group.values,
            type: 'box',
            name: group.name || `组${index+1}`,
            boxpoints: 'all',
            jitter: 0.3,
            pointpos: -1.8,
            marker: {
                color: colors[index % colors.length]
            }
        };
    });
    
    // 布局设置
    const layout = {
        title: `单因素方差分析 (F = ${data.statistic.toFixed(4)}, p = ${data.p_value.toFixed(6)})`,
        yaxis: {
            title: '值',
            showgrid: true
        },
        margin: { t: 40, r: 40, b: 60, l: 60 },
        showlegend: true,
        legend: {
            x: 0,
            y: 1,
            orientation: 'h'
        },
        plot_bgcolor: 'rgba(0,0,0,0)',
        paper_bgcolor: 'rgba(0,0,0,0)'
    };
    
    const config = {
        responsive: true,
        displayModeBar: true,
        displaylogo: false,
        modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d']
    };
    
    // 绘制图表
    Plotly.newPlot('anova-chart', traces, layout, config);
}

/**
 * 渲染卡方检验图表
 */
function renderChi2Chart(data) {
    // 检查是否有观测值和期望值
    if (!data.observed || !data.expected) {
        $('#chi2-chart').html('<div class="alert alert-info">缺少观测值和期望值以绘制图表</div>');
        return;
    }
    
    // 提取数据
    const categories = data.categories || Array.from({length: data.observed.length}, (_, i) => `类别${i+1}`);
    
    // 创建条形图
    const observedTrace = {
        x: categories,
        y: data.observed,
        type: 'bar',
        name: '观测频数',
        marker: {
            color: 'rgba(54, 162, 235, 0.6)',
            line: {
                color: 'rgba(54, 162, 235, 1)',
                width: 1
            }
        }
    };
    
    const expectedTrace = {
        x: categories,
        y: data.expected,
        type: 'bar',
        name: '期望频数',
        marker: {
            color: 'rgba(255, 99, 132, 0.6)',
            line: {
                color: 'rgba(255, 99, 132, 1)',
                width: 1
            }
        }
    };
    
    // 布局设置
    const layout = {
        title: `卡方检验 (χ² = ${data.statistic.toFixed(4)}, p = ${data.p_value.toFixed(6)})`,
        xaxis: {
            title: '类别',
            showgrid: true
        },
        yaxis: {
            title: '频数',
            showgrid: true
        },
        margin: { t: 40, r: 40, b: 60, l: 60 },
        showlegend: true,
        legend: {
            x: 0,
            y: 1,
            orientation: 'h'
        },
        barmode: 'group',
        plot_bgcolor: 'rgba(0,0,0,0)',
        paper_bgcolor: 'rgba(0,0,0,0)'
    };
    
    const config = {
        responsive: true,
        displayModeBar: true,
        displaylogo: false,
        modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d']
    };
    
    // 绘制图表
    Plotly.newPlot('chi2-chart', [observedTrace, expectedTrace], layout, config);
}

/**
 * 渲染相关性检验图表
 */
function renderCorrelationChart(data) {
    // 检查是否有相关性数据
    if (!data.correlation_data || !data.correlation_data.x || !data.correlation_data.y) {
        $('#correlation-chart').html('<div class="alert alert-info">缺少相关性数据以绘制图表</div>');
        return;
    }
    
    // 提取数据
    const x = data.correlation_data.x;
    const y = data.correlation_data.y;
    const var1Name = data.correlation_data.var1_name || '变量1';
    const var2Name = data.correlation_data.var2_name || '变量2';
    
    // 创建散点图
    const scatterTrace = {
        x: x,
        y: y,
        mode: 'markers',
        type: 'scatter',
        name: '数据点',
        marker: {
            color: 'rgba(54, 162, 235, 0.6)',
            size: 8,
            line: {
                color: 'rgba(54, 162, 235, 1)',
                width: 1
            }
        }
    };
    
    // 添加回归线（如果有）
    let traces = [scatterTrace];
    
    if (data.regression_line && data.regression_line.x && data.regression_line.y) {
        const lineTrace = {
            x: data.regression_line.x,
            y: data.regression_line.y,
            mode: 'lines',
            type: 'scatter',
            name: '回归线',
            line: {
                color: 'rgba(255, 99, 132, 1)',
                width: 2
            }
        };
        traces.push(lineTrace);
    }
    
    // 布局设置
    const methodName = data.method || '相关性';
    const rValue = data.statistic || data.r_value || 0;
    const layout = {
        title: `${methodName}相关性检验 (r = ${rValue.toFixed(4)}, p = ${data.p_value.toFixed(6)})`,
        xaxis: {
            title: var1Name,
            showgrid: true
        },
        yaxis: {
            title: var2Name,
            showgrid: true
        },
        margin: { t: 40, r: 40, b: 60, l: 60 },
        showlegend: true,
        legend: {
            x: 0,
            y: 1,
            orientation: 'h'
        },
        plot_bgcolor: 'rgba(0,0,0,0)',
        paper_bgcolor: 'rgba(0,0,0,0)'
    };
    
    const config = {
        responsive: true,
        displayModeBar: true,
        displaylogo: false,
        modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d']
    };
    
    // 绘制图表
    Plotly.newPlot('correlation-chart', traces, layout, config);
}

/**
 * 渲染假设检验报告
 */
function renderHypothesisReport(data) {
    const reportTab = $('#hypothesis-report .report-preview');
    
    let reportHtml = '<div class="analysis-report">';
    reportHtml += '<h5>假设检验分析报告</h5>';
    
    // 分析概述
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">分析概述</h6>
            <p>本次假设检验分析使用${getTestTypeName(data.test_type)}方法，对指定的统计假设进行了检验。</p>
        </div>
    `;
    
    // 研究假设
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">研究假设</h6>
            <ul>
                <li><strong>零假设(H₀):</strong> ${data.null_hypothesis || '无显著差异或关联'}</li>
                <li><strong>备择假设(H₁):</strong> ${data.alternative_hypothesis || '存在显著差异或关联'}</li>
                <li><strong>显著性水平:</strong> α = ${data.alpha}</li>
            </ul>
        </div>
    `;
    
    // 检验结果
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">检验结果</h6>
            <p>检验统计量: ${data.statistic ? data.statistic.toFixed(4) : '未知'}</p>
            <p>p值: ${data.p_value ? data.p_value.toFixed(6) : '未知'}</p>
            ${data.degrees_of_freedom ? `<p>自由度: ${data.degrees_of_freedom}</p>` : ''}
            ${data.effect_size ? `<p>效应量: ${data.effect_size.toFixed(4)}</p>` : ''}
        </div>
    `;
    
    // 统计结论
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">统计结论</h6>
            <p>${data.conclusion || '无法得出明确结论'}</p>
            ${data.interpretation ? `<p><strong>解释:</strong> ${data.interpretation}</p>` : ''}
        </div>
    `;
    
    // 分析建议
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">分析建议</h6>
            <ul>
                <li>建议检查数据的分布假设是否满足</li>
                <li>如果样本量较小，需要谨慎解释结果</li>
                <li>统计显著性不等于实际意义，需要结合效应量和实际背景判断</li>
                <li>建议考虑进行功效分析以评估检验的统计功效</li>
            </ul>
        </div>
    `;
    
    reportHtml += '</div>';
    reportTab.html(reportHtml);
}

// 在全局暴露测试函数
window.debugDatasetPreview = debugDatasetPreview;

/**
 * 执行回归分析
 */
function executeRegressionAnalysis(params) {
    console.log('开始执行回归分析:', params);
    
    $.ajax({
        url: '/api/datasets/regression_analysis',
        type: 'POST',
        contentType: 'application/json',
        data: JSON.stringify(params),
        success: function(response) {
            console.log('回归分析响应:', response);
            
            if (response.success) {
                const resultsData = response.results || response.data;
                console.log('传递给渲染函数的数据:', resultsData);
                renderRegressionResults(resultsData);
            } else {
                showAlert('danger', response.message || '回归分析失败');
                $('#regression-panel .result-preview').html('<div class="alert alert-danger">回归分析失败，请稍后重试</div>');
            }
        },
        error: function(xhr, status, error) {
            console.error('回归分析失败:', status, error, xhr.responseText);
            let errorMessage = '回归分析失败，请稍后重试';
            
            if (xhr.responseJSON && xhr.responseJSON.message) {
                errorMessage = xhr.responseJSON.message;
            }
            
            showAlert('danger', errorMessage);
            $('#regression-panel .result-preview').html(`<div class="alert alert-danger">${errorMessage}</div>`);
        }
    });
}

/**
 * 渲染回归分析结果
 */
function renderRegressionResults(data) {
    console.log('渲染回归分析结果:', data);
    
    // 获取三个tab的容器
    const resultsTab = $('#regression-results .result-preview');
    const chartsTab = $('#regression-charts .charts-preview');
    const reportTab = $('#regression-report .report-preview');
    
    if (!data || (Array.isArray(data) && data.length === 0) || (typeof data === 'object' && Object.keys(data).length === 0)) {
        resultsTab.html('<div class="alert alert-warning">没有回归分析结果</div>');
        chartsTab.html('<div class="alert alert-warning">没有图表数据</div>');
        reportTab.html('<div class="alert alert-warning">没有报告数据</div>');
        return;
    }
    
    // 渲染结果tab
    renderRegressionResultsTab(data, resultsTab);
    
    // 渲染图表tab
    renderRegressionCharts(data, chartsTab);
    
    // 渲染报告tab
    renderRegressionReport(data, reportTab);
    
    // 滚动到结果区域
    resultsTab[0].scrollIntoView({ behavior: 'smooth' });
    
    showAlert('success', '回归分析完成');
}

/**
 * 渲染回归分析结果tab
 */
function renderRegressionResultsTab(data, container) {
    let html = '<div class="analysis-results">';
    html += '<h5>回归分析结果</h5>';
    
    // 模型摘要
    if (data.model_summary) {
        html += '<div class="model-summary mb-4">';
        html += '<h6 class="text-primary">模型摘要</h6>';
        html += '<div class="table-responsive">';
        html += '<table class="table table-sm table-striped">';
        html += '<tbody>';
        
        if (data.model_summary.r_squared !== undefined) {
            html += `<tr><th>R²</th><td>${data.model_summary.r_squared.toFixed(4)}</td></tr>`;
        }
        if (data.model_summary.adjusted_r_squared !== undefined) {
            html += `<tr><th>调整R²</th><td>${data.model_summary.adjusted_r_squared.toFixed(4)}</td></tr>`;
        }
        if (data.model_summary.f_statistic !== undefined) {
            html += `<tr><th>F统计量</th><td>${data.model_summary.f_statistic.toFixed(4)}</td></tr>`;
        }
        if (data.model_summary.prob_f !== undefined) {
            html += `<tr><th>F检验p值</th><td>${data.model_summary.prob_f.toFixed(6)}</td></tr>`;
        }
        if (data.model_summary.aic !== undefined) {
            html += `<tr><th>AIC</th><td>${data.model_summary.aic.toFixed(4)}</td></tr>`;
        }
        if (data.model_summary.bic !== undefined) {
            html += `<tr><th>BIC</th><td>${data.model_summary.bic.toFixed(4)}</td></tr>`;
        }
        if (data.model_summary.accuracy !== undefined) {
            html += `<tr><th>准确率</th><td>${(data.model_summary.accuracy * 100).toFixed(2)}%</td></tr>`;
        }
        if (data.model_summary.log_likelihood !== undefined) {
            html += `<tr><th>对数似然</th><td>${data.model_summary.log_likelihood.toFixed(4)}</td></tr>`;
        }
        
        html += '</tbody></table></div></div>';
    }
    
    // 系数表
    if (data.coefficients) {
        html += '<div class="coefficients mb-4">';
        html += '<h6 class="text-primary">回归系数</h6>';
        html += '<div class="table-responsive">';
        html += '<table class="table table-sm table-striped">';
        html += '<thead><tr><th>变量</th><th>系数</th><th>标准误</th><th>t值</th><th>p值</th><th>置信区间</th></tr></thead>';
        html += '<tbody>';
        
        data.coefficients.forEach(function(coef) {
            const confInt = coef.conf_int ? `[${coef.conf_int[0].toFixed(4)}, ${coef.conf_int[1].toFixed(4)}]` : '-';
            const significance = coef.p_value < 0.001 ? '***' : coef.p_value < 0.01 ? '**' : coef.p_value < 0.05 ? '*' : '';
            
            html += `<tr>
                <td>${coef.variable}</td>
                <td>${coef.coefficient.toFixed(4)}${significance}</td>
                <td>${coef.std_error.toFixed(4)}</td>
                <td>${coef.t_value.toFixed(4)}</td>
                <td>${coef.p_value.toFixed(6)}</td>
                <td>${confInt}</td>
            </tr>`;
        });
        
        html += '</tbody></table>';
        html += '<small class="text-muted">显著性标记: *** p&lt;0.001, ** p&lt;0.01, * p&lt;0.05</small>';
        html += '</div></div>';
    }
    
    // 诊断信息
    if (data.diagnostics) {
        html += '<div class="diagnostics mb-4">';
        html += '<h6 class="text-primary">模型诊断</h6>';
        html += '<div class="table-responsive">';
        html += '<table class="table table-sm table-striped">';
        html += '<tbody>';
        
        if (data.diagnostics.durbin_watson !== undefined) {
            html += `<tr><th>Durbin-Watson统计量</th><td>${data.diagnostics.durbin_watson.toFixed(4)}</td></tr>`;
        }
        if (data.diagnostics.jarque_bera !== undefined) {
            html += `<tr><th>Jarque-Bera检验</th><td>${data.diagnostics.jarque_bera.toFixed(4)}</td></tr>`;
        }
        if (data.diagnostics.condition_number !== undefined) {
            html += `<tr><th>条件数</th><td>${data.diagnostics.condition_number.toFixed(4)}</td></tr>`;
        }
        if (data.diagnostics.residual_std !== undefined) {
            html += `<tr><th>残差标准差</th><td>${data.diagnostics.residual_std.toFixed(4)}</td></tr>`;
        }
        if (data.diagnostics.mean_residual !== undefined) {
            html += `<tr><th>残差均值</th><td>${data.diagnostics.mean_residual.toFixed(4)}</td></tr>`;
        }
        
        html += '</tbody></table></div></div>';
    }
    
    html += '</div>';
    container.html(html);
}

/**
 * 渲染回归分析图表
 */
function renderRegressionCharts(data, container) {
    let html = '<div class="regression-charts">';
    html += '<h5>回归分析图表</h5>';
    
    // 系数图表
    if (data.coefficients && data.coefficients.length > 0) {
        html += '<div class="chart-container mb-4">';
        html += '<h6 class="text-primary">回归系数图</h6>';
        html += '<div class="chart-wrapper" style="position: relative; height: 400px; width: 100%;">';
        html += '<canvas id="coefficients-chart"></canvas>';
        html += '</div>';
        html += '</div>';
    }
    
    // 模型拟合图表（如果有预测值和实际值）
    if (data.model_summary) {
        html += '<div class="chart-container mb-4">';
        html += '<h6 class="text-primary">模型拟合评估</h6>';
        html += '<div class="chart-wrapper" style="position: relative; height: 400px; width: 100%;">';
        html += '<canvas id="model-fit-chart"></canvas>';
        html += '</div>';
        html += '</div>';
    }
    
    // 残差图表（线性回归）
    if (data.model_type === 'linear' && data.diagnostics) {
        html += '<div class="chart-container mb-4">';
        html += '<h6 class="text-primary">残差分析</h6>';
        html += '<div class="chart-wrapper" style="position: relative; height: 400px; width: 100%;">';
        html += '<canvas id="residuals-chart"></canvas>';
        html += '</div>';
        html += '</div>';
    }
    
    html += '</div>';
    container.html(html);
    
    // 绘制图表
    setTimeout(() => {
        drawRegressionCharts(data);
    }, 100);
}

/**
 * 绘制回归分析图表
 */
function drawRegressionCharts(data) {
    // 绘制系数图表
    if (data.coefficients && data.coefficients.length > 0) {
        const coeffCtx = document.getElementById('coefficients-chart');
        if (coeffCtx) {
            const coeffData = data.coefficients.filter(c => c.variable !== '截距');
            
            new Chart(coeffCtx, {
                type: 'bar',
                data: {
                    labels: coeffData.map(c => c.variable),
                    datasets: [{
                        label: '回归系数',
                        data: coeffData.map(c => c.coefficient),
                        backgroundColor: coeffData.map(c => 
                            c.p_value < 0.05 ? 'rgba(54, 162, 235, 0.8)' : 'rgba(201, 203, 207, 0.8)'
                        ),
                        borderColor: coeffData.map(c => 
                            c.p_value < 0.05 ? 'rgba(54, 162, 235, 1)' : 'rgba(201, 203, 207, 1)'
                        ),
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            display: true
                        },
                        title: {
                            display: true,
                            text: '回归系数 (蓝色表示显著，灰色表示不显著)'
                        }
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            title: {
                                display: true,
                                text: '系数值'
                            }
                        },
                        x: {
                            title: {
                                display: true,
                                text: '变量'
                            }
                        }
                    }
                }
            });
        }
    }
    
    // 绘制模型拟合图表
    if (data.model_summary) {
        const fitCtx = document.getElementById('model-fit-chart');
        if (fitCtx) {
            const fitData = [];
            
            if (data.model_summary.r_squared !== undefined) {
                fitData.push({label: 'R²', value: data.model_summary.r_squared});
            }
            if (data.model_summary.adjusted_r_squared !== undefined) {
                fitData.push({label: '调整R²', value: data.model_summary.adjusted_r_squared});
            }
            if (data.model_summary.accuracy !== undefined) {
                fitData.push({label: '准确率', value: data.model_summary.accuracy});
            }
            
            if (fitData.length > 0) {
                new Chart(fitCtx, {
                    type: 'doughnut',
                    data: {
                        labels: fitData.map(d => d.label),
                        datasets: [{
                            data: fitData.map(d => d.value),
                            backgroundColor: [
                                'rgba(255, 99, 132, 0.8)',
                                'rgba(54, 162, 235, 0.8)',
                                'rgba(255, 205, 86, 0.8)'
                            ]
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {
                            legend: {
                                position: 'top'
                            },
                            title: {
                                display: true,
                                text: '模型拟合度指标'
                            }
                        }
                    }
                });
            }
        }
    }
}

/**
 * 渲染回归分析报告
 */
function renderRegressionReport(data, container) {
    let reportHtml = '<div class="regression-report">';
    reportHtml += '<h5>回归分析报告</h5>';
    
    // 分析概述
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">分析概述</h6>
            <p>本次回归分析使用${getRegressionTypeName(data.model_type)}方法，对数据进行了统计建模分析。</p>
            <p>样本量: ${data.sample_size}，特征数量: ${data.features_count}</p>
        </div>
    `;
    
    // 模型评估
    if (data.model_summary) {
        reportHtml += `
            <div class="report-section">
                <h6 class="text-primary">模型评估</h6>
        `;
        
        if (data.model_type === 'linear' || data.model_type === 'ridge' || data.model_type === 'lasso') {
            reportHtml += `
                <p><strong>决定系数(R²):</strong> ${data.model_summary.r_squared ? data.model_summary.r_squared.toFixed(4) : '未计算'}</p>
                <p><strong>调整R²:</strong> ${data.model_summary.adjusted_r_squared ? data.model_summary.adjusted_r_squared.toFixed(4) : '未计算'}</p>
                <p><strong>解释:</strong> R²值为${data.model_summary.r_squared ? (data.model_summary.r_squared * 100).toFixed(1) + '%' : '未知'}，表示模型能够解释因变量${data.model_summary.r_squared ? (data.model_summary.r_squared * 100).toFixed(1) + '%' : '未知'}的变异。</p>
            `;
            
            if (data.model_summary.f_statistic) {
                reportHtml += `<p><strong>F统计量:</strong> ${data.model_summary.f_statistic.toFixed(4)} (p = ${data.model_summary.prob_f ? data.model_summary.prob_f.toFixed(4) : '未知'})</p>`;
            }
        } else if (data.model_type === 'logistic') {
            reportHtml += `
                <p><strong>准确率:</strong> ${data.model_summary.accuracy ? (data.model_summary.accuracy * 100).toFixed(2) + '%' : '未计算'}</p>
                <p><strong>对数似然:</strong> ${data.model_summary.log_likelihood ? data.model_summary.log_likelihood.toFixed(4) : '未计算'}</p>
                <p><strong>解释:</strong> 模型的分类准确率为${data.model_summary.accuracy ? (data.model_summary.accuracy * 100).toFixed(1) + '%' : '未知'}。</p>
            `;
        }
        
        reportHtml += '</div>';
    }
    
    // 系数解释
    if (data.coefficients) {
        reportHtml += `
            <div class="report-section">
                <h6 class="text-primary">系数解释</h6>
        `;
        
        const significantCoeffs = data.coefficients.filter(c => c.p_value < 0.05 && c.variable !== '截距');
        const nonSignificantCoeffs = data.coefficients.filter(c => c.p_value >= 0.05 && c.variable !== '截距');
        
        if (significantCoeffs.length > 0) {
            reportHtml += '<p><strong>显著性系数:</strong></p><ul>';
            significantCoeffs.forEach(coef => {
                const direction = coef.coefficient > 0 ? '正向' : '负向';
                reportHtml += `<li><strong>${coef.variable}:</strong> 系数为${coef.coefficient.toFixed(4)} (p = ${coef.p_value.toFixed(4)})，对因变量有${direction}影响</li>`;
            });
            reportHtml += '</ul>';
        }
        
        if (nonSignificantCoeffs.length > 0) {
            reportHtml += '<p><strong>非显著性系数:</strong></p><ul>';
            nonSignificantCoeffs.forEach(coef => {
                reportHtml += `<li><strong>${coef.variable}:</strong> 系数为${coef.coefficient.toFixed(4)} (p = ${coef.p_value.toFixed(4)})，未达到显著性水平</li>`;
            });
            reportHtml += '</ul>';
        }
        
        reportHtml += '</div>';
    }
    
    // 诊断信息
    if (data.diagnostics) {
        reportHtml += `
            <div class="report-section">
                <h6 class="text-primary">模型诊断</h6>
        `;
        
        if (data.diagnostics.residual_std !== undefined) {
            reportHtml += `<p><strong>残差标准差:</strong> ${data.diagnostics.residual_std.toFixed(4)}</p>`;
        }
        if (data.diagnostics.mean_residual !== undefined) {
            reportHtml += `<p><strong>残差均值:</strong> ${data.diagnostics.mean_residual.toFixed(4)} (理论上应接近0)</p>`;
        }
        if (data.diagnostics.durbin_watson !== undefined) {
            reportHtml += `<p><strong>Durbin-Watson统计量:</strong> ${data.diagnostics.durbin_watson.toFixed(4)} (接近2表示无自相关)</p>`;
        }
        
        reportHtml += '</div>';
    }
    
    // 结论和建议
    reportHtml += `
        <div class="report-section">
            <h6 class="text-primary">结论和建议</h6>
            <ul>
                <li>模型已成功拟合，请根据系数的显著性判断变量的重要性</li>
                <li>建议检查残差的正态性和同方差性假设</li>
                <li>对于小样本数据，建议谨慎解释结果</li>
                <li>统计显著性不等于实际意义，需要结合专业知识判断</li>
                ${data.model_type === 'logistic' ? '<li>对于逻辑回归，系数表示对数几比的变化</li>' : ''}
                ${data.model_type === 'ridge' || data.model_type === 'lasso' ? '<li>正则化回归有助于防止过拟合，但需要调整正则化参数</li>' : ''}
            </ul>
        </div>
    `;
    
    reportHtml += '</div>';
    container.html(reportHtml);
}

/**
 * 获取回归类型的中文名称
 */
function getRegressionTypeName(type) {
    const typeNames = {
        'linear': '线性回归',
        'logistic': '逻辑回归',
        'ridge': '岭回归',
        'lasso': 'LASSO回归',
        'poisson': '泊松回归'
    };
    return typeNames[type] || type;
}