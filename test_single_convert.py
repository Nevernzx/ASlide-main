#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试转换单个SDPC文件为全分辨率PNG
"""

import sys
from pathlib import Path
from PIL import Image
import Aslide
import time

# Pillow版本兼容性处理
try:
    LANCZOS = Image.Resampling.LANCZOS
except AttributeError:
    LANCZOS = Image.LANCZOS


def convert_sdpc_full_resolution(sdpc_path, output_path, level=0):
    """
    将SDPC文件转换为全分辨率PNG

    Args:
        sdpc_path: SDPC文件路径
        output_path: 输出PNG路径
        level: 金字塔层级 (0=最高分辨率)
    """
    print(f"正在打开SDPC文件: {sdpc_path}")
    start_time = time.time()

    # 打开切片
    slide = Aslide.Slide(sdpc_path)

    # 显示基本信息
    print(f"\n切片信息:")
    print(f"  - 格式: {slide.format}")
    print(f"  - 层级数: {slide.level_count}")
    print(f"  - 尺寸 (Level 0): {slide.dimensions}")
    print(f"  - 放大倍率: {slide.magnification if hasattr(slide, 'magnification') else 'N/A'}")

    for i in range(slide.level_count):
        dims = slide.level_dimensions[i]
        downsample = slide.level_downsamples[i]
        print(f"  - Level {i}: {dims[0]}x{dims[1]} (downsample: {downsample:.2f}x)")

    # 选择层级
    width, height = slide.level_dimensions[level]
    print(f"\n正在读取 Level {level}: {width}x{height}")

    # 估算内存使用
    estimated_mb = (width * height * 3) / (1024 * 1024)  # RGB = 3 bytes per pixel
    print(f"预计内存使用: {estimated_mb:.1f} MB")

    if estimated_mb > 4000:  # 超过4GB
        print(f"警告: 图像过大 ({estimated_mb:.1f} MB), 建议使用更高层级")
        response = input("是否继续? (y/n): ")
        if response.lower() != 'y':
            print("取消转换")
            slide.close()
            return

    # 读取图像
    read_start = time.time()
    img = slide.read_region((0, 0), level, (width, height))
    read_time = time.time() - read_start
    print(f"读取耗时: {read_time:.2f} 秒")

    # 转换为RGB
    if img.mode == 'RGBA':
        print("转换RGBA为RGB...")
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])
        img = background
    elif img.mode != 'RGB':
        img = img.convert('RGB')

    # 保存PNG
    print(f"正在保存到: {output_path}")
    save_start = time.time()
    img.save(output_path, 'PNG', optimize=False)  # 不优化,速度更快
    save_time = time.time() - save_start

    # 获取文件大小
    file_size_mb = Path(output_path).stat().st_size / (1024 * 1024)

    # 关闭切片
    slide.close()

    total_time = time.time() - start_time

    print(f"\n转换完成!")
    print(f"  - 输出文件: {output_path}")
    print(f"  - 文件大小: {file_size_mb:.1f} MB")
    print(f"  - 图像尺寸: {img.width}x{img.height}")
    print(f"  - 保存耗时: {save_time:.2f} 秒")
    print(f"  - 总耗时: {total_time:.2f} 秒")


if __name__ == '__main__':
    # 默认使用第一个SDPC文件
    default_sdpc = "/data/wsi/TCTGC50k-224/BreastCytologyDataset/液基/所有液基/F198575.sdpc"

    if len(sys.argv) > 1:
        sdpc_path = sys.argv[1]
    else:
        sdpc_path = default_sdpc

    if len(sys.argv) > 2:
        level = int(sys.argv[2])
    else:
        level = 0  # 默认最高分辨率

    # 输出路径
    filename = Path(sdpc_path).stem
    output_path = f"/home/25_niezhengxin/workplace/ASlide-main/test_output_{filename}_level{level}.png"

    convert_sdpc_full_resolution(sdpc_path, output_path, level)
