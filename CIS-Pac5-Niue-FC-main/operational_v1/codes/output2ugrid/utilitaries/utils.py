# -*- coding: utf-8 -*-
"""
Created on Tue May  6 16:33:23 2025

@author: gregoires
"""

from datetime import datetime, timedelta
from io import StringIO
import json
import numpy as np
import pandas as pd
import scipy.io as spio
import sys
import xarray as xr


# JSON files
def load_json(fpath):
    with open(fpath, 'r') as file:
        fcontent = json.load(file)
    return fcontent

def write_json(fpath, fcontent):
    with open(fpath, 'w') as f:
        json.dump(fcontent, f, indent=4, sort_keys=False)

def load_text_file(fpath):
    with open(fpath, 'r') as f:
        file = f.readlines()
    return file


# SWAN Matfiles
def parse_swan_keys(keys, fmt):
    
    time = []
    keyList = []
    for key in keys:
        if key.lower() in ['xp', 'yp'] or key.lower().startswith('depth'):
            continue
        
        # key the file name -> first part are the variable, last two are the date and time
        name = '_'.join(key.split('_')[:-2])
        dtime = datetime.strptime('_'.join(key.split('_')[-2:]), fmt)
        
        if name not in keyList:
            keyList.append(name)
        
        if dtime not in time:
            time.append(dtime)

    return keyList, time

def parse_swan_data(content, keys, time, fmt):
    nNodes = len(content['Xp'].squeeze())
    shape = (len(time), nNodes)
    data = { key : np.zeros(shape) for key in keys }
    
    for key in keys:
        for ii, ti in enumerate(time):
            skey = key + '_' + ti.strftime(fmt)
            data[key][ii, :] = content[skey].squeeze().copy()
    return data


def read_fort14(filename):
    
    output = {'description': None, 'nodes': None, 'elements': None}
    with open(filename, 'r') as file:
        output['description'] = file.readline().strip()
        num_elements, num_nodes = [int(value) for value in file.readline().split()]

        # Gr3/fort.14 format cannot distinguish between a 2D mesh with one vector value (e.g. velocity, which uses 2 columns) or a 3D mesh with one scalar value. This is a design problem of the mesh format, which renders it ambiguous, and the main reason why the use of fort.14/grd formats is discouraged, in favor of UGRID. Here, we assume the input mesh is strictly a 2D mesh, and the data that follows is an array of values.
        with StringIO('\n'.join(file.readline() for _ in range(num_nodes))) as nodes_stream:
            output['nodes'] = pd.read_csv(
                nodes_stream,
                sep='\s+',
                index_col=0,
                names=[
                    'id',
                    'x',
                    'y',
                    *(f'value_{value_index}' for value_index in range(1, 5)),
                ],
            )

        with StringIO(
            '\n'.join(file.readline() for _ in range(num_elements))
        ) as elements_stream:
            output['elements'] = pd.read_csv(
                elements_stream,
                sep='\s+',
                index_col=0,
                names=['id', 'n', *(f'node_{node_index}' for node_index in range(1, 10))],
            )

        boundaries = {}

        # return on EOF
        try:
            num_open_boundaries = int(file.readline().split(maxsplit=1)[0])
        except IndexError:
            return output
        # num_open_boundary_nodes
        file.readline()
        
        # let NOPE=-1 mean an ellipsoidal-mesh
        # reassigning NOPE to 0 until further implementation is applied.
        if num_open_boundaries > 0:
            boundaries[None] = []
            for _ in range(num_open_boundaries):
                num_boundary_nodes = int(file.readline().split(maxsplit=1)[0])
                boundary = {
                    'node_id': [
                        int(file.readline().split(maxsplit=1)[0].strip())
                        for _ in range(num_boundary_nodes)
                    ]
                }
                boundaries[None].append(boundary)

        # return on EOF
        try:
            num_land_boundaries = int(file.readline().split(maxsplit=1)[0])
        except IndexError:
            return output
        # num_land_boundary_nodes
        file.readline()

        if num_land_boundaries > 0:
            for _ in range(num_land_boundaries):
                num_boundary_nodes, boundary_type = file.readline().split(maxsplit=2)[:2]
                num_boundary_nodes = int(num_boundary_nodes)
                boundary = {'node_id': []}

                last_digit = int(boundary_type[-1])

                if last_digit == 3:  # outflow
                    boundary.update(
                        {'barrier_height': [], 'supercritical_flow_coefficient': [],}
                    )
                elif last_digit == 4:  # weir
                    boundary.update(
                        {
                            'barrier_height': [],
                            'subcritical_flow_coefficient': [],
                            'supercritical_flow_coefficient': [],
                        }
                    )
                elif last_digit == 5:  # culvert
                    boundary.update(
                        {
                            'barrier_height': [],
                            'subcritical_flow_coefficient': [],
                            'supercritical_flow_coefficient': [],
                            'cross_barrier_pipe_height': [],
                            'friction_factor': [],
                            'pipe_diameter': [],
                        }
                    )

                for _ in range(num_boundary_nodes):
                    line = file.readline().split()
                    if last_digit == 3:
                        node = {
                            'node_id': (line[0],),
                            'barrier_height': float(line[1]),
                            'supercritical_flow_coefficient': float(line[2]),
                        }
                    elif last_digit == 4:
                        node = {
                            'node_id': (line[0], line[1]),
                            'barrier_height': float(line[2]),
                            'subcritical_flow_coefficient': float(line[3]),
                            'supercritical_flow_coefficient': float(line[4]),
                        }
                    elif last_digit == 5:
                        node = {
                            'node_id': (line[0], line[1]),
                            'barrier_height': float(line[2]),
                            'subcritical_flow_coefficient': float(line[3]),
                            'supercritical_flow_coefficient': float(line[4]),
                            'cross_barrier_pipe_height': float(line[5]),
                            'friction_factor': float(line[6]),
                            'pipe_diameter': float(line[7]),
                        }
                    else:
                        node = {
                            'node_id': line[0],
                        }

                    for key, value in node.items():
                        boundary[key].append(value)

                if boundary_type not in boundaries:
                    boundaries[boundary_type] = []

                boundaries[boundary_type].append(boundary)

        output['boundaries'] = boundaries
        return output

def parse_swan_grid(fgrid):
    fcontent = load_text_file(fgrid)    
    
    testLine = True
    isCoordList = False
    isTriangleNodes = False
    triConnectivity = []
    
    longitude = []
    latitude = []
    depth = []
    
    for line in fcontent:
        # Identify the dimension of the grid connectivity
        line_ = line.split(' \n')[0].split(' ')
        
        if testLine:
            try:
                nTriangles = int(line_[0])
                nNodes = int(line_[1])
                testLine = False
                isCoordList = True
                continue
            except:
                continue
        
        # First part of the file is given as [idx longitude latitude depth]
        if isCoordList:
            line_ = ' '.join(line_).strip(' ').split()
            idx = int(line_[0])

            longitude.append(float(line_[1]) )
            latitude.append(float(line_[2]))
            depth.append(float(line_[3]))
            
            if idx == nNodes:
                isCoordList = False
                isTriangleNodes = True
                continue
            
        # Second part of the file is given as [idx nNodes node_idx_1 node_idx_2 node_idx_3]
        # These are the face connectivity
        if isTriangleNodes:
            idx = int(line_[0])
            triConnectivity.append(line_[2:])
            
            if idx == nTriangles:
                break # we don't care about the other values for now (maybe later)
    return triConnectivity, longitude, latitude, depth

def load_swan_data(fpath, fgrid, fmt='%Y%m%d_%H%M%S'):
        
    # Load the matfile and initialy clean it
    content = spio.loadmat(fpath)
    _ = content.pop('__header__')
    _ = content.pop('__version__')
    _ = content.pop('__globals__')
    
    # Parse the keys then parse the data
    mKeys = content.keys()
    keys, time = parse_swan_keys(mKeys, fmt)
    data = parse_swan_data(content, keys, time, fmt)
    triConnectivity, longitude, latitude, depth = parse_swan_grid(fgrid)
    # sys.exit(0)
    
    # Generate the coordinates
    longitude = np.array(longitude, dtype=float)
    latitude = np.array(latitude, dtype=float)
    depth = np.array(depth, dtype=float)
    time = np.array(time, dtype='datetime64[ns]')
    triConnectivity = np.array(triConnectivity, dtype=int)
    
    # Dump everything into a xarray Dataset
    ds = xr.Dataset()
    dims = ['time', 'mesh_node']
    coords = None
    
    # Most of the variables are defined as a 2D array (time x node)
    for key, item in data.items():
        da_var = xr.DataArray(item, coords=coords, dims=dims)
        ds = xr.merge([ds, da_var.to_dataset(name=key)], compat='no_conflicts')
    
    # Add the longitude, latitude, depth
    da_depth = xr.DataArray(depth, coords=None, dims='mesh_node')
    ds = xr.merge([ds, da_depth.to_dataset(name='depth')], compat='no_conflicts')
    
    da_lon = xr.DataArray(longitude, coords=None, dims='mesh_node')
    ds = xr.merge([ds, da_lon.to_dataset(name='mesh_node_lon')], compat='no_conflicts')
    
    da_lat = xr.DataArray(latitude, coords=None, dims='mesh_node')
    ds = xr.merge([ds, da_lat.to_dataset(name='mesh_node_lat')], compat='no_conflicts')
    
    # Add the nodes connectivity (triangles)
    da_tri = xr.DataArray(triConnectivity, coords=None, dims=['mesh_num_faces', 'Three'])
    ds = xr.merge([ds, da_tri.to_dataset(name='mesh_face_node')], compat='no_conflicts')
    
    # Create a coordinate variable for the time dimension
    ds = ds.assign_coords({'time' : ('time',  time)})
    return ds

# Datetime
def datenum_to_datetime(datenum:float)->datetime:
    '''
    Convert Matlab datenum into Python datetime.

    Parameters
    ----------
    datenum : float
        Date in datenum format.

    Returns
    -------
    datetime
        Datetime object corresponding to datenum.

    '''
    
    days = datenum % 1
    hours = days % 1 * 24
    minutes = hours % 1 * 60
    seconds = minutes % 1 * 60
    
    out = datetime.fromordinal(int(datenum)) \
           + timedelta(days=int(days)) \
           + timedelta(hours=int(hours)) \
           + timedelta(minutes=int(minutes)) \
           + timedelta(seconds=round(seconds)) \
           - timedelta(days=366)
    return out


