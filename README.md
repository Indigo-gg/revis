# SciVis Agent

科学可视化图像场景提取与迁移 Agent。项目目标是从一张科学可视化参考图出发，提取可迁移的视觉特征，并把这些特征转换为 VTK.js 场景配置、代码模板参数，或对已有 VTK.js 代码的修改计划。

当前阶段只建立项目框架和规格文档，暂不实现代码。

## 项目定位

SciVis Agent 不是单纯的“看图描述”工具，而是一个带工具调用能力的 agent harness：

```text
用户输入文本 + 参考图
  -> Agent 规划
  -> 调用图像提取工具
  -> 汇总结构化特征 JSON
  -> 按场景选择迁移策略
  -> 输出 VTK.js 模板代码或代码修改计划
```

第一版的承诺范围是：

- 提取参考图中的主要配色、背景色、色条、图例文字和基础构图信息
- 将提取结果标准化为可检查的 `SciVisFeature` JSON
- 在用户只有数据文件时，生成 VTK.js 模板代码
- 在用户已有 VTK.js 代码时，生成代码替换计划，等待用户确认后再执行

第一版不承诺：

- 从单张截图精确恢复真实相机矩阵
- 精确还原体渲染不透明度传递函数
- 无人工确认地修改用户已有代码
- 对所有科学可视化类型都自动适配

## 推荐目录结构

```text
scivis-agent/
  README.md
  docs/
    SPEC.md
  src/
    scivis_agent/
      agent/
      tools/
      skills/
      migration/
      schemas/
  templates/
    volume_rendering/
    slice_plane/
    isosurface/
  skills/
    scivis-feature-schema/
    vtkjs-colormap/
    vtkjs-volume-rendering/
    vtkjs-camera/
    vtkjs-code-migration/
  examples/
    images/
    data/
    vtkjs/
  tests/
```

目录职责：

| 路径 | 职责 |
|---|---|
| `src/scivis_agent/agent/` | Agent loop、状态管理、prompt 组装、错误恢复 |
| `src/scivis_agent/tools/` | 图像分析、OCR、色条检测、文件读写等工具 |
| `src/scivis_agent/schemas/` | 结构化数据契约，如 `SciVisFeature`、`MigrationPlan` |
| `src/scivis_agent/migration/` | 模板生成、代码分析、代码替换计划 |
| `templates/` | VTK.js 可运行模板 |
| `skills/` | 领域知识，按需加载，不默认塞进系统提示词 |
| `examples/` | 示例输入图片、数据文件和生成结果 |
| `tests/` | 工具级测试、schema 测试、端到端样例测试 |

## 核心工作流

### 场景 A：模板生成

用户只有科学数据文件，没有现成代码。

```text
参考图 + 用户需求 + 数据路径
  -> 提取图像特征
  -> 匹配 VTK.js 模板
  -> 填充模板参数
  -> 输出可运行文件
```

### 场景 B：代码替换

用户已经有 VTK.js 代码。

```text
参考图 + 用户需求 + 代码路径
  -> 提取图像特征
  -> 分析现有代码
  -> 生成 MigrationPlan
  -> 展示给用户确认
  -> 执行批准的修改
  -> 输出 diff 和变更报告
```

场景 B 默认必须经过用户确认。

## 第一阶段 MVP

第一阶段只做最小闭环：

1. 接收用户文本和图像路径
2. 调用 3 个核心提取工具：
   - `extract_palette`
   - `detect_colorbar`
   - `ocr_regions`
3. 生成统一的 `SciVisFeature` JSON
4. 基于首批 VTK.js 模板生成可运行初稿：
   - `volume_rendering`
   - `slice_plane`
   - `isosurface`

## 已确认技术选择

| 项目 | 选择 |
|---|---|
| 模型 SDK | OpenAI SDK，便于接入自定义模型 |
| OCR | 优先选择实现和安装最简单的方案，第一版保持可替换 |
| VTK.js 模板项目 | Vite |
| 数据路径 | 第一版只支持本地路径 |
| 首批模板 | 体渲染、切面、等值面都做简单版本 |
| JS 代码分析 | 允许引入 AST 依赖，用于更稳的代码替换 |

## 设计原则

- 工具输出必须结构化，尽量不要只返回自然语言
- 所有从图像估计出来的信息都必须带 `confidence`
- 单张图片无法唯一确定的信息要标记为 `estimated` 或 `unknown`
- 代码替换必须先生成计划，不能直接修改
- skill 只存可操作的领域知识，不存大段完整 API 文档
- 第一版工具保持少而稳定，后续根据失败案例扩展

## 当前状态

- [x] 创建项目框架
- [x] 编写 README
- [x] 编写规格文档
- [x] 实现 agent loop 地基
- [x] 实现核心图像提取工具的简化版
- [x] 实现 VTK.js 模板生成的简化版
- [x] 实现场景 B 的代码分析和替换计划骨架
- [ ] 接入完整 OCR/AST 后端
- [ ] 完善真实 VTK.js reader/actor 渲染模板

## 命令行入口

安装依赖后可以用 OpenAI SDK 运行：

```sh
scivis-agent --request "按参考图风格生成 VTK.js 代码" --image examples/images/ref.png --data examples/data/thermal.vti
```

或直接运行模块：

```sh
python -m scivis_agent.cli --request "分析这张图" --image examples/images/ref.png --data examples/data/thermal.vti
```

详细规格见 [docs/SPEC.md](docs/SPEC.md)。

底层 agent harness 设计见 [docs/AGENT_ARCHITECTURE.md](docs/AGENT_ARCHITECTURE.md)。

简洁整体架构图见 [docs/ARCHITECTURE_DIAGRAM.md](docs/ARCHITECTURE_DIAGRAM.md)。
