from pathlib import Path
import os, subprocess, zipfile

root = Path(__file__).resolve().parent
python_root = Path(r'D:\minicondar-yolo')
output = root / 'package_runtime.zip'
exclude = {'site-packages', '__pycache__', 'test', 'tests', 'idlelib', 'ensurepip', 'lib2to3', 'turtledemo', 'tkinter/test', 'demos'}

def add_tree(z, source, target):
    for current, dirs, files in os.walk(source):
        dirs[:] = [d for d in dirs if d not in exclude and not d.startswith('.')]
        for name in files:
            if name.endswith(('.pyc', '.pyo', '.pdb')): continue
            item = Path(current) / name
            z.write(item, str(Path(target) / item.relative_to(source)).replace('\\', '/'))

with zipfile.ZipFile(output, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for name in ['pythonw.exe', 'python39.dll', 'python3.dll', 'vcruntime140.dll', 'vcruntime140_1.dll', 'msvcp140.dll', 'ucrtbase.dll']:
        path = python_root / name
        if path.is_file(): z.write(path, name)
    add_tree(z, python_root / 'Lib', 'Lib')
    add_tree(z, python_root / 'DLLs', 'DLLs')
    add_tree(z, python_root / 'tcl' / 'tcl8.6', 'tcl/tcl8.6')
    add_tree(z, python_root / 'tcl' / 'tk8.6', 'tcl/tk8.6')
    for name in ['libssl-1_1-x64.dll', 'libcrypto-1_1-x64.dll', 'sqlite3.dll']:
        path = python_root / 'Library' / 'bin' / name
        if path.is_file(): z.write(path, 'Library/bin/' + name)
    for name in ['app.py', 'wifi.py', 'portal.py', 'credentials.py']:
        z.write(root / name, name)
    add_tree(z, root / 'assets', 'assets')

dist = root / 'dist'
dist.mkdir(exist_ok=True)
launcher = dist / '风瑾校园网助手.exe'
csc = Path(r'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe')
args = [str(csc), '/nologo', '/target:winexe', '/platform:x64', '/codepage:65001',
        '/r:System.Windows.Forms.dll', '/r:System.IO.Compression.dll', '/r:System.IO.Compression.FileSystem.dll',
        '/win32icon:' + str(root / 'assets' / 'fengjin.ico'),
        '/resource:' + str(output) + ',bundle.zip', '/out:' + str(launcher),
        str(root / 'package_launcher.cs')]
subprocess.run(args, check=True)
print('Built:', launcher)
print('Size:', launcher.stat().st_size)
