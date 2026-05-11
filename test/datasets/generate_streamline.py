"""
Streamline Visualization Test Data Generator
Generates multiple streamline renderings with different colormap combinations.
"""
import vtk
import json
import os
import sys
import numpy as np
from vtk.util import numpy_support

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
    
    points = []
    for i in range(0, len(rgb_points), 4):
        x, r, g, b = rgb_points[i], rgb_points[i+1], rgb_points[i+2], rgb_points[i+3]
        points.append((x, r, g, b))
    
    x_values = [p[0] for p in points]
    src_min, src_max = min(x_values), max(x_values)
    src_span = src_max - src_min if src_max != src_min else 1.0
    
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

# Tube radius presets
TUBE_RADIUS_PRESETS = {
    "thin": 0.1,
    "medium": 0.3,
    "thick": 0.5
}

def main():
    print("Streamline Visualization Batch Generator")
    print("=" * 50)
    
    # 1. Load Dataset
    data_path = os.path.join(DATA_DIR, "streamline.vti")
    reader = vtk.vtkXMLImageDataReader()
    reader.SetFileName(data_path)
    reader.Update()
    data = reader.GetOutput()
    
    if data.GetNumberOfPoints() == 0:
        print(f"ERROR: Failed to load {data_path}")
        return
    
    # Set active vectors
    data.GetPointData().SetActiveVectors("Velocity")
    bounds = data.GetBounds()
    print(f"Loaded: {data_path}")
    print(f"Bounds: {bounds}")
    
    # Calculate seed parameters
    center_x = (bounds[0] + bounds[1]) / 2
    center_y = (bounds[2] + bounds[3]) / 2
    center_z = (bounds[4] + bounds[5]) / 2
    seed_center = [center_x, center_y, center_z]
    seed_radius = min(bounds[1] - bounds[0], bounds[3] - bounds[2]) / 4
    seeds_count = 500
    base_tube_radius = (bounds[1] - bounds[0]) / 200
    
    # 2. Load Colormaps
    with open(COLORMAP_FILE, 'r', encoding='utf-8') as f:
        colormaps = json.load(f)
    
    selected_colormaps = ["Turbo", "Cool to Warm", "Inferno (matplotlib)", "Rainbow Uniform", "X Ray"]
    colormap_entries = {e['Name']: e for e in colormaps if e['Name'] in selected_colormaps}
    
    print(f"Using colormaps: {list(colormap_entries.keys())}")
    print(f"Using tube radii: {list(TUBE_RADIUS_PRESETS.keys())}")
    
    # 3. Setup VTK Rendering
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.1, 0.1, 0.1)
    
    render_window = vtk.vtkRenderWindow()
    render_window.AddRenderer(renderer)
    render_window.SetSize(800, 800)
    render_window.SetOffScreenRendering(1)
    
    # Camera setup
    diagonal = np.sqrt((bounds[1]-bounds[0])**2 + (bounds[3]-bounds[2])**2 + (bounds[5]-bounds[4])**2)
    camera = renderer.GetActiveCamera()
    camera.SetFocalPoint(seed_center)
    camera.SetPosition(seed_center[0] + diagonal * 0.8, seed_center[1] + diagonal * 0.8, seed_center[2] + diagonal * 0.8)
    camera.SetViewUp(0, 0, 1)
    
    # Screenshot tools
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(render_window)
    w2i.SetInputBufferTypeToRGBA()
    
    writer = vtk.vtkPNGWriter()
    
    # Create seeds (reused)
    seeds = vtk.vtkPointSource()
    seeds.SetRadius(seed_radius)
    seeds.SetCenter(seed_center[0], seed_center[1], seed_center[2])
    seeds.SetNumberOfPoints(seeds_count)
    
    # Stream tracer (reused)
    streamer = vtk.vtkStreamTracer()
    streamer.SetInputData(data)
    streamer.SetSourceConnection(seeds.GetOutputPort())
    streamer.SetIntegrationDirectionToBoth()
    streamer.SetMaximumPropagation(500)
    streamer.SetInitialIntegrationStep(0.5)
    streamer.Update()
    
    # 4. Generate combinations (colormap × tube_radius)
    scene_id = 0
    for cmap_name, cmap_entry in colormap_entries.items():
        for radius_name, radius_factor in TUBE_RADIUS_PRESETS.items():
            scene_id += 1
            scene_name = f"streamline_{scene_id:03d}"
            
            tube_radius = base_tube_radius * radius_factor
            
            print(f"Generating: {scene_name} ({cmap_name} + {radius_name})")
            
            # Clear previous actors
            renderer.RemoveAllViewProps()
            
            # Tube filter
            tuber = vtk.vtkTubeFilter()
            tuber.SetInputConnection(streamer.GetOutputPort())
            tuber.SetRadius(tube_radius)
            tuber.SetNumberOfSides(8)
            tuber.CappingOn()
            
            # Compute magnitude
            mag_calc = vtk.vtkVectorNorm()
            mag_calc.SetInputConnection(tuber.GetOutputPort())
            mag_calc.Update()
            
            sr = mag_calc.GetOutput().GetScalarRange()
            
            # Create lookup table
            lut = create_lut_from_colormap(cmap_entry, sr)
            
            # Mapper
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(mag_calc.GetOutputPort())
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(sr)
            mapper.ScalarVisibilityOn()
            
            # Actor
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetAmbient(0.2)
            actor.GetProperty().SetDiffuse(0.8)
            actor.GetProperty().SetSpecular(0.4)
            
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
                "data_type": "vector",
                "technique": "streamline",
                "dataset": {
                    "type": "velocity_field",
                    "source_file": "streamline.vti",
                    "source_field": "Velocity"
                },
                "seed_strategy": {
                    "type": "sphere",
                    "center": seed_center,
                    "radius": seed_radius,
                    "num_seeds": seeds_count
                },
                "tube_representation": {
                    "enabled": True,
                    "radius": tube_radius,
                    "radius_preset": radius_name,
                    "num_sides": 8
                },
                "colormap": {
                    "name": cmap_name,
                    "reversed": False,
                    "value_range": list(sr)
                },
                "camera": vtk_utils.get_camera_info(renderer)
            }
            
            gt_path = os.path.join(OUTPUT_DIR, f"ground_truth/{scene_name}.json")
            os.makedirs(os.path.dirname(gt_path), exist_ok=True)
            with open(gt_path, 'w', encoding='utf-8') as f:
                json.dump(gt_data, f, indent=4, ensure_ascii=False)
    
    print("=" * 50)
    print(f"Generated {scene_id} streamline renderings!")

if __name__ == "__main__":
    main()
