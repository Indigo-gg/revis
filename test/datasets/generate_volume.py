"""
Volume Rendering Test Data Generator
Generates multiple volume renderings with different colormap/opacity combinations.
"""
import vtk
import json
import os
import sys
import numpy as np

# Add common directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'common'))
import vtk_utils

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), '../')
DATA_DIR = os.path.join(os.path.dirname(__file__), 'data')
COLORMAP_FILE = os.path.join(os.path.dirname(__file__), '../used_colormap.json')

# ============ Opacity Presets ============
OPACITY_PRESETS = {
    "linear": {
        "type": "linear",
        "description": "Linear ramp from 0 to 1"
    },
    "high_values": {
        "type": "ramp",
        "description": "Only show high values",
        "start": 0.3,
        "end": 1.0
    },
    "low_values": {
        "type": "ramp", 
        "description": "Only show low values",
        "start": 0.0,
        "end": 0.3
    },
    "gaussian_center": {
        "type": "multi_gaussian",
        "description": "Gaussian peak at center",
        "gaussians": [
            {"center": 0.5, "width": 0.15, "height": 0.8}
        ]
    },
    "two_peaks": {
        "type": "multi_gaussian",
        "description": "Two peaks at low and high values",
        "gaussians": [
            {"center": 0.25, "width": 0.1, "height": 0.6},
            {"center": 0.75, "width": 0.1, "height": 0.8}
        ]
    },
    "three_layers": {
        "type": "multi_gaussian",
        "description": "Three layer visualization",
        "gaussians": [
            {"center": 0.2, "width": 0.08, "height": 0.4},
            {"center": 0.5, "width": 0.1, "height": 0.7},
            {"center": 0.8, "width": 0.08, "height": 0.5}
        ]
    }
}

def create_opacity_function(config, scalar_range):
    """Create vtkPiecewiseFunction from config."""
    opf = vtk.vtkPiecewiseFunction()
    sr_min, sr_max = scalar_range
    sr_span = sr_max - sr_min
    
    opacity_type = config.get("type", "linear")
    
    if opacity_type == "linear":
        opf.AddPoint(sr_min, 0.0)
        opf.AddPoint(sr_max, 1.0)
        
    elif opacity_type == "ramp":
        start = config.get("start", 0.0)
        end = config.get("end", 1.0)
        opf.AddPoint(sr_min, 0.0)
        opf.AddPoint(sr_min + start * sr_span, 0.0)
        opf.AddPoint(sr_min + end * sr_span, 0.8)
        opf.AddPoint(sr_max, 0.8)
        
    elif opacity_type == "multi_gaussian":
        x_vals = np.linspace(0, 1, 256)
        y_vals = np.zeros_like(x_vals)
        
        for g in config.get("gaussians", []):
            c, w, h = g["center"], g["width"], g["height"]
            y_vals += h * np.exp(-0.5 * ((x_vals - c) / w)**2)
        
        y_vals = np.clip(y_vals, 0, 1)
        
        for x, y in zip(x_vals, y_vals):
            opf.AddPoint(sr_min + x * sr_span, y)
    
    return opf

def create_color_tf(colormap_entry, scalar_range):
    """Create vtkColorTransferFunction from colormap entry."""
    ctf = vtk.vtkColorTransferFunction()
    
    rgb_points = colormap_entry.get('RGBPoints', [])
    if not rgb_points:
        return ctf
    
    # Parse points
    points = []
    for i in range(0, len(rgb_points), 4):
        x, r, g, b = rgb_points[i], rgb_points[i+1], rgb_points[i+2], rgb_points[i+3]
        points.append((x, r, g, b))
    
    # Get source range
    x_values = [p[0] for p in points]
    src_min, src_max = min(x_values), max(x_values)
    src_span = src_max - src_min if src_max != src_min else 1.0
    
    # Map to target range
    tgt_min, tgt_max = scalar_range
    tgt_span = tgt_max - tgt_min
    
    # Set color space
    color_space = colormap_entry.get("ColorSpace", "RGB")
    if color_space == "Lab":
        ctf.SetColorSpaceToLab()
    elif color_space == "Diverging":
        ctf.SetColorSpaceToDiverging()
    else:
        ctf.SetColorSpaceToRGB()
    
    for p in points:
        norm_x = (p[0] - src_min) / src_span
        mapped_x = tgt_min + norm_x * tgt_span
        ctf.AddRGBPoint(mapped_x, p[1], p[2], p[3])
    
    return ctf

def main():
    print("Volume Rendering Batch Generator")
    print("=" * 50)
    
    # 1. Load Dataset
    data_path = os.path.join(DATA_DIR, "volume.vti")
    reader = vtk.vtkXMLImageDataReader()
    reader.SetFileName(data_path)
    reader.Update()
    raw_data = reader.GetOutput()
    
    if raw_data.GetNumberOfPoints() == 0:
        print(f"ERROR: Failed to load {data_path}")
        return
    
    # Compute velocity magnitude
    pd = raw_data.GetPointData()
    if pd.HasArray("velocity"):
        pd.SetActiveScalars("velocity")
        mag_filter = vtk.vtkImageMagnitude()
        mag_filter.SetInputData(raw_data)
        mag_filter.Update()
        data = mag_filter.GetOutput()
        data.GetPointData().GetScalars().SetName("velocityMagnitude")
    else:
        data = raw_data
    
    sr = data.GetScalarRange()
    bounds = data.GetBounds()
    print(f"Loaded: {data_path}")
    print(f"Scalar range: {sr}")
    print(f"Bounds: {bounds}")
    
    # 2. Load Colormaps
    with open(COLORMAP_FILE, 'r', encoding='utf-8') as f:
        colormaps = json.load(f)
    
    # Select a subset of colormaps
    selected_colormaps = ["Turbo", "Cool to Warm", "Inferno (matplotlib)", "X Ray", "Rainbow Uniform"]
    colormap_entries = {e['Name']: e for e in colormaps if e['Name'] in selected_colormaps}
    
    print(f"Using colormaps: {list(colormap_entries.keys())}")
    print(f"Using opacity presets: {list(OPACITY_PRESETS.keys())}")
    
    # 3. Setup VTK Rendering
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.1, 0.1, 0.1)
    
    render_window = vtk.vtkRenderWindow()
    render_window.AddRenderer(renderer)
    render_window.SetSize(800, 800)
    render_window.SetOffScreenRendering(1)
    
    # Volume Mapper
    mapper = vtk.vtkSmartVolumeMapper()
    mapper.SetInputData(data)
    
    # Volume
    volume = vtk.vtkVolume()
    volume.SetMapper(mapper)
    renderer.AddVolume(volume)
    
    # Camera setup - better viewing angle
    center = [(bounds[0] + bounds[1]) / 2,
              (bounds[2] + bounds[3]) / 2,
              (bounds[4] + bounds[5]) / 2]
    diagonal = np.sqrt((bounds[1]-bounds[0])**2 + (bounds[3]-bounds[2])**2 + (bounds[5]-bounds[4])**2)
    camera = renderer.GetActiveCamera()
    camera.SetFocalPoint(center)
    # camera.SetPosition(center[0] + diagonal * 0.8, center[1] + diagonal * 0.5, center[2] + diagonal * 0.8)
    camera.SetPosition(center[0], center[1], center[2] + diagonal*1.5)
    camera.SetViewUp(0, 1, 0)
    renderer.ResetCameraClippingRange()
    
    # Screenshot tools
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(render_window)
    w2i.SetInputBufferTypeToRGBA()
    
    writer = vtk.vtkPNGWriter()
    
    # 4. Generate combinations
    scene_id = 0
    for cmap_name, cmap_entry in colormap_entries.items():
        for opacity_name, opacity_config in OPACITY_PRESETS.items():
            scene_id += 1
            scene_name = f"volume_{scene_id:03d}"
            
            print(f"Generating: {scene_name} ({cmap_name} + {opacity_name})")
            
            # Create transfer functions
            color_tf = create_color_tf(cmap_entry, sr)
            opacity_tf = create_opacity_function(opacity_config, sr)
            
            # Volume Property
            prop = vtk.vtkVolumeProperty()
            prop.SetColor(color_tf)
            prop.SetScalarOpacity(opacity_tf)
            prop.ShadeOn()
            prop.SetInterpolationTypeToLinear()
            prop.SetAmbient(0.3)
            prop.SetDiffuse(0.7)
            prop.SetSpecular(0.3)
            prop.SetSpecularPower(20)
            
            volume.SetProperty(prop)
            
            # Render
            render_window.Render()
            w2i.Modified()
            w2i.Update()
            
            # Save image
            img_path = os.path.join(OUTPUT_DIR, f"rendered_images/{scene_name}.png")
            os.makedirs(os.path.dirname(img_path), exist_ok=True)
            writer.SetFileName(img_path)
            writer.SetInputConnection(w2i.GetOutputPort())
            writer.Write()
            
            # Save Ground Truth
            gt_data = {
                "scene_id": scene_name,
                "data_type": "scalar",
                "technique": "volume",
                "dataset": {
                    "type": "velocity_magnitude",
                    "source_file": "volume.vti",
                    "source_field": "velocity"
                },
                "colormap": {
                    "name": cmap_name,
                    "reversed": False,
                    "value_range": list(sr)
                },
                "opacity_function": opacity_config,
                "camera": vtk_utils.get_camera_info(renderer)
            }
            
            gt_path = os.path.join(OUTPUT_DIR, f"ground_truth/{scene_name}.json")
            os.makedirs(os.path.dirname(gt_path), exist_ok=True)
            with open(gt_path, 'w', encoding='utf-8') as f:
                json.dump(gt_data, f, indent=4, ensure_ascii=False)
    
    print("=" * 50)
    print(f"Generated {scene_id} volume renderings!")

if __name__ == "__main__":
    main()
