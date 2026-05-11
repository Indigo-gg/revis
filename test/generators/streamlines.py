"""
Streamlines Generator
流线可视化测试数据生成器
"""

import vtk
import json
import numpy as np
from typing import Dict, Any, Tuple, Optional
from .base_generator import BaseGenerator, BACKGROUND_PRESETS, COLORMAP_CATEGORIES


class StreamlinesGenerator(BaseGenerator):
    """流线生成器"""
    
    TECHNIQUE = "streamlines"
    DATA_FILE = "streamline.vti"
    
    # 维度预设
    DENSITY_PRESETS = {
        "sparse": {"num_seeds": 15, "description": "非常稀疏，线条可数清晰"},
        "dense": {"num_seeds": 300, "description": "密集，成块覆盖"}
    }
    
    GEOMETRY_PRESETS = {
        "wire": {"use_tube": False, "use_ribbon": False, "line_width": 1.0},
        "tube": {"use_tube": True, "use_ribbon": False, "tube_radius": 0.5},
        "ribbon": {"use_tube": False, "use_ribbon": True, "ribbon_width": 1.0}
    }
    
    def generate(self, params: Dict[str, Any]) -> Tuple[str, str]:
        """
        生成流线测试样本
        
        Args:
            params: 包含以下键:
                - visual_density: "sparse" | "dense"
                - geometry_style: "wire" | "tube" | "ribbon"
                - coloring_logic: "uniform" | "mapped"
                - background_color: HEX 颜色
                - colormap_name: 颜色表名称 (仅当 mapped)
                - lighting_model: "flat" | "shaded"
                
        Returns:
            (image_path, gt_path)
        """
        scene_id = self.generate_scene_id()
        
        # 解析参数
        density = params.get("visual_density", "sparse")
        geometry = params.get("geometry_style", "tube")
        coloring = params.get("coloring_logic", "mapped")
        bg_color = params.get("background_color", "#000000")
        colormap_name = params.get("colormap_name", "Turbo")
        lighting = params.get("lighting_model", "shaded")
        
        # 加载数据
        data = self.load_data()
        
        # 获取速度场
        velocity_array = data.GetPointData().GetArray("Velocity")
        if velocity_array is None:
            raise ValueError("数据中没有 Velocity 数组")
        
        # 计算速度范围
        velocity_range = velocity_array.GetRange(-1)  # 矢量模值范围
        
        # 设置渲染器
        renderer, render_window, interactor = self.setup_renderer(bg_color)
        
        # 创建流线
        streamer = self._create_streamlines(data, density)
        
        # 应用几何样式
        poly_data = self._apply_geometry(streamer.GetOutput(), geometry)
        
        # 创建 mapper 和 actor
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(poly_data)
        
        if coloring == "mapped":
            # 颜色映射
            lut = self.create_lut(colormap_name, velocity_range)
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(velocity_range)
            mapper.ScalarVisibilityOn()
            
            # vtkStreamTracer 默认会生成 IntegrationTime 作为 Active Scalar
            # 必须显式指定 mapper 使用 Velocity 数组来进行颜色映射
            mapper.SetScalarModeToUsePointFieldData()
            mapper.SelectColorArray("Velocity")
            
            # 尝试按照向量模长着色 (VTK > 6.2 适用)
            if hasattr(mapper, 'ColorByArrayComponent'):
                # -1 表示使用所有分量的模长计算得出标量值
                mapper.ColorByArrayComponent("Velocity", -1)
        else:
            # 单色
            mapper.ScalarVisibilityOff()
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        
        if coloring == "uniform":
            actor.GetProperty().SetColor(0.8, 0.8, 0.8)  # 灰白色
        
        # 光照设置
        if lighting == "shaded":
            actor.GetProperty().SetAmbient(0.2)
            actor.GetProperty().SetDiffuse(0.7)
            actor.GetProperty().SetSpecular(0.3)
        else:
            actor.GetProperty().SetAmbient(1.0)
            actor.GetProperty().SetDiffuse(0.0)
            actor.GetProperty().SetSpecular(0.0)
        
        if geometry == "wire":
            actor.GetProperty().SetLineWidth(self.GEOMETRY_PRESETS["wire"]["line_width"])
        
        renderer.AddActor(actor)
        
        # 设置相机
        renderer.ResetCamera()
        camera_params = self.setup_camera(renderer)
        
        # 保存截图
        image_path = self.save_screenshot(render_window, f"{scene_id}.png")
        
        # 构建 Ground Truth
        gt_data = {
            "scene_id": scene_id,
            "technique": self.TECHNIQUE,
            "global_env": {
                "background_color": bg_color,
                "lighting_model": lighting,
                "coloring_state": coloring,
            },
            "object_attrs": {
                "visual_density": density,
                "geometry_style": geometry,
                "coloring_logic": coloring
            },
            "annotations": {
                "legend_exists": False,
                "axes_type": "none"
            },
            "vtk_params": {
                "num_seeds": self.DENSITY_PRESETS[density]["num_seeds"],
                "geometry_preset": self.GEOMETRY_PRESETS[geometry],
                "velocity_range": list(velocity_range)
            },
            "camera": camera_params
        }
        
        if coloring == "mapped":
            gt_data["global_env"]["colormap_category"] = self._get_colormap_category(colormap_name)
            gt_data["global_env"]["colormap_name"] = colormap_name
        
        # 保存 GT
        gt_path = self.save_ground_truth(gt_data, scene_id)
        
        print(f"[StreamlinesGenerator] 生成: {scene_id}")
        print(f"  - Density: {density}, Geometry: {geometry}, Coloring: {coloring}")
        
        return image_path, gt_path
    
    def _create_streamlines(self, data: vtk.vtkDataSet, density: str) -> vtk.vtkStreamTracer:
        """创建流线"""
        preset = self.DENSITY_PRESETS[density]
        num_seeds = preset["num_seeds"]
        
        # 获取数据边界
        bounds = data.GetBounds()
        center = [
            (bounds[0] + bounds[1]) / 2,
            (bounds[2] + bounds[3]) / 2,
            (bounds[4] + bounds[5]) / 2
        ]
        radius = min(
            bounds[1] - bounds[0],
            bounds[3] - bounds[2],
            bounds[5] - bounds[4]
        ) / 2.5
        
        # 创建种子点 (球形分布)
        seed_source = vtk.vtkPointSource()
        seed_source.SetCenter(*center)
        seed_source.SetRadius(radius)
        seed_source.SetNumberOfPoints(num_seeds)
        seed_source.Update()
        
        # 创建流线追踪器
        streamer = vtk.vtkStreamTracer()
        streamer.SetInputData(data)
        streamer.SetSourceConnection(seed_source.GetOutputPort())
        streamer.SetMaximumPropagation(500)
        streamer.SetIntegrationDirectionToBoth()
        streamer.SetIntegratorTypeToRungeKutta4()
        streamer.Update()
        
        return streamer
    
    def _apply_geometry(self, polydata: vtk.vtkPolyData, geometry: str) -> vtk.vtkPolyData:
        """应用几何样式"""
        preset = self.GEOMETRY_PRESETS[geometry]
        
        # 动态获取空间包围盒尺度，以此决定合理的基于数据集的半径/宽度
        if polydata.GetNumberOfPoints() > 0:
            bounds = polydata.GetBounds()
            diagonal = np.sqrt((bounds[1]-bounds[0])**2 + (bounds[3]-bounds[2])**2 + (bounds[5]-bounds[4])**2)
        else:
            diagonal = 100.0  # fallback
            
        if geometry == "tube":
            tube_filter = vtk.vtkTubeFilter()
            tube_filter.SetInputData(polydata)
            
            # 使用对角线的比例作为厚度基准
            scale_ratio = diagonal / 300.0
            radius = scale_ratio * (preset.get("tube_radius", 0.5) / 0.5)
            tube_filter.SetRadius(radius)
            
            tube_filter.SetNumberOfSides(8)
            tube_filter.Update()
            return tube_filter.GetOutput()
        
        elif geometry == "ribbon":
            ribbon_filter = vtk.vtkRibbonFilter()
            ribbon_filter.SetInputData(polydata)
            
            scale_ratio = diagonal / 150.0
            width = scale_ratio * preset.get("ribbon_width", 1.0)
            ribbon_filter.SetWidth(width)
            
            ribbon_filter.Update()
            return ribbon_filter.GetOutput()
        
        else:  # wire
            return polydata
    
    def _get_colormap_category(self, name: str) -> str:
        """获取颜色表类别"""
        name_lower = name.lower()
        for category, names in COLORMAP_CATEGORIES.items():
            for n in names:
                if n.lower() in name_lower or name_lower in n.lower():
                    return category
        return "rainbow"  # 默认


def generate_streamlines_samples(data_dir: str, output_dir: str, 
                                  colormap_file: Optional[str] = None):
    """
    生成流线测试样本
    
    开发阶段：生成 1 个样本
    """
    generator = StreamlinesGenerator(data_dir, output_dir, colormap_file)
    
    # 开发阶段样本
    params = {
        "visual_density": "sparse",
        "geometry_style": "tube",
        "coloring_logic": "mapped",
        "background_color": "#000000",
        "colormap_name": "Turbo",
        "lighting_model": "shaded"
    }
    
    return generator.generate(params)


if __name__ == "__main__":
    import sys
    from pathlib import Path
    
    # 获取 test_v5 目录
    script_dir = Path(__file__).parent
    test_v5_dir = script_dir.parent
    data_dir = test_v5_dir / "datasets" / "data"
    
    generate_streamlines_samples(str(data_dir), str(test_v5_dir))
