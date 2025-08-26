# Niue Forecast System - Developer Guide

## 🛠️ Development Documentation

This guide provides detailed information for developers who want to modify, extend, or contribute to the Niue Forecast System.

## 📁 System Architecture

### Core Components

The system follows a **modular pipeline architecture** with 8 main processing steps:

```
Data Sources → Processing Pipeline → Models → Output
     ↓               ↓                ↓         ↓
   NCEP GFS      Step 1-6           SWAN     NetCDF
   CMEMS         (Python)          SFINCS    GRIB2
   TPXO10        Preprocessing      XBeach    Post-processed
```

### Directory Structure

```
CIS-Pac5-Niue-FC-main/operational_v1/
├── codes/                    # Main Python processing scripts
│   ├── main_run_operational.py   # Master orchestration script
│   ├── step1_*.py               # Individual processing steps
│   ├── output2ugrid/            # Post-processing utilities
│   └── CK/                      # Additional tools
├── extras/                   # Configuration and reference data
│   ├── niue/swan/              # Niue-specific SWAN configs
│   └── TPXO10v2/               # Global tidal model data
├── models/                   # Compiled model executables
│   ├── SWAN/                   # Wave model binaries
│   ├── SFINCS/                 # Storm surge model
│   └── XBeach/                 # Coastal morphodynamics
├── runs/YYYYMMDDHH/         # Organized output by forecast time
└── tmp/                     # Temporary processing files
```

## 🏗️ Development Setup

### Local Development Environment

#### Option 1: Docker Development with Live Code Editing (Recommended)

The development setup supports **live code synchronization** - changes made on your host system immediately reflect in the container without rebuilding.

```bash
# Build development image
sudo docker build -f Dockerfile.dev -t niueforecast-dev .

# Run with live code editing (recommended)
sudo docker run \
  -v $(pwd)/CIS-Pac5-Niue-FC-main:/NiueForecast/CIS-Pac5-Niue-FC-main \
  -v /media:/media \
  -ti --rm \
  niueforecast-dev

# Alternative: Mount entire workspace
sudo docker run \
  -v $(pwd):/workspace \
  -v /media:/media \
  -ti --rm \
  niueforecast-dev

# Inside container - test individual steps
cd /NiueForecast/CIS-Pac5-Niue-FC-main/operational_v1/codes
python step1_download_NCEP.py
python step7_run_SWAN.py
python dry_run_test.py
```

**Key Benefits of This Setup:**
- ✅ **Live Editing**: Edit files with your host editor (VS Code, vim, etc.)
- ✅ **Instant Testing**: Changes reflect immediately in container
- ✅ **No Rebuilds**: Test code changes without rebuilding Docker image
- ✅ **Full Environment**: All dependencies and models pre-installed

#### Option 2: Host Development
```bash
# Install Python dependencies
python -m venv venv
source venv/bin/activate
pip install -r pip_requirements.txt

# Install system dependencies (Ubuntu/Debian)
sudo apt-get update
sudo apt-get install -y build-essential gfortran \
  libnetcdf-dev netcdf-bin openmpi-bin libopenmpi-dev \
  default-jre python3-dev
```

### Code Organization Patterns

#### Step Module Pattern
Each processing step follows a consistent pattern:

```python
# stepN_description.py
import os
import sys
import logging

def main():
    """Main function for this processing step"""
    try:
        # Step-specific processing logic
        process_data()
        print(f"Step N completed successfully")
    except Exception as e:
        print(f"Step N failed: {e}")
        sys.exit(1)

def process_data():
    """Core processing logic"""
    pass

if __name__ == "__main__":
    main()
```

#### Configuration Management
- **Model configs**: `extras/niue/swan/`
- **Metadata configs**: `output2ugrid/configuration/`
- **Runtime configs**: Environment variables in Dockerfile

## 🔧 Adding New Features

### Adding a New Processing Step

1. **Create the step module:**
```python
# stepN_new_feature.py
import os
import sys

def main():
    """Process new feature data"""
    print("Starting Step N: New Feature")
    
    # Your processing logic here
    input_file = "../tmp/input_data.nc"
    output_file = "../tmp/processed_data.nc"
    
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"Required input: {input_file}")
    
    # Process the data
    process_new_feature(input_file, output_file)
    
    print(f"Step N completed: {output_file}")

def process_new_feature(input_path, output_path):
    """Core processing logic for new feature"""
    # Implementation here
    pass

if __name__ == "__main__":
    main()
```

2. **Add to main orchestration:**
```python
# In main_run_operational.py
import stepN_new_feature as stepN

# In main() function:
try:
    stepN.main()
    print("Step N: New Feature - COMPLETED")
except Exception as e:
    print(f"Step N failed: {e}")
    # Handle error appropriately
```

3. **Update Docker image:**
```bash
# Rebuild to include new step
sudo docker build -t niueforecast-latest .
```

### Adding Support for New Locations

#### 1. Create Location-Specific Configs
```bash
# Create new location directory
mkdir -p extras/new_location/swan/

# Required files for new location:
# - fort.14 (computational mesh)
# - swanconf.swn (SWAN configuration)
# - swaninit (initialization script)
```

#### 2. Modify SWAN Processing
```python
# In step7_run_SWAN.py - add location parameter
def run_swan(location="niue"):
    """Run SWAN model for specified location"""
    source_dir = f"../extras/{location}/swan/"
    
    if not os.path.exists(source_dir):
        raise ValueError(f"No configuration found for location: {location}")
    
    # Copy location-specific files
    shutil.copy(f"{source_dir}/fort.14", "./")
    # ... rest of SWAN setup
```

#### 3. Update Configuration Schema
```python
# Configuration structure for new locations
location_config = {
    "name": "new_location",
    "mesh_file": "fort.14",
    "swan_config": "swanconf.swn", 
    "boundary_conditions": "boundary.bnd",
    "grid_bounds": {
        "lat_min": -20.0, "lat_max": -18.0,
        "lon_min": -171.0, "lon_max": -169.0
    }
}
```

### Extending Model Chain

#### Adding Pre-processing Steps
```python
# Custom preprocessing module
def preprocess_atmospheric_data(grib_file, output_file):
    """Custom atmospheric data preprocessing"""
    import xarray as xr
    
    # Load GRIB data
    ds = xr.open_dataset(grib_file, engine='cfgrib')
    
    # Apply custom processing
    processed = apply_custom_transforms(ds)
    
    # Save processed data
    processed.to_netcdf(output_file)
    
    return output_file
```

#### Adding Post-processing Analysis
```python
# Custom analysis module
def analyze_forecast_results(netcdf_file):
    """Perform custom analysis on forecast results"""
    import xarray as xr
    import numpy as np
    
    ds = xr.open_dataset(netcdf_file)
    
    # Extract wave parameters
    wave_height = ds['Hsig']
    wave_period = ds['TPsmoo']
    
    # Compute statistics
    stats = {
        'max_wave_height': float(wave_height.max()),
        'mean_wave_height': float(wave_height.mean()),
        'peak_period_range': [float(wave_period.min()), float(wave_period.max())]
    }
    
    return stats
```

## 🧪 Testing and Validation

### Unit Testing Framework
```python
# test_forecast_system.py
import unittest
import os
import tempfile

class TestForecastSystem(unittest.TestCase):
    
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        
    def test_step1_download(self):
        """Test NCEP data download"""
        # Mock test for step 1
        pass
        
    def test_swan_execution(self):
        """Test SWAN model execution"""
        # Verify SWAN completes successfully
        pass
        
    def test_output_validation(self):
        """Test output file integrity"""
        # Validate NetCDF output structure
        pass

if __name__ == '__main__':
    unittest.main()
```

### Running Tests
```bash
# Run all tests
python -m pytest tests/

# Run specific test
python test_forecast_system.py

# Docker test environment
sudo docker run -v $(pwd):/workspace --rm niueforecast-latest \
  python -m pytest /workspace/tests/
```

### Validation Checklist
- [ ] All processing steps complete without errors
- [ ] Output NetCDF files have expected variables and dimensions
- [ ] SWAN model runs for expected number of time steps
- [ ] Post-processing generates valid metadata
- [ ] Docker build completes successfully
- [ ] System works on clean environment

## 🔍 Debugging and Diagnostics

### Common Development Issues

#### Issue: Import Path Problems
```python
# Solution: Use relative imports or sys.path modification
import sys
import os
sys.path.append(os.path.dirname(__file__))
```

#### Issue: File Path Construction
```python
# Robust path construction
import os

# Get script directory
script_dir = os.path.dirname(os.path.abspath(__file__))

# Build relative paths
config_path = os.path.join(script_dir, '..', 'extras', 'niue', 'swan')
output_path = os.path.join(script_dir, '..', 'tmp')
```

#### Issue: Docker Volume Mount Problems
```bash
# Debug volume mounts
sudo docker run -v $(pwd):/workspace --rm niueforecast-latest ls -la /workspace

# Check permissions
sudo docker run -v $(pwd):/workspace --rm niueforecast-latest \
  bash -c "whoami && id && ls -la /workspace"
```

### Logging and Debug Output
```python
# Enhanced logging setup
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('forecast_debug.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def debug_step():
    logger.info("Starting processing step")
    logger.debug(f"Working directory: {os.getcwd()}")
    logger.debug(f"Available files: {os.listdir('.')}")
```

## 📊 Performance Optimization

### Profiling Code Performance
```python
import cProfile
import pstats

def profile_step():
    """Profile a processing step"""
    pr = cProfile.Profile()
    pr.enable()
    
    # Your processing code here
    main_processing_function()
    
    pr.disable()
    stats = pstats.Stats(pr)
    stats.sort_stats('cumulative')
    stats.print_stats(10)  # Top 10 functions
```

### Memory Optimization
```python
# Efficient data processing
import xarray as xr

def process_large_dataset(file_path):
    """Process large datasets efficiently"""
    # Use chunking for large files
    ds = xr.open_dataset(file_path, chunks={'time': 10})
    
    # Process in chunks to avoid memory issues
    result = ds.compute()  # Only when necessary
    
    return result
```

## 🚀 Deployment and Distribution

### Building Custom Docker Images
```dockerfile
# Dockerfile.custom
FROM niueforecast-latest

# Add custom dependencies
RUN pip install custom-package

# Copy custom modules
COPY custom_modules/ /NiueForecast/custom/

# Set custom entry point
ENTRYPOINT ["python", "/NiueForecast/custom/custom_main.py"]
```

### Environment Configuration
```bash
# Environment variables for customization
export FORECAST_REGION="niue"
export OUTPUT_FORMAT="netcdf4"
export SWAN_THREADS=4
export DEBUG_MODE=1

# Use in code
import os

region = os.getenv('FORECAST_REGION', 'niue')
debug = bool(os.getenv('DEBUG_MODE', 0))
```

### CI/CD Pipeline Example
```yaml
# .github/workflows/forecast-system.yml
name: Forecast System CI

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    
    - name: Build Docker image
      run: docker build -t niueforecast-test .
      
    - name: Run tests
      run: |
        docker run --rm niueforecast-test python -m pytest tests/
        
    - name: Validate system
      run: |
        docker run --rm niueforecast-test python test_system.py
```

## 📚 API Reference

### Core Functions

#### Data Processing
```python
# step1_download_NCEP.py
def download_gfs_data(start_date, end_date, variables=['UGRD', 'VGRD']):
    """Download GFS atmospheric data"""
    pass

# step3_gen_tide_TPOX9_last_TMD.py  
def generate_tidal_forcing(start_time, duration_hours, location):
    """Generate tidal forcing from TPXO model"""
    pass
```

#### Model Execution
```python
# step7_run_SWAN.py
def run_swan_model(config_file, mesh_file, output_dir):
    """Execute SWAN wave model"""
    pass
```

#### Post-processing
```python
# step8_bis_postprocess_output.py
def process_swan_output(swan_dir, output_file):
    """Convert SWAN output to NetCDF"""
    pass
```

### Configuration Schema
```json
{
  "system_config": {
    "forecast_hours": 168,
    "time_step": 600,
    "grid_resolution": 0.01,
    "output_format": "netcdf4"
  },
  "data_sources": {
    "ncep_gfs": "https://nomads.ncep.noaa.gov/",
    "cmems": "https://marine.copernicus.eu/",
    "tpxo": "local"
  },
  "models": {
    "swan": {
      "executable": "/models/SWAN/swan.exe",
      "config_template": "swanconf.swn"
    }
  }
}
```

## 🤝 Contributing Guidelines

### Code Standards
- **Python**: Follow PEP 8 style guidelines
- **Documentation**: Include docstrings for all functions
- **Error Handling**: Use try/except with specific exception types
- **Logging**: Use standard logging module, not print statements

### Pull Request Process
1. Fork the repository
2. Create feature branch: `git checkout -b feature/new-functionality`
3. Make changes with tests
4. Update documentation
5. Submit pull request with clear description

### Development Workflow
```bash
# 1. Set up development environment
git clone <repository>
cd niue-forecast-docker
sudo docker build -t niueforecast-dev .

# 2. Make changes
# Edit code files...

# 3. Test changes
sudo docker run -v $(pwd):/workspace --rm niueforecast-dev python test_system.py

# 4. Commit and push
git add .
git commit -m "Add new feature: description"
git push origin feature/new-functionality
```

## 📞 Support and Resources

### Getting Help
- **Issues**: Report bugs via GitHub issues
- **Discussions**: Use GitHub discussions for questions
- **Documentation**: Check README.md and system status files

### External Documentation
- **SWAN**: http://swanmodel.sourceforge.net/
- **XBeach**: https://xbeach.readthedocs.io/
- **SFINCS**: https://sfincs.readthedocs.io/
- **NetCDF**: https://unidata.github.io/netcdf4-python/

### Development Tools
- **VS Code**: Recommended IDE with Python extension
- **Docker Desktop**: For container development
- **ncview**: NetCDF file visualization
- **CDO**: Climate data operators for file manipulation

---

**Last Updated**: August 2025  
**Version**: Development Guide v1.0  
**Status**: Ready for developer onboarding
