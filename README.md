# Niue Forecast System - Fully Operational ✅

A containerized operational coastal forecast system for Niue Island providing wave, storm surge, and flood risk predictions using coupled atmospheric-ocean-wave models.

## 🎯 System Status
- **Status**: ✅ FULLY OPERATIONAL (Steps 1-8 complete)
- **Last Successful Run**: August 26, 2025
- **Output**: `ForecastNiue_2025082418.nc` (106MB NetCDF)
- **Runtime**: ~26 minutes for 456 SWAN time steps
- **Docker Image**: `niueforecast-latest`

## Overview

This system provides automated 7-day coastal forecasts for Niue Island using:
- **NCEP GFS**: Weather/atmospheric forcing
- **CMEMS**: Sea level anomaly data
- **TPXO10**: Global tidal model
- **SWAN**: Spectral wave model
- **SFINCS**: Storm surge model
- **XBeach**: Coastal erosion/flooding model

## Quick Start

### Prerequisites
- Docker installed
- At least 16GB RAM
- 50GB free disk space
- Internet connection for data downloads

### Build and Run

```bash
# Build Docker image
sudo docker build -t niueforecast-latest .

# Run complete forecast system
sudo docker run -v /media:/media -ti --rm niueforecast-latest python main_run_operational.py

# For persistent output (recommended)
sudo docker run -v /media:/media -ti --name niue-forecast-run niueforecast-latest python main_run_operational.py

# Copy output after run
sudo docker cp niue-forecast-run:/operational_v1/tmp/ ./output/
sudo docker rm niue-forecast-run
```

## ✅ Working System Components

**Core Forecast Pipeline (Steps 1-8):**
1. **NCEP GFS Download** - Atmospheric data retrieval ✅
2. **CMEMS Sea Level** - Ocean anomaly data ✅  
3. **TPXO Tides** - Harmonic tidal predictions ✅
4. **Barometric Effects** - Inverted barometer processing ✅
5. **Wave Forcing** - Spectral boundary conditions ✅
6. **Wind Forcing** - Atmospheric forcing fields ✅
7. **SWAN Execution** - Wave model (456 time steps) ✅
8. **Post-processing** - NetCDF output generation ✅

**Output Files:**
- **Primary**: `ForecastNiue_YYYYMMDDHH.nc` (wave forecasts)
- **Location**: `/operational_v1/tmp/`
- **Size**: ~106MB (full forecast period)
- **Format**: NetCDF with CF-1.12 conventions

## Required Data Files

### Critical Files (must be present):
- `extras/niue/swan/fort.14` - ADCIRC mesh file defining computational grid
- `extras/niue/swan/swanconf.swn` - SWAN configuration file  
- `extras/niue/swan/swaninit` - SWAN initialization script
- `extras/TPXO10v2/DATA/h_tpxo10.v2` - Tidal harmonic constants
- `extras/TPXO10v2/DATA/u_tpxo10.v2` - Tidal transport harmonic constants
- `extras/TPXO10v2/DATA/grid_tpxo10` - TPXO grid definition

### Directory Structure
```
CIS-Pac5-Niue-FC-main/operational_v1/
├── codes/              # Python scripts
├── extras/            
│   ├── niue/swan/     # Niue-specific SWAN configuration
│   └── TPXO10v2/      # Global tidal model data
├── models/            # Compiled model executables
│   ├── SWAN/          # SWAN wave model
│   ├── SFINCS/        # Storm surge model  
│   └── XBeach/        # Coastal morphodynamics
├── runs/              # Model run outputs (organized by date/time)
└── tmp/               # Temporary files and downloads
```

## Docker Commands Reference

```bash
# Build image
sudo docker build -t niueforecast-latest .

# Complete forecast run
sudo docker run -v /media:/media -ti --rm niueforecast-latest python main_run_operational.py

# Run specific steps
sudo docker run -v /media:/media -ti --rm niueforecast-latest python step1_download_NCEP.py
sudo docker run -v /media:/media -ti --rm niueforecast-latest python step3_gen_tide_TPOX9_last_TMD.py

# Interactive debugging
sudo docker run -v /media:/media -ti --rm niueforecast-latest /bin/bash

# Background execution
sudo docker run -d -v /media:/media --name niue-forecast niueforecast-latest python main_run_operational.py

# Check logs
sudo docker logs niue-forecast
```

## Configuration

### Environment Variables
- `TZ=Pacific/Niue` - Timezone (optional)
- `OMP_NUM_THREADS` - OpenMP threading for SWAN

### Volume Mounts
- `-v /media:/media` - Required for accessing data files and outputs
- `-v /path/to/data:/data` - Alternative data directory mount

## Outputs

Forecast outputs are stored in `runs/YYYYMMDDHH/` directories:
- **SWAN/**: Wave height, period, direction fields
- **SFINCS/**: Water levels, velocities, flooding extents  
- **XBeach/**: Morphological changes, overwash volumes

## Troubleshooting

### Common Issues

**Missing fort.14 file**
```bash
# Copy from reference location
cp /path/to/reference/fort.14 ./CIS-Pac5-Niue-FC-main/operational_v1/extras/niue/swan/
```

**GRIB download failures**
- Check internet connectivity
- Verify NCEP servers are accessible
- Some GRIB files may be incomplete (this is normal for recent forecasts)

**TPXO errors ("The system cannot find the file specified")**
- Ensure TPXO data files exist in `extras/TPXO10v2/DATA/`
- Check file permissions and paths

**Memory issues**
- Increase Docker memory limit to 16GB+
- Monitor `/tmp` disk usage during runs

### Log Analysis
```bash
# View container logs
sudo docker logs <container_id>

# Monitor progress
sudo docker exec -it <container_id> tail -f /NiueForecast/CIS-Pac5-Niue-FC-main/operational_v1/runs/latest/swan.log
```

## Development

### Adding New Locations
1. Create new mesh file (`fort.14`) for the location
2. Update `step7_run_SWAN.py` source directory paths  
3. Create location-specific SWAN configuration files
4. Test with `step7_run_SWAN.py` individually

### Custom Scripts
```bash
# Run custom Python script in container
sudo docker run -v /media:/media -v /path/to/scripts:/scripts -ti --rm niueforecast-latest python /scripts/custom_analysis.py
```

## Data Sources & References

- **NCEP GFS**: Global weather forecasts (https://www.ncdc.noaa.gov/data-access/model-data/model-datasets/global-forcast-system-gfs)
- **CMEMS**: Copernicus Marine Environment Monitoring Service (https://marine.copernicus.eu/)
- **TPXO**: OSU Tidal Prediction Software (https://www.tpxo.net/)
- **SWAN**: Simulating WAves Nearshore (http://swanmodel.sourceforge.net/)

## System Requirements

### Minimum
- 8GB RAM, 20GB disk, 4 CPU cores
- Ubuntu 18.04+ or equivalent

### Recommended  
- 16GB+ RAM, 100GB+ disk, 8+ CPU cores
- SSD storage for faster I/O

## License & Support

This system was developed for operational coastal forecasting. For technical support or questions about the forecast system, please contact the development team.

---

**Last Updated**: August 2025  
**Container Version**: `niueforecast-latest`  
**System Status**: ✅ FULLY OPERATIONAL (Steps 1-8 Complete)
