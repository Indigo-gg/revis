"""
Surface Generator
表面/等值面可视化测试数据生成器
"""

import vtk
import numpy as np
from typing import Dict, Any, Tuple, Optional
from .base_generator import BaseGenerator, COLORMAP_CATEGORIES


class SurfaceGenerator(BaseGenerator):
    """表面/等值面生成器"""
    
    TECHNIQUE = "surface"
    DATA_FILE = "surface.vti"
    
    def generate(self, params: Dict[str, Any]) -> Tuple[str, str]:
        """
        生成表面测试样本
        
        Args:
            params: 包含以下键:
                - surface_origin: "isosurface" | "geometry"
                - shading_material: "diffuse" | "specular"
                - mesh_overlay: True | False
                - background_color: HEX 颜色
                - colormap_name: 颜色表名称 (仅当 isosurface)
        """
        scene_id = self.generate_scene_id()
        
        # 解析参数
        origin = params.get("surface_origin", "isosurface")
        shading = params.get("shading_material", "diffuse")
        mesh_overlay = params.get("mesh_overlay", False)
        bg_color = params.get("background_color", "#1A1A2E")
        colormap_name = params.get("colormap_name", "Turbo")
        
        # 加载数据
        data = self.load_data()
        
        # 使用 v02 字段 (范围 0-1，适合生成等值面) - 参考 v4 的 isosurface
        data.GetPointData().SetActiveScalars("v02")
        scalar_range = data.GetScalarRange()
        print(f"  [Debug] v02 range: {scalar_range}")
        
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
        
        if origin == "isosurface":
            # 等值面 - 使用多个等值（参考 v4）
            isovalues = [scalar_range[0] + (scalar_range[1] - scalar_range[0]) * p 
                        for p in [0.25, 0.5, 0.75]]
            
            contour = vtk.vtkContourFilter()
            contour.SetInputData(data)
            for i, val in enumerate(isovalues):
                contour.SetValue(i, val)
            contour.Update()
            
            print(f"  [Debug] Contour output points: {contour.GetOutput().GetNumberOfPoints()}")
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(contour.GetOutputPort())
            
            # Mapped 着色
            lut = self.create_lut(colormap_name, scalar_range)
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(scalar_range)
            mapper.ScalarVisibilityOn()
            
            coloring_logic = "mapped"
        else:
            # Geometry 表面展示
            geometry = vtk.vtkGeometryFilter()
            geometry.SetInputData(data)
            geometry.Update()
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(geometry.GetOutputPort())
            mapper.ScalarVisibilityOff()
            
            coloring_logic = "uniform"
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        
        # Uniform 着色
        if coloring_logic == "uniform":
            actor.GetProperty().SetColor(0.8, 0.8, 0.85)
        
        # 材质设置
        if shading == "specular":
            actor.GetProperty().SetAmbient(0.1)
            actor.GetProperty().SetDiffuse(0.5)
            actor.GetProperty().SetSpecular(0.8)
            actor.GetProperty().SetSpecularPower(80)
        else:  # diffuse
            actor.GetProperty().SetAmbient(0.3)
            actor.GetProperty().SetDiffuse(0.8)
            actor.GetProperty().SetSpecular(0.1)
            actor.GetProperty().SetSpecularPower(10)
        
        # 网格叠加
        if mesh_overlay:
            actor.GetProperty().EdgeVisibilityOn()
            actor.GetProperty().SetEdgeColor(0, 0, 0)
            actor.GetProperty().SetLineWidth(1.0)
        
        renderer.AddActor(actor)
        
        # 设置相机 - 参考 v4 的 isosurface
        camera = renderer.GetActiveCamera()
        camera.SetFocalPoint(center)
        camera.SetPosition(center[0] + diagonal * 0.6, center[1] + diagonal * 0.4, center[2] + diagonal * 0.8)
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
                "lighting_model": "shaded",
                "coloring_state": coloring_logic,
            },
            "object_attrs": {
                "surface_origin": origin,
                "shading_material": shading,
                "mesh_overlay": mesh_overlay,
                "coloring_logic": coloring_logic
            },
            "annotations": {
                "legend_exists": False,
                "axes_type": "none"
            },
            "vtk_params": {
                "scalar_range": list(scalar_range),
                "scalar_field": "v02",
                "isovalues": isovalues if origin == "isosurface" else None
            },
            "camera": camera_params
        }
        
        if coloring_logic == "mapped":
            gt_data["global_env"]["colormap_category"] = self._get_colormap_category(colormap_name)
            gt_data["global_env"]["colormap_name"] = colormap_name
        
        gt_path = self.save_ground_truth(gt_data, scene_id)
        
        print(f"[SurfaceGenerator] 生成: {scene_id}")
        print(f"  - Origin: {origin}, Shading: {shading}, Mesh: {mesh_overlay}")
        
        return image_path, gt_path
    
    def _get_colormap_category(self, name: str) -> str:
        name_lower = name.lower()
        for category, names in COLORMAP_CATEGORIES.items():
            for n in names:
                if n.lower() in name_lower or name_lower in n.lower():
                    return category
        return "rainbow"


def generate_surface_samples(data_dir: str, output_dir: str,
                             colormap_file: Optional[str] = None):
    """生成表面测试样本"""
    generator = SurfaceGenerator(data_dir, output_dir, colormap_file)
    
    params = {
        "surface_origin": "isosurface",
        "shading_material": "diffuse",
        "mesh_overlay": False,
        "background_color": "#1A1A2E",
        "colormap_name": "Turbo"
    }
    
    return generator.generate(params)
