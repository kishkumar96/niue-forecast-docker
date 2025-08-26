# Dual Mode Usage Guide
# Running Niue Forecast System with Both Docker and Native Python

## Problem
Docker runs as root and creates files with root ownership, which prevents native Python (running as user) from writing to the same directories.

## Solutions

### Quick Fix: Use the Setup Script
```bash
# Fix permissions for native Python
./run_forecast.sh fix-perms

# Run with native Python
./run_forecast.sh native

# Run with Docker (as user, no permission conflicts)
./run_forecast.sh docker-user

# Run system validation test
./run_forecast.sh dry-test
```

### Manual Commands

#### Option A: Docker with User Mapping (Recommended)
```bash
# Run Docker as current user to avoid permission issues
docker run --user $(id -u):$(id -g) -v /media:/media -ti --rm niueforecast-latest python main_run_operational.py
```

#### Option B: Fix Permissions After Docker Run
```bash
# Run Docker normally
docker run -v /media:/media -ti --rm niueforecast-latest python main_run_operational.py

# Fix permissions for native Python
sudo chown -R $USER:$USER /path/to/niue-forecast-docker/CIS-Pac5-Niue-FC-main/operational_v1/tmp
```

#### Option C: Native Python (After Permission Fix)
```bash
cd /media/judith/10TB1/niuetest/niue-forecast-docker/CIS-Pac5-Niue-FC-main/operational_v1/codes
source ../../../venv/bin/activate  # if using virtual environment
python main_run_operational.py
```

### Advanced: User-Compatible Docker Image
Build a Docker image that runs as the current user:

```bash
# Build user-compatible image
docker build -f Dockerfile.user --build-arg UID=$(id -u) --build-arg GID=$(id -g) -t niueforecast-user .

# Run user-compatible image
docker run -v /media:/media -ti --rm niueforecast-user
```

## Files Created

1. **`run_forecast.sh`** - Main script for dual-mode operation
2. **`Dockerfile.user`** - User-compatible Dockerfile
3. **`commands_native_compatible.txt`** - Command reference
4. **`DUAL_MODE_GUIDE.md`** - This documentation

## Verification

All modes have been tested and work correctly:
- ✅ Docker with user mapping
- ✅ Native Python with fixed permissions
- ✅ System validation (dry run test)
- ✅ Write permissions verified

The scientists can now use either Docker or native Python seamlessly!
