# -*- coding: utf-8 -*-
"""
Created on Thu May 20 17:51:04 2021

@author: antonioh
"""

# from adcircpy import AdcircMesh
# from AdcircPy import read_mesh
import datetime as dt
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import os
import shutil
import subprocess
from subprocess import Popen, PIPE
import sys

from output2ugrid.utilitaries.utils import parse_swan_grid, read_fort14



def get_ocean_boundary(fgrid):
    
    # You want to check this (boundaries_idx) value, to my understanding boundaries[0] should be
    # the open boundary of the domain
    
    # Parse the fort.14 file for the first time and retrieve the boundary
    grid = read_fort14(fgrid)
    boundaries = {en: bdry for en, bdry in enumerate(grid['boundaries'].get(None, []))}
    
    # Parse the fort.14 file for the second time and retrieve the longitude / latitude / triangles
    triConnectivity, longitude, latitude, _ = parse_swan_grid(fgrid)

    # Convert the outputs into numpy arrays. -1 for python indexing
    boundaries_idx = np.array(boundaries[0]['node_id']) - 1
    triConnectivity = np.array(triConnectivity, dtype=int) - 1
    longitude = np.array(longitude)
    latitude = np.array(latitude)
    
    # Plot the mesh and the boundary to check that everything works as it should
    plot = False
    if plot:
        triangles = mpl.tri.Triangulation(longitude, latitude, triangles=triConnectivity)
        
        fig, axs = plt.subplots()
        axs.triplot(triangles, 'ko-', lw=0.5, ms=0.7, zorder=0)
        axs.plot(longitude, latitude, 'o')
        axs.plot(longitude[np.unique(boundaries_idx)], latitude[np.unique(boundaries_idx)], 'or')
        plt.show()
    
    return boundaries_idx, longitude, latitude


def execute(cmd):
    popen = Popen(cmd, stdout=PIPE, universal_newlines=True)
    for stdout_line in iter(popen.stdout.readline, ""):
        yield stdout_line 
    popen.stdout.close()
    return()

def startenddate(start_str,end_str):
    fmt = '%Y%m%d%H'
    dt1 = dt.datetime.strptime(start_str, fmt)
    dt2 = dt.datetime.strptime(end_str, fmt)
    dt1f = dt1.strftime('%Y%m%d.%H%M%S')
    dt2f = dt2.strftime('%Y%m%d.%H%M%S')
    return(dt1f,dt2f)

def parallelization_fort26(folder_name,t1,t2):
    
    # import matplotlib.pyplot as plt
    # plt.figure(figsize=(15,5)) 
    # fig,ax1 = plt.subplots(num=1)
    # ax1.plot(    pbnd_x,    pbnd_y,'* k')
    # ax1.plot(    subbnd_x,    subbnd_y,'* r')
    # plt.show()
    
    # directory = os.getcwd()
    # fpath = os.path.join(directory,folder_name)
    flist = os.listdir(folder_name)    
    fgrid = os.path.join(folder_name, 'fort.14')

    # pmesh = AdcircMesh.open(fgrid, crs=4326)
    # # pmesh = read_mesh(folder_name+"/fort.14")
    # px = pmesh.x
    # py = pmesh.y
    # pbnd = pmesh.ocean_boundaries
    # pbnd_val = pbnd.indexes[0]
    # pbnd_val = np.array(pbnd_val)+1
    # pbnd_x = px[pbnd_val]
    # pbnd_y = py[pbnd_val]

    pbnd_val, longitude, latitude = get_ocean_boundary(fgrid)
    pbnd_x = longitude[pbnd_val].copy()
    pbnd_y = latitude[pbnd_val].copy()

    for fl in flist:
        if fl.startswith("PE"):
            subpath = os.path.join(folder_name, fl)
            fsmesh = os.path.join(subpath, 'fort.14')
            # sublist = os.listdir(subpath)
            # for fsub in sublist:
            # submesh = AdcircMesh.open(fsmesh, crs=4326)
            # subbnd = submesh.ocean_boundaries
            
            spbnd_val, subx, suby = get_ocean_boundary(fgrid)
            
            if  len(spbnd_val)>0:
                # subx = submesh.x
                # suby = submesh.y
                # subbnd_val = subbnd.indexes[0]
                # subbnd_val = np.array(subbnd_val)+1
                # subbnd_val2 = list(set(subbnd_val))        
                # subbnd_x = subx[subbnd_val2]
                # subbnd_y = suby[subbnd_val2]
                
                subbnd_val = list(set(spbnd_val))
                subbnd_x = subx[subbnd_val]
                subbnd_y = suby[subbnd_val]
                
                pid = np.empty(0, int)
                for sbx,sby in zip(subbnd_x,subbnd_y):
                    pos = np.sqrt((pbnd_x-sbx)**2+(pbnd_y-sby)**2).argmin()
                    # pos = np.sqrt((pbnd_x-subbnd_x[0])**2+(pbnd_y-subbnd_y[0])**2).argmin()
                    pid_val = pbnd_val[pos]
                    pid = np.append(pid,pid_val)
                    
                pidf = pid
                subidf = np.array(subbnd_val)
                bnd_txt = []
                for pf14id,subid in zip(pidf,subidf):
                    s = ("BOUN SEGMENT IJ %s VAR FILE 0 '%s.sp2' 1, &\n" % (subid,pf14id))
                    bnd_txt.append(s)
                bnd_txt[-1] = bnd_txt[-1][:-4].strip()
                bnd_str = ''.join(bnd_txt)    

                # Read in the file
                fpath_f26 = os.path.join(subpath, 'fort.26')
                with open(fpath_f26, 'r') as f:
                    filedata = f.read()

                # Replace the target string
                filedata = filedata.replace('$%%BOUND_COMMAND%%', bnd_str)
                filedata = filedata.replace('%%BOUND_STARTDATE%%', t1)
                filedata = filedata.replace('%%BOUND_ENDDATE%%', t2)

                # Write the file out again
                with open(fpath_f26, 'w') as fout:
                    fout.write(filedata)
                   
            else:
                # Read in the file
                with open(fpath_f26, 'r') as f:
                    filedata = f.read()

                # Replace the target string
                filedata = filedata.replace('%%BOUND_STARTDATE%%', t1)
                filedata = filedata.replace('%%BOUND_ENDDATE%%', t2)

                # Write the file out again
                with open(fpath_f26, 'w') as fout:
                    fout.write(filedata)
    # return(print("fort26 edited for parallelization"))

def main_fort26(folder_name,t1,t2):
    # directory = os.getcwd()
    # fpath = os.path.join(directory,folder_name)
    # flist = os.listdir(folder_name)
    
    fmesh = os.path.join(folder_name, 'fort.14')
    # pmesh = AdcircMesh.open(fmesh, crs=4326)
    #pmesh = read_mesh(folder_name+"/fort.14")
    # px = pmesh.x
    # py = pmesh.y
    # pbnd = pmesh.ocean_boundaries
    # pbnd_val = pbnd.indexes[0]
    # pbnd_val = np.array(pbnd_val)+1
    # # pbnd_x = px[pbnd_val]
    # pbnd_y = py[pbnd_val]
    
    pbnd_val, longitude, latitude = get_ocean_boundary(fmesh)
    pbnd_x = longitude[pbnd_val].copy()
    pbnd_y = latitude[pbnd_val].copy()
    
    # bnd_txt = []
    # for pf14id in pbnd_val:
    #     s = ("BOUN SEGMENT IJ %s VAR FILE 0 'Pto_%s.sp2' 1, &\n" % (pf14id ,pf14id))
    #     bnd_txt.append(s)
        
    # bnd_txt[-1] = bnd_txt[-1][:-4].strip()
    # bnd_str = ''.join(bnd_txt)
    
    # Read in the file
    fpath = os.path.join(folder_name, 'swanconf.swn')
    with open(fpath, 'r') as f:
        filedata = f.read()

    # Replace the target string
    #filedata = filedata.replace('$%%BOUND_COMMAND%%', bnd_str)
    filedata = filedata.replace('%%BOUND_STARTDATE%%', t1)
    filedata = filedata.replace('%%BOUND_ENDDATE%%', t2)

    # Write the file out again
    with open(fpath, 'w') as fout:
        fout.write(filedata)


############################################################################################################################################
def run_SWAN(now, root):
  
    # Define the paths
    dname = now.strftime('%Y%m%d%H')
    directory = os.path.join(root, 'runs', dname, 'SWAN')
    source_dir = os.path.join(root, 'extras', 'niue', 'swan')
    swan_directory = os.path.join(root, 'models', 'SWAN', 'swanrun')

    # cygfolder = '/cygdrive/d/Projects_SPC/Kiribati/CREWS-KI-Forecast-System-main/operational_v1/runs/' + now.strftime("%Y") + now.strftime("%m") + now.strftime("%d") +  now.strftime("%H")  +'/'
    # Estimate the starting / ending date of the run
    ini = now - dt.timedelta(days=2)
    end = ini + dt.timedelta(days=9.5)
    start_str = ini.strftime('%Y%m%d%H')
    end_str = end.strftime('%Y%m%d%H')
    t1,t2 = startenddate(start_str,end_str)
    
    # Loop through the list of files files to copy
    files_to_copy = ['fort.14', 'swaninit', 'swanconf.swn']
    for filename in files_to_copy:
        full_file_name = os.path.join(source_dir, filename)
        if os.path.isfile(full_file_name):
            shutil.copy(full_file_name, directory)

    # Run SWAN
    main_fort26(directory,t1,t2)
    command = 'cd {directory} &&  {swan_directory} -input swanconf -omp 20'.format(directory=directory, swan_directory=swan_directory)
    os.system(command)
    # os.system('cd %s &&  operational_v1/models/SWAN/swanrun -input swanconf -omp 20' % directory)
   
    # # Generate the commands (str) to be passed to subprocess
    # command = f"cd {directory} && swanrun swanconf"
    # dll_path = r"C:\Program Files (x86)\Common Files\Intel\Shared Libraries\intel64"
    
    # # Copy current environment
    # env = os.environ.copy()
    # env["PATH"] = dll_path + os.pathsep + env["PATH"]  # Prepend correct path
    # env["OMP_NUM_THREADS"] = "24"
    
    # # Run your command
    # result = subprocess.run(command, shell=True, text=True, capture_output=True, env=env)
   
    # # Print the output
    # print(result.stdout)
##############################################################################
 
