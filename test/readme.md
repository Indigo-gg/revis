# SciVis 特征提取评测框架 v6

科学可视化参数提取评估系统，用于测试和评估可视化风格提取算法。

v6 更新：与 `ground_truth.schema.json` v6 对齐，新增 dataset、camera 评估，technique 枚举从 `2d` 改为 `slice` + `points`，volume/streamlines/glyphs 属性扩展。

## 项目结构

```
test/
├── generators/          # 测试数据生成模块
│   ├── base_generator.py   # 生成器基类
│   ├── streamlines.py      # 流线可视化
│   ├── glyphs.py           # 符号可视化
│   ├── volume.py           # 体渲染
│   ├── two_d.py            # 切片可视化 (slice)
│   ├── surface.py          # 表面/等值面
│   ├── wireframe.py        # 线框可视化
│   ├── points.py           # 点云/粒子
│   └── run_all.py          # 批量生成脚本
├── evaluation/          # 评估模块
│   ├── metrics.py          # 评估指标 (对错表)
│   └── evaluator.py        # 评估器
├── config/
│   └── weights.json        # 评估权重配置
├── schema/
│   └── groundtruth_schema.json  # GT JSON Schema (v6)
├── datasets/data/       # 数据源
├── test_image/          # 生成的测试图像
├── ground_truth/        # Ground Truth 参数
├── process_image/       # 待评估的提取结果
└── results/             # 评估结果
```

## 快速开始

### 1. 生成测试数据
```bash
python generators/run_all.py
python generators/run_all.py --techniques streamlines glyphs
```

### 2. 评估提取结果
```bash
python evaluation/evaluator.py --gt-dir ground_truth --pred-file process_image/predictions.json --output results/report.json
```

## 支持的可视化技术

| 技术 | 数据文件 | 专属维度 (v6) |
|:---|:---|:---|
| Surface | surface.vti | surface_origin, shading_material, mesh_overlay, coloring_logic |
| Volume | volume.vti | transfer_mode, shadows, smoothness, **blend_mode, shade_enabled, opacity_preset** |
| Streamlines | streamline.vti | visual_density, geometry_style, coloring_logic, **seed_strategy** |
| Glyphs | glyph.vtu | shape_type, scaling_mode, orientation, coloring_logic |
| Wireframe | wireframe.vtp | render_style, line_coloring |
| **Slice** | slice.vti | representation, orientation, interpolation |
| **Points** | point.vtp | rendering_primitive, coloring_logic, distribution |

## 评估模式：对错表

每个维度输出 `{actual, expected, correct, delta?}` 格式：

```json
{
  "technique": {"actual": "volume", "expected": "volume", "correct": true},
  "background_color": {"actual": "#1A1A2E", "expected": "#1B1B2F", "delta": 1.2, "correct": true},
  "colormap_name": {"actual": ["Turbo", "Jet"], "expected": "Turbo", "correct": true},
  "blend_mode": {"actual": "composite", "expected": "composite", "correct": true}
}
```

### 阈值配置

| 维度类型 | 判断方式 | 阈值 |
|:---|:---|:---|
| 分类维度 | 精确匹配 | - |
| 颜色维度 | CIEDE2000 | < 10.0 |
| 数值维度 | 相对误差 | < 10% |
| 文本维度 | 相似度 | > 0.8 |
| Colormap | Top-k 命中 | k=5 |

### 依赖掩码

- `coloring_state = uniform` → `colormap_*` 维度置空
- 技术类型不匹配 → 该技术专属维度置空
- `legend_exists = false` → `legend_var_name`, `legend_range` 置空

### 一票否决

如果 `technique` 根分类错误，该样本总得分为 0。

## 三层数据模型

评估框架对应三层数据结构：

| 层 | 用途 | 评估中的角色 |
|:---|:---|:---|
| **Ground Truth** | 评估"答案" | 作为 expected 值 |
| **GSP** | Agent 从图像探索的参数 | 作为 actual 值（agent 提取结果） |
| **ParameterSheet** | 代码生成输入 | 不直接参与评估 |

评估时，prediction（agent 输出）与 ground truth 逐维度对比。

## v5 → v6 变更

| 变更 | v5 | v6 |
|:---|:---|:---|
| technique 枚举 | `2d` | `slice` + `points` |
| colormap 结构 | `global_env.colormap_category` | `global_env.colormap.category` |
| lighting_model | `flat, shaded` | `flat, gouraud, phong` |
| volume 属性 | 3 个 | 6 个 (+blend_mode, shade_enabled, opacity_preset) |
| streamlines 属性 | 3 个 | 4 个 (+seed_strategy) |
| dataset | 无 | data_type, scalar_name, scalar_range |
| camera | 仅结构 | 增加 view_angle, confidence |
| annotations | 4 个字段 | 7 个 (+legend_orientation, time_step_text, statistics_text) |

## 环境要求

```bash
conda activate vtk
# 或
D:\envs\anaconda\envs\vtk\python.exe
```

## 维度参考

详见 [main.pdf](main.pdf) 和 `params.tex` 中的评估体系章节。
