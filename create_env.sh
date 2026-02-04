#!/bin/bash

# 定义环境名称
ENV_NAME="aslide"

echo "=== 1. 创建全新的 Conda 环境 ==="
# 使用 Python 3.8 以保持与 Aslide 较好的兼容性
conda create -n $ENV_NAME python=3.8 -y
source $(conda info --base)/etc/profile.d/conda.sh
conda activate $ENV_NAME

echo "=== 2. 安装系统库与 Python 依赖 ==="
# 安装 OpenSlide 库 (解决之前的 libopenslide 报错)
# 安装 olefile (解决当前的 ImportError)
conda install -c conda-forge openslide-python -y
pip install olefile opencv-python numpy pillow

echo "=== 3. 解决 GLIBC 版本不匹配与 OpenCV 加载警告 ==="
# 报错原因是 Aslide/opencv/lib/ 下的库是在高版本 Linux 编译的
# 我们通过重命名这些有冲突的库，强制 Aslide 找不到它们，从而可能退而求其次使用系统/环境安装的 OpenCV
ASLIDE_LIB_PATH="/home/25_niezhengxin/workplace/ASlide-main/Aslide/opencv/lib"

if [ -d "$ASLIDE_LIB_PATH" ]; then
    echo "正在重命名 Aslide 内部冲突库文件以解除 GLIBC 锁定..."
    mv "$ASLIDE_LIB_PATH/libopencv_core.so.3.4" "$ASLIDE_LIB_PATH/libopencv_core.so.3.4.bak" 2>/dev/null
    mv "$ASLIDE_LIB_PATH/libopencv_imgproc.so.3.4" "$ASLIDE_LIB_PATH/libopencv_imgproc.so.3.4.bak" 2>/dev/null
    mv "$ASLIDE_LIB_PATH/libopencv_imgcodecs.so.3.4" "$ASLIDE_LIB_PATH/libopencv_imgcodecs.so.3.4.bak" 2>/dev/null
fi

echo "=== 4. 验证导入 ==="
cd /home/25_niezhengxin/workplace/ASlide-main
python -c "import Aslide; print('--- 验证成功 ---'); print('Aslide 版本:', Aslide.__version__)"