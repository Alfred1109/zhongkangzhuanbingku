#!/bin/bash

# 同步 zhongkang 文件夹到 ali-root 服务器的 /root/ 目录
# 使用 rsync 进行单向镜像同步（本地 -> 远程）
# 
# 参数说明：
# -a: 归档模式，递归并保留属性
# -v: 详细输出
# -z: 压缩传输
# --delete: 删除远程服务器上本地没有的文件（实现严格一致）
# --progress: 显示进度

# 注意：这是一个【单向】同步脚本。
# 本地是源，远程是镜像。远程 /root/zhongkang 中多余的文件将被删除。

echo "正在进行单向镜像同步：本地(./zhongkang) -> 远程(aliyun-root:/root/zhongkang)..."
echo "警告：远程 aliyun-root:/root/zhongkang 中存在但本地没有的文件将被删除！"

rsync -avz --delete --progress ./zhongkang aliyun-root:/root/

if [ $? -eq 0 ]; then
    echo "同步完成！远程 /root/zhongkang 现已与本地完全一致。"
else
    echo "同步失败，请检查网络或 SSH 配置。"
fi
