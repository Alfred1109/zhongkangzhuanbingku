// 在浏览器控制台中运行此代码来调试逻辑核查问题

console.log('=== 逻辑核查调试脚本 ===');

// 1. 检查按钮是否存在
const logicCheckBtns = document.querySelectorAll('.logic-check-btn');
console.log('找到的逻辑核查按钮数量:', logicCheckBtns.length);

if (logicCheckBtns.length === 0) {
    console.error('❌ 没有找到逻辑核查按钮！');
    console.log('可能的原因:');
    console.log('1. 项目没有关联数据集');
    console.log('2. 按钮的CSS类名不正确');
    console.log('3. 模板渲染有问题');
} else {
    // 2. 检查每个按钮的属性
    logicCheckBtns.forEach((btn, index) => {
        console.log(`\n--- 按钮 ${index + 1} ---`);
        console.log('按钮元素:', btn);
        
        const datasetId = btn.getAttribute('data-dataset-id');
        const projectId = btn.getAttribute('data-project-id');
        
        console.log('data-dataset-id:', datasetId);
        console.log('data-project-id:', projectId);
        
        // 检查属性值是否有效
        if (!datasetId) {
            console.error('❌ data-dataset-id 为空或不存在');
        } else {
            console.log('✅ data-dataset-id 有效:', datasetId);
        }
        
        if (!projectId) {
            console.error('❌ data-project-id 为空或不存在');
        } else {
            console.log('✅ data-project-id 有效:', projectId);
        }
        
        // 检查按钮是否有事件监听器
        console.log('按钮事件监听器:', getEventListeners ? getEventListeners(btn) : '无法检查事件监听器');
    });
    
    // 3. 手动测试逻辑核查功能
    const firstBtn = logicCheckBtns[0];
    const datasetId = firstBtn.getAttribute('data-dataset-id');
    const projectId = firstBtn.getAttribute('data-project-id');
    
    console.log('\n=== 手动测试逻辑核查 ===');
    
    if (!datasetId || !projectId) {
        console.error('❌ 无法测试：缺少必要的ID参数');
        console.log('datasetId:', datasetId);
        console.log('projectId:', projectId);
    } else {
        console.log('✅ 开始手动测试逻辑核查...');
        
        // 测试数据集信息API
        console.log('1. 测试数据集信息API...');
        fetch(`/api/datasets/${datasetId}/info`)
            .then(response => {
                console.log('数据集信息API响应状态:', response.status);
                return response.json();
            })
            .then(data => {
                console.log('数据集信息API响应:', data);
                if (data.success) {
                    console.log('✅ 数据集信息获取成功:', data.name);
                } else {
                    console.error('❌ 数据集信息获取失败:', data.message);
                }
            })
            .catch(error => {
                console.error('❌ 数据集信息API请求失败:', error);
            });
        
        // 测试逻辑核查API
        console.log('2. 测试逻辑核查API...');
        const logicCheckUrl = `/api/datasets/${datasetId}/logic_check?project_id=${projectId}`;
        console.log('请求URL:', logicCheckUrl);
        
        fetch(logicCheckUrl)
            .then(response => {
                console.log('逻辑核查API响应状态:', response.status);
                if (!response.ok) {
                    throw new Error(`HTTP错误! 状态码: ${response.status}`);
                }
                return response.json();
            })
            .then(data => {
                console.log('逻辑核查API响应:', data);
                if (data.success) {
                    console.log('✅ 逻辑核查执行成功');
                    console.log('统计信息:', data.stats);
                    console.log('错误数量:', data.errors ? data.errors.length : 0);
                } else {
                    console.error('❌ 逻辑核查执行失败:', data.message);
                }
            })
            .catch(error => {
                console.error('❌ 逻辑核查API请求失败:', error);
            });
    }
}

// 4. 检查模态框相关元素
console.log('\n=== 检查模态框元素 ===');
const modal = document.getElementById('logicCheckModal');
console.log('逻辑核查模态框:', modal);

const loadingElement = document.querySelector('.logic-check-loading');
console.log('加载中元素:', loadingElement);

const resultsElement = document.querySelector('.logic-check-results');
console.log('结果元素:', resultsElement);

const generateReportBtn = document.getElementById('generateReportBtn');
console.log('生成报告按钮:', generateReportBtn);

// 5. 检查performLogicCheck函数是否存在
console.log('\n=== 检查函数定义 ===');
console.log('performLogicCheck函数:', typeof performLogicCheck);
if (typeof performLogicCheck === 'undefined') {
    console.error('❌ performLogicCheck函数未定义！');
    console.log('可能的原因:');
    console.log('1. logic_check_js.html 文件没有正确加载');
    console.log('2. JavaScript代码有语法错误');
    console.log('3. 函数定义在错误的作用域中');
}

console.log('=== 调试脚本执行完成 ===');
