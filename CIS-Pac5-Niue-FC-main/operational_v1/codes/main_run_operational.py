from bs4 import BeautifulSoup
import datetime as dt
from datetime import timedelta
import time
import os
import requests
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import shutil
import sys
import warnings
from dateutil.relativedelta import relativedelta

# Suppress only deprecation warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)


import step1_download_NCEP as step1
import step2_download_CMEMS_copernicus_marine_client as step2
import step3_gen_tide_TPOX9_last_TMD as step3
import step4_gen_Inverted_Barometer as step4
import step5_make_wave_forcing as step5
import step6_make_wind_forcing as step6
import step7_run_SWAN as step7
import step8_bis_postprocess_output as step8 


# import step9_make_flood_risk as step9
# import step10_run_XBeach as step10
# import step11_run_SFINCS as step11
# import step12_postprocess_SFINCS as step12


# import step10_ingest2GUI as step10


def list_available_runs(url):
    session = requests.Session()
    retry = Retry(connect=5, backoff_factor=1)
    adapter = HTTPAdapter(max_retries=retry)
    session.mount(url, adapter)

    try:
        req = session.get(url).text
        session.close() 
        soup = BeautifulSoup(req, 'html.parser')     
        x = (soup.find_all('a'))
        runs = []
        for i in x:
            file_name = i.extract().get_text()
            try:
                # Add logic here to process file_name if needed
                if file_name.isdigit():
                    runs.append(int(file_name))
            except ValueError:
                continue
    except (ValueError, requests.RequestException) as e:
        runs = []
        print(f'Error occurred while listing available runs: {e}')
        print('Keep working on making the downloading process more robust')
    return(runs)



def delete_ndaysbefore(now,ndays):
    folder_name='../runs/'
    flist = os.listdir(folder_name)
    for d in flist:
        try:
            rundate = dt.datetime.strptime(d + '0000', "%Y%m%d%H%M%S")
            if rundate < now - timedelta(days=ndays):
                path = os.path.join(folder_name, d)
                if os.path.isdir(path):
                    try:
                        shutil.rmtree(path)
                    except Exception as e:
                        print(f"Error deleting {path}: {e}")
        except ValueError:
            continue  # Skip folders with invalid names
def delete_nmonthsbefore(now,nmonths):
    folder_name='../archives/'
    flist = os.listdir(folder_name)
    for d in flist:
        try:
            nb = d.split("_")[0]
            rundate=dt.datetime.strptime(nb+'0000',"%Y%m%d%H%M%S")
            if rundate < now - relativedelta(months=nmonths):
                shutil.rmtree(os.path.join(folder_name, d))
        except (ValueError, IndexError):
            continue  # Skip folders with invalid names
    return
            
    

###############################################################################


#- Find the latest available run in nomads.ncep.noaa.gov for ATMOSPHERIC data
now = dt.datetime.utcnow()

def check_gfs_atmospheric_availability(date_obj, cycle_hour):
    """Check if GFS atmospheric data is available for a specific date and cycle"""
    mydate = date_obj.strftime('%Y%m%d')
    Tcycle = f"{cycle_hour:02d}"
    
    # Test URL for the first forecast hour (f000) atmospheric data
    test_url = f'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl?' + \
               f'file=gfs.t{Tcycle}z.pgrb2.0p25.f000' + \
               f'&lev_mean_sea_level=on&var_PRMSL=on&subregion=&leftlon=-180' + \
               f'&rightlon=180&toplat=90&bottomlat=-90' + \
               f'&dir=%2Fgfs.{mydate}%2F{Tcycle}%2Fatmos'
    
    try:
        response = requests.get(test_url, timeout=15)
        if response.status_code != 200:
            return False
            
        # Check if response is GRIB data (should start with 'GRIB' and be reasonably large)
        if len(response.content) < 1000 or not response.content.startswith(b'GRIB'):
            return False
            
        return True
        
    except Exception:
        return False

# Try current day forecast cycles (latest first)
available_run = None
current_day = now

# First, try to find a run that's at least 3 hours old (more likely to be complete)
three_hours_ago = now - timedelta(hours=3)

for days_back in range(3):  # Try current day and up to 2 days back
    test_date = current_day - timedelta(days=days_back)
    
    # Test forecast cycles in reverse order (18, 12, 06, 00)
    for cycle in [18, 12, 6, 0]:
        # Don't test future runs
        cycle_time = test_date.replace(hour=cycle, minute=0, second=0, microsecond=0)
        if cycle_time > now:
            continue
            
        print(f"Testing GFS atmospheric data availability for {test_date.strftime('%Y%m%d')}/{cycle:02d}...")
        
        if check_gfs_atmospheric_availability(test_date, cycle):
            print(f"✓ GFS atmospheric data available for {test_date.strftime('%Y%m%d')}/{cycle:02d}")
            available_run = cycle_time
            
            # Prefer runs that are at least 3 hours old (more likely to be complete)
            if cycle_time <= three_hours_ago:
                print(f"✓ Using mature run (>3 hours old): {cycle_time.strftime('%Y%m%d%H')}")
                break
    
    if available_run and available_run <= three_hours_ago:
        break

if available_run:
    now = available_run
    print(f"Using forecast run: {now.strftime('%Y%m%d%H')} UTC")
else:
    # Fallback to a reasonable default
    print("ERROR: No GFS atmospheric data available for current or previous days!")
    print("Using fallback run (this may fail during download)")
    now = (dt.datetime.utcnow() - timedelta(1)).replace(hour=18, minute=0, second=0, microsecond=0)
    print(f"Fallback forecast run: {now.strftime('%Y%m%d%H')} UTC")


# Define the paths to be used in the run
root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
forecast_path = os.path.join(root, 'runs', now.strftime('%Y%m%d%H'))


#- Find the latest available run in nomads.ncep.noaa.gov
# now = dt.datetime.utcnow()
# url = 'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfswave.pl?dir=%2Fgfs.' + now.strftime("%Y") + now.strftime("%m") + now.strftime("%d")
# runs = list_available_runs(url)

# if not runs:
#     now = dt.datetime.utcnow()
#     now = now - dt.timedelta(days=1) 
#     url = 'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfswave.pl?dir=%2Fgfs.' + now.strftime("%Y") + now.strftime("%m") + now.strftime("%d")
#     runs = list_available_runs(url)

    
# if len(runs)==1:
#     now = dt.datetime.utcnow()-timedelta(1)
#     url = 'https://nomads.ncep.noaa.gov/cgi-bin/filter_gfswave.pl?dir=%2Fgfs.' + now.strftime("%Y") + now.strftime("%m") + now.strftime("%d")
#     runs = list_available_runs(url)
#     #- Define the run to be used
#     now = now.replace(hour=runs[-1],minute=0,second=0,microsecond=0)
# else:
#     runs=sorted(runs)
#     now = now.replace(hour=runs[len(runs)-2],minute=0,second=0,microsecond=0)



# delete previous runs older than 14 days
try:
    delete_ndaysbefore(now,14)
except Exception as e:
    print(f"Error deleting old runs: {e}")

# Create directories recursively if they don't exist
try:
    os.makedirs(forecast_path, exist_ok=True)
    os.makedirs('../runs/', exist_ok=True)
except OSError as error:
    print(error)    

# Count time elapsed
start_time = time.time()

# Run the forecast system
step1.download_NCEP(now, root)
elapsed_time = time.time() - start_time
print('End of step 1')
print(f"Elapsed time: {elapsed_time:.6f} seconds \n")

step2.download_CMEMS_copernicus_marine_client(now, root)
elapsed_time = time.time() - start_time
print('End of step 2')
print(f"Elapsed time: {elapsed_time:.6f} seconds \n")

# Skip step 3 if TPXO data is missing
try:
    step3.gen_tide(now, root)
    elapsed_time = time.time() - start_time
    print('End of step 3')
    print(f"Elapsed time: {elapsed_time:.6f} seconds")
except FileNotFoundError as e:
    print(f"Skipping step 3 - TPXO data not found: {e}")
    print("Please download TPXO data files from https://www.tpxo.net/global")
    print("Required files: grid_tpxo10, h_tpxo10.v2")
    elapsed_time = time.time() - start_time
    print('End of step 3 (skipped)')
    print(f"Elapsed time: {elapsed_time:.6f} seconds")

step4.gen_IB(now, root)
elapsed_time = time.time() - start_time
print('End of step 4')
print(f"Elapsed time: {elapsed_time:.6f} seconds\n")

step5.make_waves(now, root)
elapsed_time = time.time() - start_time
print('End of step 5')
print(f"Elapsed time: {elapsed_time:.6f} seconds\n")

step6.make_winds(now, root)
elapsed_time = time.time() - start_time
print('End of step 6')
print(f"Elapsed time: {elapsed_time:.6f} seconds\n")

step7.run_SWAN(now, root)
elapsed_time = time.time() - start_time
print(f"Elapsed time: {elapsed_time:.6f} seconds")

# Arguments:
#   (1) now -> same as other steps
#   (2) plot -> True to generate the Hs maps, False otherwise
#   (3) interpolateBoundary -> True to interpolate the SWAN output along points provided in a shapefile, False otherwise
step8.postprocess_swan(now, root, plot=False, interpolateBoundary=False)
elapsed_time = time.time() - start_time
print(f"Elapsed time: {elapsed_time:.6f} seconds")

# step9.make_flood_points(now,1,1)
# elapsed_time = time.time() - start_time
# print(f"Elapsed time: {elapsed_time:.6f} seconds")
# step10.run_XBeach_profiles(now)
# elapsed_time = time.time() - start_time
# print(f"Elapsed time: {elapsed_time:.6f} seconds")
# step11.run_SFINCS(now)
# elapsed_time = time.time() - start_time
# print(f"Elapsed time: {elapsed_time:.6f} seconds")
# step12.plot_SFINCS(now)
# elapsed_time = time.time() - start_time
# print(f"Elapsed time: {elapsed_time:.6f} seconds")




# # delete previous archived swan outputs older than 3 months
# try:
#     delete_nmonthsbefore(now,3)
# except Exception as e:
#     print(e)
    
# step9.archive_output(now)
# step10.ingest2GUI(now)

