"""
Slice Visualization Test Data Generator
Generates multiple slice renderings with different colormap combinations.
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

def create_lut_from_colormap(colormap_entry, scalar_range, num_colors=256):
    """Create vtkLookupTable from colormap entry."""
    lut = vtk.vtkLookupTable()
    lut.SetNumberOfTableValues(num_colors)
    lut.SetRange(scalar_range)
    
    rgb_points = colormap_entry.get('RGBPoints', [])
    if not rgb_points:
        lut.Build()
        return lut
    
    # Parse points
    points = []
    for i in range(0, len(rgb_points), 4):
        x, r, g, b = rgb_points[i], rgb_points[i+1], rgb_points[i+2], rgb_points[i+3]
        points.append((x, r, g, b))
    
    # Get source range
    x_values = [p[0] for p in points]
    src_min, src_max = min(x_values), max(x_values)
    src_span = src_max - src_min if src_max != src_min else 1.0
    
    # Build lookup table
    for i in range(num_colors):
        t = i / (num_colors - 1)
        for j in range(len(points) - 1):
            t1 = (points[j][0] - src_min) / src_span
            t2 = (points[j+1][0] - src_min) / src_span
            if t1 <= t <= t2:
                f = (t - t1) / (t2 - t1) if t2 != t1 else 0
                r = points[j][1] + f * (points[j+1][1] - points[j][1])
                g = points[j][2] + f * (points[j+1][2] - points[j][2])
                b = points[j][3] + f * (points[j+1][3] - points[j][3])
                lut.SetTableValue(i, r, g, b, 1.0)
                break
        else:
            lut.SetTableValue(i, points[-1][1], points[-1][2], points[-1][3], 1.0)
    
    lut.Build()
    return lut

def main():
    print("Slice Visualization Batch Generator")
    print("=" * 50)
    
    # 1. Load Dataset
    data_path = os.path.join(DATA_DIR, "slice.vti")
    reader = vtk.vtkXMLImageDataReader()
    reader.SetFileName(data_path)
    reader.Update()
    data = reader.GetOutput()
    
    if data.GetNumberOfPoints() == 0:
        print(f"ERROR: Failed to load {data_path}")
        return
    
    # Use Temperature scalar field
    data.GetPointData().SetActiveScalars("Temperature")
    sr = data.GetScalarRange()
    bounds = data.GetBounds()
    print(f"Loaded: {data_path}")
    print(f"Temperature range: {sr}")
    
    # Calculate slice position (Y-normal at 95% of Y range)
    slice_y = bounds[2] + (bounds[3] - bounds[2]) * 0.95  # 95% of Y range
    slice_origin = [(bounds[0] + bounds[1]) / 2, 
                    slice_y, 
                    (bounds[4] + bounds[5]) / 2]
    slice_normal = [0, 1, 0]  # XZ plane slice (Y-normal)
    
    # 2. Load Colormaps
    with open(COLORMAP_FILE, 'r', encoding='utf-8') as f:
        colormaps = json.load(f)
    
    # Select colormaps
    selected_colormaps = ["Turbo", "Cool to Warm", "Inferno (matplotlib)", "Rainbow Uniform", "X Ray"]
    colormap_entries = {e['Name']: e for e in colormaps if e['Name'] in selected_colormaps}
    
    # Add reversed versions
    colormap_variations = []
    for name, entry in colormap_entries.items():
        colormap_variations.append((name, entry, False))
        colormap_variations.append((name, entry, True))  # Reversed
    
    print(f"Using colormaps: {list(colormap_entries.keys())} (normal + reversed)")
    
    # 3. Setup VTK Rendering
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.1, 0.1, 0.15)
    
    render_window = vtk.vtkRenderWindow()
    render_window.AddRenderer(renderer)
    render_window.SetSize(800, 800)
    render_window.SetOffScreenRendering(1)
    
    # Camera setup - front view (looking at XZ plane from Y direction)
    camera = renderer.GetActiveCamera()
    camera.SetPosition(slice_origin[0], bounds[3] + (bounds[3] - bounds[2]) * 2, slice_origin[2])
    camera.SetFocalPoint(slice_origin)
    camera.SetViewUp(0, 0, 1)
    
    # Screenshot tools
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(render_window)
    w2i.SetInputBufferTypeToRGBA()
    
    writer = vtk.vtkPNGWriter()
    
    # Create slice geometry (reused)
    plane = vtk.vtkPlane()
    plane.SetOrigin(slice_origin)
    plane.SetNormal(slice_normal)
    
    cutter = vtk.vtkCutter()
    cutter.SetInputData(data)
    cutter.SetCutFunction(plane)
    cutter.Update()
    
    # 4. Generate for each colormap variation
    scene_id = 0
    for cmap_name, cmap_entry, is_reversed in colormap_variations:
        scene_id += 1
        scene_name = f"slice_{scene_id:03d}"
        
        suffix = "_reversed" if is_reversed else ""
        print(f"Generating: {scene_name} ({cmap_name}{suffix})")
        
        # Clear previous actors
        renderer.RemoveAllViewProps()
        
        # Create lookup table
        lut = create_lut_from_colormap(cmap_entry, sr)
        
        # Reverse if needed
        if is_reversed:
            reversed_lut = vtk.vtkLookupTable()
            reversed_lut.SetNumberOfTableValues(lut.GetNumberOfTableValues())
            reversed_lut.SetRange(sr)
            n = lut.GetNumberOfTableValues()
            for i in range(n):
                color = lut.GetTableValue(n - 1 - i)
                reversed_lut.SetTableValue(i, *color)
            reversed_lut.Build()
            lut = reversed_lut
        
        # Mapper
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputConnection(cutter.GetOutputPort())
        mapper.SetLookupTable(lut)
        mapper.SetScalarRange(sr)
        mapper.ScalarVisibilityOn()
        
        # Actor
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        
        renderer.AddActor(actor)
        renderer.ResetCameraClippingRange()
        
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
            "technique": "slice",
            "dataset": {
                "type": "temperature_field",
                "source_file": "slice.vti",
                "source_field": "Temperature"
            },
            "colormap": {
                "name": cmap_name,
                "reversed": is_reversed,
                "value_range": list(sr)
            },
            "slice_params": {
                "origin": slice_origin,
                "normal": slice_normal
            },
            "camera": vtk_utils.get_camera_info(renderer)
        }
        
        gt_path = os.path.join(OUTPUT_DIR, f"ground_truth/{scene_name}.json")
        os.makedirs(os.path.dirname(gt_path), exist_ok=True)
        with open(gt_path, 'w', encoding='utf-8') as f:
            json.dump(gt_data, f, indent=4, ensure_ascii=False)
    
    print("=" * 50)
    print(f"Generated {scene_id} slice renderings!")

if __name__ == "__main__":
    main()
