"""
批量生成测试样本
读取 JSON 配置并生成不同参数组合的样本
"""

import sys
import argparse
import json
from pathlib import Path

# 添加项目路径
script_dir = Path(__file__).parent
project_dir = script_dir.parent
sys.path.insert(0, str(project_dir))

from generators.streamlines import StreamlinesGenerator
from generators.glyphs import GlyphsGenerator
from generators.volume import VolumeGenerator
from generators.two_d import TwoDGenerator
from generators.surface import SurfaceGenerator
from generators.wireframe import WireframeGenerator
from generators.points import PointsGenerator

# python run_all.py --data-dir project_test/test_v5/datasets/data --output-dir project_test/test_v5/out/3-20 --techniques streamlines glyphs volume 2d surface wireframe points
def main():
    parser = argparse.ArgumentParser(description="生成 SciVis 测试样本")
    parser.add_argument("--data-dir", type=str, default=None,
                        help="数据文件目录")
    parser.add_argument("--output-dir", type=str, default=None,
                        help="输出目录 (test_v5 根目录)")
    parser.add_argument("--techniques", nargs="+", 
                        default=["streamlines", "glyphs", "volume", "2d", "surface", "wireframe", "points"],
                        help="要生成的技术类型")
    parser.add_argument("--config", type=str, default="batch_config.json",
                        help="配置文件路径 (默认同目录下 batch_config.json)")
    
    args = parser.parse_args()
    
    # 默认路径
    if args.data_dir is None:
        args.data_dir = str(project_dir / "datasets" / "data")
    if args.output_dir is None:
        args.output_dir = str(project_dir)
        
    config_path = args.config
    if not Path(config_path).is_absolute():
        config_path = script_dir / config_path
        
    if not Path(config_path).exists():
        print(f"[run_all] 错误: 找不到配置文件 {config_path}")
        return

    with open(config_path, 'r', encoding='utf-8') as f:
        batch_config = json.load(f)
    
    print(f"[run_all] 数据目录: {args.data_dir}")
    print(f"[run_all] 输出目录: {args.output_dir}")
    print(f"[run_all] 配置文件: {config_path}")
    print(f"[run_all] 技术类型: {args.techniques}")
    print()
    
    results = {}
    
    generators = {
        "streamlines": StreamlinesGenerator,
        "glyphs": GlyphsGenerator,
        "volume": VolumeGenerator,
        "2d": TwoDGenerator,
        "surface": SurfaceGenerator,
        "wireframe": WireframeGenerator,
        "points": PointsGenerator,
    }
    
    for tech in args.techniques:
        if tech not in generators:
            print(f"[run_all] 警告: 未知技术类型 '{tech}'")
            continue
            
        configs = batch_config.get(tech, [])
        if not configs:
            print(f"[run_all] 警告: 配置文件中没有 {tech} 的参数，跳过...")
            continue
        
        print(f"[run_all] 正在批量生成 {tech} ({len(configs)} 组参数)...")
        gen_class = generators[tech]
        
        try:
            generator = gen_class(args.data_dir, args.output_dir)
            
            success_count = 0
            generated_samples = []
            
            for i, params in enumerate(configs):
                try:
                    img_path, gt_path = generator.generate(params)
                    success_count += 1
                    generated_samples.append((img_path, gt_path))
                except Exception as ex:
                    print(f"  [run_all] ✗ {tech} 参数组 {i+1} 生成失败: {ex}")
            
            results[tech] = {
                "success": success_count == len(configs) and success_count > 0,
                "count": len(configs),
                "success_count": success_count,
                "samples": generated_samples
            }
            print(f"[run_all] ✓ {tech} 生成完成 ({success_count}/{len(configs)})")
        except Exception as e:
            print(f"[run_all] ✗ {tech} 发生严重错误: {e}")
            results[tech] = {
                "success": False,
                "error": str(e)
            }
        print()
    
    # 汇总
    print("=" * 50)
    print("[run_all] 批量生成完成!")
    all_success = sum(1 for r in results.values() if r.get('success'))
    print(f"全部成功类型: {all_success}/{len(results)}")
    
    for tech, result in results.items():
        if result.get("success_count", 0) > 0:
            status = f"✓ ({result['success_count']}/{result.get('count', '?')})"
        else:
            status = "✗ (0)"
        print(f"  {status} {tech}")


if __name__ == "__main__":
    main()
