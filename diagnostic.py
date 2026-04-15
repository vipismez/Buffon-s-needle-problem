"""
诊断脚本：验证蒲丰投针问题的相交判断逻辑和 π 估算
"""
import math
import random


def check_hit_standard(y_center: float, spacing: float, length: float, theta: float) -> bool:
    """
    标准的相交判断：检查针是否与任意平行线相交
    
    这种方法直接检查针的y轴范围内是否包含某条平行线
    """
    dy = 0.5 * length * math.sin(theta)
    y_min = y_center - dy
    y_max = y_center + dy
    
    # 找到y_min所在的最近下方线
    line_below = math.floor(y_min / spacing) * spacing
    
    # 检查这条线及其上一条线是否在针的范围内
    for line_y in [line_below, line_below + spacing]:
        if y_min <= line_y <= y_max:
            return True
    return False


def check_hit_modulo(y_center: float, spacing: float, length: float, theta: float) -> bool:
    """
    模运算方式的相交判断（当前代码使用的方式）
    """
    dy = 0.5 * length * math.sin(theta)
    mod = y_center % spacing
    dist_to_nearest_line = min(mod, spacing - mod)
    return dist_to_nearest_line <= dy


def simulate_buffon(num_needles: int, spacing: float, length: float, method: str = "modulo") -> tuple[int, float, float]:
    """
    蒲丰投针模拟
    
    Args:
        num_needles: 投针次数
        spacing: 平行线间距
        length: 针长
        method: 相交判断方法 ("modulo" 或 "standard")
    
    Returns:
        (命中次数, 命中率, 估算的π)
    """
    if length > spacing:
        print(f"警告：针长 {length} > 线距 {spacing}，公式不适用")
    
    hit_count = 0
    checker = check_hit_modulo if method == "modulo" else check_hit_standard
    
    for _ in range(num_needles):
        y_center = random.uniform(0, spacing * 10)  # 跨越多个周期以增加统计可靠性
        theta = random.uniform(0.0, math.pi)
        
        if checker(y_center, spacing, length, theta):
            hit_count += 1
    
    hit_ratio = hit_count / num_needles
    
    # π估算：2*L*N / (t*H)
    if hit_count > 0:
        pi_est = (2.0 * length * num_needles) / (spacing * hit_count)
    else:
        pi_est = float('inf')
    
    return hit_count, hit_ratio, pi_est


def verify_specific_case(spacing: float, length: float) -> None:
    """
    验证特定参数下的理论vs实际命中率
    """
    print(f"\n{'='*60}")
    print(f"参数: 线距 t={spacing}, 针长 L={length}")
    print(f"{'='*60}")
    
    # 理论命中率
    theoretical_ratio = (2.0 * length) / (math.pi * spacing)
    print(f"理论命中率: 2*L/(π*t) = 2*{length}/(π*{spacing}) = {theoretical_ratio:.6f}")
    
    # 模拟1: 原始方法
    hits1, ratio1, pi1 = simulate_buffon(100000, spacing, length, "modulo")
    error1 = abs(pi1 - math.pi) / math.pi * 100
    print(f"\n【模运算方式】")
    print(f"  命中数: {hits1}, 命中率: {ratio1:.6f}")
    print(f"  π估算值: {pi1:.8f} (误差: {error1:.4f}%)")
    
    # 模拟2: 标准方法（作为参考）
    random.seed(42)  # 使用相同种子进行对比
    hits2, ratio2, pi2 = simulate_buffon(100000, spacing, length, "standard")
    error2 = abs(pi2 - math.pi) / math.pi * 100
    print(f"\n【标准方式（参考）】")
    print(f"  命中数: {hits2}, 命中率: {ratio2:.6f}")
    print(f"  π估算值: {pi2:.8f} (误差: {error2:.4f}%)")
    
    print(f"\n实际π = {math.pi:.8f}")
    print(f"理论命中率 vs 实际:")
    print(f"  模运算方式: {ratio1:.6f} (理论: {theoretical_ratio:.6f}, 差: {abs(ratio1 - theoretical_ratio):.6f})")
    print(f"  标准方式:   {ratio2:.6f} (理论: {theoretical_ratio:.6f}, 差: {abs(ratio2 - theoretical_ratio):.6f})")


if __name__ == "__main__":
    # 测试默认参数
    random.seed(42)
    verify_specific_case(spacing=10.0, length=8.0)
    
    # 测试针长接近线距的情况
    random.seed(42)
    verify_specific_case(spacing=10.0, length=9.8)
    
    # 测试较小的针
    random.seed(42)
    verify_specific_case(spacing=10.0, length=5.0)
