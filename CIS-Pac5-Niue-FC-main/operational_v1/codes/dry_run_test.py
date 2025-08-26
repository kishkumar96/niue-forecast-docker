#!/usr/bin/env python3
"""
Dry run test script for testing individual components without requiring internet connection
"""
import os
import sys
import datetime as dt

# Add the current directory to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_dry_run():
    """Test individual system components without downloading real data"""
    print("=" * 60)
    print("NIUE FORECAST SYSTEM - DRY RUN TEST")
    print("=" * 60)
    
    # Test 1: Directory structure
    print("\n1. Testing directory structure...")
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    
    required_dirs = [
        'extras/niue/swan',
        'extras/TPXO10v2/DATA',
        'models/SWAN',
        'tmp'
    ]
    
    for dir_path in required_dirs:
        full_path = os.path.join(base_dir, dir_path)
        if os.path.exists(full_path):
            print(f"   ✅ {dir_path} - EXISTS")
        else:
            print(f"   ❌ {dir_path} - MISSING")
    
    # Test 2: Critical files
    print("\n2. Testing critical files...")
    critical_files = [
        'extras/niue/swan/fort.14',
        'extras/niue/swan/swanconf.swn',
        'models/SWAN/swan.exe'
    ]
    
    for file_path in critical_files:
        full_path = os.path.join(base_dir, file_path)
        if os.path.exists(full_path):
            size = os.path.getsize(full_path)
            print(f"   ✅ {file_path} - EXISTS ({size:,} bytes)")
        else:
            print(f"   ❌ {file_path} - MISSING")
    
    # Test 3: Previous outputs
    print("\n3. Testing previous outputs...")
    tmp_dir = os.path.join(base_dir, 'tmp')
    if os.path.exists(tmp_dir):
        nc_files = [f for f in os.listdir(tmp_dir) if f.endswith('.nc')]
        if nc_files:
            print(f"   ✅ Found {len(nc_files)} NetCDF output files:")
            for nc_file in nc_files[:3]:  # Show first 3
                full_path = os.path.join(tmp_dir, nc_file)
                size = os.path.getsize(full_path)
                print(f"      - {nc_file} ({size:,} bytes)")
        else:
            print("   ⚠️  No NetCDF output files found")
    
    # Test 4: System info
    print("\n4. System information...")
    print(f"   Current time: {dt.datetime.now()}")
    print(f"   Working directory: {os.getcwd()}")
    print(f"   Python path: {sys.executable}")
    
    # Test 5: Import test
    print("\n5. Testing module imports...")
    try:
        import xarray as xr
        print("   ✅ xarray - OK")
    except ImportError:
        print("   ❌ xarray - MISSING")
    
    try:
        import netCDF4
        print("   ✅ netCDF4 - OK")
    except ImportError:
        print("   ❌ netCDF4 - MISSING")
    
    try:
        import requests
        print("   ✅ requests - OK")
    except ImportError:
        print("   ❌ requests - MISSING")
    
    print("\n" + "=" * 60)
    print("DRY RUN TEST COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    test_dry_run()
