#!/usr/bin/env python3
import os
import re
from datetime import datetime
import psycopg2
from PIL import Image

# ==========================================================
# CONFIGURAÇÃO
# ==========================================================
MOSAIC_ROOT = "/home/jurandir/share/radar/decea"
SCAN_DIR = os.path.join(MOSAIC_ROOT, "decea/santiago/cappi/cappi3km")

LAYER = "cappi3km"

TIME_REGEX = re.compile(r"_(\d{12})")
TIME_FMT = "%Y%m%d%H%M"

PG_CONN = {
    "host": "localhost",
    "port": 15432,
    "dbname": "mosaicdb",
    "user": "postgres",
    "password": "pgteste@01"
}

TABLE = f"{LAYER}_index"

# ==========================================================
def read_pgw(pgw, png):
    with open(pgw) as f:
        a, d, b, e, c, f0 = [float(x.strip()) for x in f.readlines()]

    width, height = Image.open(png).size
    pixel_x = a
    pixel_y = abs(e)

    minx = c
    maxy = f0
    maxx = c + width * pixel_x
    miny = f0 - height * pixel_y

    return minx, miny, maxx, maxy


def extract_time(name):
    m = TIME_REGEX.search(name)
    if not m:
        return None
    return datetime.strptime(m.group(1), TIME_FMT)


# ==========================================================
def main():
    conn = psycopg2.connect(**PG_CONN)
    cur = conn.cursor()

    cur.execute(f"""
        CREATE TABLE IF NOT EXISTS {TABLE} (
            id SERIAL PRIMARY KEY,
            location TEXT UNIQUE,
            time TIMESTAMP,
            geom GEOMETRY(Polygon, 4326)
        );
    """)
    conn.commit()

    for root, _, files in os.walk(SCAN_DIR):
        for fname in files:
            if not fname.lower().endswith(".png"):
                continue

            png = os.path.join(root, fname)
            pgw = png.replace(".png", ".pgw")
            if not os.path.exists(pgw):
                continue

            time_val = extract_time(fname)
            if not time_val:
                continue

            rel_path = os.path.relpath(png, MOSAIC_ROOT)

            cur.execute(
                f"SELECT 1 FROM {TABLE} WHERE location=%s",
                (rel_path,)
            )
            if cur.fetchone():
                continue

            minx, miny, maxx, maxy = read_pgw(pgw, png)

            wkt = (
                f"POLYGON(({minx} {miny},{minx} {maxy},"
                f"{maxx} {maxy},{maxx} {miny},{minx} {miny}))"
            )

            cur.execute(
                f"""
                INSERT INTO {TABLE} (location, time, geom)
                VALUES (%s, %s, ST_GeomFromText(%s, 4326))
                """,
                (rel_path, time_val, wkt)
            )

    conn.commit()
    cur.close()
    conn.close()

    print("✔ Banco PostGIS populado com sucesso")


# ==========================================================
if __name__ == "__main__":
    main()




# #!/usr/bin/env python3
# import os
# import re
# from datetime import datetime
# import psycopg2
# from PIL import Image

# # ==========================================================
# # CONFIGURAÇÃO
# # ==========================================================
# BASE_DIR = "home/jurandir/share/radar/decea/santiago/cappi/cappi3km/2025/12"
# LAYER = "cappi3km"

# TIME_REGEX = re.compile(r"_(\d{12})")
# TIME_FMT = "%Y%m%d%H%M"

# PG_CONN = {
#     "host": "localhost",
#     "port": 15432,
#     "dbname": "mosaicdb",
#     "user": "postgres",
#     "password": "pgteste@01"
# }

# TABLE = f"{LAYER}_index"

# # ==========================================================
# def read_pgw(pgw, png):
#     with open(pgw) as f:
#         a, d, b, e, c, f0 = [float(x.strip()) for x in f.readlines()]

#     width, height = Image.open(png).size
#     pixel_x = a
#     pixel_y = abs(e)

#     minx = c
#     maxy = f0
#     maxx = c + width * pixel_x
#     miny = f0 - height * pixel_y

#     return minx, miny, maxx, maxy


# def extract_time(name):
#     m = TIME_REGEX.search(name)
#     if not m:
#         return None
#     return datetime.strptime(m.group(1), TIME_FMT)


# # ==========================================================
# def main():
#     conn = psycopg2.connect(**PG_CONN)
#     cur = conn.cursor()

#     cur.execute(f"""
#         CREATE TABLE IF NOT EXISTS {TABLE} (
#             id SERIAL PRIMARY KEY,
#             location TEXT UNIQUE,
#             time TIMESTAMP,
#             geom GEOMETRY(Polygon, 4326)
#         );
#     """)
#     conn.commit()

#     for root, _, files in os.walk(BASE_DIR):
#         for f in files:
#             if not f.lower().endswith(".png"):
#                 continue

#             png = os.path.join(root, f)
#             pgw = png.replace(".png", ".pgw")
#             if not os.path.exists(pgw):
#                 continue

#             rel_path = os.path.relpath(png, BASE_DIR)
#             time_val = extract_time(f)
#             if not time_val:
#                 continue

#             cur.execute(
#                 f"SELECT 1 FROM {TABLE} WHERE location=%s",
#                 (rel_path,)
#             )
#             if cur.fetchone():
#                 continue  # incremental

#             minx, miny, maxx, maxy = read_pgw(pgw, png)

#             wkt = (
#                 f"POLYGON(({minx} {miny},{minx} {maxy},"
#                 f"{maxx} {maxy},{maxx} {miny},{minx} {miny}))"
#             )

#             cur.execute(
#                 f"""
#                 INSERT INTO {TABLE} (location, time, geom)
#                 VALUES (%s, %s, ST_GeomFromText(%s, 4326))
#                 """,
#                 (rel_path, time_val, wkt)
#             )

#     conn.commit()
#     cur.close()
#     conn.close()

#     generate_properties()
#     print("✔ Banco e .properties atualizados")


# # ==========================================================
# def generate_properties():
#     files = {
#         "indexer.properties": """TimeAttribute=time
# Schema=*the_geom:Polygon,location:String,time:java.util.Date
# PropertyCollectors=TimestampFileNameExtractorSPI[timeregex](time)
# AbsolutePath=true
# MosaicCRS=EPSG\:4326
# GranuleAcceptors=org.geotools.gce.imagemosaic.acceptors.HeterogeneousCRSAcceptorFactory
# GranuleHandler=org.geotools.gce.imagemosaic.granulehandler.ReprojectingGranuleHandlerFactory
# CoverageNameCollectorSPI=org.geotools.gce.imagemosaic.namecollector.FileNameRegexNameCollectorSPI:regex=(R12558322|R12557549|R12554965)
# #CoverageNameCollectorSPI=it.geosolutions.imageioimpl.plugins.tiff.TIFFImageReaderSpi
# IndexingDirectories=/opt/geoserver_data/data/radares/decea
# #Wildcard=*.png
# Recursive=true
# """,
#         "timeregex.properties": r"regex=.([0-9]{12}).,format=yyyyMMddHHmm",

#         "datastore.properties": """SPI=org.geotools.data.postgis.PostgisNGDataStoreFactory
# host=postgres-geoserver-estrela
# port=5432
# database=gis
# schema=public
# user=gis
# passwd=gis
# Loose\ bbox=true
# Estimated\ extends=false
# validate\ connections=true
# Connection\ timeout=10
# preparedStatements=true
# """
#     }

#     for name, content in files.items():
#         with open(os.path.join(BASE_DIR, name), "w") as f:
#             f.write(content)


# # ==========================================================
# if __name__ == "__main__":
#     main()
