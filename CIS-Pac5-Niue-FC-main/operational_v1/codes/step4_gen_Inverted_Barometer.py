# -*- coding: utf-8 -*-
"""
Created on Mon Oct  7 14:06:28 2024

@author: antonioh
"""

import datetime as dt
import netCDF4
import numpy as np
import os
import pandas as pd
from scipy.interpolate import interp1d

# Functions
def read_netcdf(nc_fname,dtt,length_dt):
    # Function to read Sea Level Pressure  contained in the netCDF files from step1_download_NCEP.py
    nc_fnameX = nc_fname + '_' + "{0:0>3}".format(0) +'.nc'
    nc = netCDF4.Dataset(nc_fnameX)
    # kk = np.array(nc['ordered_sequence_of_data'])
    ln = np.array(nc['lon'])
    lt = np.array(nc['lat'])
   
    
    # lon,lat =np.meshgrid(ln,lt)
    
    # from matplotlib import pyplot as plt
    # plt.pcolor(lon,lat,slp[0,:,:], cmap='viridis')
    # plt.colorbar() 
    # plt.plot(lon[5,4],lat[5,4],'*')
    # plt.show()
    
    
   
    
    tt =  dt.datetime.strptime(nc['time'].units[11:-1],"%Y-%m-%dT%H:%M:%S") +  dt.timedelta(hours=int(nc['time'][:].data[0]))
    slp = np.nan_to_num(np.array(nc['Pressure_surface'])[:,1,1])    # Position 1,1 is close to Niue but not impacted by the land

   
   # read SLP from hour=3 to hour=180 every 3 hours
    for i in range(dtt,length_dt,dtt):
        nc_fnameX = nc_fname + '_' +  "{0:0>3}".format(i) +'.nc'
        nc = netCDF4.Dataset(nc_fnameX)
        tt_ = dt.datetime.strptime(nc['time'].units[11:-1],"%Y-%m-%dT%H:%M:%S") +  dt.timedelta(hours=int(nc['time'][:].data[0]))
        tt = np.append(tt,tt_)
        slp = np.nan_to_num(np.append(slp,np.array(nc['Pressure_surface'])[:,1,1],axis=0))
        print(nc_fnameX)
        
  

    return(tt,slp)



###############################################################################
def gen_IB(now, root):
    
    print('Proccessing Inverted Barometer Effect')  

    # Define the output directory and the files path (full name will created during function call)
    folder_tmp = os.path.join(root, 'tmp')
    fpath_slp = os.path.join(folder_tmp, 'slp_tmp')
    fpath_h_slp = os.path.join(folder_tmp, 'h_slp_tmp')
    fpath_hh_slp = os.path.join(folder_tmp, 'hh_slp_tmp')

    # Define some additional parameters
    slp_dt = 3
    time_length = 181
    h_time_length = 22
     
    # Read SLP nc files
    tt, slp = read_netcdf(fpath_slp, slp_dt, time_length) 
    h_tt, h_slp = read_netcdf(fpath_h_slp, slp_dt, h_time_length) 
    hh_tt, hh_slp = read_netcdf(fpath_hh_slp, slp_dt, h_time_length) 
    
    tt = np.concatenate((hh_tt, h_tt, tt), axis=0)
    slp = np.concatenate((hh_slp ,h_slp, slp), axis=0)
    ss = (1013 - slp/100)   # 0.01 m per Mb
    
    tt_h = np.array([pd.Timestamp(d).timestamp() for d in tt])
    dates = pd.date_range(start=tt[0], end=tt[-1], freq='h')
    tt_hour = np.array([pd.Timestamp(d).timestamp() for d in dates])
    f = interp1d(tt_h,ss)
    ss_hour = f(tt_hour)
    
    #-- Save netcdf with the 10 days IB forecast hourly 
    fn = os.path.join(folder_tmp, 'IB_hourly.nc')
    try:
        os.remove(fn)
    except:
        print('The system cannot find the file specified')
    
    # Create a new netCDF to store the hourly Inverse Barometer
    ds = netCDF4.Dataset(fn, 'w', format='NETCDF4')
    
    time = ds.createDimension('time', None)
    times = ds.createVariable('time', 'f8', ('time',))
    times.units = 'hours since 1950-01-01 00:00:00'
    times.calendar = 'gregorian'
    times[:] = [ netCDF4.date2num(x,units=times.units,calendar=times.calendar) for x in dates ]
    
    IB = ds.createVariable('IB', 'f4', ('time',))
    IB.units = 'cm'
    IB[:] = ss_hour
    
    ds.close()
    print('1 hour IB stored as ' + fn)
    
    
    # Interpolate the hourly barometer effect to 1-minute sampling
    dates = pd.date_range(start=tt[0], end=tt[-1], freq='min')
    tt_min = np.array([pd.Timestamp(d).timestamp() for d in dates])
    f = interp1d(tt_h,ss)
    ss_min = f(tt_min)
    
    #-- Save  IB forecast in netcdf in 1 minute
    fn = folder_tmp  + 'IB_minute.nc'
    try:
        os.remove(fn)
    except:
        print('The system cannot find the file specified')
    
    # Create a new netCDF to store the hourly Inverse Barometer
    ds = netCDF4.Dataset(fn, 'w', format='NETCDF4')
    
    time = ds.createDimension('time', None)
    times = ds.createVariable('time', 'f8', ('time',))
    times.units='hours since 1950-01-01 00:00:00'
    times.calendar='gregorian'
    times[:] = [ netCDF4.date2num(x,units=times.units,calendar=times.calendar) for x in dates ]
    
    tide = ds.createVariable('tide', 'f4', ('time',))
    tide.units = 'cm'
    tide[:] = ss_min
    
    ds.close() 
    print('1 minute IB stored as ' + fn)
