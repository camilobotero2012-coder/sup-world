"""Build a local DEM grid from the public Copernicus GLO-30 tile. No API key.
Run: pip install rasterio numpy requests
python tools/build_terrain.py
"""
import json
from pathlib import Path
import requests
import rasterio
from rasterio.windows import from_bounds
from rasterio.enums import Resampling
import numpy as np
root=Path(__file__).resolve().parents[1]
tile="Copernicus_DSM_COG_10_N11_00_W075_00_DEM"
url=f"https://copernicus-dem-30m.s3.amazonaws.com/{tile}/{tile}.tif"
cache=root/"terrain-source.tif"
if not cache.exists():
    with requests.get(url,stream=True,timeout=180) as r:
        r.raise_for_status()
        with cache.open("wb") as f:
            for chunk in r.iter_content(1024*1024): f.write(chunk)
west,south,east,north=-74.27,11.19,-73.94,11.39
w,h=384,240
with rasterio.open(cache) as ds:
    window=from_bounds(west,south,east,north,ds.transform)
    a=ds.read(1,window=window,out_shape=(h,w),resampling=Resampling.bilinear,masked=True)
    if np.any(np.ma.getmaskarray(a)) or not np.isfinite(a).all(): raise ValueError("Missing elevation samples")
    a=np.rint(a).astype(int)
out={"source":url,"bounds":[west,south,east,north],"width":w,"height":h,"rowOrder":"north-to-south","registration":"pixel-center","units":"m","elevation":a.ravel().tolist(),"warning":"DSM: not bathymetry or authoritative coastline"}
(root/"data").mkdir(exist_ok=True)
(root/"data"/"terrain.json").write_text(json.dumps(out,separators=(",",":")))
print("Grid written",a.shape,int(a.min()),int(a.max()))
