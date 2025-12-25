// 使用try-catch包装所有的代码，确保不会因为光标自定义导致界面卡死
try {
    // 创建一个简单的跟随鼠标的光标效果
    document.addEventListener('DOMContentLoaded', function() {
        // 获取CSS变量中定义的颜色
        const style = getComputedStyle(document.documentElement);
        const primaryColor = style.getPropertyValue('--primary-blue').trim() || '#6699CC';
        const secondaryColor = style.getPropertyValue('--secondary-blue').trim() || '#336699';
        
        // 创建自定义光标元素 - 只保留一个简单的圆点
        const cursor = document.createElement('div');
        cursor.classList.add('custom-cursor-follower');
        
        // 设置简化的光标样式
        cursor.style.cssText = `
            position: fixed;
            width: 12px;
            height: 12px;
            background-color: ${primaryColor};
            border-radius: 50%;
            transform: translate(-50%, -50%);
            pointer-events: none;
            z-index: 9999;
            opacity: 0.7;
            display: none;
        `;
        
        // 添加到body
        document.body.appendChild(cursor);
        
        // 移动光标函数 - 简化版本
        function moveCursor(e) {
            // 检查是否在可见区域内
            if (e.clientX >= 0 && e.clientY >= 0 && 
                e.clientX <= window.innerWidth && e.clientY <= window.innerHeight) {
                
                cursor.style.display = 'block';
                
                // 直接设置位置，不使用requestAnimationFrame
                cursor.style.left = `${e.clientX}px`;
                cursor.style.top = `${e.clientY}px`;
            } else {
                // 如果鼠标移出窗口，隐藏自定义光标
                cursor.style.display = 'none';
            }
        }
        
        // 简单的可点击元素交互效果
        function cursorHover() {
            cursor.style.width = '15px';
            cursor.style.height = '15px';
            cursor.style.backgroundColor = secondaryColor;
        }
        
        function cursorLeave() {
            cursor.style.width = '12px';
            cursor.style.height = '12px';
            cursor.style.backgroundColor = primaryColor;
        }
        
        // 添加事件监听器
        document.addEventListener('mousemove', moveCursor);
        
        // 为可点击元素添加简单的悬停效果
        function addHoverEffects(elements) {
            elements.forEach(element => {
                element.addEventListener('mouseenter', cursorHover);
                element.addEventListener('mouseleave', cursorLeave);
            });
        }
        
        // 初始化时为已有元素添加效果
        const clickableElements = document.querySelectorAll('a, button, .btn, [role="button"], [type="button"], [type="submit"], [type="reset"], .clinical-button, .modal-header .btn-close');
        addHoverEffects(clickableElements);
        
        // 使用MutationObserver替代DOMNodeInserted事件
        const observer = new MutationObserver(function(mutations) {
            mutations.forEach(function(mutation) {
                if (mutation.addedNodes.length) {
                    mutation.addedNodes.forEach(function(node) {
                        if (node.nodeType === 1) { // 元素节点
                            const newClickableElements = node.querySelectorAll('a, button, .btn, [role="button"], [type="button"], [type="submit"], [type="reset"], .clinical-button, .modal-header .btn-close');
                            addHoverEffects(newClickableElements);
                        }
                    });
                }
            });
        });
        
        // 配置观察选项
        const config = { childList: true, subtree: true };
        
        // 开始观察文档body
        observer.observe(document.body, config);
        
        // 在移动设备上禁用自定义光标
        function checkMobile() {
            if (window.innerWidth <= 768 || 'ontouchstart' in window) {
                cursor.style.display = 'none';
            }
        }
        
        // 检查是否为移动设备
        checkMobile();
        window.addEventListener('resize', checkMobile);
    });
} catch (error) {
    console.error('光标自定义功能发生错误:', error);
    // 出错时不影响页面其他功能
} 