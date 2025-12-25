#!/bin/bash

# 同步 ali-root 服务器的 /root/zhongkang 目录到本地
# 使用 rsync 进行单向镜像同步（远程 -> 本地）
# 
# 参数说明：
# -a: 归档模式，递归并保留属性
# -v: 详细输出
# -z: 压缩传输
# --delete: 删除本地上远程服务器没有的文件（实现严格一致）
# --progress: 显示进度

# 注意：这是一个【单向】同步脚本。
# 远程是源，本地是镜像。本地 ./zhongkang 中多余的文件将被删除。

echo "正在进行单向镜像同步：远程(aliyun-root:/root/zhongkang) -> 本地(./zhongkang)..."
echo "警告：本地 ./zhongkang 中存在但远程没有的文件将被删除！"

rsync -avz --delete --progress aliyun-root:/root/zhongkang ./

if [ $? -eq 0 ]; then
    echo "同步完成！本地 ./zhongkang 现已与远程完全一致。"
else
    echo "同步失败，请检查网络或 SSH 配置。"
fi
