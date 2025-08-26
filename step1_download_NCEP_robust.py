#!/usr/bin/env python3
"""
Robust NCEP GFS download script that validates GRIB files and handles missing forecast runs
"""

import os, glob
import requests
from requests.adapters import HTTPAdapter
try:
    from requests.packages.urllib3.util.retry import Retry
except ImportError:
    from urllib3.util.retry import Retry
import subprocess
from datetime import timedelta, datetime

def is_valid_grib_file(file_path, min_size=1000):
    """
    Check if a file is a valid GRIB file based on size and magic bytes.
    
    Args:
        file_path: Path to the file to check
        min_size: Minimum expected file size in bytes
        
    Returns:
        bool: True if file appears to be valid GRIB data
    """
    try:
        if not os.path.exists(file_path):
            return False
            
        # Check file size - GRIB files should be much larger than error messages
        if os.path.getsize(file_path) < min_size:
            print(f"File {file_path} is too small ({os.path.getsize(file_path)} bytes), likely an error message")
            return False
            
        # Check for GRIB magic bytes at the beginning
        with open(file_path, 'rb') as f:
            header = f.read(4)
            if header != b'GRIB':
                print(f"File {file_path} does not have GRIB magic bytes, checking content...")
                # Check if it's an HTML error message
                f.seek(0)
                content = f.read(200).decode('utf-8', errors='ignore')
                if 'DOCTYPE html' in content or 'Data file is not present' in content:
                    print(f"File {file_path} contains HTML error message")
                    return False
                return False
        
        return True
        
    except Exception as e:
        print(f"Error checking GRIB file {file_path}: {e}")
        return False

def validate_and_cleanup_grib(file_path):
    """
    Validate a GRIB file and remove it if invalid.
    
    Args:
        file_path: Path to the GRIB file to validate
        
    Returns:
        bool: True if file is valid, False if invalid (and removed)
    """
    if is_valid_grib_file(file_path):
        return True
    else:
        try:
            print(f"Removing invalid GRIB file: {file_path}")
            os.remove(file_path)
        except Exception as e:
            print(f"Failed to remove invalid file {file_path}: {e}")
        return False

def convert_grib_2_nc(grb_fl_name, nc_fl_name):
    """Convert GRIB2 files to netCDF, with validation"""
    
    # First validate the GRIB file
    if not validate_and_cleanup_grib(grb_fl_name):
        print(f"Skipping conversion of invalid GRIB file: {grb_fl_name}")
        return False
    
    # Get the directory where this script is located, then construct path to JAR
    script_dir = os.path.dirname(os.path.abspath(__file__))
    jar_path = os.path.join(script_dir, "toolsUI-5.4.1.jar")
    
    try:
        result = subprocess.call(["/usr/bin/java", "-Xmx512m",
                         "-cp", jar_path, "ucar.nc2.dataset.NetcdfDataset", 
                         "-in", grb_fl_name, "-out", nc_fl_name], 
                        shell=False)
        if result == 0:
            print(f"Successfully converted {grb_fl_name} to {nc_fl_name}")
            return True
        else:
            print(f"Java conversion failed with exit code {result} for {grb_fl_name}")
            return False
    except Exception as e:
        print(f"Error converting {grb_fl_name}: {e}")
        return False

def download_all_wind_grb_and_convert_2_nc(mydate, Tcycle, dt, end_tt, leftlon, rightlon, toplat, bottomlat, grb_out, nc_out):
    """
    Download wind GRIB files with validation and robust error handling
    """
    
    class TimeoutHTTPAdapter(HTTPAdapter):
        def __init__(self, *args, **kwargs):
            if "timeout" in kwargs:
                self.timeout = kwargs["timeout"]
                del kwargs["timeout"]
            else:
                self.timeout = 5   # or whatever default you want
            super().__init__(*args, **kwargs)
            
        def send(self, request, **kwargs):
            if kwargs["timeout"] is None:
                kwargs["timeout"] = self.timeout
            return super().send(request, **kwargs)

    # Define parameters for the connection with the server
    session = requests.Session()
    adapter = TimeoutHTTPAdapter(timeout=(10, 60), max_retries=Retry(total=3, backoff_factor=1.5, allowed_methods=False, status_forcelist=[429, 500, 502, 503, 504]))

    successful_downloads = 0
    failed_downloads = 0
    
    print(f"Attempting to download wind data for {mydate}/{Tcycle} forecast run")
      
    # There are independent files for each time step, we need to go through all the times in the forecast period
    for i in range(0, end_tt, dt):
        
        # URL to define the time and region to download
        url = 'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl?' + \
        'file=gfs.t' + Tcycle + 'z' + \
        '.pgrb2.0p25.f' + "{0:0>3}".format(i) + \
        '&lev_10_m_above_ground=on&var_UGRD=on&var_VGRD=on&subregion=&leftlon=' + leftlon + \
        '&rightlon=' + rightlon + \
        '&toplat=' + toplat + \
        '&bottomlat=' + bottomlat + \
        '&dir=%2Fgfs.' + mydate + '%2F' + Tcycle + '%2Fatmos'
   
        grb_outX = grb_out + '_' + "{0:0>3}".format(i) + '.grib2'
        nc_outX = nc_out + '_' + "{0:0>3}".format(i) + '.nc'

        try:
            session.mount(url, adapter)
            print(f"Downloading forecast hour {i:03d}...")
            r = session.get(url)
            
            # Check HTTP response
            if r.status_code != 200:
                print(f"HTTP error {r.status_code} for hour {i:03d}")
                failed_downloads += 1
                continue
                
            # Write GRIB2 file to disk
            with open(grb_outX, 'wb') as f:
                f.write(r.content)
            
            print(f'GRIB file downloaded and stored as {grb_outX}')
            
            # Validate and convert to netCDF
            if convert_grib_2_nc(grb_outX, nc_outX):
                successful_downloads += 1
                print(f"Successfully processed hour {i:03d}")
            else:
                failed_downloads += 1
                print(f"Failed to process hour {i:03d}")
                
        except Exception as e:
            print(f"Error downloading hour {i:03d}: {e}")
            failed_downloads += 1
            continue
    
    session.close()
    
    print(f"\nDownload summary: {successful_downloads} successful, {failed_downloads} failed")
    
    # If most downloads failed, this forecast run is likely not available
    if failed_downloads > successful_downloads:
        print(f"WARNING: Forecast run {mydate}/{Tcycle} appears to be incomplete or unavailable")
        print("Consider trying a previous forecast run")
        return False
    
    return True

def download_all_slp_grb_and_convert_2_nc(mydate, Tcycle, dt, end_tt, leftlon, rightlon, toplat, bottomlat, grb_out, nc_out):
    """
    Download SLP GRIB files with validation and robust error handling
    """
    
    class TimeoutHTTPAdapter(HTTPAdapter):
        def __init__(self, *args, **kwargs):
            if "timeout" in kwargs:
                self.timeout = kwargs["timeout"]
                del kwargs["timeout"]
            else:
                self.timeout = 5   # or whatever default you want
            super().__init__(*args, **kwargs)
            
        def send(self, request, **kwargs):
            if kwargs["timeout"] is None:
                kwargs["timeout"] = self.timeout
            return super().send(request, **kwargs)

    # Define parameters for the connection with the server
    session = requests.Session()
    adapter = TimeoutHTTPAdapter(timeout=(10, 60), max_retries=Retry(total=3, backoff_factor=1.5, allowed_methods=False, status_forcelist=[429, 500, 502, 503, 504]))

    successful_downloads = 0
    failed_downloads = 0
    
    print(f"Attempting to download SLP data for {mydate}/{Tcycle} forecast run")
      
    # There are independent files for each time step
    for i in range(0, end_tt, dt):
        
        # URL for SLP data
        url = 'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl?' + \
        'file=gfs.t' + Tcycle + 'z' + \
        '.pgrb2.0p25.f' + "{0:0>3}".format(i) + \
        '&lev_mean_sea_level=on&var_PRMSL=on&subregion=&leftlon=' + leftlon + \
        '&rightlon=' + rightlon + \
        '&toplat=' + toplat + \
        '&bottomlat=' + bottomlat + \
        '&dir=%2Fgfs.' + mydate + '%2F' + Tcycle + '%2Fatmos'
   
        grb_outX = grb_out + '_' + "{0:0>3}".format(i) + '.grib2'
        nc_outX = nc_out + '_' + "{0:0>3}".format(i) + '.nc'

        try:
            session.mount(url, adapter)
            print(f"Downloading SLP forecast hour {i:03d}...")
            r = session.get(url)
            
            # Check HTTP response
            if r.status_code != 200:
                print(f"HTTP error {r.status_code} for SLP hour {i:03d}")
                failed_downloads += 1
                continue
                
            # Write GRIB2 file to disk
            with open(grb_outX, 'wb') as f:
                f.write(r.content)
            
            print(f'SLP GRIB file downloaded and stored as {grb_outX}')
            
            # Validate and convert to netCDF
            if convert_grib_2_nc(grb_outX, nc_outX):
                successful_downloads += 1
                print(f"Successfully processed SLP hour {i:03d}")
            else:
                failed_downloads += 1
                print(f"Failed to process SLP hour {i:03d}")
                
        except Exception as e:
            print(f"Error downloading SLP hour {i:03d}: {e}")
            failed_downloads += 1
            continue
    
    session.close()
    
    print(f"\nSLP Download summary: {successful_downloads} successful, {failed_downloads} failed")
    
    # If most downloads failed, this forecast run is likely not available
    if failed_downloads > successful_downloads:
        print(f"WARNING: SLP forecast run {mydate}/{Tcycle} appears to be incomplete or unavailable")
        return False
    
    return True

def check_forecast_run_availability(mydate, Tcycle):
    """
    Check if a specific GFS forecast run is available by testing a single file download
    
    Args:
        mydate: Date string (YYYYMMDD)
        Tcycle: Cycle string (00, 06, 12, 18)
        
    Returns:
        bool: True if forecast run appears to be available
    """
    # Test URL for the first forecast hour (f000)
    test_url = f'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl?' + \
               f'file=gfs.t{Tcycle}z.pgrb2.0p25.f000' + \
               f'&lev_mean_sea_level=on&var_PRMSL=on&subregion=&leftlon=-180' + \
               f'&rightlon=180&toplat=90&bottomlat=-90' + \
               f'&dir=%2Fgfs.{mydate}%2F{Tcycle}%2Fatmos'
    
    try:
        response = requests.get(test_url, timeout=30)
        if response.status_code != 200:
            return False
            
        # Check if response is HTML (error) or GRIB data
        if len(response.content) < 1000:  # GRIB files should be much larger
            return False
            
        # Check for GRIB magic bytes
        if not response.content.startswith(b'GRIB'):
            return False
            
        return True
        
    except Exception as e:
        print(f"Error checking forecast availability: {e}")
        return False

if __name__ == "__main__":
    # Test the availability checker
    print("Testing forecast run availability...")
    
    # Test current and previous runs
    now = datetime.utcnow()
    for hours_ago in [0, 6, 12, 18]:
        test_time = now - timedelta(hours=hours_ago)
        # Round to nearest 6-hour forecast cycle
        cycle_hour = (test_time.hour // 6) * 6
        test_time = test_time.replace(hour=cycle_hour, minute=0, second=0, microsecond=0)
        
        mydate = test_time.strftime('%Y%m%d')
        Tcycle = f"{cycle_hour:02d}"
        
        available = check_forecast_run_availability(mydate, Tcycle)
        print(f"Forecast run {mydate}/{Tcycle}: {'AVAILABLE' if available else 'NOT AVAILABLE'}")
