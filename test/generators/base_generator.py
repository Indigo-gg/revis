"""
SciVis Test Data Generators - Base Class
生成器基类，定义通用接口和工具函数
"""

import vtk
import json
import os
import numpy as np
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path


class BaseGenerator(ABC):
    """生成器基类"""
    
    # 子类需要覆盖
    TECHNIQUE = "base"
    DATA_FILE = None
    
    def __init__(self, data_dir: str, output_dir: str, colormap_file: Optional[str] = None):
        """
        初始化生成器
        
        Args:
            data_dir: 数据文件目录
            output_dir: 输出目录 (test_v5 根目录)
            colormap_file: 颜色表文件路径（可选）
        """
        self.data_dir = Path(data_dir)
        self.output_dir = Path(output_dir)
        self.gt_dir = self.output_dir / "ground_truth"
        self.img_dir = self.output_dir / "test_image"
        
        # 确保目录存在
        self.gt_dir.mkdir(parents=True, exist_ok=True)
        self.img_dir.mkdir(parents=True, exist_ok=True)
        
        # 加载颜色表库
        self.colormaps = {}
        if colormap_file and os.path.exists(colormap_file):
            with open(colormap_file, 'r', encoding='utf-8') as f:
                self.colormaps = json.load(f)
        
        # 渲染窗口大小，提升分辨率以保证高清
        self.window_size = (1920, 1080)
        
        # 计数器
        self.sample_counter = 0
    
    def load_data(self) -> vtk.vtkDataSet:
        """加载数据文件"""
        if self.DATA_FILE is None:
            raise NotImplementedError("子类需要设置 DATA_FILE")
        
        filepath = self.data_dir / self.DATA_FILE
        if not filepath.exists():
            raise FileNotFoundError(f"数据文件不存在: {filepath}")
        
        ext = filepath.suffix.lower()
        
        if ext == ".vti":
            reader = vtk.vtkXMLImageDataReader()
        elif ext == ".vtp":
            reader = vtk.vtkXMLPolyDataReader()
        elif ext == ".vtu":
            reader = vtk.vtkXMLUnstructuredGridReader()
        else:
            raise ValueError(f"不支持的文件格式: {ext}")
        
        reader.SetFileName(str(filepath))
        reader.Update()
        
        return reader.GetOutput()
    
    def create_lut(self, colormap_name: str, scalar_range: Tuple[float, float],
                   num_colors: int = 256) -> vtk.vtkLookupTable:
        """
        创建颜色查找表
        
        Args:
            colormap_name: 颜色表名称
            scalar_range: 标量值范围 (min, max)
            num_colors: 颜色数量
            
        Returns:
            vtkLookupTable
        """
        lut = vtk.vtkLookupTable()
        lut.SetNumberOfTableValues(num_colors)
        lut.SetRange(scalar_range)
        
        # 尝试从颜色表库中获取
        if colormap_name in self.colormaps:
            colors = self.colormaps[colormap_name]
            for i, color in enumerate(colors):
                if i >= num_colors:
                    break
                if len(color) == 3:
                    lut.SetTableValue(i, color[0], color[1], color[2], 1.0)
                else:
                    lut.SetTableValue(i, *color)
        else:
            # 使用 VTK 内置颜色表
            lut.SetHueRange(0.667, 0.0)  # Rainbow
        
        lut.Build()
        return lut
    
    def create_color_transfer_function(self, colormap_name: str, 
                                        scalar_range: Tuple[float, float]) -> vtk.vtkColorTransferFunction:
        """
        创建颜色传输函数 (用于体渲染)
        
        Args:
            colormap_name: 颜色表名称
            scalar_range: 标量值范围
            
        Returns:
            vtkColorTransferFunction
        """
        ctf = vtk.vtkColorTransferFunction()
        
        min_val, max_val = scalar_range
        
        # 简化实现：使用内置的一些颜色方案
        if "viridis" in colormap_name.lower():
            ctf.AddRGBPoint(min_val, 0.267, 0.004, 0.329)
            ctf.AddRGBPoint(min_val + (max_val - min_val) * 0.25, 0.282, 0.140, 0.458)
            ctf.AddRGBPoint(min_val + (max_val - min_val) * 0.5, 0.127, 0.566, 0.551)
            ctf.AddRGBPoint(min_val + (max_val - min_val) * 0.75, 0.369, 0.789, 0.383)
            ctf.AddRGBPoint(max_val, 0.993, 0.906, 0.144)
        elif "coolwarm" in colormap_name.lower() or "diverging" in colormap_name.lower():
            ctf.AddRGBPoint(min_val, 0.231, 0.298, 0.753)
            ctf.AddRGBPoint((min_val + max_val) / 2, 0.865, 0.865, 0.865)
            ctf.AddRGBPoint(max_val, 0.706, 0.016, 0.150)
        else:
            # 默认 Turbo
            ctf.AddRGBPoint(min_val, 0.190, 0.072, 0.232)
            ctf.AddRGBPoint(min_val + (max_val - min_val) * 0.25, 0.085, 0.532, 0.882)
            ctf.AddRGBPoint(min_val + (max_val - min_val) * 0.5, 0.471, 0.880, 0.310)
            ctf.AddRGBPoint(min_val + (max_val - min_val) * 0.75, 0.975, 0.624, 0.089)
            ctf.AddRGBPoint(max_val, 0.640, 0.100, 0.060)
        
        return ctf
    
    def setup_renderer(self, background_color: str = "#000000") -> Tuple[vtk.vtkRenderer, 
                                                                          vtk.vtkRenderWindow,
                                                                          vtk.vtkRenderWindowInteractor]:
        """
        设置渲染器
        
        Args:
            background_color: 背景颜色 (HEX)
            
        Returns:
            (renderer, render_window, interactor)
        """
        renderer = vtk.vtkRenderer()
        
        # 设置背景颜色
        r, g, b = self._hex_to_rgb(background_color)
        renderer.SetBackground(r, g, b)
        
        render_window = vtk.vtkRenderWindow()
        render_window.SetSize(*self.window_size)
        render_window.AddRenderer(renderer)
        render_window.SetOffScreenRendering(1)
        render_window.SetMultiSamples(8)  # 开启 8x 抗锯齿
        
        interactor = vtk.vtkRenderWindowInteractor()
        interactor.SetRenderWindow(render_window)
        
        return renderer, render_window, interactor
    
    def setup_camera(self, renderer: vtk.vtkRenderer, 
                     focal_point: Optional[List[float]] = None,
                     position: Optional[List[float]] = None,
                     view_up: Optional[List[float]] = None) -> Dict[str, List[float]]:
        """
        设置相机
        
        Returns:
            相机参数字典
        """
        camera = renderer.GetActiveCamera()
        
        if focal_point:
            camera.SetFocalPoint(*focal_point)
        if position:
            camera.SetPosition(*position)
        if view_up:
            camera.SetViewUp(*view_up)
        
        renderer.ResetCameraClippingRange()
        
        return {
            "position": list(camera.GetPosition()),
            "focal_point": list(camera.GetFocalPoint()),
            "view_up": list(camera.GetViewUp())
        }
    
    def save_screenshot(self, render_window: vtk.vtkRenderWindow, 
                        filename: str) -> str:
        """
        保存截图
        
        Args:
            render_window: 渲染窗口
            filename: 文件名（不含路径）
            
        Returns:
            保存的文件路径
        """
        filepath = self.img_dir / filename
        
        render_window.Render()
        
        w2if = vtk.vtkWindowToImageFilter()
        w2if.SetInput(render_window)
        w2if.Update()
        
        writer = vtk.vtkPNGWriter()
        writer.SetFileName(str(filepath))
        writer.SetInputConnection(w2if.GetOutputPort())
        writer.Write()
        
        return str(filepath)
    
    def save_ground_truth(self, gt_data: Dict[str, Any], scene_id: str) -> str:
        """
        保存 Ground Truth
        
        Args:
            gt_data: Ground Truth 数据
            scene_id: 场景 ID
            
        Returns:
            保存的文件路径
        """
        filepath = self.gt_dir / f"{scene_id}.json"
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(gt_data, f, indent=2, ensure_ascii=False)
        
        return str(filepath)
    
    def generate_scene_id(self) -> str:
        """生成场景 ID"""
        self.sample_counter += 1
        return f"{self.TECHNIQUE}_{self.sample_counter:03d}"
    
    @abstractmethod
    def generate(self, params: Dict[str, Any]) -> Tuple[str, str]:
        """
        生成测试样本
        
        Args:
            params: 生成参数
            
        Returns:
            (image_path, gt_path)
        """
        pass
    
    @staticmethod
    def _hex_to_rgb(hex_color: str) -> Tuple[float, float, float]:
        """HEX 转归一化 RGB"""
        hex_color = hex_color.lstrip('#')
        r = int(hex_color[0:2], 16) / 255.0
        g = int(hex_color[2:4], 16) / 255.0
        b = int(hex_color[4:6], 16) / 255.0
        return r, g, b
    
    @staticmethod
    def _rgb_to_hex(r: float, g: float, b: float) -> str:
        """归一化 RGB 转 HEX"""
        return f"#{int(r*255):02X}{int(g*255):02X}{int(b*255):02X}"


# 通用参数预设
BACKGROUND_PRESETS = {
    "black": "#000000",
    "white": "#FFFFFF",
    "gray": "#4A4A4A",
    "dark_blue": "#1A1A2E"
}

COLORMAP_CATEGORIES = {
    "rainbow": ["Turbo", "Jet", "Rainbow", "Spectral"],
    "viridis_like": ["Viridis", "Plasma", "Magma", "Inferno"],
    "diverging": ["CoolWarm", "RdBu", "PiYG", "PRGn"],
    "grayscale": ["Grayscale", "Gray", "Bone"]
}
