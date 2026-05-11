"""
Points/Particles Generator
点云/粒子可视化测试数据生成器
"""

import vtk
import numpy as np
from typing import Dict, Any, Tuple, Optional
from .base_generator import BaseGenerator, COLORMAP_CATEGORIES


class PointsGenerator(BaseGenerator):
    """点云/粒子生成器"""
    
    TECHNIQUE = "points"
    DATA_FILE = "point.vtp"
    
    def generate(self, params: Dict[str, Any]) -> Tuple[str, str]:
        """
        生成点云测试样本
        
        Args:
            params: 包含以下键:
                - rendering_primitive: "pixel" | "sphere" | "gaussian"
                - coloring_logic: "uniform" | "mapped"
                - distribution: "grid_aligned" | "random" (定性判断)
                - background_color: HEX 颜色
                - colormap_name: 颜色表名称 (仅当 mapped)
                - point_size: 点大小
        """
        scene_id = self.generate_scene_id()
        
        # 解析参数
        primitive = params.get("rendering_primitive", "sphere")
        coloring = params.get("coloring_logic", "mapped")
        distribution = params.get("distribution", "random")
        bg_color = params.get("background_color", "#1A1A2E")
        colormap_name = params.get("colormap_name", "Turbo")
        point_size = params.get("point_size", 5.0)
        
        # 加载数据
        data = self.load_data()
        
        print(f"  [Debug] Points: {data.GetNumberOfPoints()}")
        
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
        
        # 尝试获取标量数据
        pd = data.GetPointData()
        has_scalars = pd.GetNumberOfArrays() > 0
        scalar_range = (0, 1)
        scalar_field = None
        
        if has_scalars:
            # 寻找非 ID 类型的标量数组
            for i in range(pd.GetNumberOfArrays()):
                arr = pd.GetArray(i)
                name = arr.GetName()
                if not name.startswith("vtk") and arr.GetNumberOfComponents() == 1:
                    data.GetPointData().SetActiveScalars(name)
                    scalar_range = data.GetScalarRange()
                    scalar_field = name
                    break
        
        if scalar_field:
            print(f"  [Debug] Scalar field: {scalar_field}, range: {scalar_range}")
        else:
            print(f"  [Debug] No suitable scalar field found, using uniform coloring")
            coloring = "uniform"
        
        # 设置渲染器
        renderer, render_window, interactor = self.setup_renderer(bg_color)
        
        # 根据渲染图元类型创建不同的可视化
        if primitive == "sphere":
            # 使用 Glyph3D 渲染球体
            sphere_source = vtk.vtkSphereSource()
            sphere_source.SetRadius(1.0)
            sphere_source.SetPhiResolution(8)
            sphere_source.SetThetaResolution(8)
            
            glyph = vtk.vtkGlyph3D()
            glyph.SetInputData(data)
            glyph.SetSourceConnection(sphere_source.GetOutputPort())
            glyph.SetScaleModeToDataScalingOff()
            # 根据点大小和对角线计算真实渲染大小
            glyph.SetScaleFactor((diagonal / 300.0) * (point_size / 5.0))
            glyph.SetColorModeToColorByScalar()
            glyph.Update()
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(glyph.GetOutputPort())
            
        elif primitive == "gaussian":
            # 使用高斯 Splat
            splatter = vtk.vtkGaussianSplatter()
            splatter.SetInputData(data)
            splatter.SetRadius(0.05)
            splatter.ScalarWarpingOff()
            splatter.Update()
            
            # 等值面提取
            surface = vtk.vtkContourFilter()
            surface.SetInputConnection(splatter.GetOutputPort())
            surface.SetValue(0, 0.01)
            surface.Update()
            
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(surface.GetOutputPort())
            
        else:  # pixel (默认点渲染)
            mapper = vtk.vtkPolyDataMapper()
            
            # 检查是否为 PolyData
            if data.GetClassName() == "vtkPolyData":
                mapper.SetInputData(data)
            else:
                # 转换为 PolyData
                geometry = vtk.vtkGeometryFilter()
                geometry.SetInputData(data)
                geometry.Update()
                mapper.SetInputConnection(geometry.GetOutputPort())
        
        # 设置颜色映射
        if coloring == "mapped" and scalar_field:
            lut = self.create_lut(colormap_name, scalar_range)
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(scalar_range)
            mapper.ScalarVisibilityOn()
        else:
            mapper.ScalarVisibilityOff()
        
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        
        # 点渲染属性
        if primitive == "pixel":
            actor.GetProperty().SetPointSize(point_size)
            actor.GetProperty().SetRepresentationToPoints()
        
        # 固有色设置
        if coloring == "uniform":
            actor.GetProperty().SetColor(0.8, 0.9, 1.0)  # 淡蓝色
        
        # 光照设置
        actor.GetProperty().SetAmbient(0.4)
        actor.GetProperty().SetDiffuse(0.6)
        
        renderer.AddActor(actor)
        
        # 设置相机
        camera = renderer.GetActiveCamera()
        camera.SetFocalPoint(center)
        camera.SetPosition(center[0] + diagonal * 0.8, center[1] + diagonal * 0.4, center[2] + diagonal * 0.8)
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
                "lighting_model": "shaded",
                "coloring_state": coloring,
            },
            "object_attrs": {
                "rendering_primitive": primitive,
                "coloring_logic": coloring,
                "distribution": distribution,
                "point_size": point_size
            },
            "annotations": {
                "legend_exists": False,
                "axes_type": "none"
            },
            "vtk_params": {
                "scalar_range": list(scalar_range) if scalar_field else None,
                "scalar_field": scalar_field,
                "num_points": data.GetNumberOfPoints()
            },
            "camera": camera_params
        }
        
        if coloring == "mapped":
            gt_data["global_env"]["colormap_category"] = self._get_colormap_category(colormap_name)
            gt_data["global_env"]["colormap_name"] = colormap_name
        
        gt_path = self.save_ground_truth(gt_data, scene_id)
        
        print(f"[PointsGenerator] 生成: {scene_id}")
        print(f"  - Primitive: {primitive}, Coloring: {coloring}, Distribution: {distribution}")
        
        return image_path, gt_path
    
    def load_data(self):
        """重写加载方法以支持 .vtp 格式"""
        from pathlib import Path
        filepath = Path(self.data_dir) / self.DATA_FILE
        
        if not filepath.exists():
            raise FileNotFoundError(f"数据文件不存在: {filepath}")
        
        # 使用 XML PolyData 读取器
        reader = vtk.vtkXMLPolyDataReader()
        reader.SetFileName(str(filepath))
        reader.Update()
        
        return reader.GetOutput()
    
    def _get_colormap_category(self, name: str) -> str:
        name_lower = name.lower()
        for category, names in COLORMAP_CATEGORIES.items():
            for n in names:
                if n.lower() in name_lower or name_lower in n.lower():
                    return category
        return "rainbow"


def generate_points_samples(data_dir: str, output_dir: str,
                            colormap_file: Optional[str] = None):
    """生成点云测试样本"""
    generator = PointsGenerator(data_dir, output_dir, colormap_file)
    
    params = {
        "rendering_primitive": "sphere",  # pixel / sphere / gaussian
        "coloring_logic": "uniform",
        "distribution": "random",
        "background_color": "#1A1A2E",
        "colormap_name": "Turbo",
        "point_size": 5.0
    }
    
    return generator.generate(params)
