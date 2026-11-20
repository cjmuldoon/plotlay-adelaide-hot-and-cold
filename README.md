# Adelaide's hot days and cold nights

How different are the hottest days and the coldest nights across Adelaide and its regions? Thirty years of daily air temperatures, 1996 to 2025, from SILO's gridded data, read at each of 665 suburbs and localities from Gawler to Victor Harbor and Murray Bridge. **Live version, with an interactive map, a time slider and any two suburbs side by side:** [getplotlay.com/showcase/adelaide-hot-and-cold](https://www.getplotlay.com/showcase/adelaide-hot-and-cold/)

![Each suburb's hottest day of the year, averaged over 1996 to 2025: blue along the Hills, red on the northern plains and around Murray Bridge](visuals/mhot_16x9.jpg)

**Andrews Farm, on the northern plains, averages 7.4 days of 40 °C or more a year. Crafers, 35 km away in the Hills, averages 0.4.** On 6 January 1999 Gawler reached 43.1 °C while McLaren Vale, 71 km to the south, reached 31.6 °C: 11.5 °C apart on the same afternoon. The northern plains and the Murraylands get both ends: the hottest days and the coldest nights. The Hills are cooler by day; the coast is milder at both ends.

The suburbs, the charts and the map pictures were made in [Plotlay](https://www.getplotlay.com): the table of SAL codes linked to an empty data layer, the official areas made from the codes, each year linked as a time series, coloured on the Temperature palette either side of the city's own value.

[![Open in Plotlay](https://img.shields.io/badge/Open_in-Plotlay-1d4f91)](https://app.plotlay.io/?example=adelaide-hot-and-cold&as=client)

## Read this first

- **A grid, not a thermometer in every street.** SILO interpolates the Bureau of Meteorology's station records onto cells of 0.05 degrees (about 5 km), using height for temperature. Each suburb is read from the four cells around a point inside it. Frost hollows, sea breezes a few streets inland and the warmth of a dense centre are smoothed out: a station in a Hills valley will often record colder nights than the grid shows.
- **Air temperature in the shade**, as a weather station measures it. Not how hot a roof, a road or a home gets.
- **Averages of extremes.** "Hottest day" is the mean over 1996 to 2025 of each year's single hottest day; "coldest night" the mean of each year's lowest minimum. SILO's minimum for a date is the lowest in the 24 hours to 9 am that day.
- **Grid values differ a little from station records.** The grid reads 46.9 °C in the city on 24 January 2019; the Bureau's West Terrace station recorded 46.6 °C.

## The numbers

| Place | Hottest day (°C, mean) | Coldest night (°C, mean) | Days of 40 °C or more a year | Nights of 2 °C or less a year |
|---|---|---|---|---|
| Roseworthy | 44.2 | −0.5 | 8.7 | 13.4 |
| Murray Bridge | 44.1 | −1.4 | 7.5 | 15.0 |
| Gawler | 44.0 | −0.4 | 8.1 | 12.9 |
| Adelaide CBD | 42.5 | 1.7 | 4.1 | 1.5 |
| Glenelg | 42.0 | 1.9 | 2.8 | 1.4 |
| Noarlunga | 41.6 | 2.8 | 2.3 | 0.3 |
| Victor Harbor | 41.5 | 1.5 | 1.9 | 1.5 |
| Mount Barker | 40.4 | 0.0 | 1.4 | 8.1 |
| Mount Lofty | 39.1 | 1.3 | 0.5 | 2.4 |
| Stirling | 39.0 | 1.3 | 0.4 | 2.7 |

All 23 places are in `data/places.csv`. Of the 665 suburbs and localities, 125 average 6 or more days of 40 °C a year. Within 30 km of the city, nights of 2 °C or less run from 0.2 a year at Seaford Meadows to 9.9 at Blakeview. On the city's coldest night of the 30 years, 5 August 2020, the grid read 0.0 °C in the city, −2.4 °C at Gawler, −2.7 °C at Murray Bridge and 2.1 °C at Goolwa.

## What's here

| Folder | What |
|---|---|
| [`data/`](data) | `suburbs.csv`: each suburb or locality by SAL code, with its figures and its point. `suburbs_by_year.csv`: each one's hottest day and coldest night, year by year (19,950 rows). `places.csv`, `places_by_year.csv`: 23 named places. `days.csv`: the places on 6 January 1999, 24 January 2019 and 5 August 2020. `suburbs.geojson`: the 665 areas with their figures. `hottest_day_mean.tif`, `coldest_night_mean.tif`: the two averages as 0.05-degree grids (EPSG:4326). `numbers.json`: every number on the page. |
| [`data/powerbi/`](data/powerbi) | Flat tables for Power BI: the same CSVs keyed by `sal_code`, `suburbs.topojson` for the Shape Map, `suburbs_wkt.csv` (outlines as WKT, with centres) for Azure Maps |
| [`python/`](python) | The notebook that gets the numbers and the maps again from `data/` ([`adelaide_hot_and_cold.ipynb`](python/adelaide_hot_and_cold.ipynb)), and the two scripts that made `data/` from SILO's grids: `fetch_silo.py` and `analyse.py` |
| [`visuals/`](visuals) | The maps and charts, made in Plotlay |

### Run the notebook

```
python3 -m venv .venv
.venv/bin/pip install -r python/requirements.txt
cd python && ../.venv/bin/jupyter lab adelaide_hot_and_cold.ipynb
```

### Power BI

Load `data/powerbi/suburbs.csv` and `suburbs_by_year.csv` and relate them on `sal_code` (one to many). For a filled map, use the Shape Map with `suburbs.topojson` as a custom map (its key is the SAL code). For Azure Maps, use `latitude` and `longitude` from `suburbs.csv` (a point inside each suburb), or the outlines in `suburbs_wkt.csv`.

## How it was made

1. **The grids**: SILO's daily maximum and minimum temperature for 1996 to 2025, read from the yearly NetCDF files on the public `silo-open-data` bucket, only the rows over the region (`fetch_silo.py`, one range request a day).
2. **Each cell, each year**: the hottest day, the coldest night, days of 40 °C or more, nights of 2 °C or less; then their means over the 30 years (`analyse.py`).
3. **Suburbs and places**: a point inside each of the ABS's 2021 Suburbs and Localities in the area, and 23 named places; each read from the grid by bilinear interpolation between the four cell centres around it.
4. **Same-day gaps**: for every day, the highest and lowest maximum among the named places within 40 km of the city; the widest gap on a day of 40 °C or more was 6 January 1999.
5. **In Plotlay**: the suburbs' table linked to an empty data layer by SAL code, Make the areas for me, the yearly table linked as a time series, the Temperature palette with its midpoint at the city's value, charts and map pictures on the Analysis page.

## Sources and licences

- Daily maximum and minimum temperature grids: [SILO](https://www.longpaddock.qld.gov.au/silo/) (Scientific Information for Land Owners), Queensland Government, from Bureau of Meteorology station records, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Suburbs and Localities 2021, ASGS Edition 3: Australian Bureau of Statistics, CC BY 4.0.

The data in `data/` is licensed under CC BY 4.0 (`LICENSE-DATA`). The pictures in `visuals/` are CC BY 4.0 too; their base map is © OpenStreetMap contributors (ODbL). The code is MIT (`LICENSE`). See `NOTICE`.

This is independent work using open data, not endorsed by the Queensland Government, the Bureau of Meteorology or the ABS.
