/**
 * ZL-GeniusMedVault Clinical Theme JavaScript
 * Provides interactive functionality for the clinical theme interface
 */

document.addEventListener('DOMContentLoaded', function() {
    // Toggle sidebar sections
    const sidebarTitles = document.querySelectorAll('.sidebar-title');
    sidebarTitles.forEach(title => {
        title.addEventListener('click', function() {
            const content = this.nextElementSibling;
            if (content.style.display === 'none') {
                content.style.display = 'block';
                this.classList.remove('collapsed');
            } else {
                content.style.display = 'none';
                this.classList.add('collapsed');
            }
        });
    });

    // Add hover effects to clinical tables
    const tableRows = document.querySelectorAll('.clinical-table tbody tr');
    tableRows.forEach(row => {
        row.addEventListener('mouseenter', function() {
            this.classList.add('row-highlight');
        });
        row.addEventListener('mouseleave', function() {
            this.classList.remove('row-highlight');
        });
    });

    // Format any dates in the interface
    formatDates();

    // Add click handler for info boxes
    const infoBoxes = document.querySelectorAll('.clinical-info-box');
    infoBoxes.forEach(box => {
        box.addEventListener('click', function(e) {
            // Don't trigger if clicking on a button or link
            if (e.target.tagName !== 'A' && e.target.tagName !== 'BUTTON') {
                // 跳过带有no-click-log类的元素
                if (this.classList.contains('no-click-log')) {
                    return;
                }
                const boxTitle = this.querySelector('.info-box-title').textContent.trim();
                console.log(`Info box clicked: ${boxTitle}`);
                // Could expand or navigate based on the box
            }
        });
    });
    
    // Initialize any tooltips
    initTooltips();

    // 全局AJAX错误处理
    // 检查jQuery是否可用
    if (typeof jQuery !== 'undefined') {
        // 添加全局AJAX错误处理
        jQuery(document).ajaxError(function(event, jqXHR, settings, thrownError) {
            console.error("AJAX请求失败:", thrownError);
            
            // 清除可能存在的加载指示器
            jQuery(".loading-overlay").hide();
            jQuery(".spinner-border").hide();
            jQuery("button[type='submit']").prop("disabled", false);
            
            let errorMessage = "请求失败";
            
            // 根据HTTP状态码提供不同的错误消息
            switch(jqXHR.status) {
                case 400:
                    errorMessage = "请求参数有误";
                    break;
                case 401:
                    errorMessage = "未授权，请重新登录";
                    // 可能需要重定向到登录页面
                    setTimeout(function() {
                        window.location.href = "/login";
                    }, 2000);
                    break;
                case 403:
                    errorMessage = "您没有权限执行此操作";
                    break;
                case 404:
                    errorMessage = "请求的资源不存在";
                    break;
                case 500:
                    errorMessage = "服务器内部错误，请稍后再试";
                    break;
                case 0:
                    // 通常是网络连接问题
                    errorMessage = "网络连接中断，请检查您的网络连接";
                    break;
                default:
                    errorMessage = "发生错误 (状态码: " + jqXHR.status + ")";
            }
            
            // 尝试从响应中获取更详细的错误信息
            if (jqXHR.responseJSON && jqXHR.responseJSON.message) {
                errorMessage += "：" + jqXHR.responseJSON.message;
            }
            
            // 显示错误提示
            if (typeof Swal !== 'undefined') {
                // 如果有SweetAlert2可用
                Swal.fire({
                    icon: 'error',
                    title: '错误',
                    text: errorMessage,
                    confirmButtonText: '确定'
                });
            } else {
                // 否则使用alert
                alert("错误: " + errorMessage);
            }
            
            // 对于表单提交，重新启用提交按钮
            jQuery("form button[type='submit'], form input[type='submit']").prop("disabled", false);
        });
        
        // 添加全局AJAX开始和结束处理
        jQuery(document).ajaxStart(function() {
            // 可以在这里添加全局加载指示器
            // $("#global-loading").show();
        }).ajaxStop(function() {
            // 隐藏全局加载指示器
            // $("#global-loading").hide();
        });
    } else {
        console.warn("jQuery未加载，跳过AJAX错误处理配置");
    }
});

/**
 * Format dates in a more readable way
 */
function formatDates() {
    const dateElements = document.querySelectorAll('.date-format');
    dateElements.forEach(el => {
        const dateStr = el.textContent.trim();
        try {
            const date = new Date(dateStr);
            if (!isNaN(date)) {
                const options = { year: 'numeric', month: 'short', day: 'numeric' };
                el.textContent = date.toLocaleDateString('zh-CN', options);
            }
        } catch (e) {
            console.error('Error formatting date:', e);
        }
    });
}

/**
 * Initialize tooltips
 */
function initTooltips() {
    const tooltips = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    tooltips.forEach(tooltip => {
        new bootstrap.Tooltip(tooltip);
    });
}

/**
 * Update the clinical-table sorting
 * @param {HTMLElement} headerCell - The header cell that was clicked
 * @param {string} tableId - The ID of the table to sort
 */
function sortTable(headerCell, tableId) {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const headerIndex = Array.from(headerCell.parentNode.children).indexOf(headerCell);
    const isAscending = headerCell.classList.contains('sort-asc');
    
    // Reset all headers
    const headers = headerCell.parentNode.querySelectorAll('th');
    headers.forEach(header => {
        header.classList.remove('sort-asc', 'sort-desc');
    });
    
    // Set new sort direction
    headerCell.classList.toggle('sort-desc', isAscending);
    headerCell.classList.toggle('sort-asc', !isAscending);
    
    // Get rows and convert to array for sorting
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    
    // Sort the rows
    rows.sort((a, b) => {
        const aValue = a.children[headerIndex].textContent.trim();
        const bValue = b.children[headerIndex].textContent.trim();
        
        // Check if it's a number
        if (!isNaN(aValue) && !isNaN(bValue)) {
            return isAscending ? 
                parseFloat(bValue) - parseFloat(aValue) : 
                parseFloat(aValue) - parseFloat(bValue);
        }
        
        // Otherwise sort as strings
        return isAscending ? 
            bValue.localeCompare(aValue) : 
            aValue.localeCompare(bValue);
    });
    
    // Remove existing rows
    while (tbody.firstChild) {
        tbody.removeChild(tbody.firstChild);
    }
    
    // Add sorted rows
    rows.forEach(row => {
        tbody.appendChild(row);
    });
} 