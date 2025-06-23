# -*- coding: utf-8 -*-
"""
Created on Fri Dec  1 13:12:34 2023

@author: antonioh
"""

from datetime import datetime, timedelta
import netCDF4 as nc
import numpy as np
import os
import pyTMD
from scipy.interpolate import interp1d


###############################################################################
def gen_tide(now, root):
    
    print('Generating tide from TPOX10v2 Global Tidal Model https://www.tpxo.net/global')
    
    # Define the output directory
    folder_tmp = os.path.join(root, 'tmp')
    pytmd_dir = os.path.join(root, 'extras')

    # default coordinates to use
    LAT, LON = (-19.0, 190.25)
    
    # Generate time vectors (1-minute and 1-hour samplings)
    t0 = now - timedelta(2)
    t1 = t0 + timedelta(days=9.5, minutes=1)
    dt0 = timedelta(minutes=1)
    dt1 = timedelta(hours=1)
    EPOCH = np.datetime64('1992-01-01T00:00:00', 's')
    
    time_tide = np.arange(t0, t1, dt0, dtype='datetime64[s]')
    time_tide_hourly = np.arange(t0, t1, dt1, dtype='datetime64[s]')
    
    # Convert the datetime64 to float (number of days since EPOCH)
    time_tmd = (time_tide - EPOCH).astype(float) / (3600 * 24)
    time_tmd_hourly = (time_tide_hourly - EPOCH).astype(float) / (3600 * 24)
    
    # Create the pytmd model used to read the tide data
    Model = pyTMD.io.model(directory=pytmd_dir)
    
    Model.format = 'OTIS'
    Model.grid_file = os.path.join(pytmd_dir, 'TPXO10v2', 'DATA', 'grid_tpxo10')
    Model.model_file = os.path.join(pytmd_dir, 'TPXO10v2', 'DATA', 'h_tpxo10.v2')
    Model.name = 'TPXO10v2'
    Model.projection = '4326'
    Model.type = 'z'
    Model.variable = 'tide_ocean'
    
    # Extract the amplitudes / phases / list of constituents
    amp, ph, c = Model.extract_constants(np.array([LON]), np.array([LAT]), **{'extrapolate' : True})
    
    # Estimate the complexe phase and constituent oscillation
    cph = -1j*ph*np.pi/180.0
    hc = amp*np.exp(cph)
    
    # Predict tidal elevation with 1-minute sampling and convert from meters to centimeters
    TIDE = pyTMD.predict.time_series(time_tmd, hc, c)
    MINOR = pyTMD.predict.infer_minor(time_tmd, hc, c)
    TIDE.data[:] += MINOR.data[:]
    TIDE.data[:] *= 100.0
    
    # Interpolate tidal elevation into an 1-hour sampled record
    f = interp1d(time_tmd, TIDE.data)
    TIDE_hourly = f(time_tmd_hourly)


    #-- Save netcdf with the 10 days tide forecast hourly 
    fn = os.path.join(folder_tmp, 'tide_hourly.nc')
    try:
        os.remove(fn)
    except:
        print('The system cannot find the file specified')
    
    # Create a new netCDF to store the hourly tide elevations
    ds = nc.Dataset(fn, 'w', format='NETCDF4')
    
    time = ds.createDimension('time', None)
    times = ds.createVariable('time', 'f8', ('time',))
    times.units='hours since 1950-01-01 00:00:00'
    times.calendar='gregorian'
    times[:] = [ nc.date2num(x, units=times.units, calendar=times.calendar) for x in time_tide_hourly.astype(datetime) ]
    
    tide = ds.createVariable('tide', 'f4', ('time',))
    tide.units = 'cm'
    tide[:] = TIDE_hourly
    
    ds.close()
    print('1 hour tides stored as ' + fn)
    
    #-- Save  tide forecast in netcdf in 1 minute and one hour resolution 
    fn = os.path.join(folder_tmp, 'tide_minutes.nc')
    try:
        os.remove(fn)
    except:
        print('The system cannot find the file specified')
    
    # Create a new netCDF to store the hourly tide elevations
    ds = nc.Dataset(fn, 'w', format='NETCDF4')
    
    time = ds.createDimension('time', None)
    times = ds.createVariable('time', 'f8', ('time',))
    times.units = 'hours since 1950-01-01 00:00:00'
    times.calendar = 'gregorian'
    times[:] = [ nc.date2num(x, units=times.units, calendar=times.calendar) for x in time_tide.astype(datetime) ]
    
    tide = ds.createVariable('tide', 'f4', ('time',))
    tide.units = 'cm'
    tide[:] = TIDE.data
    
    ds.close()
    
    print('1 minute tides stored as ' + fn)
    
    
    
    # #-- differentiate to calculate high and low tides
    # diff = np.zeros_like(time_tide, dtype=np.float64)
    # #-- forward differentiation for starting point
    # diff[0] = TIDE.data[1] - TIDE.data[0]
    # #-- backward differentiation for end point
    # diff[-1] = TIDE.data[-1] - TIDE.data[-2]
    # #-- centered differentiation for all others
    # diff[1:-1] = (TIDE.data[2:] - TIDE.data[0:-2])/2.0
    # htindex, = np.nonzero((np.sign(diff[0:-1]) >= 0) & (np.sign(diff[1:]) < 0))
    # ltindex, = np.nonzero((np.sign(diff[0:-1]) <= 0) & (np.sign(diff[1:]) > 0))
    
    # #-- create plot with tidal displacements, high and low tides and dates
    # plt.figure(figsize=(15,5)) 
    # fig,ax1 = plt.subplots(num=1)
    # ax1.plot(date_time,TIDE.data,'k')
    # ax1.plot(date_time_hourly,TIDE_hourly,'k*')
    # ax1.plot(date_time[htindex],TIDE.data[htindex],'r*')
    # ax1.plot(date_time[ltindex],TIDE.data[ltindex],'b*')
    # ax1.plot(np.matlib.repmat(now,5,1),np.linspace(-100,100,5),'r')
    # plt.ylim((-100,100))
    # for h in range(0,len(date_time),60*24):
    #     ax1.axvline(date_time[h],color='gray',lw=0.5,ls='dashed',dashes=(11,5))
    # ylbl = ax1.axes.get_yticks()
    # for h in range(0,len(ylbl)):
    #     ax1.axhline(ylbl[h],color='gray',lw=0.5,ls='dashed',dashes=(11,5))
    # # ax1.set_xlim(0,7*24)
    # ax1.set_ylabel('{0} Tidal Displacement [cm]'.format('tpxo8'))
    # ax1.set_title(u'{0:0.6f}\u00b0N {1:0.6f}\u00b0W'.format(LAT,LON))
    # fig.subplots_adjust(left=0.10,right=0.98,bottom=0.30,top=0.7)
    # plt.show()
    