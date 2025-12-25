#!/bin/bash

# 滋兰科技医学临床科研专病数据平台部署脚本
# 目标服务器: 60.205.104.86

echo "=== 开始部署滋兰科技医学临床科研专病数据平台 ==="

# 设置变量
REMOTE_USER="root"
REMOTE_HOST="60.205.104.86"
REMOTE_DIR="/opt/ZL-GeniusMedVault"
APP_NAME="zl_geniusmedvault"

# 确认部署
echo "即将部署到服务器: $REMOTE_USER@$REMOTE_HOST:$REMOTE_DIR"
read -p "请确认是否继续? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]
then
    echo "部署已取消"
    exit 1
fi

# 创建远程目录
echo "=== 创建远程目录 ==="
ssh $REMOTE_USER@$REMOTE_HOST "mkdir -p $REMOTE_DIR"

# 同步文件到远程服务器
echo "=== 同步文件到远程服务器 ==="
rsync -avz --exclude '__pycache__' \
           --exclude 'venv' \
           --exclude 'temp_venv' \
           --exclude '.git' \
           --exclude 'instance' \
           --exclude '*.pyc' \
           ./ $REMOTE_USER@$REMOTE_HOST:$REMOTE_DIR/

# 远程执行安装和配置
echo "=== 在远程服务器上执行安装和配置 ==="
ssh $REMOTE_USER@$REMOTE_HOST << EOF
    cd $REMOTE_DIR
    
    # 安装系统依赖
    apt-get update
    apt-get install -y python3 python3-pip python3-venv nginx supervisor
    
    # 创建虚拟环境
    python3 -m venv venv
    source venv/bin/activate
    
    # 安装Python依赖
    pip install --upgrade pip
    pip install -r requirements.txt
    pip install gunicorn
    
    # 创建必要的目录
    mkdir -p uploads
    mkdir -p projectfiles
    mkdir -p logs
    mkdir -p instance
    
    # 设置权限
    chmod -R 755 $REMOTE_DIR
    
    # 创建.env文件
    cat > .env << EOL
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(16))')
DATABASE_URI=sqlite:///instance/zl_geniusmedvault.db
UPLOAD_FOLDER=uploads
PROJECT_FILES_DIR=projectfiles
EOL
    
    # 初始化数据库
    export FLASK_APP=app.py
    flask db init
    flask db migrate -m "initial migration"
    flask db upgrade
    
    # 配置Gunicorn服务
    cat > /etc/supervisor/conf.d/${APP_NAME}.conf << EOL
[program:${APP_NAME}]
directory=$REMOTE_DIR
command=$REMOTE_DIR/venv/bin/gunicorn -w 4 -b 127.0.0.1:8000 app:app
autostart=true
autorestart=true
stderr_logfile=$REMOTE_DIR/logs/gunicorn.err.log
stdout_logfile=$REMOTE_DIR/logs/gunicorn.out.log
user=$REMOTE_USER
environment=PYTHONPATH=$REMOTE_DIR
EOL
    
    # 配置Nginx
    cat > /etc/nginx/sites-available/${APP_NAME} << EOL
server {
    listen 80;
    server_name $REMOTE_HOST;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location /static {
        alias $REMOTE_DIR/static;
    }
}
EOL
    
    # 启用Nginx配置
    ln -sf /etc/nginx/sites-available/${APP_NAME} /etc/nginx/sites-enabled/
    
    # 重启服务
    supervisorctl reread
    supervisorctl update
    supervisorctl restart ${APP_NAME}
    systemctl restart nginx
    
    echo "部署完成！应用已在 http://$REMOTE_HOST 上运行"
EOF

echo "=== 部署完成 ==="
echo "请访问 http://$REMOTE_HOST 查看应用" 