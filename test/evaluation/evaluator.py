"""
SciVis 特征提取评估器 v6 — 对错表模式
输出格式: {actual, expected, correct, delta?}

与 ground_truth.schema.json v6 对齐：
- technique 枚举: surface, volume, streamlines, glyphs, wireframe, slice, points
- global_env.colormap 为嵌套对象 (category, name_candidates, control_points)
- 新增 dataset, camera 评估
- annotations 扩展: legend_orientation, time_step_text
"""

import json
import os
from typing import Dict, Any, List, Optional
from pathlib import Path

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


class Evaluator:
    """对错表评估器"""

    def __init__(self, gt_dir: str, config_dir: Optional[str] = None):
        self.gt_dir = Path(gt_dir)
        self.config_dir = Path(config_dir) if config_dir else None

        self.thresholds = THRESHOLDS.copy()
        if self.config_dir:
            threshold_file = self.config_dir / "thresholds.json"
            if threshold_file.exists():
                with open(threshold_file, 'r') as f:
                    self.thresholds.update(json.load(f))

    def load_ground_truth(self, scene_id: str) -> Dict[str, Any]:
        gt_path = self.gt_dir / f"{scene_id}.json"
        if not gt_path.exists():
            raise FileNotFoundError(f"Ground Truth not found: {gt_path}")
        with open(gt_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def evaluate_single(self, prediction: Dict[str, Any],
                        ground_truth: Dict[str, Any]) -> Dict[str, Any]:
        scene_id = ground_truth.get("scene_id", "unknown")
        gt_technique = ground_truth.get("technique", "")
        gt_global = ground_truth.get("global_env", {})
        gt_object = ground_truth.get("object_attrs", {})
        gt_annot = ground_truth.get("annotations", {})
        gt_dataset = ground_truth.get("dataset", {})
        gt_camera = ground_truth.get("camera", {})

        pred_technique = prediction.get("technique", "")
        pred_global = prediction.get("global_env", {})
        pred_object = prediction.get("object_attrs", {})
        pred_annot = prediction.get("annotations", {})
        pred_dataset = prediction.get("dataset", {})
        pred_camera = prediction.get("camera", {})

        coloring_state = gt_global.get("coloring_state", "mapped")
        mask = compute_mask(gt_technique, coloring_state)

        dimensions = {}

        # === 0. 根分类 (一票否决) ===
        dimensions["technique"] = check_exact_match(pred_technique, gt_technique)

        # === 1. Dataset ===
        if gt_dataset:
            dimensions["data_type"] = check_exact_match(
                pred_dataset.get("data_type"),
                gt_dataset.get("data_type")
            )
            if gt_dataset.get("scalar_name"):
                dimensions["scalar_name"] = check_text_match(
                    pred_dataset.get("scalar_name"),
                    gt_dataset.get("scalar_name")
                )
            if gt_dataset.get("scalar_range"):
                dimensions["scalar_range"] = check_range_match(
                    pred_dataset.get("scalar_range"),
                    gt_dataset.get("scalar_range")
                )

        # === 2. 全局环境 ===
        if mask.get("background_color", True):
            dimensions["background_color"] = check_color_match(
                pred_global.get("background_color"),
                gt_global.get("background_color")
            )

        if mask.get("lighting_model", True):
            dimensions["lighting_model"] = check_exact_match(
                pred_global.get("lighting_model"),
                gt_global.get("lighting_model")
            )

        if mask.get("coloring_state", True):
            dimensions["coloring_state"] = check_exact_match(
                pred_global.get("coloring_state"),
                gt_global.get("coloring_state")
            )

        # colormap (v6: nested under global_env.colormap)
        gt_colormap = gt_global.get("colormap") or {}
        pred_colormap = pred_global.get("colormap") or {}

        if mask.get("colormap_category", False):
            dimensions["colormap_category"] = check_exact_match(
                pred_colormap.get("category"),
                gt_colormap.get("category")
            )

        if mask.get("colormap_name", False):
            pred_cmap = pred_colormap.get("name_candidates") or pred_colormap.get("name")
            if isinstance(pred_cmap, str):
                pred_cmap = [pred_cmap]
            gt_cmap_name = gt_colormap.get("name") or (
                gt_colormap.get("name_candidates", [None])[0]
                if isinstance(gt_colormap.get("name_candidates"), list) else None
            )
            dimensions["colormap_name"] = check_topk_match(pred_cmap, gt_cmap_name)

        # === 3. Annotations ===
        if mask.get("legend_exists", True):
            dimensions["legend_exists"] = check_exact_match(
                pred_annot.get("legend_exists"),
                gt_annot.get("legend_exists")
            )

        if gt_annot.get("legend_exists") and gt_annot.get("legend_var_name"):
            dimensions["legend_var_name"] = check_text_match(
                pred_annot.get("legend_var_name"),
                gt_annot.get("legend_var_name")
            )

        if gt_annot.get("legend_exists") and gt_annot.get("legend_range"):
            dimensions["legend_range"] = check_range_match(
                pred_annot.get("legend_range"),
                gt_annot.get("legend_range")
            )

        if gt_annot.get("legend_orientation"):
            dimensions["legend_orientation"] = check_exact_match(
                pred_annot.get("legend_orientation"),
                gt_annot.get("legend_orientation")
            )

        if mask.get("axes_type", True):
            dimensions["axes_type"] = check_exact_match(
                pred_annot.get("axes_type"),
                gt_annot.get("axes_type")
            )

        if gt_annot.get("time_step_text"):
            dimensions["time_step_text"] = check_text_match(
                pred_annot.get("time_step_text"),
                gt_annot.get("time_step_text")
            )

        # === 4. 技术专属属性 ===
        technique_attrs = self._get_technique_attrs(gt_technique)
        for attr in technique_attrs:
            if mask.get(attr, False):
                dimensions[attr] = check_exact_match(
                    pred_object.get(attr),
                    gt_object.get(attr)
                )

        # === 5. Camera ===
        if gt_camera and gt_camera.get("position"):
            for cam_key in ["position", "focal_point"]:
                gt_val = gt_camera.get(cam_key)
                pred_val = pred_camera.get(cam_key)
                if gt_val and pred_val and len(gt_val) == len(pred_val):
                    import math
                    dist = math.sqrt(sum((a - b) ** 2 for a, b in zip(pred_val, gt_val)))
                    gt_norm = math.sqrt(sum(v ** 2 for v in gt_val)) or 1.0
                    rel_error = dist / gt_norm
                    dimensions[f"camera_{cam_key}"] = {
                        "actual": pred_val,
                        "expected": gt_val,
                        "delta_ratio": round(rel_error, 4),
                        "correct": rel_error < 0.5
                    }

        # === 6. 汇总 ===
        summary = self._compute_summary(dimensions)

        return {
            "scene_id": scene_id,
            "technique": gt_technique,
            "dimensions": dimensions,
            "summary": summary
        }

    def _get_technique_attrs(self, technique: str) -> List[str]:
        """获取技术专属属性列表 — v6 schema 对齐"""
        attrs_map = {
            "surface": ["surface_origin", "shading_material", "mesh_overlay", "coloring_logic"],
            "volume": ["transfer_mode", "shadows", "smoothness", "blend_mode", "shade_enabled", "opacity_preset"],
            "streamlines": ["visual_density", "geometry_style", "coloring_logic", "seed_strategy"],
            "glyphs": ["shape_type", "scaling_mode", "orientation", "coloring_logic"],
            "wireframe": ["render_style", "line_coloring"],
            "slice": ["representation", "orientation", "interpolation"],
            "points": ["rendering_primitive", "coloring_logic", "distribution"],
        }
        return attrs_map.get(technique, [])

    def _compute_summary(self, dimensions: Dict[str, Dict]) -> Dict[str, int]:
        total = 0
        correct = 0
        incorrect = 0
        skipped = 0

        for dim_name, result in dimensions.items():
            is_correct = result.get("correct")
            if is_correct is None:
                skipped += 1
            elif is_correct:
                total += 1
                correct += 1
            else:
                total += 1
                incorrect += 1

        return {
            "total": total,
            "correct": correct,
            "incorrect": incorrect,
            "skipped": skipped,
            "accuracy": round(correct / total, 4) if total > 0 else 0.0
        }

    def evaluate_batch(self, predictions: List[Dict[str, Any]]) -> Dict[str, Any]:
        results = []
        for pred in predictions:
            scene_id = pred.get("scene_id", "")
            try:
                gt = self.load_ground_truth(scene_id)
                result = self.evaluate_single(pred, gt)
                results.append(result)
            except FileNotFoundError as e:
                results.append({
                    "scene_id": scene_id,
                    "error": str(e),
                    "dimensions": {},
                    "summary": {"total": 0, "correct": 0, "incorrect": 0, "skipped": 0}
                })

        total_correct = sum(r["summary"]["correct"] for r in results)
        total_items = sum(r["summary"]["total"] for r in results)

        # 按技术类型分组统计
        per_technique = {}
        for r in results:
            tech = r.get("technique", "unknown")
            if tech not in per_technique:
                per_technique[tech] = {"correct": 0, "total": 0, "samples": 0}
            per_technique[tech]["correct"] += r["summary"]["correct"]
            per_technique[tech]["total"] += r["summary"]["total"]
            per_technique[tech]["samples"] += 1

        for tech, stats in per_technique.items():
            stats["accuracy"] = round(stats["correct"] / stats["total"], 4) if stats["total"] > 0 else 0.0

        aggregate = {
            "num_samples": len(results),
            "total_dimensions": total_items,
            "total_correct": total_correct,
            "overall_accuracy": round(total_correct / total_items, 4) if total_items > 0 else 0.0,
            "per_technique": per_technique,
            "veto_triggered": sum(
                1 for r in results
                if r.get("dimensions", {}).get("technique", {}).get("correct") is False
            )
        }

        return {"results": results, "aggregate": aggregate}

    def save_results(self, results: Dict[str, Any], output_path: str):
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"[Evaluator] 结果已保存: {output_path}")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="SciVis 评估器 v6")
    parser.add_argument("--gt-dir", type=str, required=True, help="Ground Truth 目录")
    parser.add_argument("--pred-file", type=str, required=True, help="预测结果文件")
    parser.add_argument("--output", type=str, default="evaluation_results.json", help="输出文件")

    args = parser.parse_args()

    evaluator = Evaluator(args.gt_dir)

    with open(args.pred_file, 'r', encoding='utf-8') as f:
        predictions = json.load(f)

    if isinstance(predictions, dict):
        predictions = [predictions]

    results = evaluator.evaluate_batch(predictions)
    evaluator.save_results(results, args.output)

    print(f"\n=== 评估完成 (v6) ===")
    print(f"样本数: {results['aggregate']['num_samples']}")
    print(f"总维度数: {results['aggregate']['total_dimensions']}")
    print(f"正确数: {results['aggregate']['total_correct']}")
    print(f"准确率: {results['aggregate']['overall_accuracy']:.2%}")
    print(f"一票否决触发: {results['aggregate']['veto_triggered']} 次")

    if results['aggregate']['per_technique']:
        print(f"\n--- 按技术类型 ---")
        for tech, stats in results['aggregate']['per_technique'].items():
            print(f"  {tech}: {stats['accuracy']:.2%} ({stats['correct']}/{stats['total']}, {stats['samples']} samples)")


if __name__ == "__main__":
    main()
