#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
GPU 测试程序
测试0号和1号显卡是否正常工作
"""

import torch
import time
import sys


def test_gpu_basic_info():
    """测试GPU基本信息"""
    print("="*80)
    print("GPU 基本信息测试")
    print("="*80)

    # 检查CUDA是否可用
    cuda_available = torch.cuda.is_available()
    print(f"\nCUDA 可用: {cuda_available}")

    if not cuda_available:
        print("错误: CUDA 不可用,请检查PyTorch和CUDA安装")
        return False

    # 显卡数量
    gpu_count = torch.cuda.device_count()
    print(f"检测到 {gpu_count} 个GPU")

    # 每个GPU的详细信息
    for i in range(gpu_count):
        print(f"\n--- GPU {i} ---")
        print(f"  名称: {torch.cuda.get_device_name(i)}")

        # 获取显存信息
        total_memory = torch.cuda.get_device_properties(i).total_memory / (1024**3)
        print(f"  总显存: {total_memory:.2f} GB")

        # 当前显存使用情况
        torch.cuda.set_device(i)
        allocated = torch.cuda.memory_allocated(i) / (1024**3)
        reserved = torch.cuda.memory_reserved(i) / (1024**3)
        print(f"  已分配显存: {allocated:.2f} GB")
        print(f"  预留显存: {reserved:.2f} GB")
        print(f"  可用显存: {total_memory - reserved:.2f} GB")

        # 计算能力
        capability = torch.cuda.get_device_capability(i)
        print(f"  计算能力: {capability[0]}.{capability[1]}")

    return True


def test_gpu_computation(gpu_id, matrix_size=10000, iterations=5):
    """测试GPU计算能力"""
    print(f"\n{'='*80}")
    print(f"GPU {gpu_id} 计算能力测试")
    print(f"{'='*80}")

    try:
        # 设置使用的GPU
        device = torch.device(f'cuda:{gpu_id}')
        print(f"\n使用设备: {device}")
        print(f"矩阵大小: {matrix_size}x{matrix_size}")
        print(f"迭代次数: {iterations}")

        # 创建随机矩阵
        print(f"\n正在创建随机矩阵...")
        a = torch.randn(matrix_size, matrix_size, device=device)
        b = torch.randn(matrix_size, matrix_size, device=device)

        # 预热
        print("预热GPU...")
        _ = torch.matmul(a, b)
        torch.cuda.synchronize(device)

        # 计时测试
        print(f"\n开始计算测试 (矩阵乘法 {iterations} 次)...")
        times = []

        for i in range(iterations):
            start_time = time.time()
            c = torch.matmul(a, b)
            torch.cuda.synchronize(device)
            elapsed = time.time() - start_time
            times.append(elapsed)
            print(f"  迭代 {i+1}/{iterations}: {elapsed:.4f} 秒")

        # 统计结果
        avg_time = sum(times) / len(times)
        min_time = min(times)
        max_time = max(times)

        print(f"\n结果统计:")
        print(f"  平均时间: {avg_time:.4f} 秒")
        print(f"  最快时间: {min_time:.4f} 秒")
        print(f"  最慢时间: {max_time:.4f} 秒")
        print(f"  计算吞吐量: {(2 * matrix_size**3) / (avg_time * 1e9):.2f} GFLOPS")

        # 显存使用情况
        allocated = torch.cuda.memory_allocated(device) / (1024**3)
        reserved = torch.cuda.memory_reserved(device) / (1024**3)
        print(f"\n显存使用:")
        print(f"  已分配: {allocated:.2f} GB")
        print(f"  预留: {reserved:.2f} GB")

        # 清理显存
        del a, b, c
        torch.cuda.empty_cache()

        print(f"\n✓ GPU {gpu_id} 计算测试通过!")
        return True

    except Exception as e:
        print(f"\n✗ GPU {gpu_id} 计算测试失败!")
        print(f"错误信息: {str(e)}")
        return False


def test_gpu_memory(gpu_id):
    """测试GPU显存分配和释放"""
    print(f"\n{'='*80}")
    print(f"GPU {gpu_id} 显存测试")
    print(f"{'='*80}")

    try:
        device = torch.device(f'cuda:{gpu_id}')

        # 获取总显存
        total_memory = torch.cuda.get_device_properties(gpu_id).total_memory / (1024**3)
        print(f"\n总显存: {total_memory:.2f} GB")

        # 测试分配不同大小的显存
        test_sizes = [0.5, 1.0, 2.0]  # GB

        for size_gb in test_sizes:
            if size_gb > total_memory * 0.8:
                print(f"\n跳过 {size_gb} GB 测试 (超过显存限制)")
                continue

            print(f"\n测试分配 {size_gb} GB 显存...")

            # 计算需要的元素数量 (float32 = 4 bytes)
            num_elements = int(size_gb * 1024**3 / 4)

            try:
                tensor = torch.randn(num_elements, device=device)
                allocated = torch.cuda.memory_allocated(device) / (1024**3)
                print(f"  成功分配: {allocated:.2f} GB")

                # 释放显存
                del tensor
                torch.cuda.empty_cache()
                print(f"  已释放显存")

            except RuntimeError as e:
                print(f"  分配失败: {str(e)}")
                torch.cuda.empty_cache()

        print(f"\n✓ GPU {gpu_id} 显存测试完成!")
        return True

    except Exception as e:
        print(f"\n✗ GPU {gpu_id} 显存测试失败!")
        print(f"错误信息: {str(e)}")
        return False


def test_multi_gpu_communication():
    """测试多GPU之间的通信"""
    print(f"\n{'='*80}")
    print("多GPU通信测试")
    print(f"{'='*80}")

    gpu_count = torch.cuda.device_count()

    if gpu_count < 2:
        print("\n只有1个GPU,跳过多GPU通信测试")
        return True

    try:
        # 在GPU 0上创建张量
        print("\n在 GPU 0 上创建张量...")
        tensor_size = (1000, 1000)
        tensor_gpu0 = torch.randn(*tensor_size, device='cuda:0')
        print(f"  张量大小: {tensor_size}")

        # 复制到GPU 1
        print("复制张量从 GPU 0 到 GPU 1...")
        start_time = time.time()
        tensor_gpu1 = tensor_gpu0.to('cuda:1')
        torch.cuda.synchronize()
        elapsed = time.time() - start_time
        print(f"  传输时间: {elapsed:.4f} 秒")

        # 计算传输速度
        data_size_mb = tensor_size[0] * tensor_size[1] * 4 / (1024**2)
        speed = data_size_mb / elapsed
        print(f"  数据大小: {data_size_mb:.2f} MB")
        print(f"  传输速度: {speed:.2f} MB/s")

        # 验证数据一致性
        tensor_cpu = tensor_gpu0.cpu()
        tensor_check = tensor_gpu1.cpu()
        is_equal = torch.allclose(tensor_cpu, tensor_check)
        print(f"  数据一致性检查: {'通过' if is_equal else '失败'}")

        # 清理
        del tensor_gpu0, tensor_gpu1, tensor_cpu, tensor_check
        torch.cuda.empty_cache()

        print(f"\n✓ 多GPU通信测试通过!")
        return True

    except Exception as e:
        print(f"\n✗ 多GPU通信测试失败!")
        print(f"错误信息: {str(e)}")
        return False


def main():
    """主测试函数"""
    print("\n" + "="*80)
    print("GPU 综合测试程序")
    print("="*80)

    results = {}

    # 1. 基本信息测试
    results['basic_info'] = test_gpu_basic_info()

    if not results['basic_info']:
        print("\n基本信息测试失败,退出测试")
        sys.exit(1)

    gpu_count = torch.cuda.device_count()

    # 2. 测试GPU 0
    if gpu_count >= 1:
        print("\n" + "="*80)
        print("开始测试 GPU 0")
        print("="*80)
        results['gpu0_compute'] = test_gpu_computation(0, matrix_size=8000, iterations=3)
        results['gpu0_memory'] = test_gpu_memory(0)

    # 3. 测试GPU 1
    if gpu_count >= 2:
        print("\n" + "="*80)
        print("开始测试 GPU 1")
        print("="*80)
        results['gpu1_compute'] = test_gpu_computation(1, matrix_size=8000, iterations=3)
        results['gpu1_memory'] = test_gpu_memory(1)

    # 4. 多GPU通信测试
    if gpu_count >= 2:
        results['multi_gpu'] = test_multi_gpu_communication()

    # 汇总结果
    print("\n" + "="*80)
    print("测试结果汇总")
    print("="*80)

    for test_name, result in results.items():
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test_name:20s}: {status}")

    # 判断整体是否通过
    all_passed = all(results.values())

    print("\n" + "="*80)
    if all_passed:
        print("所有测试通过! GPU工作正常")
    else:
        print("部分测试失败,请检查GPU状态")
    print("="*80 + "\n")

    return 0 if all_passed else 1


if __name__ == '__main__':
    try:
        exit_code = main()
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n\n测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n测试过程中发生错误: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
