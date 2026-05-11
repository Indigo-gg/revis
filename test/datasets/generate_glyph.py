"""
Glyph Visualization Test Data Generator
Generates multiple glyph renderings with different colormap/glyph type combinations.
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

# ============ Glyph Type Presets ============
GLYPH_TYPES = {
    "sphere": {
        "description": "Sphere glyph",
        "create": lambda: create_sphere_source()
    },
    "arrow": {
        "description": "Arrow glyph",
        "create": lambda: create_arrow_source()
    },
    "cone": {
        "description": "Cone glyph", 
        "create": lambda: create_cone_source()
    },
    "cube": {
        "description": "Cube glyph",
        "create": lambda: create_cube_source()
    }
}

def create_sphere_source():
    source = vtk.vtkSphereSource()
    source.SetRadius(1.0)
    source.SetPhiResolution(12)
    source.SetThetaResolution(12)
    return source

def create_arrow_source():
    source = vtk.vtkArrowSource()
    source.SetTipResolution(12)
    source.SetShaftResolution(12)
    return source

def create_cone_source():
    source = vtk.vtkConeSource()
    source.SetResolution(12)
    source.SetRadius(0.5)
    source.SetHeight(1.0)
    return source

def create_cube_source():
    source = vtk.vtkCubeSource()
    return source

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
        # Find the two points to interpolate between
        for j in range(len(points) - 1):
            t1 = (points[j][0] - src_min) / src_span
            t2 = (points[j+1][0] - src_min) / src_span
            if t1 <= t <= t2:
                # Linear interpolation
                f = (t - t1) / (t2 - t1) if t2 != t1 else 0
                r = points[j][1] + f * (points[j+1][1] - points[j][1])
                g = points[j][2] + f * (points[j+1][2] - points[j][2])
                b = points[j][3] + f * (points[j+1][3] - points[j][3])
                lut.SetTableValue(i, r, g, b, 1.0)
                break
        else:
            # Use last color if beyond range
            lut.SetTableValue(i, points[-1][1], points[-1][2], points[-1][3], 1.0)
    
    lut.Build()
    return lut

def main():
    print("Glyph Visualization Batch Generator")
    print("=" * 50)
    
    # 1. Load Dataset (UnstructuredGrid)
    data_path = os.path.join(DATA_DIR, "glyph.vtu")
    reader = vtk.vtkXMLUnstructuredGridReader()
    reader.SetFileName(data_path)
    reader.Update()
    data = reader.GetOutput()
    
    if data.GetNumberOfPoints() == 0:
        print(f"ERROR: Failed to load {data_path}")
        return
    
    # Subsample for glyphs
    mask = vtk.vtkMaskPoints()
    mask.SetInputData(data)
    mask.SetOnRatio(100)  # Keep 1 in 100 points
    mask.RandomModeOn()
    mask.Update()
    glyph_data = mask.GetOutput()
    
    bounds = data.GetBounds()
    sr = data.GetPointData().GetArray("Pressure").GetRange()
    print(f"Loaded: {data_path}")
    print(f"Pressure range: {sr}")
    print(f"Points after subsampling: {glyph_data.GetNumberOfPoints()}")
    
    # 2. Load Colormaps
    with open(COLORMAP_FILE, 'r', encoding='utf-8') as f:
        colormaps = json.load(f)
    
    # Select colormaps
    selected_colormaps = ["Turbo", "Cool to Warm", "Inferno (matplotlib)", "Rainbow Uniform", "X Ray"]
    colormap_entries = {e['Name']: e for e in colormaps if e['Name'] in selected_colormaps}
    
    print(f"Using colormaps: {list(colormap_entries.keys())}")
    print(f"Using glyph types: {list(GLYPH_TYPES.keys())}")
    
    # 3. Setup VTK Rendering
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(0.2, 0.2, 0.3)
    
    render_window = vtk.vtkRenderWindow()
    render_window.AddRenderer(renderer)
    render_window.SetSize(800, 800)
    render_window.SetOffScreenRendering(1)
    
    # Camera setup
    center = [(bounds[0] + bounds[1]) / 2,
              (bounds[2] + bounds[3]) / 2,
              (bounds[4] + bounds[5]) / 2]
    diagonal = np.sqrt((bounds[1]-bounds[0])**2 + (bounds[3]-bounds[2])**2 + (bounds[5]-bounds[4])**2)
    
    camera = renderer.GetActiveCamera()
    camera.SetFocalPoint(center)
    camera.SetPosition(center[0], center[1], center[2] + diagonal * 1.5)
    camera.SetViewUp(0, 1, 0)
    
    # Screenshot tools
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(render_window)
    w2i.SetInputBufferTypeToRGBA()
    
    writer = vtk.vtkPNGWriter()
    
    # Calculate scale factor - MUCH larger for visibility
    scale_factor = diagonal / 50  # Increased from /500 to /50
    
    # Ensure Pressure is set as active scalars on input data
    glyph_data.GetPointData().SetActiveScalars("Pressure")
    
    # 4. Generate combinations
    scene_id = 0
    for cmap_name, cmap_entry in colormap_entries.items():
        for glyph_name, glyph_config in GLYPH_TYPES.items():
            scene_id += 1
            scene_name = f"glyph_{scene_id:03d}"
            
            print(f"Generating: {scene_name} ({cmap_name} + {glyph_name})")
            
            # Clear previous actors
            renderer.RemoveAllViewProps()
            
            # Create glyph source
            glyph_source = glyph_config["create"]()
            
            # Create glyph filter - DON'T scale by scalar, just use fixed size
            glypher = vtk.vtkGlyph3D()
            glypher.SetSourceConnection(glyph_source.GetOutputPort())
            glypher.SetInputData(glyph_data)
            glypher.SetScaleModeToDataScalingOff()  # Fixed size, not by scalar
            glypher.SetScaleFactor(scale_factor)
            glypher.SetColorModeToColorByScalar()  # Color by scalar
            glypher.Update()
            
            # Create lookup table from colormap
            lut = create_lut_from_colormap(cmap_entry, sr)
            
            # Mapper with colormap
            mapper = vtk.vtkPolyDataMapper()
            mapper.SetInputConnection(glypher.GetOutputPort())
            mapper.SetLookupTable(lut)
            mapper.SetScalarRange(sr)
            mapper.ScalarVisibilityOn()
            mapper.SetScalarModeToUsePointData()  # Ensure using point data
            
            # Actor
            actor = vtk.vtkActor()
            actor.SetMapper(mapper)
            actor.GetProperty().SetAmbient(0.3)
            actor.GetProperty().SetDiffuse(0.7)
            actor.GetProperty().SetSpecular(0.3)
            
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
                "technique": "glyph",
                "dataset": {
                    "type": "pressure_field",
                    "source_file": "glyph.vtu",
                    "source_field": "Pressure"
                },
                "glyph_type": glyph_name,
                "scaling": {
                    "mode": "scale_by_magnitude",
                    "scale_factor": scale_factor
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
    print(f"Generated {scene_id} glyph renderings!")

if __name__ == "__main__":
    main()
