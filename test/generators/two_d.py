"""
2D Representation Generator
切片可视化测试数据生成器
"""

import vtk
import numpy as np
from typing import Dict, Any, Tuple, Optional
from .base_generator import BaseGenerator, COLORMAP_CATEGORIES


class TwoDGenerator(BaseGenerator):
    """切片生成器"""
    
    TECHNIQUE = "2d"
    DATA_FILE = "slice.vti"
    
    def generate(self, params: Dict[str, Any]) -> Tuple[str, str]:
        """
        生成切片测试样本
        
        Args:
            params: 包含以下键:
                - representation: "filled" | "contour_lines" | "crinkle"
                - orientation: "orthogonal" | "oblique"
                - interpolation: "blocky" | "smooth"
                - background_color: HEX 颜色
                - colormap_name: 颜色表名称
                - lighting_model: "flat" | "shaded"
        """
        scene_id = self.generate_scene_id()
        
        # 解析参数
        representation = params.get("representation", "filled")
        orientation = params.get("orientation", "orthogonal")
        interpolation = params.get("interpolation", "smooth")
        bg_color = params.get("background_color", "#1A1A2E")  # 深色背景更容易看到
        colormap_name = params.get("colormap_name", "Viridis")
        lighting = params.get("lighting_model", "flat")
        
        # 加载数据
        data = self.load_data()
        
        # 设置活动标量 - 关键！使用 Temperature 字段
        data.GetPointData().SetActiveScalars("Temperature")
        scalar_range = data.GetScalarRange()
        print(f"  [Debug] Temperature range: {scalar_range}")
        
        # 获取数据边界
        bounds = data.GetBounds()
        
        # 计算切片位置 - 使用 Y 方向 95% 位置（参考 v4）
        plane_y = bounds[2] + (bounds[3] - bounds[2]) * 0.95
        plane_origin = [
            (bounds[0] + bounds[1]) / 2,
            plane_y,
            (bounds[4] + bounds[5]) / 2
        ]
        
        # 设置渲染器
        renderer, render_window, interactor = self.setup_renderer(bg_color)
        
        # 创建切片平面
        plane = vtk.vtkPlane()
        plane.SetOrigin(plane_origin)
        
        if orientation == "orthogonal":
            plane.SetNormal(0, 1, 0)  # Y 平面 (XZ 切面) - 参考 v4
        else:
            # 斜切
            plane.SetNormal(0.5, 0.5, 0.707)
        
        # 创建切片
        cutter = vtk.vtkCutter()
        cutter.SetInputData(data)
        cutter.SetCutFunction(plane)
        cutter.Update()
        
        print(f"  [Debug] Cutter output points: {cutter.GetOutput().GetNumberOfPoints()}")
        
        if representation == "filled":
            # 填充面
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(cutter.GetOutputPort())
            
            lut = self.create_lut(colormap_name, scalar_range)
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(scalar_range)
            mapper.ScalarVisibilityOn()
            
            # 插值模式
            if interpolation == "smooth":
                mapper.InterpolateScalarsBeforeMappingOn()
            else:
                mapper.InterpolateScalarsBeforeMappingOff()
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            
        elif representation == "contour_lines":
            # 等值线
            contour = vtk.vtkContourFilter()
            contour.SetInputConnection(cutter.GetOutputPort())
            contour.GenerateValues(10, scalar_range[0], scalar_range[1])
            contour.Update()
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(contour.GetOutputPort())
            
            lut = self.create_lut(colormap_name, scalar_range)
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(scalar_range)
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetLineWidth(2.0)
            
        else:  # crinkle
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(cutter.GetOutputPort())
            
            lut = self.create_lut(colormap_name, scalar_range)
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(scalar_range)
            mapper.InterpolateScalarsBeforeMappingOff()
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().EdgeVisibilityOn()
            actor.GetProperty().SetEdgeColor(0, 0, 0)
        
        # 光照设置
        if lighting == "shaded":
            actor.GetProperty().SetAmbient(0.3)
            actor.GetProperty().SetDiffuse(0.6)
        else:
            actor.GetProperty().SetAmbient(1.0)
            actor.GetProperty().SetDiffuse(0.0)
        
        renderer.AddActor(actor)
        
        # 设置相机 - 参考 v4：从 Y 方向观察
        camera = renderer.GetActiveCamera()
        camera.SetPosition(plane_origin[0], bounds[3] + (bounds[3] - bounds[2]) * 2, plane_origin[2])
        camera.SetFocalPoint(plane_origin)
        camera.SetViewUp(0, 0, 1)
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
                "coloring_state": "mapped",
                "colormap_category": self._get_colormap_category(colormap_name),
                "colormap_name": colormap_name
            },
            "object_attrs": {
                "representation": representation,
                "orientation": orientation,
                "interpolation": interpolation
            },
            "annotations": {
                "legend_exists": False,
                "axes_type": "none"
            },
            "vtk_params": {
                "plane_origin": plane_origin,
                "plane_normal": list(plane.GetNormal()),
                "scalar_range": list(scalar_range),
                "scalar_field": "Temperature"
            },
            "camera": camera_params
        }
        
        gt_path = self.save_ground_truth(gt_data, scene_id)
        
        print(f"[TwoDGenerator] 生成: {scene_id}")
        print(f"  - Repr: {representation}, Orient: {orientation}, Interp: {interpolation}")
        
        return image_path, gt_path
    
    def _get_colormap_category(self, name: str) -> str:
        name_lower = name.lower()
        for category, names in COLORMAP_CATEGORIES.items():
            for n in names:
                if n.lower() in name_lower or name_lower in n.lower():
                    return category
        return "viridis_like"


def generate_2d_samples(data_dir: str, output_dir: str,
                           colormap_file: Optional[str] = None):
    """生成切片测试样本"""
    generator = TwoDGenerator(data_dir, output_dir, colormap_file)
    
    params = {
        "representation": "filled",
        "orientation": "orthogonal",
        "interpolation": "smooth",
        "background_color": "#1A1A2E",
        "colormap_name": "Turbo",
        "lighting_model": "flat"
    }
    
    return generator.generate(params)
