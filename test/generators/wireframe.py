"""
Wireframe Generator
线框可视化测试数据生成器
"""

import vtk
import numpy as np
from typing import Dict, Any, Tuple, Optional
from .base_generator import BaseGenerator, COLORMAP_CATEGORIES


class WireframeGenerator(BaseGenerator):
    """线框生成器"""
    
    TECHNIQUE = "wireframe"
    DATA_FILE = "wireframe.vtp"
    
    def generate(self, params: Dict[str, Any]) -> Tuple[str, str]:
        """
        生成线框测试样本
        
        Args:
            params: 包含以下键:
                - render_style: "pure_wireframe" | "on_surface"
                - line_coloring: "uniform" | "mapped"
                - background_color: HEX 颜色
                - colormap_name: 颜色表名称 (仅当 mapped)
                - lighting_model: "flat" | "shaded"
        """
        scene_id = self.generate_scene_id()
        
        # 解析参数
        style = params.get("render_style", "pure_wireframe")
        coloring = params.get("line_coloring", "mapped")
        bg_color = params.get("background_color", "#1A1A2E")
        colormap_name = params.get("colormap_name", "Turbo")
        lighting = params.get("lighting_model", "flat")
        
        # 加载数据
        data = self.load_data()
        
        # 设置活动标量 - 使用 Pressure 或 Temperature
        if data.GetPointData().GetArray("Pressure"):
            data.GetPointData().SetActiveScalars("Pressure")
            scalar_field = "Pressure"
        elif data.GetPointData().GetArray("Temperature"):
            data.GetPointData().SetActiveScalars("Temperature")
            scalar_field = "Temperature"
        else:
            # 使用第一个标量数组
            arr = data.GetPointData().GetArray(0)
            if arr:
                data.GetPointData().SetActiveScalars(arr.GetName())
                scalar_field = arr.GetName()
            else:
                raise ValueError("没有找到任何可用的标量数组")
                
        # 安全地获取当前数组的范围，避免 VTK 默认提取错误数组
        scalar_range = data.GetPointData().GetArray(scalar_field).GetRange(-1)
        print(f"  [Debug] {scalar_field} range: {scalar_range}")
        print(f"  [Debug] Data points: {data.GetNumberOfPoints()}")
        
        # 获取边界
        bounds = data.GetBounds()
        center = [
            (bounds[0] + bounds[1]) / 2,
            (bounds[2] + bounds[3]) / 2,
            (bounds[4] + bounds[5]) / 2
        ]
        diagonal = np.sqrt((bounds[1]-bounds[0])**2 + (bounds[3]-bounds[2])**2 + (bounds[5]-bounds[4])**2)
        
        # 设置渲染器
        renderer, render_window, interactor = self.setup_renderer(bg_color)
        
        if style == "pure_wireframe":
            # 纯线框 - 直接使用 wireframe 表示
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputData(data)
            
            if coloring == "mapped":
                lut = self.create_lut(colormap_name, scalar_range)
                mapper.SetLookupTable(lut)
                mapper.SetScalarRange(scalar_range)
                mapper.ScalarVisibilityOn()
                # [修复 1] 强制开启标量映射，无论是否为 unsigned char 都会使用设置的 colormap
                mapper.SetColorModeToMapScalars()
                mapper.SetScalarModeToUsePointFieldData()
                
                # [修复 2] 弃用 SelectColorArray，改用 ColorByArrayComponent
                # 传入 -1 表示按照向量的“模长”映射，与前面 GetRange(-1) 保持完全一致
                mapper.ColorByArrayComponent(scalar_field, -1)
            else:
                mapper.ScalarVisibilityOff()
            
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetRepresentationToWireframe()
            actor.GetProperty().SetLineWidth(1.5)
            
            if coloring == "uniform":
                actor.GetProperty().SetColor(0.8, 0.8, 0.8)
            
            renderer.AddActor(actor)
            
        else:  # on_surface
            # 表面 + 线框叠加 (典型的 Surface with Edges)
            # 先添加表面，如果需要 mapping，surface 施加 mapped 渲染
            surface_mapper = vtk.vtkPolyDataMapper()
            surface_mapper.SetInputData(data)
            
            if coloring == "mapped":
                lut = self.create_lut(colormap_name, scalar_range)
                surface_mapper.SetLookupTable(lut)
                surface_mapper.SetScalarRange(scalar_range)
                surface_mapper.ScalarVisibilityOn()
                # [修复 1] 强制开启标量映射
                surface_mapper.SetColorModeToMapScalars()
                surface_mapper.SetScalarModeToUsePointFieldData()
                
                # [修复 2] 弃用 SelectColorArray，改用 ColorByArrayComponent 对应模长
                surface_mapper.ColorByArrayComponent(scalar_field, -1)
            else:
                surface_mapper.ScalarVisibilityOff()
            
            surface_actor = vtk.vtkActor()
            surface_actor.SetMapper(surface_mapper)
            if coloring == "uniform":
                surface_actor.GetProperty().SetColor(0.9, 0.9, 0.9)
            
            # 使用多边形偏移，防止线框与表面深度冲突 (Z-fighting)
            surface_mapper.SetResolveCoincidentTopologyToPolygonOffset()
            
            if lighting == "shaded":
                surface_actor.GetProperty().SetAmbient(0.3)
                surface_actor.GetProperty().SetDiffuse(0.7)
            else:
                surface_actor.GetProperty().SetAmbient(1.0)
                surface_actor.GetProperty().SetDiffuse(0.0)
            
            renderer.AddActor(surface_actor)
            
            # 再添加线框 (线框固定为深色，不施加 colormap 着色以免画面混乱)
            wire_mapper = vtk.vtkPolyDataMapper()
            wire_mapper.SetInputData(data)
            wire_mapper.ScalarVisibilityOff()
            
            wire_actor = vtk.vtkActor()
            wire_actor.SetMapper(wire_mapper)
            wire_actor.GetProperty().SetRepresentationToWireframe()
            wire_actor.GetProperty().SetLineWidth(1.5)
            # 线框通常使用纯黑色或深灰色高对比度显示
            wire_actor.GetProperty().SetColor(0.0, 0.0, 0.0)
            wire_actor.GetProperty().SetLighting(False) # 线框不受光照影响更清晰
            
            renderer.AddActor(wire_actor)
        
        # 设置相机
        camera = renderer.GetActiveCamera()
        camera.SetFocalPoint(center)
        camera.SetPosition(center[0] + diagonal * 0.8, center[1] + diagonal * 0.5, center[2] + diagonal * 1.0)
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
                "render_style": style,
                "line_coloring": coloring
            },
            "annotations": {
                "legend_exists": False,
                "axes_type": "none"
            },
            "vtk_params": {
                "scalar_range": list(scalar_range),
                "scalar_field": scalar_field
            },
            "camera": camera_params
        }
        
        if coloring == "mapped":
            gt_data["global_env"]["colormap_category"] = self._get_colormap_category(colormap_name)
            gt_data["global_env"]["colormap_name"] = colormap_name
        
        gt_path = self.save_ground_truth(gt_data, scene_id)
        
        print(f"[WireframeGenerator] 生成: {scene_id}")
        print(f"  - Style: {style}, Coloring: {coloring}")
        
        return image_path, gt_path
    
    def _get_colormap_category(self, name: str) -> str:
        name_lower = name.lower()
        for category, names in COLORMAP_CATEGORIES.items():
            for n in names:
                if n.lower() in name_lower or name_lower in n.lower():
                    return category
        return "rainbow"


def generate_wireframe_samples(data_dir: str, output_dir: str,
                               colormap_file: Optional[str] = None):
    """生成线框测试样本"""
    generator = WireframeGenerator(data_dir, output_dir, colormap_file)
    
    params = {
        "render_style": "pure_wireframe",
        "line_coloring": "mapped",
        "background_color": "#1A1A2E",
        "colormap_name": "Turbo",
        "lighting_model": "flat"
    }
    
    return generator.generate(params)
