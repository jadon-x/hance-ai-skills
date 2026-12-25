"""用另一种算法复算三处机位。python3 check.py scene.json。只读本地 JSON。"""
from fractions import Fraction as F
import json
import sys
from pathlib import Path


def examine(obj):
    keys = {"person", "tower", "mast", "tx", "mx"}
    if not isinstance(obj, dict) or set(obj) != keys:
        raise ValueError("字段应为 person tower mast tx mx")
    if any(type(v) not in (int, float) or not 0 < v < 1000 for v in obj.values()):
        raise ValueError("必须用有限正数")
    p, t, m, u, v = [F(str(obj[k])) for k in ("person","tower","mast","tx","mx")]
    if not (3 <= p <= 12 and p <= t <= 60 and p <= m <= 60 and 33 <= u <= 687 and 3 <= v <= 717):
        raise ValueError("距离或位置超出了练习范围")
    summary = []
    for offset in [-80, 0, 80]:
        shift = F(offset, 100)
        def project(x, z):
            return 700 * (x-shift) / z
        person = project(0,p)
        issues = []
        coords = {}
        for name, start, depth, radius in [("塔", u, t, 33), ("杆", v, m, 3)]:
            x = (start-240)*depth/700
            mid = 240 + project(x, depth)-person
            gap = abs(mid-240)-radius-42
            coords[name]=float(mid)
            if mid-radius < 0 or mid+radius > 720:
                issues.append(name+"出框")
            if gap <= 0:
                issues.append(name+"碰帽")
        summary.append(dict(cm=offset, x=coords, issues=issues))
    return summary


if __name__ == "__main__":
    if len(sys.argv)!=2:
        raise SystemExit("用法 python3 check.py scene.json")
    path=Path(sys.argv[1])
    if not path.is_file() or path.stat().st_size > 8192:
        raise SystemExit("需要小于等于 8 KiB 的本地场景文件")
    try:
        data=json.loads(path.read_text(encoding="utf-8"))
        result=examine(data)
    except (ValueError, RecursionError, OSError) as e:
        raise SystemExit(str(e))
    gaps={}
    for cm in (80,65):
        right=F(cm,100)
        x1,x2=(F(str(data[k])) - 700*right/F(str(data[z])) for k,z in (("tx","tower"),("mx","mast")))
        gaps[str(cm)]=float(abs(x1-x2)-34)
    print(json.dumps(dict(views=result,platform_to_mast=gaps),ensure_ascii=False,indent=2))
