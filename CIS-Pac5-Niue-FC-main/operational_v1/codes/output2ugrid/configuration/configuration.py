# -*- coding: utf-8 -*-
"""
Created on Wed May  7 11:37:42 2025

@author: gregoires
"""

from datetime import datetime
import fnmatch
import os

from utilitaries.utils import load_json, write_json

class ConfigurationManager:
    
    dft_configFile = os.path.join(os.path.abspath('.'), 'operational_v1', 'codes', 'output2ugrid', 'configuration', 'default_configuration_file.json')
    dft_globalAttributes = os.path.join(os.path.abspath('.'), 'operational_v1', 'codes', 'output2ugrid', 'configuration', 'metadata', 'default_global_attributes.json')
    
    def __init__(self, fconfig=None):
        
        # Handle configuration file
        if fconfig is None:
            txt = 'No configuration file was provided. Please create one using the helper functions.'
            raise ValueError(txt)
        
        # Load the file
        self.params = load_json(fconfig)
        
        # Generate the path to the global attributes metadata file
        fname = self.params['input_metadataFile']
        fpath = os.path.join(os.path.split(fconfig)[0], fname)
        self.fpath_globAttrs = os.path.join(fpath)
        
    @staticmethod
    def generate_default_configuration(name):
        
        directory = os.path.join(os.path.abspath('..'), 'inputConfigurations', name)
        
        if not os.path.exists(directory):
            os.mkdir(directory)
        
        # Create a default Global Attributes file
        gattrs = load_json(ConfigurationManager.dft_globalAttributes)
        fout_gattrs = os.path.join(directory, 'metadata_global_attributes.json')
        write_json(fout_gattrs, gattrs)
        
        # Create a default Configuration file
        config = load_json(ConfigurationManager.dft_configFile)
        fout_config = os.path.join(directory, 'configuration.json')
        write_json(fout_config, config)
        return
        
    def generate_flist(self):
        
        if self.params['time_start'] is not None:
            t0 = datetime.strptime(self.params['time_start'], self.params['time_fmt'])
        else:
            t0 = datetime(year=1950, month=1, day=1)
            
        if self.params['time_end'] is not None:
            t1 = datetime.strptime(self.params['time_start'], self.params['time_fmt'])
        else:
            t1 = datetime(year=2150, month=1, day=1)
        
        pattern = self.params['fname_fmt']
        directory = self.params['input_data_directory']
        flist = []
        for f in os.listdir(directory):
            if not fnmatch.fnmatch(f, pattern):
                continue
            
            # String Case matching passed the test -> last 6 characters before the extension 
            # are the year and the month
            yearMonth = f.split('_')[-1].split('.')[0]
            dtime = datetime.strptime(yearMonth, '%Y%m')
            
            if dtime <= t0 or dtime >= t1:
                continue
            
            flist.append(os.path.join(directory, f))
        return flist


    