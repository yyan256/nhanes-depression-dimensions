#!/usr/bin/env python3
"""下载 Next Cancer 项目缺失的 NHANES 文件：MCQ(癌症史) + CRP + HSCRP。

已有文件（depression_dimensions_study/data/raw）：DPQ/DEMO/BMX/DR1TOT/DR2TOT/SMQ/ALQ/PAQ
缺：MCQ_E..J（癌症史 MCQ220）、CRP_E/F（标准CRP）、HSCRP_I/J（高敏CRP）

周期: 2007-08=E, 2009-10=F, 2011-12=G, 2013-14=H, 2015-16=I, 2017-18=J
"""
import os
import ssl
import time
import urllib.request

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "data", "raw")
os.makedirs(OUT, exist_ok=True)

# 文件: (表名, 周期字母, 年份) —— 只有真实存在的组合
FILES = [
    ("MCQ", "E", 2007), ("MCQ", "F", 2009), ("MCQ", "G", 2011),
    ("MCQ", "H", 2013), ("MCQ", "I", 2015), ("MCQ", "J", 2017),
    ("CRP", "E", 2007), ("CRP", "F", 2009),
    ("HSCRP", "I", 2015), ("HSCRP", "J", 2017),
]

# 探测确认：CDCN 官网文件名大写 .XPT
BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{year}/DataFiles/{file}_{sfx}.XPT"

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


def download(url, dest, retries=4):
    if os.path.exists(dest) and os.path.getsize(dest) > 1000:
        return "cached"
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=90, context=ctx) as r:
                data = r.read()
            if not data.startswith(b"HEADER RECORD"):
                raise ValueError("not a valid XPT (bad header)")
            with open(dest, "wb") as f:
                f.write(data)
            return f"ok {len(data)}"
        except Exception as e:
            last = e
            time.sleep(1.5 * (i + 1))
    return f"FAIL {type(last).__name__}: {str(last)[:80]}"


def main():
    ok = fail = cached = 0
    for tab, sfx, year in FILES:
        url = BASE.format(year=year, file=tab, sfx=sfx)
        dest = os.path.join(OUT, f"{tab}_{year}-{year+1}.xpt")
        status = download(url, dest)
        if status == "cached":
            cached += 1
        elif status.startswith("ok"):
            ok += 1
        else:
            fail += 1
        print(f"[{year}-{year+1}] {tab:7s} {status}")
    print(f"\nSUMMARY downloaded={ok} cached={cached} failed={fail}")
    print(f"Output dir: {OUT}")


if __name__ == "__main__":
    main()
