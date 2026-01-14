#!/usr/bin/env python3
import time
import requests
from pathlib import Path

# ================= CONFIGURAÇÃO =================
BASE_URL = "http://localhost:8080/geoserver"
REST = f"{BASE_URL}/rest"

USER = "admin"
PASS = "geoserver"

WORKSPACE = "radares"
STORE = "decea"
COVERAGE = "cappi3km"

# Caminho NO HOST (onde você escreve os arquivos)
HOST_DATA_DIR = Path(
    "/home/jurandir/share/radar/decea/"
)

DATASTORE_PATH = (
    "file:/opt/geoserver_data/data/radares/decea"
)
# DATASTORE_PATH = (
#     "file:/opt/geoserver_data/radares/decea"
#     "radares/"
# )

# ===============================================


# ========== FUNÇÕES AUXILIARES ==========
def req(method, url, **kwargs):
    return requests.request(method, url, auth=(USER, PASS), **kwargs)


def write_file(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"📝 Criado: {path.name}")


# ========== CRIAÇÃO DOS .PROPERTIES ==========
def create_properties():
    print("▶ Criando arquivos .properties")

    write_file(
        HOST_DATA_DIR / "indexer.properties",
        """TimeAttribute=time
Schema=*the_geom:Polygon,location:String,time:java.util.Date
PropertyCollectors=TimestampFileNameExtractorSPI[timeregex](time)
AbsolutePath=true
MosaicCRS=EPSG\:4326
GranuleAcceptors=org.geotools.gce.imagemosaic.acceptors.HeterogeneousCRSAcceptorFactory
GranuleHandler=org.geotools.gce.imagemosaic.granulehandler.ReprojectingGranuleHandlerFactory
CoverageNameCollectorSPI=org.geotools.gce.imagemosaic.namecollector.FileNameRegexNameCollectorSPI:regex=(R12558322|R12557549|R12554965)
#CoverageNameCollectorSPI=it.geosolutions.imageioimpl.plugins.tiff.TIFFImageReaderSpi
IndexingDirectories=/opt/geoserver_data/data/radares/decea
#Wildcard=*.png
Recursive=true
"""
    )

    write_file(
        HOST_DATA_DIR / "timeregex.properties",
        r"regex=.([0-9]{12}).,format=yyyyMMddHHmm"
    )

    write_file(
        HOST_DATA_DIR / "datastore.properties",
        """SPI=org.geotools.data.postgis.PostgisNGDataStoreFactory
host=postgres-geoserver-estrela
port=5432
database=gis
schema=public
user=gis
passwd=gis
Loose\ bbox=true
Estimated\ extends=false
validate\ connections=true
Connection\ timeout=10
preparedStatements=true
"""
    )


# ========== GEOSERVER ==========
def ensure_workspace():
    r = req("GET", f"{REST}/workspaces/{WORKSPACE}.json")
    if r.status_code == 200:
        print(f"✔ Workspace '{WORKSPACE}' já existe")
        return

    xml = f"<workspace><name>{WORKSPACE}</name></workspace>"
    r = req(
        "POST",
        f"{REST}/workspaces",
        headers={"Content-Type": "application/xml"},
        data=xml
    )
    print(f"▶ Criando workspace ({r.status_code})")


def ensure_store():
    r = req(
        "GET",
        f"{REST}/workspaces/{WORKSPACE}/coveragestores/{STORE}.json"
    )
    if r.status_code == 200:
        print(f"✔ Store '{STORE}' já existe")
        return

    xml = f"""
<coverageStore>
  <name>{STORE}</name>
  <type>ImageMosaic</type>
  <enabled>true</enabled>
  <url>{DATASTORE_PATH}</url>
</coverageStore>
"""
    r = req(
        "POST",
        f"{REST}/workspaces/{WORKSPACE}/coveragestores",
        headers={"Content-Type": "application/xml"},
        data=xml
    )
    print(f"▶ Criando store ImageMosaic ({r.status_code})")

    # tempo para inicializar o mosaic
    time.sleep(5)


def ensure_coverage():
    r = req(
        "GET",
        f"{REST}/workspaces/{WORKSPACE}/coveragestores/{STORE}/coverages/{COVERAGE}.json"
    )
    if r.status_code == 200:
        print(f"✔ Coverage '{COVERAGE}' já existe")
        return

    xml = f"<coverage><name>{COVERAGE}</name></coverage>"
    r = req(
        "POST",
        f"{REST}/workspaces/{WORKSPACE}/coveragestores/{STORE}/coverages",
        headers={"Content-Type": "application/xml"},
        data=xml
    )
    print(f"▶ Criando coverage ({r.status_code})")


def enable_time_dimension():
    xml = """
<coverage>
  <enabled>true</enabled>
  <metadata>
    <entry key="time">
      <dimensionInfo>
        <enabled>true</enabled>
        <presentation>LIST</presentation>
        <units>ISO8601</units>
        <defaultValue>
          <strategy>MAXIMUM</strategy>
        </defaultValue>
      </dimensionInfo>
    </entry>
  </metadata>
</coverage>
"""
    r = req(
        "PUT",
        f"{REST}/workspaces/{WORKSPACE}/coveragestores/{STORE}/coverages/{COVERAGE}",
        headers={"Content-Type": "application/xml"},
        data=xml
    )
    print(f"▶ Habilitando dimensão TIME ({r.status_code})")


# ========== MAIN ==========
if __name__ == "__main__":
    print("🚀 Publicando RADAR ImageMosaic")

    create_properties()
    ensure_workspace()
    ensure_store()
    ensure_coverage()
    enable_time_dimension()

    print("✅ RADAR publicado com TIME com sucesso")


