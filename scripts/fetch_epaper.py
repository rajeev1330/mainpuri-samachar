"""
अमर उजाला और हिन्दुस्तान का मैनपुरी ई-पेपर PDF रोज़ एक बार डाउनलोड करके
epaper/<paper>/<date>.pdf में रखता है और epaper/editions.json अपडेट करता है।

यह सिर्फ़ उसी PDF लिंक से डाउनलोड करता है जो अख़बार ने आपकी अनुमति के तहत
दिया है (GitHub Secrets में)। यह किसी लॉगिन पेज, पेवॉल या कैप्चा को बायपास नहीं करता।

Secrets (हर अख़बार के लिए, नाम में AMAR_UJALA या HINDUSTAN):
  <NAME>_PDF_URL   ज़रूरी। PDF का लिंक, तारीख़ के लिए {YYYY} {MM} {DD} {DDMMYYYY} {YYYYMMDD} लिख सकते हैं।
  <NAME>_HEADER    वैकल्पिक। अख़बार ने टोकन दिया हो तो, जैसे "Authorization: Bearer abc123"।
"""
import datetime as dt
import json
import os
import pathlib
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
EDITIONS = ROOT / "epaper" / "editions.json"
PAPERS = {"amar-ujala": "AMAR_UJALA", "hindustan": "HINDUSTAN"}
MAX_BYTES = 95 * 1024 * 1024  # GitHub की 100 MB सीमा से नीचे
KEEP_DAYS = int(os.environ.get("KEEP_DAYS", "30"))
UA = "MainpuriSamachar-epaper/1.0 (licensed daily fetch)"


def ist_today():
    return (dt.datetime.utcnow() + dt.timedelta(hours=5, minutes=30)).date()


def fill(url, d):
    return (url.replace("{YYYY}", f"{d:%Y}").replace("{MM}", f"{d:%m}").replace("{DD}", f"{d:%d}")
               .replace("{DDMMYYYY}", f"{d:%d%m%Y}").replace("{YYYYMMDD}", f"{d:%Y%m%d}"))


def download(url, header):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    if header and ":" in header:
        k, v = header.split(":", 1)
        req.add_header(k.strip(), v.strip())
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("PDF 95 MB से बड़ा है")
    if not data.startswith(b"%PDF"):
        raise ValueError("जवाब PDF नहीं है (शायद लॉगिन पेज या त्रुटि पेज आया)")
    return data


def main():
    d = dt.date.fromisoformat(os.environ["EPAPER_DATE"]) if os.environ.get("EPAPER_DATE") else ist_today()
    eds = json.loads(EDITIONS.read_text(encoding="utf-8")) if EDITIONS.exists() else []
    failed = 0
    for paper, key in PAPERS.items():
        url = os.environ.get(f"{key}_PDF_URL", "").strip()
        if not url:
            print(f"{paper}: {key}_PDF_URL secret नहीं है, छोड़ा")
            continue
        rel = f"epaper/{paper}/{d.isoformat()}.pdf"
        if any(e.get("paper") == paper and e.get("date") == d.isoformat() for e in eds):
            print(f"{paper}: {d} पहले से है")
            continue
        try:
            data = download(fill(url, d), os.environ.get(f"{key}_HEADER", ""))
        except Exception as e:  # noqa: BLE001
            print(f"{paper}: डाउनलोड नहीं हुआ: {e}")
            failed += 1
            continue
        out = ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        eds.append({"paper": paper, "date": d.isoformat(), "pdf": rel})
        print(f"{paper}: {rel} ({len(data) // 1024} KB) सहेजा")
        time.sleep(5)

    # पुराने संस्करण हटाएँ (सिर्फ़ अमर उजाला/हिन्दुस्तान के, अपना अख़बार नहीं)
    cutoff = (d - dt.timedelta(days=KEEP_DAYS)).isoformat()
    keep = []
    for e in eds:
        if e.get("paper") in PAPERS and e.get("date", "") < cutoff:
            (ROOT / e["pdf"]).unlink(missing_ok=True)
            print(f"पुराना हटाया: {e['pdf']}")
        else:
            keep.append(e)
    keep.sort(key=lambda e: (e.get("date", ""), e.get("paper", "")), reverse=True)
    EDITIONS.write_text("[\n" + ",\n".join("  " + json.dumps(e, ensure_ascii=False) for e in keep) + "\n]\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
