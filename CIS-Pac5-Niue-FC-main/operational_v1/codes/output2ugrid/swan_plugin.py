# -*- coding: utf-8 -*-
"""
Created on Thu Jun 12 12:03:53 2025

@author: gregoires
"""

from datetime import datetime, timedelta
import fnmatch
import numpy as np
import os
import sys
import warnings

# Discard scipy warning regarding a duplicate variables (Xp or Yp) when loading matfiles
warnings.filterwarnings("ignore", message="Duplicate variable name")

from . utilitaries.datasets import FormattedDataset
from . utilitaries.dataset_figures import plot_unstructured_mesh_Hs_Dir

def clean_up_actions(directory, prefix, pattern="*_[?0-9][?0-9][?0-9][?0-9][?0-9].nc"):
    
    files = os.listdir(directory)
    files_to_remove = [ fname for fname in files if fname.startswith(prefix) and fnmatch.fnmatch(fname, pattern) ]
    
    for fname in files_to_remove:
        fpath = os.path.join(directory, fname)
        os.remove(fpath)
    return



def swan2nc(directory, outdir, mapping, globAttrs, prefix, spinupTime=None):
    
    # Check the inputs
    flist = os.listdir(directory)
    
    if not 'output.mat' in flist:
        raise #TODO
        
    if not 'fort.14' in flist:
        raise
    
    # Manage the outputs
    fname_fmt = "{prefix}_{date}.nc"
    
    # Now that we are sure all files are present we can create the paths
    fmat = os.path.join(directory, 'output.mat')
    fgrid = os.path.join(directory, 'fort.14')
    
    # Load the matfile and the grid file
    Data = FormattedDataset.from_matfile(fmat, fgrid, varMapping=mapping, globAttrs=globAttrs)
    
    # Remove the spin-up time if it exists
    if spinupTime is not None:
        dt = np.timedelta64(spinupTime, 'h')
        t0 = Data.ds['time'].values[0] + dt
        t1 = Data.ds['time'].values[-1]
        Data.ds = Data.ds.sel(time=slice(t0, t1))
    
    # Re-work the dataset to be UGRID-compliant
    Data.rename_variables_to_mapping()
    Data.set_nodes_indexing()
    Data.check_dimensions()
    Data.set_variables_attributes()
    Data.control_longitude()
    Data.create_automatic_metadata()
    
    # Make sure only the new file will be left in the output directory
    clean_up_actions(directory=outdir, prefix=prefix)
    
    # Save the forecast dataset
    t0 = Data.ds['time'].values[0].astype('datetime64[s]').astype(datetime).strftime('%Y%m%d%H')
    fname = fname_fmt.format(prefix=prefix, date=t0)
    
    Data.to_netcdf(directory=outdir, fname=fname)
    return Data.ds



# Everything below this comment is not needed anymore, it is legacy codes from when I was developping
# everything on my laptop
if __name__ == '__main__':
    directory = os.path.join('S:\\', 'TEMP', 'FJ_NAB', 'Gregoire', 'Niue_Forecast_System', '2025051812', 'SWAN')
    outdir = os.path.join('C:\\', 'Users', 'gregoires', 'OneDrive - SPC', 'Desktop', 'code_file', 'dev_output', 'swan2nc')
    
    
    # fpath = os.path.join(outdir, 'ForecastRarotonga_20250516.nc')
    
    fpath = 'https://ocean-thredds01.spc.int/thredds/dodsC/POP/model/country/spc/forecast/hourly/NIU/ForecastNiue_2025051600.nc'
    import xarray as xr
    kwargs = {'decode_times':True} #TODO: switch it to True / False depending on the hindcast (see comment bellow)
    with xr.open_dataset(fpath, **kwargs) as fncdf:
        ds = fncdf
    
    
    
    plot_unstructured_mesh_Hs_Dir(Hs=ds['hs'].data, mdir=ds['dirp'].data, 
                                  time=ds['time'].values, 
                                  longitude=ds['mesh_node_lon'].data, 
                                  latitude=ds['mesh_node_lat'].data, 
                                  triangles=ds['mesh_face_node'].data, 
                                  outdir=outdir)
    
    sys.exit(0)
    
    
    
    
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


    globAttrs = {"title": None,                                 # Be creative
                "source": None,                                 # Write the SWAN version
                "summary": None,                                # Describe what this dataset is / what is it used for / which project is funding it ...
                "creator_name": None,                           # You should know your name
                "creator_email": None,                          # And your email address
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
    
    
    swan2nc(directory, outdir, mapping, globAttrs)