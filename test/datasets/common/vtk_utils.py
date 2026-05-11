import vtk
import json
import os
import numpy as np

def setup_renderer(background_color=(0.1, 0.1, 0.1)):
    """Initialize renderer, render window, and interactor."""
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(background_color)
    
    render_window = vtk.vtkRenderWindow()
    render_window.AddRenderer(renderer)
    render_window.SetSize(800, 800)
    render_window.SetOffScreenRendering(1)  # Enable offscreen rendering
    
    return renderer, render_window

def apply_colormap(mapper, colormap_name, colormap_library_path, scalar_range=None):
    """Apply a colormap from the library to a mapper.
    
    Supports both PolyDataMapper (uses SetLookupTable) and VolumeMapper (returns ColorTransferFunction).
    """
    with open(colormap_library_path, 'r') as f:
        library = json.load(f)
    
    found = False
    entry = None
    for e in library:
        if e['Name'] == colormap_name:
            entry = e
            found = True
            break
    
    if not found:
        raise ValueError(f"Colormap '{colormap_name}' not found in library.")
    
    # Parse RGBPoints: [x, r, g, b, x, r, g, b, ...]
    rgb_points = entry.get('RGBPoints', [])
    if not rgb_points:
        raise ValueError(f"Colormap '{colormap_name}' has no RGBPoints.")
    
    # Collect points
    points = []
    for i in range(0, len(rgb_points), 4):
        x, r, g, b = rgb_points[i], rgb_points[i+1], rgb_points[i+2], rgb_points[i+3]
        points.append((x, r, g, b))
    
    # Determine x range in source data
    x_values = [p[0] for p in points]
    src_min, src_max = min(x_values), max(x_values)
    
    # Create color transfer function
    lut = vtk.vtkColorTransferFunction()
    
    # Set color space
    color_space = entry.get("ColorSpace", "RGB")
    if color_space == "Lab":
        lut.SetColorSpaceToLab()
    elif color_space == "Diverging":
        lut.SetColorSpaceToDiverging()
    else:
        lut.SetColorSpaceToRGB()
    
    # Map points to target scalar range
    if scalar_range:
        tgt_min, tgt_max = scalar_range
    else:
        tgt_min, tgt_max = src_min, src_max
    
    tgt_width = tgt_max - tgt_min
    src_width = src_max - src_min if src_max != src_min else 1.0
    
    for p in points:
        # Normalize x to [0,1] then scale to target range
        norm_x = (p[0] - src_min) / src_width
        mapped_x = tgt_min + norm_x * tgt_width
        lut.AddRGBPoint(mapped_x, p[1], p[2], p[3])
    
    # Apply to mapper if it's a PolyDataMapper
    if hasattr(mapper, 'SetLookupTable'):
        mapper.SetLookupTable(lut)
    
    return lut

def save_screenshot(render_window, filename):
    """Save the current render window to a PNG file."""
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(render_window)
    w2i.Update()
    
    writer = vtk.vtkPNGWriter()
    writer.SetInputConnection(w2i.GetOutputPort())
    writer.SetFileName(filename)
    writer.Write()

def save_ground_truth(data, filename):
    """Save the ground truth JSON."""
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def get_camera_info(renderer):
    """Extract camera parameters."""
    camera = renderer.GetActiveCamera()
    return {
        "position": list(camera.GetPosition()),
        "focal_point": list(camera.GetFocalPoint()),
        "view_up": list(camera.GetViewUp())
    }

def set_camera(renderer, config):
    """Set camera parameters."""
    camera = renderer.GetActiveCamera()
    if "position" in config:
        camera.SetPosition(config["position"])
    if "focal_point" in config:
        camera.SetFocalPoint(config["focal_point"])
    if "view_up" in config:
        camera.SetViewUp(config["view_up"])
    renderer.ResetCameraClippingRange()

def create_noise_volume(dims=(64, 64, 64), freq=10):
    """Create a vtkImageData with Perlin-like noise."""
    # Use vtkPerlinNoise and vtkSampleFunction
    noise = vtk.vtkPerlinNoise()
    noise.SetFrequency(freq, freq, freq)
    
    sample = vtk.vtkSampleFunction()
    sample.SetImplicitFunction(noise)
    sample.SetModelBounds(-1, 1, -1, 1, -1, 1)
    sample.SetSampleDimensions(*dims)
    sample.ComputeNormalsOff()
    sample.Update()
    
    # Normalize to 0-1
    data = sample.GetOutput()
    
    # Simple normalization filter? Or manual
    # Let's trust vtkPerlinNoise output range is roughly -1 to 1?
    # Actually vtkPerlinNoise usually -0.5 to 0.5 or similar.
    # Let's just use it as is, but maybe shift/scale if needed.
    
    return data
