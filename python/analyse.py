# Hot days and cold nights across Adelaide and its regions, from SILO's daily gridded temperatures (0.05 degrees,
# about 5 km; Queensland Government, CC BY 4.0), 1996 to 2025. Reads the region's band of the grids (fetch_silo.py),
# works out each cell's figures, reads them at each suburb's inside point and at named places (bilinear between cell
# centres, cells with no value left out), and writes the tables, the grids for GeoTIFFs and numbers.json.
#   python3 analyse.py <silo band dir> <build dir>
import sys, os, json, math, csv, datetime as dt
import numpy as np
SRC, B = sys.argv[1], sys.argv[2]
Y0, Y1 = 1996, 2025
LAT0, LON0, STEP = -35.80, 137.90, 0.05          # the band's first row and column (cell centres), south and west
FILL = -32767
def load(v, y):
    a = np.load(f'{SRC}/{v}_{y}.npy').astype('f4'); a[a <= FILL + 1] = np.nan; return a / 10.0
years = list(range(Y0, Y1 + 1))
TX = {y: load('max_temp', y) for y in years}
TN = {y: load('min_temp', y) for y in years}
dates = {y: [dt.date(y, 1, 1) + dt.timedelta(days=i) for i in range(TX[y].shape[0])] for y in years}
NR, NC = TX[Y0].shape[1:]
land = np.isfinite(TX[Y0][0])
# per year: the hottest day, the coldest night, days 40 and over, nights 2 and under, nights 0 and under (each cell)
txx = np.stack([np.nanmax(TX[y], 0) for y in years]); tnn = np.stack([np.nanmin(TN[y], 0) for y in years])
d40 = np.stack([(TX[y] >= 40).sum(0) for y in years]).astype('f4'); n2 = np.stack([(TN[y] <= 2).sum(0) for y in years]).astype('f4'); n0 = np.stack([(TN[y] <= 0).sum(0) for y in years]).astype('f4')
d35 = np.stack([(TX[y] >= 35).sum(0) for y in years]).astype('f4')
for a in (d40, n2, n0, d35): a[:, ~land] = np.nan
allx = np.concatenate([TX[y] for y in years]); alln = np.concatenate([TN[y] for y in years]); alld = sum((dates[y] for y in years), [])
G = {
    'hottest_day_mean': np.nanmean(txx, 0), 'coldest_night_mean': np.nanmean(tnn, 0),
    'days_40_mean': np.nanmean(d40, 0), 'days_35_mean': np.nanmean(d35, 0), 'nights_2_mean': np.nanmean(n2, 0), 'nights_0_mean': np.nanmean(n0, 0),
    'hottest_day_record': np.nanmax(allx, 0), 'coldest_night_record': np.nanmin(alln, 0),
    'summer_max_mean': np.nanmean(np.concatenate([TX[y][[i for i, d in enumerate(dates[y]) if d.month in (12, 1, 2)]] for y in years]), 0),
    'winter_min_mean': np.nanmean(np.concatenate([TN[y][[i for i, d in enumerate(dates[y]) if d.month in (6, 7, 8)]] for y in years]), 0),
}
for k in G: G[k][~land] = np.nan
G['span_mean'] = G['hottest_day_mean'] - G['coldest_night_mean']
# bilinear between cell centres, cells with no value left out (the coast), at [lat, lng]
def at(grid, lat, lng):
    r, c = (lat - LAT0) / STEP, (lng - LON0) / STEP
    r0, c0 = int(math.floor(r)), int(math.floor(c)); fr, fc = r - r0, c - c0
    tot = wsum = 0.0
    for dr, dc, w in ((0, 0, (1 - fr) * (1 - fc)), (1, 0, fr * (1 - fc)), (0, 1, (1 - fr) * fc), (1, 1, fr * fc)):
        rr, cc = r0 + dr, c0 + dc
        if 0 <= rr < NR and 0 <= cc < NC and np.isfinite(grid[rr, cc]) and w > 0: tot += grid[rr, cc] * w; wsum += w
    if wsum == 0:   # all four at sea: the nearest land cell
        best = None
        for rr in range(max(0, r0 - 2), min(NR, r0 + 4)):
            for cc in range(max(0, c0 - 2), min(NC, c0 + 4)):
                if np.isfinite(grid[rr, cc]): d = (rr - r) ** 2 + (cc - c) ** 2; best = (d, grid[rr, cc]) if not best or d < best[0] else best
        return float(best[1]) if best else None
    return float(tot / wsum)
def series_at(stack, lat, lng): return [at(stack[i], lat, lng) for i in range(stack.shape[0])]
# named places: a point in each town or suburb (the town centre); Mount Lofty is the summit
PLACES = [
    ('Gawler', 'North', -34.600, 138.745), ('Roseworthy', 'North', -34.533, 138.690), ('Elizabeth', 'North', -34.716, 138.672),
    ('Salisbury', 'North', -34.760, 138.643), ('Two Wells', 'North', -34.593, 138.513), ('Port Adelaide', 'West', -34.846, 138.503),
    ('Semaphore', 'West', -34.839, 138.482), ('West Lakes', 'West', -34.873, 138.494), ('Adelaide CBD', 'City', -34.928, 138.600),
    ('Glenelg', 'West', -34.980, 138.515), ('Brighton', 'South', -35.018, 138.523), ('Modbury', 'North east', -34.833, 138.684),
    ('Noarlunga', 'South', -35.140, 138.497), ('McLaren Vale', 'South', -35.219, 138.543), ('Aldinga', 'South', -35.278, 138.458),
    ('Stirling', 'Hills', -35.004, 138.719), ('Mount Lofty', 'Hills', -34.977, 138.709), ('Lobethal', 'Hills', -34.903, 138.872),
    ('Mount Barker', 'Hills', -35.067, 138.859), ('Strathalbyn', 'Hills', -35.260, 138.893), ('Murray Bridge', 'Murraylands', -35.120, 139.273),
    ('Victor Harbor', 'Fleurieu', -35.552, 138.618), ('Goolwa', 'Fleurieu', -35.502, 138.782),
]
CBD = (-34.928, 138.600)
def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b)); h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371.0088 * 2 * math.asin(math.sqrt(h))
r1 = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 1)
COLS = ['hottest_day_mean', 'coldest_night_mean', 'span_mean', 'days_40_mean', 'days_35_mean', 'nights_2_mean', 'nights_0_mean', 'hottest_day_record', 'coldest_night_record', 'summer_max_mean', 'winter_min_mean']
places = []
for name, region, lat, lng in PLACES:
    row = {'place': name, 'region': region, 'lat': lat, 'lng': lng, 'km_from_cbd': round(km(CBD, (lat, lng)), 1)}
    for k in COLS: row[k] = r1(at(G[k], lat, lng))
    places.append(row)
# the same day, everywhere: each day's spread of the highest temperature across the named places of the plains,
# coast and hills within 40 km of the city (the far towns left out, so it is the city's own spread)
near = [p for p in places if p['km_from_cbd'] <= 40]
ptx = np.array([[at(allx[i], p['lat'], p['lng']) for p in near] for i in range(allx.shape[0])])
ptn = np.array([[at(alln[i], p['lat'], p['lng']) for p in near] for i in range(alln.shape[0])])
def top_days(arr, n=8, hottest=True):
    spread = arr.max(1) - arr.min(1); order = np.argsort(-spread)[:n]
    return [{'date': alld[i].isoformat(), 'spread': r1(spread[i]), 'high': {'place': near[int(arr[i].argmax())]['place'], 'value': r1(arr[i].max())}, 'low': {'place': near[int(arr[i].argmin())]['place'], 'value': r1(arr[i].min())}} for i in order]
spread_tx = top_days(ptx); spread_tn = top_days(ptn)
# Glenelg against Gawler, the beach against the northern plains, on the same day
gi, wi = [p['place'] for p in near].index('Glenelg'), [p['place'] for p in near].index('Gawler')
dgw = ptx[:, wi] - ptx[:, gi]; ig = int(np.nanargmax(dgw))
beach = {'date': alld[ig].isoformat(), 'gawler': r1(ptx[ig, wi]), 'glenelg': r1(ptx[ig, gi]), 'diff': r1(dgw[ig]), 'days_5_plus_per_year': r1((dgw >= 5).sum() / len(years)), 'days_8_plus': int((dgw >= 8).sum())}
# 24 January 2019, and the period's coldest night in the city
def day_index(d): return alld.index(d)
i24 = day_index(dt.date(2019, 1, 24))
featured = {'2019-01-24': {p['place']: r1(at(allx[i24], p['lat'], p['lng'])) for p in places}}
cbd_tn = np.array([at(alln[i], *CBD) for i in range(alln.shape[0])]); ic = int(np.nanargmin(cbd_tn)); featured_cold_date = alld[ic].isoformat().replace('-', '_')
featured_cold = {'date': alld[ic].isoformat(), 'values': {p['place']: r1(at(alln[ic], p['lat'], p['lng'])) for p in places}}
# three days at every named place: the biggest same-day spread of the hottest temperature (6 January 1999), the
# record heat of 24 January 2019, and the city's coldest night of the period
i99 = day_index(dt.date(1999, 1, 6))
days_rows = [{'place': p['place'], 'region': p['region'], 'km_from_cbd': p['km_from_cbd'], 'max_1999_01_06': r1(at(allx[i99], p['lat'], p['lng'])), 'max_2019_01_24': r1(at(allx[i24], p['lat'], p['lng'])), f"min_{featured_cold_date}": r1(at(alln[ic], p['lat'], p['lng']))} for p in places]
# per year at each place (for the line chart and the notebook)
peryear = []
for p in places:
    hx, cn = series_at(txx, p['lat'], p['lng']), series_at(tnn, p['lat'], p['lng'])
    for y, a, b in zip(years, hx, cn): peryear.append({'place': p['place'], 'year': y, 'hottest_day': r1(a), 'coldest_night': r1(b)})
# suburbs: each one's figures at its inside point, and each year's hottest day and coldest night (the time slider)
subs = json.load(open(f'{B}/raw/suburbs_sal2021.geojson'))['features']
srows, slong = [], []
for f in subs:
    pr = f['properties']; lng, lat = pr['inside']
    row = {'sal_code': pr['code'], 'suburb': pr['name'], 'lat': round(lat, 5), 'lng': round(lng, 5), 'km_from_cbd': round(km(CBD, (lat, lng)), 1)}
    for k in COLS: row[k] = r1(at(G[k], lat, lng))
    row['hottest_day_2019_01_24'] = r1(at(allx[i24], lat, lng))
    srows.append(row)
    for y, a, b in zip(years, series_at(txx, lat, lng), series_at(tnn, lat, lng)): slong.append({'sal_code': pr['code'], 'suburb': pr['name'], 'year': y, 'hottest_day': r1(a), 'coldest_night': r1(b)})
def wcsv(path, rows):
    with open(path, 'w', newline='') as fh: w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
os.makedirs(f'{B}/tables', exist_ok=True)
wcsv(f'{B}/tables/places.csv', places); wcsv(f'{B}/tables/days.csv', days_rows); wcsv(f'{B}/tables/places_by_year.csv', peryear); wcsv(f'{B}/tables/suburbs.csv', srows); wcsv(f'{B}/tables/suburbs_by_year.csv', slong)
# the grids, row by row from the north, for the GeoTIFFs (tiff.mjs)
os.makedirs(f'{B}/work', exist_ok=True)
gmeta = {'west': LON0 - STEP / 2, 'north': LAT0 + (NR - 0.5) * STEP, 'step': STEP, 'width': NC, 'height': NR, 'grids': {}}
for k in ['hottest_day_mean', 'coldest_night_mean', 'days_40_mean', 'nights_2_mean', 'span_mean']:
    a = G[k][::-1].astype('<f4'); a = np.where(np.isfinite(a), a, -9999).astype('<f4'); a.tofile(f'{B}/work/{k}.f32'); gmeta['grids'][k] = f'{k}.f32'
a = allx[i24][::-1].astype('<f4'); a = np.where(np.isfinite(a), a, -9999).astype('<f4'); a.tofile(f'{B}/work/hottest_day_2019_01_24.f32'); gmeta['grids']['hottest_day_2019_01_24'] = 'hottest_day_2019_01_24.f32'
json.dump(gmeta, open(f'{B}/work/grids.json', 'w'), indent=1)
# the headline numbers
S = {k: [r[k] for r in srows if r[k] is not None] for k in COLS}
def ext(k, hi=True):
    rows = sorted([r for r in srows if r[k] is not None], key=lambda r: r[k], reverse=hi); return {'suburb': rows[0]['suburb'], 'value': rows[0][k], 'km_from_cbd': rows[0]['km_from_cbd']}
metro = [r for r in srows if r['km_from_cbd'] <= 30]
def ext_m(k, hi=True):
    rows = sorted([r for r in metro if r[k] is not None], key=lambda r: r[k], reverse=hi); return {'suburb': rows[0]['suburb'], 'value': rows[0][k], 'km_from_cbd': rows[0]['km_from_cbd'], 'lat': rows[0]['lat'], 'lng': rows[0]['lng']}
N = {'period': f'{Y0} to {Y1}', 'years': len(years), 'suburbs': len(srows), 'grid_cells_land': int(land.sum()), 'grid_cells': int(NR * NC),
     'suburbs_all': {k: {'hottest': ext(k, True), 'lowest': ext(k, False)} for k in COLS},
     'suburbs_within_30km': {k: {'hottest': ext_m(k, True), 'lowest': ext_m(k, False)} for k in COLS},
     'places': places, 'spread_hottest_days': spread_tx, 'spread_coldest_nights': spread_tn, 'gawler_vs_glenelg': beach,
     'featured_2019_01_24': featured['2019-01-24'], 'cbd_coldest_night': featured_cold}
json.dump(N, open(f'{B}/numbers.json', 'w'), indent=1)
print(json.dumps({k: N[k] for k in ['suburbs', 'grid_cells_land']}), '\n', json.dumps(N['suburbs_within_30km']['hottest_day_mean']), json.dumps(N['suburbs_within_30km']['coldest_night_mean']))
for p in places: print(f"{p['place']:14s} {p['km_from_cbd']:5.1f} km  TXx {p['hottest_day_mean']}  TNn {p['coldest_night_mean']}  d40 {p['days_40_mean']}  n2 {p['nights_2_mean']}  n0 {p['nights_0_mean']}  rec {p['hottest_day_record']} / {p['coldest_night_record']}")
print('spread tx', json.dumps(spread_tx[:4])); print('spread tn', json.dumps(spread_tn[:4])); print('beach', beach); print('cold', featured_cold['date'], featured_cold['values'])
print('24 Jan 2019', featured['2019-01-24'])
