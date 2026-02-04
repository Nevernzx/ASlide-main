#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
SDPC to PNG Converter
将乳腺细胞学数据集中的SDPC文件批量转换为PNG格式

使用方法:
    python convert_sdpc_to_png.py
"""

import os
import sys
from pathlib import Path
from PIL import Image
import Aslide
from tqdm import tqdm
import argparse
import multiprocessing as mp
from functools import partial

# Pillow版本兼容性处理
try:
    LANCZOS = Image.Resampling.LANCZOS
except AttributeError:
    LANCZOS = Image.LANCZOS


def convert_single_sdpc(args_tuple):
    """
    转换单个SDPC文件为PNG (multiprocessing兼容版本)

    Args:
        args_tuple: (category, sdpc_path, output_dir, level, thumbnail_size, max_size)

    Returns:
        (success, message)
    """
    category, sdpc_path, output_base, level, thumbnail_size, max_size = args_tuple
    output_dir = Path(output_base) / category

    try:
        # 打开SDPC文件
        slide = Aslide.Slide(sdpc_path)

        # 获取文件名(不含扩展名)
        filename = Path(sdpc_path).stem

        # 确定输出路径
        output_path = Path(output_dir) / f"{filename}.png"

        # 读取图像
        if thumbnail_size:
            # 生成缩略图
            img = slide.get_thumbnail(thumbnail_size)
        else:
            # 读取指定层级
            if level is None:
                level = 0  # 最高分辨率

            # 获取该层级的尺寸
            width, height = slide.level_dimensions[level]

            # 如果指定了最大尺寸,检查是否需要使用更低分辨率的层级
            if max_size and (width > max_size or height > max_size):
                # 尝试找到合适的层级
                for lvl in range(slide.level_count):
                    w, h = slide.level_dimensions[lvl]
                    if w <= max_size and h <= max_size:
                        level = lvl
                        width, height = w, h
                        break
                else:
                    # 如果所有层级都太大,使用最后一层并缩放
                    level = slide.level_count - 1
                    width, height = slide.level_dimensions[level]

            # 读取区域
            img = slide.read_region((0, 0), level, (width, height))

        # 转换为RGB(SDPC可能返回RGBA)
        if img.mode == 'RGBA':
            # 创建白色背景
            background = Image.new('RGB', img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[3])  # 使用alpha通道作为mask
            img = background
        elif img.mode != 'RGB':
            img = img.convert('RGB')

        # 如果指定了最大尺寸且图像仍然太大,进行缩放
        if max_size and (img.width > max_size or img.height > max_size):
            img.thumbnail((max_size, max_size), LANCZOS)

        # 保存为PNG
        img.save(output_path, 'PNG', optimize=True)

        # 关闭切片
        slide.close()

        return (True, f"✓ {filename}: {img.width}x{img.height}")

    except Exception as e:
        filename = Path(sdpc_path).stem
        return (False, f"✗ {filename}: {str(e)}")


def find_sdpc_files(base_dir):
    """
    查找所有SDPC文件

    Args:
        base_dir: 基础目录

    Returns:
        list: SDPC文件路径列表,格式为 (类别, 文件路径)
    """
    sdpc_files = []
    base_path = Path(base_dir)

    for category_dir in ['液基/所有液基', '普片/所有普片']:
        category_path = base_path / category_dir
        if category_path.exists():
            category_name = '液基' if '液基' in category_dir else '普片'
            for sdpc_file in category_path.glob('*.sdpc'):
                sdpc_files.append((category_name, str(sdpc_file)))

    return sdpc_files


def main():
    parser = argparse.ArgumentParser(description='SDPC to PNG Converter')
    parser.add_argument('--input', '-i', type=str,
                        default='/data/wsi/BreastCytologyDataset',
                        help='输入目录(默认: /data/wsi/BreastCytologyDataset)')
    parser.add_argument('--output', '-o', type=str,
                        default='/data/wsi/TCTGC50k-224/BreastCytologyDataset_PNG',
                        help='输出目录(默认: /data/wsi/TCTGC50k-224/BreastCytologyDataset_PNG)')
    parser.add_argument('--level', type=int, default=None,
                        help='金字塔层级(0为最高分辨率,默认: 0)')
    parser.add_argument('--thumbnail', action='store_true',
                        help='生成缩略图而非全分辨率图像')
    parser.add_argument('--thumbnail-size', type=int, nargs=2, default=[2048, 2048],
                        metavar=('WIDTH', 'HEIGHT'),
                        help='缩略图尺寸(默认: 2048 2048)')
    parser.add_argument('--max-size', type=int, default=None,
                        help='最大尺寸限制(宽度和高度),超过则缩小')
    parser.add_argument('--workers', '-w', type=int, default=4,
                        help='并行处理进程数(默认: 4)')
    parser.add_argument('--test', action='store_true',
                        help='测试模式:仅转换前5个文件')

    args = parser.parse_args()

    # 查找所有SDPC文件
    print(f"正在搜索SDPC文件: {args.input}")
    sdpc_files = find_sdpc_files(args.input)

    if not sdpc_files:
        print("错误: 未找到SDPC文件")
        return

    print(f"找到 {len(sdpc_files)} 个SDPC文件")

    # 统计每个类别的文件数
    categories = {}
    for category, _ in sdpc_files:
        categories[category] = categories.get(category, 0) + 1

    for category, count in categories.items():
        print(f"  - {category}: {count} 个文件")

    # 测试模式
    if args.test:
        sdpc_files = sdpc_files[:5]
        print(f"\n测试模式: 仅转换前 {len(sdpc_files)} 个文件")

    # 创建输出目录
    output_base = Path(args.output)
    for category in categories.keys():
        category_output = output_base / category
        category_output.mkdir(parents=True, exist_ok=True)
        print(f"创建输出目录: {category_output}")

    # 准备转换参数
    thumbnail_size = tuple(args.thumbnail_size) if args.thumbnail else None

    # 开始转换
    print(f"\n开始转换...")
    print(f"配置:")
    print(f"  - 层级: {args.level if args.level is not None else '0 (最高分辨率)'}")
    if thumbnail_size:
        print(f"  - 缩略图模式: {thumbnail_size[0]}x{thumbnail_size[1]}")
    if args.max_size:
        print(f"  - 最大尺寸: {args.max_size}")
    print(f"  - 并行进程: {args.workers}")
    print()

    # 准备参数元组列表
    task_args = [
        (category, sdpc_path, str(output_base), args.level, thumbnail_size, args.max_size)
        for category, sdpc_path in sdpc_files
    ]

    # 使用进程池并行处理
    if args.workers > 1:
        with mp.Pool(processes=args.workers) as pool:
            results = list(tqdm(
                pool.imap(convert_single_sdpc, task_args),
                total=len(task_args),
                desc="转换进度",
                ncols=100
            ))
    else:
        # 单进程模式
        results = []
        for task_arg in tqdm(task_args, desc="转换进度", ncols=100):
            results.append(convert_single_sdpc(task_arg))

    # 统计结果
    success_count = sum(1 for success, _ in results if success)
    fail_count = len(results) - success_count

    print(f"\n转换完成!")
    print(f"  - 成功: {success_count}")
    print(f"  - 失败: {fail_count}")

    # 显示失败的文件
    if fail_count > 0:
        print("\n失败的文件:")
        for success, msg in results:
            if not success:
                print(f"  {msg}")

    print(f"\n输出目录: {output_base}")


if __name__ == '__main__':
    main()
