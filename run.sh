#!/bin/bash
# 播客转录工具启动脚本
# 自动配置 CUDA/cuDNN 环境

# 切换到脚本所在目录
cd "$(dirname "$0")"

# 激活虚拟环境
source .venv/bin/activate

# 设置 cuDNN 9 库路径 (ctranslate2 >= 4.5 需要)
export LD_LIBRARY_PATH=$(python3 -c 'import os; import nvidia.cublas.lib; import nvidia.cudnn.lib; print(os.path.dirname(nvidia.cublas.lib.__file__) + ":" + os.path.dirname(nvidia.cudnn.lib.__file__))'):$LD_LIBRARY_PATH

# 运行主程序，传递所有参数
python main.py "$@"
