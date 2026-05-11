"""
Glyphs Generator
图符可视化测试数据生成器
"""

import vtk
import numpy as np
from typing import Dict, Any, Tuple, Optional
from .base_generator import BaseGenerator, COLORMAP_CATEGORIES


class GlyphsGenerator(BaseGenerator):
    """图符生成器"""
    
    TECHNIQUE = "glyphs"
    DATA_FILE = "glyph.vtu"
    
    # 形状预设
    SHAPE_PRESETS = {
        "arrow": lambda: GlyphsGenerator._create_arrow_source(),
        "cone": lambda: GlyphsGenerator._create_cone_source(),
        "sphere": lambda: GlyphsGenerator._create_sphere_source(),
        "cube": lambda: GlyphsGenerator._create_cube_source()
    }
    
    def generate(self, params: Dict[str, Any]) -> Tuple[str, str]:
        """
        生成图符测试样本
        
        Args:
            params: 包含以下键:
                - shape_type: "arrow" | "cone" | "sphere" | "cube"
                - scaling_mode: "uniform" | "scaled"
                - orientation: "ordered" | "varied"
                - coloring_logic: "uniform" | "mapped"
                - background_color: HEX 颜色
                - colormap_name: 颜色表名称
                - lighting_model: "flat" | "shaded"
        """
        scene_id = self.generate_scene_id()
        
        # 解析参数
        shape = params.get("shape_type", "sphere")
        scaling = params.get("scaling_mode", "scaled")
        orientation = params.get("orientation", "ordered")
        coloring = params.get("coloring_logic", "mapped")
        bg_color = params.get("background_color", "#000000")
        colormap_name = params.get("colormap_name", "Turbo")
        lighting = params.get("lighting_model", "shaded")
        
        # 加载数据
        data = self.load_data()
        
        # 设置活动标量 - 关键！
        data.GetPointData().SetActiveScalars("Pressure")
        
        # 获取标量数据范围
        scalar_range = data.GetScalarRange()
        print(f"  [Debug] Pressure range: {scalar_range}")
        print(f"  [Debug] Total points: {data.GetNumberOfPoints()}")
        
        # 获取边界
        bounds = data.GetBounds()
        center = [
            (bounds[0] + bounds[1]) / 2,
            (bounds[2] + bounds[3]) / 2,
            (bounds[4] + bounds[5]) / 2
        ]
        diagonal = np.sqrt(
            (bounds[1] - bounds[0])**2 + 
            (bounds[3] - bounds[2])**2 + 
            (bounds[5] - bounds[4])**2
        )
        
        # 设置渲染器 - 使用深色背景
        renderer, render_window, interactor = self.setup_renderer(bg_color)
        
        # 下采样点数（避免太多 glyph）
        mask = vtk.vtkMaskPoints()
        mask.SetInputData(data)
        mask.SetOnRatio(100)  # 每100个点取1个
        mask.RandomModeOn()
        mask.Update()
        
        # 创建 glyph 源
        glyph_source = self.SHAPE_PRESETS[shape]()
        
        # 创建 glyph3D
        glyph = vtk.vtkGlyph3D()
        glyph.SetInputConnection(mask.GetOutputPort())
        glyph.SetSourceConnection(glyph_source.GetOutputPort())
        
        # 计算缩放因子 - 参考 v4: diagonal / 50
        bounds = data.GetBounds()
        diagonal = np.sqrt(
            (bounds[1] - bounds[0])**2 + 
            (bounds[3] - bounds[2])**2 + 
            (bounds[5] - bounds[4])**2
        )
        scale_factor = diagonal / 80.0
        print(f"  [Debug] Diagonal: {diagonal:.4f}, Scale factor: {scale_factor:.6f}")
        
        # 缩放模式
        if scaling == "scaled":
            # 按标量值缩放大小
            glyph.SetScaleModeToScaleByScalar()
            # 需要归一化标量值，否则球太大
            glyph.SetScaleFactor(scale_factor / (scalar_range[1] - scalar_range[0]) * 2)
        else:
            # 固定大小，颜色按标量变化
            glyph.SetScaleModeToDataScalingOff()
            glyph.SetScaleFactor(scale_factor)
        
        # 颜色按标量值
        glyph.SetColorModeToColorByScalar()
        
        # 方向模式 (只对有方向的 glyph 有效，如 arrow)
        if shape in ["arrow", "cone"] and orientation == "ordered":
            # 使用法向量或速度方向
            glyph.SetVectorModeToUseVector()
        else:
            glyph.SetVectorModeToVectorRotationOff()
        
        glyph.Update()
        print(f"  [Debug] Glyph output points: {glyph.GetOutput().GetNumberOfPoints()}")
        
        # 创建 mapper 和 actor
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(glyph.GetOutputPort())
        
        if coloring == "mapped":
            lut = self.create_lut(colormap_name, scalar_range)
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(scalar_range)
            mapper.ScalarVisibilityOn()
            mapper.SetScalarModeToUsePointData()  # 确保使用点数据
        else:
            mapper.ScalarVisibilityOff()
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        
        if coloring == "uniform":
            actor.GetProperty().SetColor(0.7, 0.7, 0.9)
        
        # 光照设置
        if lighting == "shaded":
            actor.GetProperty().SetAmbient(0.3)
            actor.GetProperty().SetDiffuse(0.7)
            actor.GetProperty().SetSpecular(0.3)
        else:
            actor.GetProperty().SetAmbient(1.0)
            actor.GetProperty().SetDiffuse(0.0)
        
        renderer.AddActor(actor)
        
        # 设置相机 - 参考 v4：从 Z 方向观察
        camera = renderer.GetActiveCamera()
        camera.SetFocalPoint(center)
        camera.SetPosition(center[0], center[1], center[2] + diagonal * 1.5)
        camera.SetViewUp(0, 1, 0)
        renderer.ResetCameraClippingRange()
        
        camera_params = {
            "position": list(camera.GetPosition()),
            "focal_point": list(camera.GetFocalPoint()),
            "view_up": list(camera.GetViewUp())
        }
        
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
                "shape_type": shape,
                "scaling_mode": scaling,
                "orientation": orientation,
                "coloring_logic": coloring
            },
            "annotations": {
                "legend_exists": False,
                "axes_type": "none"
            },
            "vtk_params": {
                "scalar_range": list(scalar_range),
                "mask_ratio": 100
            },
            "camera": camera_params
        }
        
        if coloring == "mapped":
            gt_data["global_env"]["colormap_category"] = self._get_colormap_category(colormap_name)
            gt_data["global_env"]["colormap_name"] = colormap_name
        
        gt_path = self.save_ground_truth(gt_data, scene_id)
        
        print(f"[GlyphsGenerator] 生成: {scene_id}")
        print(f"  - Shape: {shape}, Scaling: {scaling}, Orientation: {orientation}")
        
        return image_path, gt_path
    
    @staticmethod
    def _create_arrow_source():
        arrow = vtk.vtkArrowSource()
        arrow.SetTipResolution(16)
        arrow.SetShaftResolution(16)
        return arrow
    
    @staticmethod
    def _create_cone_source():
        cone = vtk.vtkConeSource()
        cone.SetResolution(16)
        return cone
    
    @staticmethod
    def _create_sphere_source():
        sphere = vtk.vtkSphereSource()
        sphere.SetThetaResolution(16)
        sphere.SetPhiResolution(16)
        return sphere
    
    @staticmethod
    def _create_cube_source():
        cube = vtk.vtkCubeSource()
        return cube
    
    def _get_colormap_category(self, name: str) -> str:
        name_lower = name.lower()
        for category, names in COLORMAP_CATEGORIES.items():
            for n in names:
                if n.lower() in name_lower or name_lower in n.lower():
                    return category
        return "rainbow"


def generate_glyphs_samples(data_dir: str, output_dir: str, 
                            colormap_file: Optional[str] = None):
    """生成图符测试样本"""
    generator = GlyphsGenerator(data_dir, output_dir, colormap_file)
    
    params = {
        "shape_type": "sphere",
        "scaling_mode": "scaled",  # uniform 固定大小 / scaled 按数据值缩放
        "orientation": "ordered",
        "coloring_logic": "mapped",
        "background_color": "#2A2A3A",
        "colormap_name": "Turbo",
        "lighting_model": "shaded"
    }
    
    return generator.generate(params)
