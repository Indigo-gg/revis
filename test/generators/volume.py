"""
Volume Generator
体渲染测试数据生成器
"""

import vtk
import numpy as np
from typing import Dict, Any, Tuple, Optional
from .base_generator import BaseGenerator, COLORMAP_CATEGORIES


class VolumeGenerator(BaseGenerator):
    """体渲染生成器"""
    
    TECHNIQUE = "volume"
    DATA_FILE = "volume.vti"
    
    def generate(self, params: Dict[str, Any]) -> Tuple[str, str]:
        """
        生成体渲染测试样本
        
        Args:
            params: 包含以下键:
                - transfer_mode: "continuous" | "contour_like"
                - shadows: True | False
                - smoothness: "voxelized" | "smooth"
                - background_color: HEX 颜色
                - colormap_name: 颜色表名称
        """
        scene_id = self.generate_scene_id()
        
        # 解析参数
        transfer = params.get("transfer_mode", "continuous")
        shadows = params.get("shadows", False)
        smoothness = params.get("smoothness", "smooth")
        bg_color = params.get("background_color", "#000000")
        colormap_name = params.get("colormap_name", "Viridis")
        
        # 加载数据
        data = self.load_data()
        
        # 获取标量范围 (从 velocity magnitude)
        velocity = data.GetPointData().GetArray("velocity")
        if velocity:
            # 计算速度模值
            calc = vtk.vtkArrayCalculator()
            calc.SetInputData(data)
            calc.AddVectorArrayName("velocity")
            calc.SetFunction("mag(velocity)")
            calc.SetResultArrayName("velocity_mag")
            calc.Update()
            data = calc.GetOutput()
            scalar_range = data.GetPointData().GetArray("velocity_mag").GetRange()
        else:
            scalar_array = data.GetPointData().GetArray(0)
            scalar_range = scalar_array.GetRange()
        
        # 设置渲染器
        renderer, render_window, interactor = self.setup_renderer(bg_color)
        
        # 创建体渲染管线
        volume_mapper = vtk.vtkSmartVolumeMapper()
        volume_mapper.SetInputData(data)
        
        # 插值模式
        if smoothness == "smooth":
            volume_mapper.SetInterpolationModeToLinear()
        else:
            volume_mapper.SetInterpolationModeToNearestNeighbor()
        
        # 创建传输函数
        color_tf = self.create_color_transfer_function(colormap_name, scalar_range)
        
        opacity_tf = vtk.vtkPiecewiseFunction()
        span = scalar_range[1] - scalar_range[0]
        if span == 0:
            span = 1.0
            
        if transfer == "continuous":
            # 连续雾状，增加透明度让整个体更亮更饱满
            opacity_tf.AddPoint(scalar_range[0], 0.0)
            opacity_tf.AddPoint(scalar_range[0] + span * 0.2, 0.1)
            opacity_tf.AddPoint(scalar_range[0] + span * 0.5, 0.4)
            opacity_tf.AddPoint(scalar_range[1], 0.8)
        else:
            # 层状/等值面效果，按比例设置宽度而不是固定值0.05，并提高最高不透明度
            mid1 = scalar_range[0] + span * 0.3
            mid2 = scalar_range[0] + span * 0.7
            width = span * 0.05
            
            opacity_tf.AddPoint(scalar_range[0], 0.0)
            opacity_tf.AddPoint(mid1 - width, 0.0)
            opacity_tf.AddPoint(mid1, 0.7)
            opacity_tf.AddPoint(mid1 + width, 0.0)
            opacity_tf.AddPoint(mid2 - width, 0.0)
            opacity_tf.AddPoint(mid2, 0.7)
            opacity_tf.AddPoint(mid2 + width, 0.0)
            opacity_tf.AddPoint(scalar_range[1], 0.0)
        
        # 体属性
        volume_property = vtk.vtkVolumeProperty()
        volume_property.SetColor(color_tf)
        volume_property.SetScalarOpacity(opacity_tf)
        
        if shadows:
            volume_property.ShadeOn()
            volume_property.SetAmbient(0.5)  # 提亮环境光
            volume_property.SetDiffuse(0.8)  # 提亮漫反射
            volume_property.SetSpecular(0.3)
        else:
            volume_property.ShadeOff()
        
        # 创建体
        volume = vtk.vtkVolume()
        volume.SetMapper(volume_mapper)
        volume.SetProperty(volume_property)
        
        renderer.AddVolume(volume)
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
                "lighting_model": "shaded" if shadows else "flat",
                "coloring_state": "mapped",
                "colormap_category": self._get_colormap_category(colormap_name),
                "colormap_name": colormap_name
            },
            "object_attrs": {
                "transfer_mode": transfer,
                "shadows": shadows,
                "smoothness": smoothness
            },
            "annotations": {
                "legend_exists": False,
                "axes_type": "none"
            },
            "vtk_params": {
                "scalar_range": list(scalar_range)
            },
            "camera": camera_params
        }
        
        gt_path = self.save_ground_truth(gt_data, scene_id)
        
        print(f"[VolumeGenerator] 生成: {scene_id}")
        print(f"  - Transfer: {transfer}, Shadows: {shadows}, Smoothness: {smoothness}")
        
        return image_path, gt_path
    
    def _get_colormap_category(self, name: str) -> str:
        name_lower = name.lower()
        for category, names in COLORMAP_CATEGORIES.items():
            for n in names:
                if n.lower() in name_lower or name_lower in n.lower():
                    return category
        return "viridis_like"


def generate_volume_samples(data_dir: str, output_dir: str,
                            colormap_file: Optional[str] = None):
    """生成体渲染测试样本"""
    generator = VolumeGenerator(data_dir, output_dir, colormap_file)
    
    params = {
        "transfer_mode": "continuous",
        "shadows": True,
        "smoothness": "smooth",
        "background_color": "#000000",
        "colormap_name": "Viridis"
    }
    
    return generator.generate(params)
