"""Local captioned tutorial cutter. Python 3.9+, ffmpeg with libass, ffprobe.
In the same directory as read.html, run python3 check.py to try the sample.
For your own material, first use --scan local.mp4, then pass local.mp4 plan.json.
Use a short, silent, 24 fps CFR MP4. Frame numbers are zero-based, end exclusive.
"""
import subprocess as sp
import base64,sys,json,hashlib,shutil,re,tempfile
from pathlib import Path as P
from datetime import datetime

def need(ok,msg):
    if not ok:raise ValueError(msg)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for part in iter(lambda:stream.read(262144),b''):h.update(part)
    return h.hexdigest()

def info(src):
    need(src.is_file() and src.suffix.lower()=='.mp4','请提供本地 MP4')
    d=json.loads(sp.check_output(['ffprobe','-v','error','-protocol_whitelist','file','-show_streams','-show_entries','format=duration','-of','json',str(src)]))
    v=d['streams'][0]
    need(len(d['streams'])==1 and v['codec_type']=='video','仅支持单画面的无声视频')
    need(v['r_frame_rate']==v['avg_frame_rate']=='24/1' and 0<float(d['format']['duration'])<=90,'请先整理为不超过 90 秒的恒定 24 帧无声样片')
    return int(v['nb_frames'])

def demo():
    page=P(__file__).resolve().with_name('read.html').read_text(encoding='utf-8')
    src=P('source.mp4')
    raw=base64.b64decode(page.split('id="raw" src="data:video/mp4;base64,')[1].split('"')[0],validate=True)
    if not src.exists():
        with src.open('xb') as f:f.write(raw)
    need(digest(src)==hashlib.sha256(raw).hexdigest(),'source.mp4 已有其他内容，请在空目录试用')
    plan=json.loads(page.split('<script type="application/json" id="plan">')[1].split('</script>')[0])
    return src.resolve(),plan

def stamp(n):
    h=round(n/24*100);return f'0:{h//6000:02d}:{h//100%60:02d}.{h%100:02d}'

def run(src,p,folder):
    size=info(src)
    need(digest(src)==p['sha256'],'这份方案不属于所选录屏，请重新核对原片')
    need(p.get('confirmed') is True and p.get('button') and p['button'] in p['post'],'选项未核实，停止制作')
    segs=p['shots']
    need(1<=len(segs)<=20,'段数错误')
    title="""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1080
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Default,PingFang SC,37,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,5,10,10,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    cursor=0
    filters=[];links=[];captions=[]
    for i,(a,b,hold,text) in enumerate(segs):
        need(all(type(x)==int for x in (a,b,hold)) and 0<=a<b<=size and 0<=hold<=144,'画面编号越界')
        need(isinstance(text,str) and 0<len(text)<=17 and not any(c in text for c in '{}\n\r'+chr(92)),'每段限一句短字幕')
        end=cursor+b-a+hold
        title+=f'Dialogue: 0,{stamp(cursor)},{stamp(end)},Default,,0,0,0,,'+'{'+chr(92)+'pos(360,990)}'+text+'\n'
        filters.append(f'[0:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop={hold}[s{i}]')
        links.append(f'[s{i}]');captions.append(text);cursor=end
    need(cursor==p['frames'] and cursor<=2160 and p['button'] in ''.join(captions),'请核对总时长与字幕')
    filters.append(''.join(links)+f'concat=n={len(links)}:v=1:a=0,scale=720:900:force_original_aspect_ratio=decrease,pad=720:1080:(ow-iw)/2:(900-ih)/2:color=0x272724,setsar=1,ass=words.ass[out]')
    (folder/'words.ass').write_text(title,encoding='utf-8')
    sp.run(['ffmpeg','-nostdin','-v','error','-n','-threads','1','-protocol_whitelist','file','-i',str(src),'-filter_complex_threads','1','-filter_complex',';'.join(filters),'-map','[out]','-an','-c:v','libx264','-threads','2','-crf','16','-pix_fmt','yuv420p','-r','24','-movflags','+faststart','tutorial.mp4'],check=True,cwd=folder)
    need(info(folder/'tutorial.mp4')==cursor,'请检查输出时长')
    (folder/'post.txt').write_text(p['post']+'\n',encoding='utf-8')
    (folder/'plan.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8')
    return cursor

if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--scan':
        source=P(sys.argv[2]).resolve()
        print(json.dumps(dict(sha256=digest(source),frames=info(source))))
        sys.exit()
    if len(sys.argv)==1:source,plan=demo()
    elif len(sys.argv)==3:
        source=P(sys.argv[1]).resolve()
        plan=json.loads(P(sys.argv[2]).read_text(encoding='utf-8'))
    else:raise SystemExit('python3 check.py [local.mp4 plan.json]')
    with tempfile.TemporaryDirectory(dir='.') as d:
        folder=P(d).resolve()
        count=run(source,plan,folder)
        dest=P('cut-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        need(not dest.exists(),'目标已存在')
        shutil.copytree(folder,dest)
        print(dest,count,'frames')
