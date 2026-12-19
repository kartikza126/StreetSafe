"""
====================================================================
SIMULATED - FOR TESTING ONLY
====================================================================
This script generates small synthetic CSV files inside data_sample/
so a beginner can test the pipeline structure without real data.
NEVER describe this output as real data and NEVER use it for final
reported results. All real project results come exclusively from data/.
====================================================================
"""

import os
import pandas as pd

OUT_DIR = "data_sample"
os.makedirs(OUT_DIR, exist_ok=True)

print("SIMULATED - for testing only: writing sample CSVs to data_sample/")

sample_crashes = pd.DataFrame([
    {"date": "2022-03-14", "time": "22:15", "lat": 26.555, "lon": 79.316, "killed": 2, "grievous": 3, "minor": 1, "note": "SIMULATED - for testing only"},
    {"date": "2023-07-08", "time": "14:30", "lat": 27.212, "lon": 77.968, "killed": 1, "grievous": 2, "minor": 4, "note": "SIMULATED - for testing only"},
    {"date": "2024-11-19", "time": "01:40", "lat": 26.412, "lon": 80.387, "killed": 3, "grievous": 1, "minor": 0, "note": "SIMULATED - for testing only"},
])
sample_crashes.to_csv(os.path.join(OUT_DIR, "crashes.csv"), index=False)

sample_bases = pd.DataFrame([
    {"name": "SIMULATED Base A", "lat": 26.595, "lon": 79.268, "note": "SIMULATED - for testing only"},
    {"name": "SIMULATED Base B", "lat": 27.218, "lon": 78.273, "note": "SIMULATED - for testing only"},
])
sample_bases.to_csv(os.path.join(OUT_DIR, "ambulance_bases.csv"), index=False)

sample_hospitals = pd.DataFrame([
    {"name": "SIMULATED Hospital A", "lat": 27.188, "lon": 78.002, "note": "SIMULATED - for testing only"},
    {"name": "SIMULATED Hospital B", "lat": 26.479, "lon": 80.312, "note": "SIMULATED - for testing only"},
])
sample_hospitals.to_csv(os.path.join(OUT_DIR, "hospitals.csv"), index=False)

print("Done. Reminder: SIMULATED - for testing only.")
