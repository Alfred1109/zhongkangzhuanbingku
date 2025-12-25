#!/bin/bash

# 项目管理脚本
PROJECT_NAME="zhongkang"
APP_FILE="app.py"
PORT=6001
LOG_DIR="logs"
PID_FILE="${LOG_DIR}/${PROJECT_NAME}.pid"
VENV_DIR="venv"
ANALYSISPY_VENV_DIR="analysispy/venv"

# 确保日志目录存在
mkdir -p ${LOG_DIR}

# 检测并激活虚拟环境
activate_venv() {
    # 默认使用系统python
    PYTHON_EXEC="python"
    
    # 检查项目根目录虚拟环境
    if [ -d "$VENV_DIR" ] && [ -f "${VENV_DIR}/bin/python" ]; then
        echo "使用虚拟环境 ${VENV_DIR}..."
        PYTHON_EXEC="${VENV_DIR}/bin/python"
        # source ${VENV_DIR}/bin/activate # 不再依赖activate
    # 检查分析模块中的虚拟环境
    elif [ -d "$ANALYSISPY_VENV_DIR" ] && [ -f "${ANALYSISPY_VENV_DIR}/bin/python" ]; then
        echo "使用分析模块虚拟环境 ${ANALYSISPY_VENV_DIR}..."
        PYTHON_EXEC="${ANALYSISPY_VENV_DIR}/bin/python"
    else
        echo "警告: 未找到虚拟环境，尝试使用系统Python。"
        if [ -d "/root/venv" ] && [ -f "/root/venv/bin/python" ]; then
            echo "使用备用虚拟环境 /root/venv..."
            PYTHON_EXEC="/root/venv/bin/python"
        fi
    fi
    
    # 显示Python和pip版本
    echo "当前Python环境: $PYTHON_EXEC"
    $PYTHON_EXEC --version
}

# 安装项目依赖
install_deps() {
    echo "安装项目依赖..."
    
    # 激活虚拟环境
    activate_venv
    
    # 检查系统是否有必要的库（用于WeasyPrint）
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        case $ID in
            debian|ubuntu)
                echo "检测到Debian/Ubuntu系统，安装WeasyPrint依赖..."
                sudo apt-get update
                sudo apt-get install -y build-essential python3-dev python3-pip python3-setuptools python3-wheel python3-cffi libcairo2 libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf2.0-0 libffi-dev shared-mime-info
                ;;
            centos|rhel|fedora)
                echo "检测到CentOS/RHEL/Fedora系统，安装WeasyPrint依赖..."
                sudo yum install -y redhat-rpm-config python3-devel python3-pip python3-setuptools python3-wheel python3-cffi libffi-devel cairo pango gdk-pixbuf2
                ;;
            *)
                echo "未知系统，请手动安装WeasyPrint依赖。详情参考: https://doc.courtbouillon.org/weasyprint/stable/first_steps.html"
                ;;
        esac
    else
        echo "无法检测操作系统类型，请手动安装WeasyPrint依赖。"
    fi
    
    # 安装Python依赖
    echo "安装Python依赖..."
    $PYTHON_EXEC -m pip install -r requirements.txt
    
    echo "依赖安装完成！"
}

# 启动应用
start() {
    echo "启动 ${PROJECT_NAME}..."
    
    # 检查是否已经运行
    if [ -f "$PID_FILE" ] && ps -p $(cat "$PID_FILE") > /dev/null; then
        echo "${PROJECT_NAME} 已在运行中，PID: $(cat $PID_FILE)"
        return 1
    fi
    
    # 激活虚拟环境
    activate_venv
    
    # 设置环境变量
    export FLASK_APP=app.py
    export FLASK_ENV=development
    export FLASK_DEBUG=1
    
    # 启动应用
    echo "启动应用，端口: ${PORT}..."
    nohup $PYTHON_EXEC ${APP_FILE} --host=0.0.0.0 --port=${PORT} > ${LOG_DIR}/${PROJECT_NAME}.log 2>&1 &
    
    # 保存PID
    echo $! > "$PID_FILE"
    echo "${PROJECT_NAME} 已启动，PID: $!"
    echo "日志文件: ${LOG_DIR}/${PROJECT_NAME}.log"
}

# 启动应用(前台运行)
start_fg() {
    echo "在前台启动 ${PROJECT_NAME}..."
    
    # 激活虚拟环境
    activate_venv
    
    # 设置环境变量
    export FLASK_APP=app.py
    export FLASK_ENV=development
    export FLASK_DEBUG=1
    
    # 前台启动
    $PYTHON_EXEC ${APP_FILE} --host=0.0.0.0 --port=${PORT}
}

# 停止应用
stop() {
    echo "停止 ${PROJECT_NAME}..."
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p $PID > /dev/null; then
            kill $PID
            echo "${PROJECT_NAME} 已停止"
        else
            echo "${PROJECT_NAME} 未在运行"
        fi
        rm -f "$PID_FILE"
    else
        echo "${PROJECT_NAME} 未在运行"
    fi
}

# 重启应用
restart() {
    stop
    sleep 2
    start
}

# 显示状态
status() {
    if [ -f "$PID_FILE" ] && ps -p $(cat "$PID_FILE") > /dev/null; then
        echo "${PROJECT_NAME} 正在运行，PID: $(cat $PID_FILE)"
    else
        echo "${PROJECT_NAME} 未在运行"
    fi
}

# 显示使用帮助
show_help() {
    echo "使用方法: $0 [命令]"
    echo "命令:"
    echo "  start      - 在后台启动应用"
    echo "  start-fg   - 在前台启动应用"
    echo "  stop       - 停止应用"
    echo "  restart    - 重启应用"
    echo "  status     - 显示应用运行状态"
    echo "  install    - 安装项目依赖"
    echo "  help       - 显示此帮助信息"
}

# 主逻辑
case "$1" in
    start)
        start
        ;;
    start-fg)
        start_fg
        ;;
    stop)
        stop
        ;;
    restart)
        restart
        ;;
    status)
        status
        ;;
    install)
        install_deps
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        show_help
        exit 1
        ;;
esac

exit 0 