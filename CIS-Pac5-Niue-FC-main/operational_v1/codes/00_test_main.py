# -*- coding: utf-8 -*-
"""
Created on Wed Jun 18 10:22:14 2025

@author: gregoires
"""

from datetime import datetime, timezone, timedelta
import matplotlib.pyplot as plt
import os
import sys
import xarray as xr

from step3_gen_tide_TPOX9_last_TMD import gen_tide
from step8_bis_postprocess_output import postprocess_swan



# Avoid deprecation warnings by using the proper call
now = datetime.now(timezone.utc)



now = datetime(2025, 5, 17, 12) + timedelta(2)


postprocess_swan(now, plot=False, interpolateBoundary=True)
