"""One-shot public source acquisition probe; stdlib only, no changes to model/data.

Archives exact downloaded bytes and an inspection report in an ignored output
directory. Public URLs only, no credentials. An XLSX that downloads is not
automatically a valid historical trade series. Archive API results are leads,
not permission to retrieve protected materials.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import hashlib
from io import BytesIO
import json
from pathlib import Path
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile

ROOT=Path(__file__).resolve().parent
LEGACY="https://www.bcb.gov.br/content/estatisticas/Documents/Indicadores_consolidados/IE5-13.xlsx"
SOURCES={
    "bcb_legacy_v13":(LEGACY,"xlsx"),
    "mdic_calendar":("https://balanca.mdic.gov.br/balanca/bd/calendario/dados_calendario.xlsx","xlsx"),
    "mdic_weekly_crosswalk":("https://balanca.mdic.gov.br/balanca/bd/tabelas/CLASSIFICACAO-SEMANAL-ANTIGA_x_ISIC_x_CUCI-GRUPO.xlsx","xlsx"),
    "archive_bcb_v13":("https://archive.org/wayback/available?"+urllib.parse.urlencode({"url":LEGACY,"timestamp":"20190930"}),"json"),
}
NS={"s":"http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

def inspect_xlsx(raw):
    with zipfile.ZipFile(BytesIO(raw)) as z:
        root=ET.fromstring(z.read("xl/workbook.xml"))
        sheets=[s.attrib.get("name") for s in root.findall("s:sheets/s:sheet",NS)]
        dims={}
        for p in z.namelist():
            if p.startswith("xl/worksheets/sheet") and p.endswith(".xml"):
                # Don't decompress enormous files just to inspect header metadata.
                if z.getinfo(p).file_size>25_000_000:
                    dims[p]="not inspected (size cap)"
                    continue
                r=ET.fromstring(z.read(p))
                dim=r.find("s:dimension",NS)
                dims[p]=dim.attrib.get("ref") if dim is not None else None
        return {"sheets":sheets,"dimensions":dims}

def probe(item,out):
    name,(url,kind)=item
    r={"id":name,"url":url,"kind":kind,"retrieved_utc":dt.datetime.now(dt.timezone.utc).isoformat()}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"PublicTradeResearch/0.1"})
        with urllib.request.urlopen(req,timeout=22) as response:
            r["http_status"]=response.status
            r["resolved_url"]=response.geturl()
            r["content_type"]=response.headers.get("Content-Type")
            raw=response.read(30_000_001)
        if len(raw)>30_000_000:
            raise ValueError("Size cap exceeded")
        r["bytes"]=len(raw)
        r["sha256"]=hashlib.sha256(raw).hexdigest()
        if kind=="xlsx":
            r.update(inspect_xlsx(raw))
        elif kind=="json":
            r["archive_metadata"]=json.loads(raw.decode("utf-8"))
        file=out/(name+"."+kind)
        file.write_bytes(raw)
        r["file"]=file.name
        r["status"]="downloaded_unreviewed"
    except Exception as e:
        r["status"]="not_recovered"
        r["error"]=f"{type(e).__name__}: {e}"
    return r

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=ROOT/"output"/"source_probe")
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        report=list(pool.map(lambda item:probe(item,a.out),SOURCES.items()))
    (a.out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2,ensure_ascii=False))
    print("No source was promoted to the live data or model.")

if __name__=="__main__":
    main()
