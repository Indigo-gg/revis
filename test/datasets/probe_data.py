import os
import vtk
import sys

def get_reader(filename):
    ext = os.path.splitext(filename)[1].lower()
    if ext == '.vti':
        return vtk.vtkXMLImageDataReader()
    elif ext == '.vtu':
        return vtk.vtkXMLUnstructuredGridReader()
    elif ext == '.vtp':
        return vtk.vtkXMLPolyDataReader()
    elif ext == '.vtk':
        return vtk.vtkDataSetReader()
    return None

def probe_file(filepath):
    reader = get_reader(filepath)
    if not reader:
        print(f"Skipping {os.path.basename(filepath)}: Unknown extension")
        return

    print(f"Probing: {os.path.basename(filepath)}")
    try:
        reader.SetFileName(filepath)
        reader.Update()
        data = reader.GetOutput()
    except Exception as e:
        print(f"  Error reading file: {e}")
        return

    print(f"  Type: {data.GetClassName()}")
    print(f"  Points: {data.GetNumberOfPoints()}")
    print(f"  Cells: {data.GetNumberOfCells()}")
    
    if data.IsA("vtkImageData"):
        dims = data.GetDimensions()
        print(f"  Dimensions: {dims}")
        print(f"  Spacing: {data.GetSpacing()}")
        print(f"  Origin: {data.GetOrigin()}")
    
    bounds = data.GetBounds()
    print(f"  Bounds: [{bounds[0]:.2f}, {bounds[1]:.2f}, {bounds[2]:.2f}, {bounds[3]:.2f}, {bounds[4]:.2f}, {bounds[5]:.2f}]")

    print("  Point Data:")
    pd = data.GetPointData()
    for i in range(pd.GetNumberOfArrays()):
        array = pd.GetArray(i)
        name = array.GetName()
        comps = array.GetNumberOfComponents()
        rng = array.GetRange(-1) # Global range for all components
        print(f"    Name: {name}, Components: {comps}, Range: {rng}")
        # If vector, print magnitude range roughly? Or just per component? 
        # range(-1) gives magnitude range for vectors if I recall correctly for some versions, 
        # but usually it gives range of specific component. 
        # Actually vtkDataArray.GetRange(component)
        # component -1 is usually the L2 norm for vectors if computed? 
        # Let's just trust GetRange() default behavior for now or iterate if needed.
        # usually GetRange() (no args) returns range of 0-th component.
        # Let's print specific component ranges if small number of components
        if comps > 1:
            for c in range(comps):
                c_rng = array.GetRange(c)
                print(f"      Component {c} Range: {c_rng}")

    print("  Cell Data:")
    cd = data.GetCellData()
    for i in range(cd.GetNumberOfArrays()):
        array = cd.GetArray(i)
        name = array.GetName()
        comps = array.GetNumberOfComponents()
        rng = array.GetRange(-1)
        print(f"    Name: {name}, Components: {comps}, Range: {rng}")
    print("-" * 40)

def main():
    target_dir = os.path.join(os.path.dirname(__file__), 'data')
    if not os.path.exists(target_dir):
        print(f"Directory not found: {target_dir}")
        sys.exit(1)

    files = sorted([f for f in os.listdir(target_dir) if f.lower().endswith(('.vti', '.vtu', '.vtp', '.vtk'))])
    
    if not files:
        print("No VTK files found.")
        return

    print(f"Found {len(files)} files in {target_dir}\n")
    for f in files:
        probe_file(os.path.join(target_dir, f))

if __name__ == "__main__":
    main()
