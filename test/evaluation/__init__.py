"""
SciVis Feature Extraction Evaluation Package
"""

from .metrics import (
    check_color_match,
    check_exact_match,
    check_topk_match,
    check_text_match,
    check_range_match,
    check_numeric_match,
    compute_mask,
    THRESHOLDS,
)

from .evaluator import Evaluator

__all__ = [
    'check_color_match',
    'check_exact_match',
    'check_topk_match',
    'check_text_match',
    'check_range_match',
    'check_numeric_match',
    'compute_mask',
    'THRESHOLDS',
    'Evaluator',
]
