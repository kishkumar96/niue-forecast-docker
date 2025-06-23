# -*- coding: utf-8 -*-
"""
Created on Thu Jun 19 10:48:41 2025

@author: gregoires
"""

from datetime import datetime, timedelta
import geopandas as gpd
import numpy as np
import os
from scipy.interpolate import NearestNDInterpolator
import sys
import xarray as xr


from output2ugrid.swan_plugin import swan2nc
from output2ugrid.utilitaries.dataset_figures import plot_unstructured_mesh_Hs_Dir
from output2ugrid.utilitaries.utils import load_json



#TODO
    # (1) See with Antonio what the 'forereef' attribute is used for and whether we 
    # want to keep using it or not

def interp_triGrid_to_latlon(ds, lon, lat, globAttrs, prefix, directory):
    def interpolator(xgrid, ygrid, zgrid, x, y):
        interp = NearestNDInterpolator(list(zip(xgrid, ygrid)), zgrid)
        z = interp(x, y)
        return z
    
    # Standard datetime format (ISO8601)
    standard_datetime_fmt = "%Y-%m-%dT%H:%M:%SZ"
    
    # Load the variables / coordinates attributes
    root = os.path.join(os.path.abspath('.'), 'operational_v1', 'codes', 'output2ugrid', 'configuration', 'metadata')
    vattrs = load_json(os.path.join(root, 'default_variable_attributes.json'))
    cattrs = load_json(os.path.join(root, 'default_coordinate_attributes.json'))
    
    # Making sure every longitude are in the [-180;180] range
    lon[lon>180] -= 360
    
    # Keys we don't want to export
    keys_to_skip = ['mesh', 'mesh_face_node']
    keys = ds.keys()
    
    # Unique indeces to be used as coordinates in the netcdf
    indeces = np.arange(0, len(lon))
    dsList = []
    
    for key in keys:
        if key in keys_to_skip:
            continue
        
        elif key == 'depth':
            arr = interpolator(ds['mesh_node_lon'].data, ds['mesh_node_lat'].data, 
                               ds[key].data, lon, lat).T
            
            # Create the coordinates of this dataset
            coords = {'indeces' : indeces}
            
        # Do both the longitude and latitude manually
        elif key == 'mesh_node_lon':
            arr = lon.copy()
            coords = {'indeces' : indeces}
            key = 'longitude'   # Overwrite the key to match the short_names
        
        elif key == 'mesh_node_lat':
            arr = lat.copy()
            coords = {'indeces' : indeces}    
            key = 'latitude'    # Overwrite the key to match the short_names
        
        else:
            arr = interpolator(ds['mesh_node_lon'].data, ds['mesh_node_lat'].data, 
                               ds[key].data.T, lon, lat).T
            
            # Create the coordinates of this dataset
            coords = {'time_model' : ds['time'].values, 'indeces' : indeces}
        
        # Retrieve the corresponding attributes
        attrs = vattrs[key].copy() if key in vattrs.keys() else cattrs[key].copy()
        
        # Create a DataArray containing the extrapolated data
        dims = list(coords.keys())
        da_var = xr.DataArray(arr, 
                              coords = coords,
                              dims   = dims,
                              attrs  = attrs )
        dsList.append(da_var.to_dataset(name=key))
        
    # Out of the loop, let's concatenate the individual datasets into a common one
    dsOut = xr.merge(dsList, compat='no_conflicts')
    
    # Rename the time dimension and add corresponding attributes
    dsOut = dsOut.rename({'time_model' : 'time'})
    dsOut['time'].attrs = cattrs['time_model']
    
    # Rename the indeces dimension and add corresponding attributes
    dsOut = dsOut.rename({'indeces' : 'location_index'})
    dsOut['location_index'].attrs = {'compress' : 'latitude longitude'}
    
    # Generate the global attributes
    globAttrs['geospatial_lat_min'] = round(np.nanmin(lat), 5)
    globAttrs['geospatial_lat_max'] = round(np.nanmax(lat), 5)
    
    globAttrs['geospatial_lon_min'] = round(np.nanmin(lon), 5)
    globAttrs['geospatial_lon_max'] = round(np.nanmax(lon), 5)
    
    if 'depth' in dsOut.keys():
        globAttrs['geospatial_vertical_min'] = round(np.nanmin(dsOut['depth'].data), 3)
        globAttrs['geospatial_vertical_max'] = round(np.nanmax(dsOut['depth'].data), 3)
        
    # Weird numpy behaviour on the time conversion, see https://github.com/numpy/numpy/issues/20351
    t0 = dsOut['time'].values[0].astype('datetime64[s]')
    t1 = dsOut['time'].values[-1].astype('datetime64[s]')
    
    globAttrs['time_coverage_start'] = t0.astype(datetime).strftime(standard_datetime_fmt)
    globAttrs['time_coverage_end'] = t1.astype(datetime).strftime(standard_datetime_fmt)
    
    dt = (dsOut['time'].values[1].astype('datetime64[s]') - t0).astype(timedelta).total_seconds()
    globAttrs['time_coverage_resolution'] = 'PT{}S'.format(int(dt))
    
    # Change the conventions followed (we are not ugrid compliant anymore)
    globAttrs['Conventions'] = 'CF-1.12'
        
    # Creation date / history
    tnow = datetime.utcnow().strftime(standard_datetime_fmt)
    history = '{} - File creation'.format(tnow)
    globAttrs['date_created'] = tnow
    globAttrs['history'] = history
    
    # Make sure there is no None left in the dict
    for key, item in globAttrs.items():
        if item is None:
            globAttrs[key] = 'N/A'
    
    # Modifying the comment attributes
    t0 = dsOut['time'].values[0].astype('datetime64[s]').astype(datetime).strftime('%Y%m%d%H')
    globAttrs['comment'] = 'These points were exctracted from the Niue Operational Forecast System ' + \
        'developed by the Pacific Community. They are used to force the XBeach model ' + \
        'describing the nearshore wave transformations. Original dataset can be found ' +\
        'in the file named {}.'.format("{prefix}_{date}.nc".format(prefix=prefix, date=t0))
    
    # Update the dataset attributes
    dsOut.attrs = globAttrs
    
    # time encoding scheme for the conversion from np.datetime64 to numtime
    encoding = { 'time': 
                    {'dtype' : 'float', 
                     'units' : "days since 1950-01-01T00:00:00Z", 
                     'calendar' : "proleptic_gregorian",
                     '_FillValue' : None},
                'depth' : {'_FillValue' : None},
                'longitude' : {'_FillValue' : None},
                'latitude' : {'_FillValue' : None},
                'location_index' : {'_FillValue' : None}
                }
    
    # Creating the name of the output file
    fname = "{prefix}_interpolated_{date}.nc".format(prefix=prefix, date=t0)
        
    fpath = os.path.join(directory, fname)
    dsOut.to_netcdf(path=fpath, format=globAttrs['netcdf_version'], encoding=encoding)
    return


def postprocess_swan(now, root, plot=True, interpolateBoundary=False):
    
    # Prefix used at the begining of the netcdf file name
    prefix = 'ForecastNiue'
    
    # Define the directories where:
    #   (1) The netcdf file will be saved (outdir)
    #   (2) SWAN output are stored (directory)
    #   (3) The plots will be saved (result_folder)
    #   (4) Path to the shapefile storing the transects
    dname = now.strftime('%Y%m%d%H')
    
    outdir = os.path.join(root, 'tmp')
    directory = os.path.join(root, 'runs', dname, 'SWAN')
    result_folder = os.path.join(root, 'runs', dname, 'results')
    fpath_tr = os.path.join(root, 'extras', 'niue', 'gis', 'Transect_Niue_100_20241104.shp')
    
    # Retrieve the global attributes and the variable mapping
    globAttrs, mapping = metadata()
    
    # Create the results folder if it doesn't exist yet
    try :
        os.mkdir(result_folder)
    except:
        print("results already exists")
    
    # Wrapping function to load the matfile and export it to netcdf
    # Notes:
    #   - prefix -> prefix used to generate the netcdf file name. The name is 
    #           given following the 'prefix_datetime.nc' format; e.g., 
    #           prefix='ForecastNiue' => ForecastNiue_2025051200.nc 
    #   - spinupTime -> number of HOURS used in model spinup. This duration will
    #           be removed from the begin of the timeserie
    ds = swan2nc(directory, outdir, mapping, globAttrs, prefix=prefix, spinupTime=24)
    
    # Generate the Hs plots (1 map per hour)
    if plot:
        plot_folder = os.path.join(result_folder, 'plots')
        if not os.path.exists(plot_folder):
            os.mkdir(plot_folder)

        plot_unstructured_mesh_Hs_Dir(Hs=ds['hs'].data, mdir=ds['dirp'].data, 
                                      time=ds['time'].values, 
                                      longitude=ds['mesh_node_lon'].data, 
                                      latitude=ds['mesh_node_lat'].data, 
                                      triangles=ds['mesh_face_node'].data, 
                                      outdir=plot_folder)
    
    # Load the shapefile and extract the (x,y) positions along the boundary
    if interpolateBoundary:
        gdf = gpd.read_file(fpath_tr)
        gdf = gdf.to_crs(epsg=4326)
        points = np.array([ v.coords[:][0] for v in gdf.geometry ]).squeeze()
        
        interp_triGrid_to_latlon(ds, lon=points[:,0], lat=points[:,1], globAttrs=globAttrs, prefix=prefix, directory=outdir)
        print('Dataset was interpolated and saved in ', directory)
    return







def metadata():
    # This mapping was designed for Niue's Forecast, if the output generated
    # by SWAN changes it will need to be updated
    mapping = {"Two": None,
            "Three": 'Three',
            "mesh": None,
            "mesh_num_nodes": None,
            "mesh_num_faces": 'mesh_num_faces',
            "time": 'time',
            "mesh_node_lon": 'mesh_node_lon',
            "mesh_node_lat": 'mesh_node_lat',
            "mesh_node": 'mesh_node',
            "mesh_face_node": 'mesh_face_node',
            "depth": 'depth',
            "hs": 'Hsig',
            "tm01" : None,
            "tm02": 'Tm02',
            "tm10": None,
            "tpeak": 'RTpeak',
            "dirm": 'Dir',
            "dirp": 'PkDir',
            "dspr": 'Dspr',
            "fspr": 'FSpr',
            "hs_sw": None,
            "hs_p1": None,
            "hs_p2": None,
            "hs_p3": None,
            "hs_p4": None,
            "hs_p5": None,
            "hs_p6": None,
            "tp_p1": None,
            "tp_p2": None,
            "tp_p3": None,
            "tp_p4": None,
            "tp_p5": None,
            "tp_p6": None,
            "dspr_p1": None,
            "dspr_p2": None,
            "dspr_p3": None,
            "dspr_p4": None,
            "dspr_p5": None,
            "dspr_p6": None,
            "dirp_p1": None,
            "dirp_p2": None,
            "dirp_p3": None,
            "dirp_p4": None,
            "dirp_p5": None,
            "dirp_p6": None,
            "transp_x": None,
            "transp_y": None,
            "u10": 'Windv_x',
            "v10": 'Windv_y',
            "wavelength": None
        }

    # Same as the mapping, these metadata were made for Niue
    globAttrs = {"title": 'Niue Wave Forecast',                 # Be creative
                "source": "SWAN (Simulation of Waves in Near Shore Areas) - version 41.51", # Write the SWAN version
                "summary": "Wave forecast running on an unstructured mesh. " + \
                    "The model is forced with wind fields and 2d wave spectra from NOAA's global forecasting system https://nomads.ncep.noaa.gov",
                "creator_name": "Moritz Wandres",
                "creator_email": "moritzw@spc.int",
                "institution": "Pacific Community (SPC) - Geoscience, Energy and Maritime Division (GEM) - Ocean Team",
                "keywords_vocabulary": "Gloabl Change Master Directory (GCMD)",
                "keywords": 'EARTH SCIENCE > OCEANS > OCEAN WAVES > SIGNIFICANT WAVE HEIGHT\n' + \
                            'EARTH SCIENCE > OCEANS > OCEAN WAVES > WAVE DIRECTION\n' + \
                            'EARTH SCIENCE > OCEANS > OCEAN WAVES > WAVE PERIOD\n' + \
                            'EARTH SCIENCE SERVICES > ENVIRONMENTAL ADVISORIES > MARINE ADVISORIES > MARINE WEATHER/FORECAST',
                "comment": None,                                # Optional
                "geospatial_lat_min": None,                     # Leave it as None
                "geospatial_lat_max": None,                     # Leave it as None
                "geospatial_lat_units": "degrees_north",
                "geospatial_lon_min": None,                     # Leave it as None
                "geospatial_lon_max": None,                     # Leave it as None
                "geospatial_lon_units": "degrees_east",
                "geospatial_vertical_min": None,                # Leave it as None
                "geospatial_vertical_max": None,                # Leave it as None
                "geospatial_vertical_units": "metres",
                "geospatial_vertical_positive": "down",         # Change to "up" if the depths are negative (with the MSL being the 0 reference)
                "time_coverage_start": None,                    # Leave it as None
                "time_coverage_end": None,                      # Leave it as None
                "time_coverage_resolution": None,               # Leave it as None
                "Conventions": "CF-1.12, UGRID-1.0",
                "netcdf_version": "NETCDF4_CLASSIC",
                "publisher_name": "GSD Ocean and Tide Experts",
                "publisher_email": "oceanexperts@spc.int",
                "publisher_url" : "https://gem.spc.int/",
                "update_interval": "void",
                "license": None,                                # We need to discuss this one
                "references": None,                             # If there is a DOI we can put it there
                "acknowledgements": None,                       # Optional
                "date_created": None,                           # Leave it as None
                "date_modified": "",
                "history": ""
            }
    
    return globAttrs, mapping











