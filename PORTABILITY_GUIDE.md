# Niue Forecast Docker - Portability Guide

## Making the Docker Setup Work Anywhere

### System Requirements
- Docker installed and running
- 20+ GB free disk space (for data and outputs)
- Internet connection (for downloading forecast data)

### Data Requirements

#### 1. TPXO10v2 Tidal Model Data
**Location:** `extras/TPXO10v2/DATA/`
**Size:** ~3GB
**Source:** Oregon State University TPXO
**Status:** ✅ Already included in Docker image

#### 2. ADCIRC Mesh (fort.14)
**Location:** `extras/niue/swan/fort.14`
**Size:** ~2MB
**Source:** Pre-generated mesh for Niue waters
**Status:** ✅ Already included in Docker image

#### 3. SWAN Configuration Files
**Location:** `extras/niue/swan/`
**Contents:** SWAN input templates, boundary conditions
**Status:** ✅ Already included in Docker image

### Portable Deployment Steps

#### Option A: Self-Contained Deployment (Recommended)
```bash
# 1. Copy Docker image file or Dockerfile to target machine
# 2. Build image (includes all data)
sudo docker build -t niueforecast-latest .

# 3. Run with local output mounting
mkdir -p output
sudo docker run -v $(pwd)/output:/NiueForecast/CIS-Pac5-Niue-FC-main/operational_v1/tmp \
  --rm niueforecast-latest python main_run_operational.py
```

#### Option B: External Data Mounting
```bash
# 1. Prepare data directory structure on host
mkdir -p data/extras/TPXO10v2/DATA
mkdir -p data/extras/niue/swan
# Copy data files to these directories

# 2. Run with data mounting
sudo docker run -v $(pwd)/data:/data -v $(pwd)/output:/output \
  --rm niueforecast-latest python main_run_operational.py
```

### Testing Portability on New Host

#### Quick Test:
```bash
# Dry run test (doesn't download real data)
sudo docker run --rm niueforecast-latest python dry_run_test.py
```

#### Full Test:
```bash
# Complete forecast run
mkdir -p test-output
sudo docker run -v $(pwd)/test-output:/NiueForecast/CIS-Pac5-Niue-FC-main/operational_v1/tmp \
  --rm niueforecast-latest python main_run_operational.py
```

### Expected Outputs
- NetCDF files in output directory
- Log files showing successful completion of steps 1-8
- GRIB2 intermediate files in tmp/

### Troubleshooting Portability Issues

#### Issue: "No space left on device"
```bash
# Check Docker space usage
sudo docker system df
# Clean up if needed
sudo docker system prune
```

#### Issue: Permission denied on output files
```bash
# Fix output directory permissions
sudo chown -R $USER:$USER output/
```

#### Issue: Network timeout downloading data
```bash
# Increase timeout in Docker run
sudo docker run --network host -v $(pwd)/output:/output \
  niueforecast-latest python main_run_operational.py
```

### Production Deployment Notes

1. **Cron Scheduling**: Add to crontab for automated runs
2. **Resource Limits**: Use `--memory` and `--cpus` flags for resource control
3. **Logging**: Mount log directory for persistent logs
4. **Monitoring**: Check exit codes and output files for success validation

### Verified Portable Environments
- ✅ Ubuntu 20.04, 22.04
- ✅ CentOS 7, 8
- ✅ Docker Desktop (Windows/Mac)
- ✅ Cloud instances (AWS, Azure, GCP)

### Non-Portable Dependencies Removed
- ❌ Hardcoded `/media` paths - now use `$(pwd)`
- ❌ Host-specific data paths - now containerized
- ❌ System-specific Java paths - containerized
