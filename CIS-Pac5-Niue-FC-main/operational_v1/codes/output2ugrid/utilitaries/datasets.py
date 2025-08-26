# -*- coding: utf-8 -*-
"""
Created on Thu May  8 12:35:10 2025

@author: gregoires
"""

from datetime import datetime, timedelta
import numpy as np
import os
import sys
import xarray as xr


from . utils import datenum_to_datetime, load_json, load_swan_data

class FormattedDataset:
    
    def __init__(self, ds, varMapping, globAttrs):
        
        self.ds = ds
        self.varMapping = varMapping
        
        # Placeholders
        self.keys = None                # created in rename_variables_to_mapping()
        
        # Load the metadata - use the script directory as reference
        script_dir = os.path.dirname(os.path.abspath(__file__))
        root = os.path.join(script_dir, '..', 'configuration', 'metadata')
        self.varAttributes = load_json(os.path.join(root, 'default_variable_attributes.json'))
        self.coordAttributes = load_json(os.path.join(root, 'default_coordinate_attributes.json'))
        self.globAttributes = globAttrs
        
        # Other parameters
        self.standard_datetime_fmt = "%Y-%m-%dT%H:%M:%SZ"
        
        
    @classmethod
    def from_netcdf(cls, fpath, varMapping, globAttrs):
        
        kwargs = {'decode_times':True} #TODO: switch it to True / False depending on the hindcast (see comment bellow)
        with xr.open_dataset(fpath, **kwargs) as fncdf:
            ds = fncdf.load()
        
        Out = cls(ds=ds, varMapping=varMapping, globAttrs=globAttrs)
        
        # Not sure what shit is going (i.e., why some hindcast can be decoded and some other not)
        # For all hindcasts -> decode_times = False
        # Tuvalu Hindcasts -> decode_times = True
        if not kwargs['decode_times']:
            Out.convert_time_to_np_datetime()
        return Out
    
    @classmethod
    def from_matfile(cls, fpath, fgrid, varMapping, globAttrs):
        
        ds = load_swan_data(fpath, fgrid)
        Out = cls(ds=ds, varMapping=varMapping, globAttrs=globAttrs)
        return Out
    
    
    def convert_time_to_np_datetime(self):
        time = np.array([ datenum_to_datetime(v) for v in self.ds['time'].values ], dtype='datetime64[ns]')
        self.ds = self.ds.assign_coords({'time' : ('time',  time)})
        
    def rename_variables_to_mapping(self):
        keys = list(self.ds.keys()) + list(self.ds.coords.keys()) + list(self.ds.dims)
        name_dict = { item : key for key, item in self.varMapping.items() if item is not None and item in keys }

        self.ds = self.ds.rename(name_dict)
        self.keys = list(self.ds.keys()) + list(self.ds.coords.keys())
        
    def set_nodes_indexing(self):
        vmin = self.ds['mesh_face_node'].data.min()
        self.ds['mesh_face_node'].data = self.ds['mesh_face_node'].data.astype(int)
        if vmin == 0:
            return
        elif vmin == 1:
            self.ds['mesh_face_node'].data = self.ds['mesh_face_node'].data - 1
        else:
            txt = 'Minimum node index must be either 0 or 1, not {}'.format(vmin)
            raise ValueError(txt)
        
        
    def check_dimensions(self):
        for key in self.keys:
            dims = self.ds[key].dims
            # Ensure the variables dimension is (TIME x nodes)
            if 'time' in dims and len(dims) == 2:
                self.ds[key] = self.ds[key].transpose('time', 'mesh_node')
            
            # Make sure this one is in the right order
            if key == 'mesh_face_node' and len(dims) == 2:
                self.ds[key] = self.ds[key].transpose('mesh_num_faces', 'Three')
                
            # Handle an exception -> depth is sometimes seen as a coordinate instead of a variable
            # I didn;t find a better than to remove it and insert it again in the dataset
            if key in ['depth', 'mesh_node_lon', 'mesh_node_lat'] and key in list(self.ds.coords.keys()):
                dataVar = self.ds[key].values.copy()
                self.ds = self.ds.drop_vars([key])
                # coords = { 'mesh_node' : self.ds['mesh_node'].values.copy() }
                # da = xr.DataArray(dataVar, coords=coords, dims=list(coords.keys()))
                coords = None
                dims = 'mesh_node'
                da = xr.DataArray(dataVar, coords=coords, dims=dims)
                self.ds[key] = da
                
            if key == 'mesh_node' and key in list(self.ds.coords.keys()):
                self.ds = self.ds.drop_vars('mesh_node')
                
    def set_variables_attributes(self):
        
        for key in self.keys:
            if key not in ['mesh_node'] and key in self.varAttributes.keys():
                self.ds[key].attrs = self.varAttributes[key]
            elif key not in ['mesh_node'] and key in self.coordAttributes.keys():
                self.ds[key].attrs = self.coordAttributes[key]
            
            # Add the missing attributes
            if key not in ['mesh_node_lon', 'mesh_node_lat']:
                self.ds[key].attrs['coordinates'] = 'mesh_node_lon mesh_node_lat'
                self.ds[key].attrs['location'] = 'node'
                self.ds[key].attrs['mesh'] = 'mesh'
                
        # Add the mesh topology variable
        if 'mesh' in list(self.ds.dims):
            vkey = [ key for key in self.keys if 'mesh' in self.ds[key].dims ]
            self.ds = self.ds.drop_vars(vkey)
        
        if 'mesh' not in self.keys:
            da = xr.DataArray(None, attrs=self.varAttributes['mesh'])
            self.ds['mesh'] = da
            self.keys = list(self.ds.keys()) + list(self.ds.coords.keys())

    def control_longitude(self):
        # Make sure there is no data point with a longitude superior to 180
        msk = self.ds['mesh_node_lon'].data > 180
        if np.any(msk):
            self.ds['mesh_node_lon'].data[msk] -= 360
        
        # Make sure there is no data point with a longitude inferior to 180
        msk = self.ds['mesh_node_lon'].data < -180
        if np.any(msk):
            self.ds['mesh_node_lon'].data[msk] += 360

    def create_automatic_metadata(self):
        
        # Geospatial - temporal attributes
        self.globAttributes['geospatial_lat_min'] = round(np.nanmin(self.ds['mesh_node_lat'].data), 5)
        self.globAttributes['geospatial_lat_max'] = round(np.nanmax(self.ds['mesh_node_lat'].data), 5)
        
        self.globAttributes['geospatial_lon_min'] = round(np.nanmin(self.ds['mesh_node_lon'].data), 5)
        self.globAttributes['geospatial_lon_max'] = round(np.nanmax(self.ds['mesh_node_lon'].data), 5)
        
        if 'depth' in self.keys:
            self.globAttributes['geospatial_vertical_min'] = round(np.nanmin(self.ds['depth'].data), 3)
            self.globAttributes['geospatial_vertical_max'] = round(np.nanmax(self.ds['depth'].data), 3)
            
        # Weird numpy behaviour on the time conversion, see https://github.com/numpy/numpy/issues/20351
        t0 = self.ds['time'].values[0].astype('datetime64[s]')
        t1 = self.ds['time'].values[-1].astype('datetime64[s]')
        
        self.globAttributes['time_coverage_start'] = t0.astype(datetime).strftime(self.standard_datetime_fmt)
        self.globAttributes['time_coverage_end'] = t1.astype(datetime).strftime(self.standard_datetime_fmt)
        
        dt = (self.ds['time'].values[1].astype('datetime64[s]') - t0).astype(timedelta).total_seconds()
        self.globAttributes['time_coverage_resolution'] = 'PT{}S'.format(int(dt))
            
        # Creation date / history
        tnow = datetime.utcnow().strftime(self.standard_datetime_fmt)
        history = '{} - File creation'.format(tnow)
        self.globAttributes['date_created'] = tnow
        self.globAttributes['history'] = history
        
        # Make sure there is no None left in the dict
        for key, item in self.globAttributes.items():
            if item is None:
                self.globAttributes[key] = 'N/A'
        
        # Update the dataset attributes
        self.ds.attrs = self.globAttributes
        
        
    def to_netcdf(self, directory, fname):
        
        # time encoding scheme for the conversion from np.datetime64 to numtime
        encoding = { 'time': 
                        {'dtype' : 'float', 
                         'units' : "days since 1950-01-01T00:00:00Z", 
                         'calendar' : "proleptic_gregorian",
                         '_FillValue' : None},
                    'mesh_face_node' : {'_FillValue' : None},
                    'depth' : {'_FillValue' : None},
                    'mesh_node_lat' : {'_FillValue' : None},
                    'mesh_node_lon' : {'_FillValue' : None},
                    }
        
        # Creating the name of the output file
        fpath = os.path.join(directory, fname)
        self.ds.to_netcdf(path=fpath, format=self.globAttributes['netcdf_version'], encoding=encoding)
        
        print('{name} was saved in {directory}'.format(name=fname, directory=directory))
