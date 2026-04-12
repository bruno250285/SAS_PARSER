import re

# --- DATA step ---
DATA_START = re.compile(r"^\s*data\s+(.+?);", re.IGNORECASE)

# --- SET statement ---
SET_SOURCE = re.compile(r"^\s*set\s+([^;]+);", re.IGNORECASE)

# --- MERGE statement (NEW) ---
MERGE_SOURCE = re.compile(r"^\s*merge\s+([^;]+);", re.IGNORECASE)

# --- PROC step ---
PROC_START = re.compile(r"^\s*proc\s+(\w+)", re.IGNORECASE)

# --- Step endings ---
RUN = re.compile(r"^\s*run\s*;", re.IGNORECASE)
QUIT = re.compile(r"^\s*quit\s*;", re.IGNORECASE)

# --- Assignment ---
ASSIGNMENT = re.compile(r"^\s*(\w+)\s*=\s*(.+);", re.IGNORECASE)