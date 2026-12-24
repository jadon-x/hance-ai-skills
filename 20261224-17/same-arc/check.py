"""只验画板的弧线和两个耳尖中心点。默认 88 格，例 python3 check.py 48。"""
from sys import argv


def test(h):
    if type(h) is not int or not 40 <= h <= 100:
        raise ValueError('弧高只收 40 至 100 格的整数')
    # 二次贝塞尔弧，端点横坐标 -100 和 100，中点高 h。
    tips = (-20,20)
    heights = [h*(1-(x/100)**2) for x in tips]
    return {'height':h,'ear_room':min(heights)-66,'inside':min(heights)>=66}


if __name__=='__main__':
    for n in (argv[1:] or ['88','48']):
        r=test(int(n))
        print(r['height'],'格 / 耳尖到弧线的余量',round(r['ear_room'],2),'格 /',
              '耳尖在罩内或线上' if r['inside'] else '耳尖超出，草图要重想')
