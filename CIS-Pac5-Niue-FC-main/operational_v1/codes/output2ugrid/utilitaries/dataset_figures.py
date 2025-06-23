# -*- coding: utf-8 -*-
"""
Created on Tue Jun 17 12:15:39 2025

@author: gregoires
"""

from datetime import datetime
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import os
from scipy.interpolate import NearestNDInterpolator


def get_custom_colormap(nColors=None, vmin=None, vmax=None, cmap_name='gist_ncar', cmap=None):
    
    if cmap is None:
        cmap = plt.cm.get_cmap(cmap_name)
    
    if nColors is not None:
        bounds = np.linspace(vmin, vmax, nColors+1)
        norm = mpl.colors.BoundaryNorm(bounds, cmap.N)
        return cmap, norm, bounds
    return cmap

def interpolate_directions(x, y, xgrid, ygrid, zgrid):
    
    interp = NearestNDInterpolator(list(zip(xgrid, ygrid)), zgrid)
    z = interp(x, y)
    return z



def plot_unstructured_mesh_Hs_Dir(Hs, mdir, time, longitude, latitude, triangles, outdir):
    
    # Define some parameters for the plot
    fname_fmt = 'Hs_{date_time}_v2.jpeg'
    
    # Define the Triangulation object
    nan_mask = np.any(np.isnan(Hs), axis=0)
    
    Triangles = mpl.tri.Triangulation(longitude, latitude, triangles)
    tri_mask = np.any(np.where(nan_mask[Triangles.triangles], True, False), axis=1)
    Triangles.set_mask(tri_mask)
    
    # Generate the colormap we will be using
    fcmap = os.path.join(os.path.abspath('.'), 'operational_v1', 'codes', 'output2ugrid', 'configuration', 'Hs_colormap.dat')
    colors = np.loadtxt(fcmap)
    colors = np.hstack((colors, np.ones((len(colors[:,1]),1))))
    cmap = mpl.colors.ListedColormap(colors)
    
    # Define the parameters for the colorbar
    vmin = 0
    vmax = 6
    dbins = 0.20
    nColors = np.ceil(vmax / dbins).astype(int)
    cmap, norm, bounds = get_custom_colormap(nColors=nColors, vmin=vmin, vmax=vmax, cmap=cmap)
    ticks = bounds[::5] if len(bounds) > 10 else bounds
        
    # Colorbar kwargs
    cbkwargs = {'location' : 'bottom',
                'extend' : 'max',
                'format' : '{x:.2f} [m]',
                'drawedges' : True,
                'label' : 'Significant Wave Height [m]',
                'norm' : norm,
                'ticks' : ticks,                # Ticks displayed on the colorbar
                'boundaries' : bounds}          # Boundary of each colorbin
    
    # Define the Figure arguments
    kwargs = {'ncols' : 1,
              'nrows' : 1,
              'figsize' : (12,10),
              'dpi' : 200,
              'layout' : 'compressed'
              }
    
    qkwargs = {'color' : 'k',
               'zorder' : 3,
               'units' : 'xy',
              }
    
    # Generate a rectangular grid to display the arrows
    xlon = np.linspace(longitude.min(), longitude.max(), num=30)
    ylat = np.linspace(latitude.min(), latitude.max(), num=30)
    
    xlon, ylat = np.meshgrid(xlon, ylat)
    xlon = xlon.flatten()
    ylat = ylat.flatten()
    
    # Interpolate (nearest neighbour scheme) the direction of propagation at each grid point
    zdir = interpolate_directions(xlon, ylat, xgrid=longitude, ygrid=latitude, zgrid=mdir.T)    

    # Transform the directions from polar to cartesian coordinates (and reverse from nautical to classic convention)
    zdir = 270 - zdir
    zdir[zdir < 0] += 360
    udir = np.cos(np.deg2rad(zdir))
    vdir = np.sin(np.deg2rad(zdir))
    
    # Plot each timestep
    for ii in range(len(time)):
        date_time = time[ii].astype('datetime64[s]').astype(datetime).strftime('%Y%m%d_%H%M%S')
        fname = fname_fmt.format(date_time=date_time)
        fout = os.path.join(outdir, fname)
        
        
        fig, axs = plt.subplots(**kwargs)
        axs.set_aspect('equal')
        
        axs.tricontourf(Triangles, Hs[ii,:], cmap=cmap, norm=norm)
        axs.quiver(xlon, ylat, udir[:,ii], vdir[:,ii], **qkwargs)
        
        # Add some decorations to the plot
        axs.set(xlabel='Longitude [Degrees East]', ylabel='Latitude [Degrees North]', title=date_time)
        axs.grid()
        
        # Create the colorbar
        sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
        sm.set_array([])
        plt.colorbar(sm, ax=axs, **cbkwargs)
        
        plt.savefig(fout)
        plt.close()
    return