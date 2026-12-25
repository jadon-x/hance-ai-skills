import Foundation
import AppKit
import Vision
import ImageIO
import UniformTypeIdentifiers
import CoreImage

// 只读取指定图片。输出必须是一个尚不存在的本地目录。
func stop(_ reason:String) -> Never {
    FileHandle.standardError.write(Data((reason+"\n").utf8))
    exit(1)
}
guard CommandLine.arguments.count == 3 else {stop("用法：swift peel.swift 输入图片 输出新目录")}
guard #available(macOS 14, *) else {stop("需要 macOS 14 或更新版本")}
let fm = FileManager.default
let source = URL(fileURLWithPath:CommandLine.arguments[1]).standardizedFileURL
let out = URL(fileURLWithPath:CommandLine.arguments[2]).standardizedFileURL
guard !fm.fileExists(atPath:out.path) else {stop("输出目录已存在，换一个新名字。")}
guard let file = CGImageSourceCreateWithURL(source as CFURL,nil),CGImageSourceGetCount(file)==1,
      let raw = CGImageSourceGetType(file) as String?,["public.jpeg","public.png"].contains(raw),
      let props=CGImageSourceCopyPropertiesAtIndex(file,0,nil) as? [CFString:Any],
      let w=props[kCGImagePropertyPixelWidth] as? Int, let h=props[kCGImagePropertyPixelHeight] as? Int,
      w>0,h>0,w<=10000,h<=10000,w*h<=16000000 else {stop("请用单张 JPG 或 PNG，边长不超过一万像素，总计不超过一千六百万像素。")}
let start=Date()
let context=CIContext(options:[.cacheIntermediates:false])
let color=CGColorSpace(name:CGColorSpace.sRGB)!
guard let rawImage=CGImageSourceCreateImageAtIndex(file,0,nil) else {stop("原图无法读取")}
let original=CIImage(cgImage:rawImage).oriented(forExifOrientation:Int32(props[kCGImagePropertyOrientation] as? Int ?? 1))
let request=VNGenerateForegroundInstanceMaskRequest()
let run=VNImageRequestHandler(ciImage:original,options:[:])
do {
    try run.perform([request])
    guard let answer=request.results?.first,!answer.allInstances.isEmpty else {stop("没认出主体。保留原图，请手动选范围。")}
    let result=try answer.generateMaskedImage(ofInstances:answer.allInstances,from:run,croppedToInstancesExtent:false)
    let cut=CIImage(cvPixelBuffer:result)
    guard cut.extent.size==original.extent.size else {stop("画布尺寸不一致。")}
    guard let png=context.pngRepresentation(of:cut,format:.RGBA8,colorSpace:color),
          let src=context.pngRepresentation(of:original,format:.RGBA8,colorSpace:color) else {stop("转换未完成")}
    try fm.createDirectory(at:out,withIntermediateDirectories:false)
    try png.write(to:out.appendingPathComponent("cut.png"),options:.withoutOverwriting)
    let html = """
    <!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
    <title>抠图检查</title><style>
    *{box-sizing:border-box}body{margin:0;background:#fff;color:#202323;font:16px/1.45 -apple-system,sans-serif}main{max-width:700px;margin:auto;padding:12px}header,nav{display:flex;align-items:center;justify-content:space-between;gap:5px}header{margin:0 0 10px;font-weight:650;font-size:20px}small{font-size:14px;font-weight:400;color:#665f5c}button{font:inherit;color:inherit;border:1px solid #b2b2ae;background:white;border-radius:7px;padding:6px 11px}button[aria-pressed=true]{background:#252425;color:white}#view{margin:12px 0;position:relative;overflow:hidden;touch-action:manipulation}canvas{width:100%;display:block;cursor:crosshair}p{font-size:15px;color:#514c4a;margin:9px 0 0}label{display:flex;align-items:center;gap:8px;margin:9px 0}input{flex:1;min-width:70px}#original,#cut{display:none}#bg{display:flex;gap:5px}#bg button{padding:6px 9px}
    </style><main><header>抠图检查 <small>\(Int(cut.extent.width)) × \(Int(cut.extent.height))　cut.png</small></header>
    <nav id="modes"><button id="raw">原图</button><button id="wand">点背景去色</button><button id="ai">本机 AI</button></nav>
    <div id="view"><canvas id="cv"></canvas></div>
    <nav><div id="bg"><button id="black">黑底</button><button id="white">白底</button><button id="pink">粉底</button></div><button id="zoom">放大</button></nav>
    <label id="opts">选色范围 <input type="range" id="range" min="0" max="442" value="70"><output id="val">70</output></label>
    <p id="hint"></p>
    <img id="original" src="data:image/png;base64,\(src.base64EncodedString())"><img id="cut" src="data:image/png;base64,\(png.base64EncodedString())">
    </main><script>
    const el=k=>document.getElementById(k),cv=el("cv"),cx=cv.getContext('2d',{willReadFrequently:true}),a=el('original'),b=el('cut');
    let mode='ai',bg='black',z=1,x=.5,y=.5,sx=.03,sy=.04,buf,mask;
    const colors={black:'#19191a',white:'#ffffff',pink:'#f4bcc8'};
    function remove(){
      const w=a.naturalWidth,h=a.naturalHeight,n=w*h,raw=buf.data,seed=Math.floor(sy*h)*w+Math.floor(sx*w),o=4*seed,T=Number(el('range').value);
      const seen=new Uint8Array(n),q=new Int32Array(n),result=new ImageData(new Uint8ClampedArray(raw),w,h);
      let ptr=0,end=1;q[0]=seed;seen[seed]=1;
      function add(i){if(!seen[i]){seen[i]=1;q[end++]=i}}
      while(ptr<end){let i=q[ptr++],j=i*4;
        if((raw[j]-raw[o])**2+(raw[j+1]-raw[o+1])**2+(raw[j+2]-raw[o+2])**2>T*T)continue;
        result.data[j+3]=0;
        if(i%w>0)add(i-1);if(i%w<w-1)add(i+1);if(i>=w)add(i-w);if(i+w<n)add(i+w)
      }
      mask.getContext("2d").putImageData(result,0,0);
    }
    function draw(){
      const w=cv.width,h=cv.height,u=Math.min(w-w/z,Math.max(0,x*w-w/z/2)),v=Math.min(h-h/z,Math.max(0,y*h-h/z/2));
      if(mode==='wand')remove();
      cx.clearRect(0,0,w,h);cx.drawImage(mode==='ai'?b:mode==='wand'?mask:a,u,v,w/z,h/z,0,0,w,h);
      cv.style.background=colors[bg];el('opts').style.display=mode==='wand'?'flex':'none';el('val').value=el('range').value;
      for(let k of ['ai','raw','wand','black','white','pink'])el(k).setAttribute('aria-pressed',String(k===mode||k===bg));
      el('zoom').innerText=z>1?'还原':'放大';
      el('hint').innerText=z>1?'点「还原」回看整张。放大只用于检查。':mode==='wand'?'点一处背景，拖动范围。仅去除与这点相连的相近颜色。':mode==='ai'?'切换底色，检查漏掉的边缘。透明原片是旁边的 cut.png。':'点要检查的位置再放大。切换原图和本机 AI 可以对照同一处。';
    }
    Promise.all([a.decode(),b.decode()]).then(()=>{
      cv.width=a.naturalWidth;cv.height=a.naturalHeight;cx.drawImage(a,0,0);buf=cx.getImageData(0,0,cv.width,cv.height);
      mask=document.createElement('canvas');mask.width=cv.width;mask.height=cv.height;
      for(let k of ['ai','raw','wand'])el(k).onclick=()=>{mode=k;draw()};
      for(let k of Object.keys(colors))el(k).onclick=()=>{bg=k;draw()};
      el('range').oninput=draw;el('zoom').onclick=()=>{z=z===1?3:1;draw()};
      cv.onclick=e=>{if(z>1)return;const r=cv.getBoundingClientRect();x=Math.min(.99999,Math.max(0,(e.clientX-r.left)/r.width));y=Math.min(.99999,Math.max(0,(e.clientY-r.top)/r.height));if(mode==='wand'){sx=x;sy=y;draw()}};
      draw();window.loaded=true
    });
    </script>
    """
    try Data(html.utf8).write(to:out.appendingPathComponent("check.html"),options:.withoutOverwriting)
    print("完成",answer.allInstances.count,"个主体",png.count,"字节",Date().timeIntervalSince(start),"秒")
} catch {stop("没有完成，请查新目录是否有部分输出。"+error.localizedDescription)}
