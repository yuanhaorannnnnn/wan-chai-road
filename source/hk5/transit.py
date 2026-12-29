"""Offline identity cross-check. Do not move the old station collision geometry to match a newer timetable."""

import zipfile
import csv
import io
import numpy as np
from pyproj import Transformer
from .base import A, STUDY, digest, write


def lookup(p):
    t = Transformer.from_crs(4326, 2326, always_xy=True)
    s, x, y, *_ = np.loadtxt(A / "review/alignment.csv", delimiter=",").T
    path = np.c_[x, y]
    tangent = np.gradient(path, axis=0)
    normal = np.c_[-tangent[:, 1], tangent[:, 0]]
    ctr = path - 1.75 * normal
    records = {}

    def rows(file, key):
        return csv.DictReader(
            io.TextIOWrapper(file.open(key + ".txt"), encoding="utf-8-sig")
        )

    with zipfile.ZipFile(p) as file:
        for f in rows(file, "stops"):
            lat, lon = float(f["stop_lat"]), float(f["stop_lon"])
            if not (22.275 < lat < 22.28 and 114.175 < lon < 114.181):
                continue
            v = np.array(t.transform(lon, lat)) - [835500, 815900]
            dist = np.linalg.norm(ctr - v, axis=1)
            j = dist.argmin()
            if dist[j] > 47:
                continue
            k = (v - ctr[j]) @ normal[j]
            records[f["stop_id"]] = dict(
                station=int(s[j]),
                lat=lat,
                lon=lon,
                lateral_m=round(float(k), 2),
                distance_m=round(float(dist[j]), 2),
                stop_name=f["stop_name"],
                stop_id=f["stop_id"],
                services={},
            )
        transit = {row["route_id"]: row for row in rows(file, "routes")}
        trips = {row["trip_id"]: row["route_id"] for row in rows(file, "trips")}
        for row in rows(file, "stop_times"):
            stop = row["stop_id"]
            if stop not in records:
                continue
            service = transit[trips[row["trip_id"]]]
            records[stop]["services"][service["route_short_name"]] = service[
                "route_long_name"
            ]
        output = dict(
            source="https://static.data.gov.hk/td/pt-headway-tc/gtfs.zip",
            sha256=digest(p),
            timestamp=file.getinfo("stops.txt").date_time,
            records=list(records.values()),
            note="Current stop points resolved against sampled A in EPSG:2326. No timetable, lane, fare or surveyed stop claim.",
        )
    write(STUDY / "stops.json", output)
    for key in ("235", "236"):
        print(key, records[key]["services"])


if __name__ == "__main__":
    lookup(STUDY / "td.zip")
