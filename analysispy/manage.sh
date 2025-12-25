#!/bin/bash
# 数据分析平台管理脚本

# 设置变量
APP_NAME="数据分析平台"
APP_FILE="app.py"
PORT=8501
LOG_FILE="app.log"

# 检测操作系统
detect_os() {
    case "$(uname -s)" in
        Linux*)     OS="Linux";;
        Darwin*)    OS="Mac";;
        CYGWIN*)    OS="Windows";;
        MINGW*)     OS="Windows";;
        MSYS*)      OS="Windows";;
        *)          OS="Unknown";;
    esac
    echo $OS
}

# 检测并激活虚拟环境
activate_virtualenv() {
    OS=$(detect_os)
    
    # 根据操作系统设置激活脚本路径
    if [ "$OS" == "Windows" ]; then
        ACTIVATE_DIR="Scripts"
    else
        ACTIVATE_DIR="bin"
    fi
    
    # 检查常见的虚拟环境目录
    if [ -d "venv" ] && [ -f "venv/$ACTIVATE_DIR/activate" ]; then
        echo "激活venv虚拟环境..."
        source venv/$ACTIVATE_DIR/activate
    elif [ -d ".venv" ] && [ -f ".venv/$ACTIVATE_DIR/activate" ]; then
        echo "激活.venv虚拟环境..."
        source .venv/$ACTIVATE_DIR/activate
    elif [ -d "env" ] && [ -f "env/$ACTIVATE_DIR/activate" ]; then
        echo "激活env虚拟环境..."
        source env/$ACTIVATE_DIR/activate
    elif [ -d "${VIRTUAL_ENV}" ] && [ -f "${VIRTUAL_ENV}/$ACTIVATE_DIR/activate" ]; then
        echo "使用已激活的虚拟环境: ${VIRTUAL_ENV}"
    else
        echo "警告: 未找到虚拟环境。应用可能无法正常运行。"
        echo "请创建并激活虚拟环境，然后安装所需依赖:"
        if [ "$OS" == "Windows" ]; then
            echo "  python -m venv venv"
            echo "  .\\venv\\Scripts\\activate"
            echo "  pip install -r requirements.txt"
        else
            echo "  python -m venv venv"
            echo "  source venv/bin/activate"
            echo "  pip install -r requirements.txt"
        fi
        
        # 询问用户是否继续
        read -p "是否继续执行操作? (y/n): " choice
        case "$choice" in
            y|Y ) echo "继续执行..." ;;
            * ) echo "操作已取消"; exit 1 ;;
        esac
    fi
    
    # 检查是否安装了所需的依赖
    if ! command -v streamlit &> /dev/null; then
        echo "警告: streamlit 未安装。尝试安装依赖..."
        if [ -f "requirements.txt" ]; then
            pip install -r requirements.txt
        else
            echo "错误: requirements.txt 文件不存在，无法安装依赖。"
            exit 1
        fi
    fi
}

# 显示帮助信息
show_help() {
    echo "使用方法: ./$(basename "$0") [选项]"
    echo "选项:"
    echo "  start        - 启动应用"
    echo "  start-bg     - 在后台启动应用"
    echo "  stop         - 停止应用（如果在后台运行）"
    echo "  restart      - 重启应用"
    echo "  sample-db    - 创建示例数据库"
    echo "  help         - 显示此帮助信息"
}

# 启动应用
start_app() {
    echo "启动${APP_NAME}..."
    activate_virtualenv
    streamlit run $APP_FILE --server.port=$PORT
}

# 在后台启动应用
start_app_background() {
    echo "在后台启动${APP_NAME}..."
    activate_virtualenv
    nohup streamlit run $APP_FILE --server.port=$PORT > $LOG_FILE 2>&1 &
    echo $! > app.pid
    echo "应用已在后台启动，PID: $(cat app.pid)"
}

# 停止应用
stop_app() {
    if [ -f app.pid ]; then
        PID=$(cat app.pid)
        echo "停止应用 (PID: $PID)..."
        kill $PID
        rm app.pid
        echo "应用已停止"
    else
        echo "未找到应用运行记录"
    fi
}

# 重启应用
restart_app() {
    stop_app
    sleep 2
    start_app
}

# 生成示例数据库
create_sample_db() {
    echo "创建示例数据库..."
    activate_virtualenv
    python data/create_sample_db.py
    echo "示例数据库创建完成"
}

# 主逻辑
case "$1" in
    start)
        start_app
        ;;
    start-bg)
        start_app_background
        ;;
    stop)
        stop_app
        ;;
    restart)
        restart_app
        ;;
    sample-db)
        create_sample_db
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo "未知选项: $1"
        show_help
        start_app
        ;;
esac

exit 0