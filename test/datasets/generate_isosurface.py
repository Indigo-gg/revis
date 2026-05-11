"""
Isosurface Visualization Test Data Generator
Generates multiple isosurface renderings with different colormap combinations.
Each isosurface is colored by its isovalue using the colormap.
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
        t = i / (num_colors - 1)  # 0 to 1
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

def get_color_from_colormap(colormap_entry, normalized_value):
    """Get RGB color from colormap at a normalized value (0-1)."""
    rgb_points = colormap_entry.get('RGBPoints', [])
    if not rgb_points:
        return [0.8, 0.8, 0.8]  # Default grey
    
    # Parse points
    points = []
    for i in range(0, len(rgb_points), 4):
        x, r, g, b = rgb_points[i], rgb_points[i+1], rgb_points[i+2], rgb_points[i+3]
        points.append((x, r, g, b))
    
    # Get source range
    x_values = [p[0] for p in points]
    src_min, src_max = min(x_values), max(x_values)
    src_span = src_max - src_min if src_max != src_min else 1.0
    
    # Find color at normalized_value
    t = normalized_value
    for j in range(len(points) - 1):
        t1 = (points[j][0] - src_min) / src_span
        t2 = (points[j+1][0] - src_min) / src_span
        if t1 <= t <= t2:
            f = (t - t1) / (t2 - t1) if t2 != t1 else 0
            r = points[j][1] + f * (points[j+1][1] - points[j][1])
            g = points[j][2] + f * (points[j+1][2] - points[j][2])
            b = points[j][3] + f * (points[j+1][3] - points[j][3])
            return [r, g, b]
    
    return [points[-1][1], points[-1][2], points[-1][3]]

# Material presets
MATERIAL_PRESETS = {
    "matte": {"ambient": 0.3, "diffuse": 0.8, "specular": 0.1, "specular_power": 10},
    "plastic": {"ambient": 0.1, "diffuse": 0.7, "specular": 0.5, "specular_power": 40},
    "metallic": {"ambient": 0.1, "diffuse": 0.5, "specular": 0.8, "specular_power": 80}
}

def main():
    print("Isosurface Visualization Batch Generator")
    print("=" * 50)
    
    # 1. Load Dataset
    data_path = os.path.join(DATA_DIR, "isosurface.vti")
    reader = vtk.vtkXMLImageDataReader()
    reader.SetFileName(data_path)
    reader.Update()
    data = reader.GetOutput()
    
    if data.GetNumberOfPoints() == 0:
        print(f"ERROR: Failed to load {data_path}")
        return
    
    # Use 'prs' (pressure) scalar field
    data.GetPointData().SetActiveScalars("v02")
    sr = data.GetScalarRange()
    bounds = data.GetBounds()
    print(f"Loaded: {data_path}")
    print(f"Scalar range: {sr}")
    
    # Calculate isovalues at different percentiles
    sr_min, sr_max = sr
    isovalues = [sr_min + (sr_max - sr_min) * p for p in [0.25, 0.5, 0.75]]
    
    # 2. Load Colormaps
    with open(COLORMAP_FILE, 'r', encoding='utf-8') as f:
        colormaps = json.load(f)
    
    # Select colormaps
    selected_colormaps = ["Turbo", "Cool to Warm", "Inferno (matplotlib)", "Rainbow Uniform", "X Ray"]
    colormap_entries = {e['Name']: e for e in colormaps if e['Name'] in selected_colormaps}
    
    print(f"Using colormaps: {list(colormap_entries.keys())}")
    print(f"Using materials: {list(MATERIAL_PRESETS.keys())}")
    
    # 3. Setup VTK Rendering
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.1, 0.1, 0.1)
    
    render_window = vtk.vtkRenderWindow()
    render_window.AddRenderer(renderer)
    render_window.SetSize(800, 800)
    render_window.SetOffScreenRendering(1)
    
    # Screenshot tools
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(render_window)
    w2i.SetInputBufferTypeToRGBA()
    
    writer = vtk.vtkPNGWriter()
    
    # Camera setup
    center = [(bounds[0] + bounds[1]) / 2,
              (bounds[2] + bounds[3]) / 2,
              (bounds[4] + bounds[5]) / 2]
    diagonal = np.sqrt((bounds[1]-bounds[0])**2 + (bounds[3]-bounds[2])**2 + (bounds[5]-bounds[4])**2)
    
    camera = renderer.GetActiveCamera()
    camera.SetFocalPoint(center)
    camera.SetPosition(center[0] + diagonal * 0.6, center[1] + diagonal * 0.4, center[2] + diagonal * 0.8)
    camera.SetViewUp(0, 1, 0)
    
    # 4. Generate combinations (colormap × material)
    scene_id = 0
    for cmap_name, cmap_entry in colormap_entries.items():
        for material_name, material_props in MATERIAL_PRESETS.items():
            scene_id += 1
            scene_name = f"isosurface_{scene_id:03d}"
            
            # Pick a color from the middle of the colormap for single-color mode
            diffuse_color = get_color_from_colormap(cmap_entry, 0.5)
            
            print(f"Generating: {scene_name} ({cmap_name} + {material_name})")
            
            # Clear previous actors
            renderer.RemoveAllViewProps()
            
            # Create contour filter
            contour = vtk.vtkContourFilter()
            contour.SetInputData(data)
            for i, val in enumerate(isovalues):
                contour.SetValue(i, val)
            contour.Update()
            
            # Create lookup table from colormap
            lut = create_lut_from_colormap(cmap_entry, sr)
            
            # Mapper - color by scalar value
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(contour.GetOutputPort())
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(sr)
            mapper.ScalarVisibilityOn()
            
            # Actor
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            prop = actor.GetProperty()
            prop.SetAmbient(material_props["ambient"])
            prop.SetDiffuse(material_props["diffuse"])
            prop.SetSpecular(material_props["specular"])
            prop.SetSpecularPower(material_props["specular_power"])
            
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
                "technique": "isosurface",
                "dataset": {
                    "type": "pressure_field",
                    "source_file": "isosurface.vti",
                    "source_field": "prs",
                    "scalar_range": list(sr)
                },
                "technique_params": {
                    "isovalues": isovalues
                },
                "colormap": {
                    "name": cmap_name,
                    "reversed": False,
                    "value_range": list(sr)
                },
                "material": {
                    "diffuse_color": diffuse_color,
                    "type": material_name
                },
                "camera": vtk_utils.get_camera_info(renderer)
            }
            
            gt_path = os.path.join(OUTPUT_DIR, f"ground_truth/{scene_name}.json")
            os.makedirs(os.path.dirname(gt_path), exist_ok=True)
            with open(gt_path, 'w', encoding='utf-8') as f:
                json.dump(gt_data, f, indent=4, ensure_ascii=False)
    
    print("=" * 50)
    print(f"Generated {scene_id} isosurface renderings!")

if __name__ == "__main__":
    main()
