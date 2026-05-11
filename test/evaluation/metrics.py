"""
SciVis 特征提取评估指标 - 对错表模式
每个维度返回 {actual, expected, correct, delta?}
"""

import numpy as np
from typing import Dict, Any, List, Optional, Tuple, Union
from difflib import SequenceMatcher


# ============ 阈值配置 ============
THRESHOLDS = {
    "color_delta": 10.0,        # CIEDE2000 阈值
    "numeric_ratio": 0.10,      # 相对误差 10%
    "text_similarity": 0.8,     # 字符串相似度
    "colormap_topk": 5,         # Top-k 命中
}


# ============ 颜色相关 ============
def hex_to_lab(hex_color: str) -> Tuple[float, float, float]:
    """HEX 转 Lab 颜色空间 (简化版)"""
    hex_color = hex_color.lstrip('#')
    r = int(hex_color[0:2], 16) / 255.0
    g = int(hex_color[2:4], 16) / 255.0
    b = int(hex_color[4:6], 16) / 255.0
    
    # sRGB to XYZ
    def linearize(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    
    r, g, b = linearize(r), linearize(g), linearize(b)
    
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
    
    # XYZ to Lab (D65)
    xn, yn, zn = 0.95047, 1.0, 1.08883
    
    def f(t):
        return t ** (1/3) if t > 0.008856 else (7.787 * t) + (16/116)
    
    L = 116 * f(y/yn) - 16
    a = 500 * (f(x/xn) - f(y/yn))
    b_val = 200 * (f(y/yn) - f(z/zn))
    
    return L, a, b_val


def ciede2000(lab1: Tuple, lab2: Tuple) -> float:
    """CIEDE2000 颜色差异 (简化版)"""
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2
    
    # 简化为 CIE76
    dL = L2 - L1
    da = a2 - a1
    db = b2 - b1
    
    return np.sqrt(dL**2 + da**2 + db**2)


def check_color_match(actual: str, expected: str, 
                      threshold: float = None) -> Dict[str, Any]:
    """
    检查颜色是否匹配
    
    Returns:
        {actual, expected, delta, correct}
    """
    if threshold is None:
        threshold = THRESHOLDS["color_delta"]
    
    if not actual or not expected:
        return {"actual": actual, "expected": expected, "delta": None, "correct": None}
    
    try:
        lab1 = hex_to_lab(actual)
        lab2 = hex_to_lab(expected)
        delta = ciede2000(lab1, lab2)
        correct = bool(delta <= threshold)
        
        return {
            "actual": actual,
            "expected": expected,
            "delta": float(round(delta, 2)),
            "correct": correct
        }
    except Exception:
        return {"actual": actual, "expected": expected, "delta": None, "correct": False}


# ============ 数值相关 ============
def check_numeric_match(actual: Union[float, int], expected: Union[float, int],
                        threshold_ratio: float = None) -> Dict[str, Any]:
    """
    检查数值是否匹配
    
    Returns:
        {actual, expected, delta_ratio, correct}
    """
    if threshold_ratio is None:
        threshold_ratio = THRESHOLDS["numeric_ratio"]
    
    if actual is None or expected is None:
        return {"actual": actual, "expected": expected, "delta_ratio": None, "correct": None}
    
    if expected == 0:
        correct = actual == 0
        delta_ratio = 0.0 if correct else 1.0
    else:
        delta_ratio = abs(actual - expected) / abs(expected)
        correct = bool(delta_ratio <= threshold_ratio)
    
    return {
        "actual": actual,
        "expected": expected,
        "delta_ratio": float(round(delta_ratio, 4)),
        "correct": correct
    }


def check_range_match(actual_range: List[float], expected_range: List[float],
                      threshold_ratio: float = None) -> Dict[str, Any]:
    """
    检查数值范围是否匹配
    """
    if threshold_ratio is None:
        threshold_ratio = THRESHOLDS["numeric_ratio"]
    
    if not actual_range or not expected_range:
        return {"actual": actual_range, "expected": expected_range, "correct": None}
    
    min_match = check_numeric_match(actual_range[0], expected_range[0], threshold_ratio)
    max_match = check_numeric_match(actual_range[1], expected_range[1], threshold_ratio)
    
    correct = bool(min_match["correct"] and max_match["correct"])
    
    return {
        "actual": actual_range,
        "expected": expected_range,
        "correct": correct,
        "details": {"min": min_match, "max": max_match}
    }


# ============ 文本相关 ============
def text_similarity(a: str, b: str) -> float:
    """计算字符串相似度"""
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def check_text_match(actual: str, expected: str,
                     threshold: float = None) -> Dict[str, Any]:
    """
    检查文本是否匹配
    """
    if threshold is None:
        threshold = THRESHOLDS["text_similarity"]
    
    if not actual or not expected:
        return {"actual": actual, "expected": expected, "similarity": None, "correct": None}
    
    sim = text_similarity(actual, expected)
    correct = sim >= threshold
    
    return {
        "actual": actual,
        "expected": expected,
        "similarity": round(sim, 3),
        "correct": correct
    }


# ============ 分类相关 ============
def check_exact_match(actual: Any, expected: Any) -> Dict[str, Any]:
    """
    检查精确匹配
    """
    if actual is None or expected is None:
        return {"actual": actual, "expected": expected, "correct": None}
    
    # 字符串比较忽略大小写
    if isinstance(actual, str) and isinstance(expected, str):
        correct = actual.lower().strip() == expected.lower().strip()
    else:
        correct = actual == expected
    
    return {
        "actual": actual,
        "expected": expected,
        "correct": correct
    }


def check_topk_match(actual_list: List[str], expected: str,
                     k: int = None) -> Dict[str, Any]:
    """
    检查 Top-k 命中
    """
    if k is None:
        k = THRESHOLDS["colormap_topk"]
    
    if not actual_list or not expected:
        return {"actual": actual_list, "expected": expected, "correct": None}
    
    # 取前 k 个
    topk = actual_list[:k] if isinstance(actual_list, list) else [actual_list]
    
    # 检查是否命中
    expected_lower = expected.lower().strip()
    correct = any(a.lower().strip() == expected_lower for a in topk)
    
    return {
        "actual": topk,
        "expected": expected,
        "correct": correct
    }


# ============ 依赖掩码 ============
def compute_mask(technique: str, coloring_state: str) -> Dict[str, bool]:
    """
    计算评估掩码 v6 — 与 ground_truth.schema.json 对齐

    Returns:
        维度名 -> 是否评估
    """
    mask = {
        # 全局维度 - 总是评估
        "technique": True,
        "background_color": True,
        "lighting_model": True,
        "coloring_state": True,

        # 颜色相关 - 依赖 coloring_state
        "colormap_category": coloring_state == "mapped",
        "colormap_name": coloring_state == "mapped",

        # 标注 - 总是评估
        "legend_exists": True,
        "legend_var_name": True,
        "legend_range": True,
        "legend_orientation": True,
        "axes_type": True,
        "time_step_text": True,
    }

    # 技术专属维度 — v6 schema field names
    technique_specific = {
        "surface": ["surface_origin", "shading_material", "mesh_overlay", "coloring_logic"],
        "volume": ["transfer_mode", "shadows", "smoothness", "blend_mode", "shade_enabled", "opacity_preset"],
        "streamlines": ["visual_density", "geometry_style", "coloring_logic", "seed_strategy"],
        "glyphs": ["shape_type", "scaling_mode", "orientation", "coloring_logic"],
        "wireframe": ["render_style", "line_coloring"],
        "slice": ["representation", "orientation", "interpolation"],
        "points": ["rendering_primitive", "coloring_logic", "distribution"],
    }

    for tech, attrs in technique_specific.items():
        for attr in attrs:
            mask[attr] = (technique == tech)

    return mask
