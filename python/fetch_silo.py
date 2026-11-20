# Fetch the Adelaide-region band of SILO's daily max/min temperature grids (annual NetCDF4 files on the public
# silo-open-data S3 bucket, CC BY 4.0) by HTTP range requests: only the rows over the region, one request a day.
#   fetch_silo.py <out dir> <first year> <last year>
import sys, os, io, time, numpy as np, fsspec, h5py, requests
from concurrent.futures import ThreadPoolExecutor
OUT, Y0, Y1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
BASE = 'https://s3-ap-southeast-2.amazonaws.com/silo-open-data/Official/annual/{v}/{y}.{v}.nc'
R0, R1 = 164, 201          # rows: lat -35.80 .. -34.00 (0.05 deg, south to north)
C0, C1 = 518, 559          # cols: lon 137.90 .. 139.90
NX, BPV = 841, 2
os.makedirs(OUT, exist_ok=True)
S = requests.Session(); S.headers['User-Agent'] = 'plotlay-showcase-fetch/1.0'
def one(v, y):
    dst = f'{OUT}/{v}_{y}.npy'
    if os.path.exists(dst): return dst
    url = BASE.format(v=v, y=y)
    fs = fsspec.filesystem('http')
    with fs.open(url, 'rb', block_size=2**16, cache_type='bytes') as f:
        h = h5py.File(f, 'r'); d = h[v]; n = d.shape[0]
        offs = [d.id.get_chunk_info_by_coord((t, 0, 0)).byte_offset for t in range(n)]
        sf = float(d.attrs['scale_factor'][0]); fill = int(d.attrs['_FillValue'][0])
    lo, hi = R0 * NX * BPV, R1 * NX * BPV
    def day(t):
        for k in range(5):
            try:
                r = S.get(url, headers={'Range': f'bytes={offs[t]+lo}-{offs[t]+hi-1}'}, timeout=60)
                if r.status_code == 206 and len(r.content) == hi - lo: return np.frombuffer(r.content, '<i2').reshape(R1 - R0, NX)[:, C0:C1]
            except Exception: pass
            time.sleep(2 * (k + 1))
        raise RuntimeError(f'{v} {y} day {t}')
    with ThreadPoolExecutor(6) as ex: arr = np.stack(list(ex.map(day, range(n))))
    np.save(dst, arr); return dst
for y in range(Y0, Y1 + 1):
    for v in ('max_temp', 'min_temp'):
        t0 = time.time(); one(v, y); print(v, y, f'{time.time()-t0:.0f}s', flush=True)
