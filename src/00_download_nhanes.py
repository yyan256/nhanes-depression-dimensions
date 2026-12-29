#!/usr/bin/env python3
"""下载 NHANES 2007-2018 六个周期的 XPT 数据文件。

需要的表：
- DPQ  : PHQ-9 抑郁量表（DPQ010-DPQ090 九个条目）
- DEMO : 人口学（年龄/性别/种族/教育/收入）
- DR1TOT: 第一天 24h 膳食回顾总营养素摄入
- BMX  : 体格检查（BMI）
- SMQ  : 吸烟
- ALQ  : 饮酒
- PAQ  : 体力活动（部分周期）
- HDL / GH 等可选

周期字母: 2007-08=E, 2009-10=F, 2011-12=G, 2013-14=H, 2015-16=I, 2017-18=J
"""
import os
import ssl
import time
import urllib.request

BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{year}/DataFiles/{file}_{sfx}.xpt"
OUT = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "raw")
os.makedirs(OUT, exist_ok=True)

CYCLES = [
    (2007, "E"), (2009, "F"), (2011, "G"),
    (2013, "H"), (2015, "I"), (2017, "J"),
]
TABLES = ["DPQ", "DEMO", "DR1TOT", "BMX", "SMQ", "ALQ", "PAQ"]

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


def download(url, dest, retries=3):
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        return "cached"
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60, context=ctx) as r:
                data = r.read()
            if not data.startswith(b"HEADER RECORD"):
                raise ValueError("not a valid XPT file (bad header)")
            with open(dest, "wb") as f:
                f.write(data)
            return f"ok {len(data)}"
        except Exception as e:
            last = e
            time.sleep(1.5 * (i + 1))
    return f"FAIL {type(last).__name__}: {str(last)[:70]}"


def main():
    total = ok = fail = cached = 0
    for year, sfx in CYCLES:
        for tab in TABLES:
            url = BASE.format(year=year, file=tab, sfx=sfx)
            dest = os.path.join(OUT, f"{tab}_{year}-{year+1}.xpt")
            total += 1
            status = download(url, dest)
            if status == "cached":
                cached += 1
            elif status.startswith("ok"):
                ok += 1
            else:
                fail += 1
            print(f"[{year}-{year+1}] {tab:8s} {status}")
    print(f"\nSUMMARY total={total} downloaded={ok} cached={cached} failed={fail}")
    print(f"Output dir: {OUT}")


if __name__ == "__main__":
    main()
