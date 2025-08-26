# Quick Developer Reference

## Essential Commands

```bash
# Build development image with live code editing support
sudo docker build -f Dockerfile.dev -t niueforecast-dev .

# Run with LIVE CODE EDITING (changes on host reflect immediately in container)
sudo docker run \
  -v $(pwd)/CIS-Pac5-Niue-FC-main:/NiueForecast/CIS-Pac5-Niue-FC-main \
  -v /media:/media \
  -ti --rm \
  niueforecast-dev

# Alternative: Mount entire workspace  
sudo docker run -v $(pwd):/workspace -v /media:/media -ti --rm niueforecast-dev

# Run production system
sudo docker run -v /media:/media -ti --rm niueforecast-latest python main_run_operational.py

# Inside container - test individual steps
cd /NiueForecast/CIS-Pac5-Niue-FC-main/operational_v1/codes
python step1_download_NCEP.py
python step7_run_SWAN.py 
python step8_bis_postprocess_output.py
python dry_run_test.py
```

## 🔥 Live Development Workflow

1. **Edit files on host** using VS Code, vim, nano, or any editor
2. **Changes sync automatically** to container via volume mounts
3. **Test immediately** in container without rebuilding
4. **When satisfied**, rebuild production image for deployment

## Key Files for Development

### Core Processing Scripts
- `main_run_operational.py` - Master orchestration
- `step1_download_NCEP.py` - Atmospheric data download
- `step7_run_SWAN.py` - Wave model execution
- `step8_bis_postprocess_output.py` - NetCDF output generation

### Configuration Files
- `extras/niue/swan/fort.14` - Computational mesh
- `extras/niue/swan/swanconf.swn` - SWAN model config
- `output2ugrid/configuration/metadata/` - Output metadata configs

### Model Executables
- `models/SWAN/swan.exe` - SWAN wave model
- `models/SFINCS/` - Storm surge model
- `models/XBeach/` - Coastal morphodynamics

## Common Development Tasks

### Add New Processing Step
1. Create `stepN_description.py` following the pattern
2. Import in `main_run_operational.py`
3. Add to execution sequence
4. Rebuild Docker image

### Add New Location
1. Create `extras/new_location/swan/` directory
2. Add required files (fort.14, swanconf.swn, swaninit)
3. Modify `step7_run_SWAN.py` to support location parameter
4. Test with new location data

### Debug Issues
```bash
# Check file paths and permissions
ls -la /NiueForecast/CIS-Pac5-Niue-FC-main/operational_v1/

# Verify data files exist
ls -la /NiueForecast/CIS-Pac5-Niue-FC-main/operational_v1/extras/niue/swan/

# Check processing outputs
ls -la /NiueForecast/CIS-Pac5-Niue-FC-main/operational_v1/tmp/
```

### Validate Output
```bash
# Check NetCDF file structure
ncdump -h output_file.nc

# Verify SWAN completion
grep "SWAN terminated" swan.log

# Check processing logs
tail -n 50 /path/to/log/file
```

## System Architecture Overview

```
Input Data → Processing Steps → Models → Output
    ↓             ↓              ↓        ↓
  NCEP GFS    Steps 1-6         SWAN    NetCDF
  CMEMS       (Python)         SFINCS   Files
  TPXO10      Scripts          XBeach   
```

## Environment Variables
- `FORECAST_REGION="niue"` - Target region
- `OUTPUT_FORMAT="netcdf4"` - Output file format  
- `SWAN_THREADS=4` - SWAN parallel threads
- `DEBUG_MODE=1` - Enable debug output

## Troubleshooting Checklist
- [ ] Docker image builds without errors
- [ ] All required data files present in `extras/`
- [ ] Volume mounts configured correctly (`-v /media:/media`)
- [ ] Sufficient disk space (50GB+ recommended)
- [ ] Network connectivity for data downloads
- [ ] Processing steps complete in sequence
- [ ] Output files generated in expected location
