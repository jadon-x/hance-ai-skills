// macOS + Swift. Only for your own trusted, self-contained local demo.
// swift run.swift app.html plan.json NEW_DIRECTORY
import AppKit
import WebKit
import Foundation
struct Step:Decodable {
 let click:String?, set:[String:String]?, expect:[String:String]?, capture:String?, name:String?, download:String?
}
struct Stop:Error,CustomStringConvertible { var description:String;init(_ m:String){description=m} }
let fm=FileManager.default
guard CommandLine.arguments.count==4 else{print("swift run.swift app.html plan.json NEW_DIRECTORY");exit(2)}
let u=CommandLine.arguments.dropFirst().map{URL(fileURLWithPath:$0).standardizedFileURL}
let plan=try JSONDecoder().decode([Step].self,from:Data(contentsOf:u[1]))
guard u[0].pathExtension=="html", !fm.fileExists(atPath:u[2].path) else{throw Stop("Use a trusted .html and a NEW output folder")}
try fm.createDirectory(at:u[2],withIntermediateDirectories:true)
let app=NSApplication.shared
app.setActivationPolicy(.prohibited)
let cfg=WKWebViewConfiguration()
cfg.websiteDataStore = .nonPersistent()
let w=WKWebView(frame:NSRect(x:0,y:0,width:390,height:1100),configuration:cfg)
let win=NSWindow(contentRect:w.frame,styleMask:.borderless,backing:.buffered,defer:false)
win.contentView=w
@MainActor final class Local:NSObject, WKNavigationDelegate, WKDownloadDelegate {
 var dest:URL?,done=false
 func webView(_ webView:WKWebView,decidePolicyFor action:WKNavigationAction,decisionHandler:@escaping (WKNavigationActionPolicy)->Void) {
   if action.shouldPerformDownload && action.request.url?.scheme=="blob" && dest != nil {decisionHandler(.download)}
   else {decisionHandler(action.request.url?.standardizedFileURL == u[0] ? .allow : .cancel)}
 }
 func webView(_ webView:WKWebView,navigationAction:WKNavigationAction,didBecome download:WKDownload) {download.delegate=self}
 func download(_ download:WKDownload,decideDestinationUsing response:URLResponse,suggestedFilename:String,completionHandler:@escaping (URL?)->Void){completionHandler(dest)}
 func downloadDidFinish(_ download:WKDownload){done=true}
}
let action=#"""
(a=>{
const one=k=>{let all=document.querySelectorAll(k);if(all.length!==1||!all[0].getClientRects().length)throw Error("Missing or hidden: "+k);return all[0]};
let touched=[];
if(a.set)for(let [k,v] of Object.entries(a.set)){
 const e=one(k);if(!['INPUT','TEXTAREA','SELECT'].includes(e.tagName)||e.disabled||['file','password','submit'].includes(e.type))throw Error(k);
 e.focus();e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));e.blur();if(e.value!==v)throw Error("not set "+k);touched.push(k)
}
if(a.click){const e=one(a.click);if(!['SUMMARY','BUTTON'].includes(e.tagName)||e.disabled||e.closest("form"))throw Error("Not an available local button: "+a.click);e.click();touched.push(a.click)}
return JSON.stringify({touched,visible:document.body.innerText,controls:[...document.querySelectorAll('button,input,summary,textarea,select')].map(e=>[e.tagName,e.id,e.textContent.trim(),!!e.getClientRects().length]),fields:Object.fromEntries([...document.querySelectorAll('input,textarea,select')].map(e=>[e.id,e.value])),checks:Object.entries(a.expect||{}).map(([k,v])=>{const e=one(k),y=e.getAttribute('aria-pressed')??e.value??e.textContent;return [k,v,y,y.includes(v)]})})
})
"""#
@MainActor func run()async throws {
 let observer=Local()
 w.navigationDelegate=observer
 w.loadFileURL(u[0],allowingReadAccessTo:u[0])
 for _ in 0..<150 {try await Task.sleep(nanoseconds:40000000);if !w.isLoading && (w.url != nil){break}}
 let jobs=try JSONSerialization.jsonObject(with:Data(contentsOf:u[1])) as! [[String:Any]]
 var fail=0
 var items="",other="",checked=0
 func esc(_ s:String)->String {s.replacingOccurrences(of:"&",with:"&amp;").replacingOccurrences(of:"<",with:"&lt;").replacingOccurrences(of:">",with:"&gt;")}
 var actions=Set<String>(),seen=Set<String>()
 for (n,s) in plan.enumerated(){
   let path=u[2].appendingPathComponent(String(format:"%02d",n))
   if s.download != nil{observer.dest=path.appendingPathExtension("svg");observer.done=false}
   let a=String(data:try JSONSerialization.data(withJSONObject:jobs[n]),encoding:.utf8)!
   let raw=try await w.evaluateJavaScript(action+"("+a+")") as! String
   var row=try JSONSerialization.jsonObject(with:Data(raw.utf8)) as! [String:Any]
   for k in row["touched"] as! [String] {actions.insert(k)}
   for ctl in row["controls"] as! [[Any]] {let id=ctl[1] as! String;if id != "" {seen.insert("#"+id)}}
   let checks=row["checks"] as! [[Any]]
   var ok=checks.allSatisfy{$0[3] as! Bool}
   if let expected=s.download {
     for _ in 0..<100 {if observer.done{break};try await Task.sleep(nanoseconds:30000000)}
     guard observer.done,let f=observer.dest else{throw Stop("Download not completed at \(n)")}
     let data=try String(contentsOf:f,encoding:.utf8)
     let pass=data.contains(expected)
     row["file"]=f.lastPathComponent;row["expectedText"]=expected;row["found"]=pass
     ok=ok && pass;observer.dest=nil
     let title=esc(s.name ?? "查看下载内容")
     let block="<section><h2>\(title)</h2><p>要找的字　<b>\(esc(expected))</b></p><img src=\"\(f.lastPathComponent)\" alt=\"下载文件预览\"><p class=\"\(pass ? "ok" : "warn")\">\(pass ? "文件含这行字" : "文件里没找到这行字")</p><a href=\"\(f.lastPathComponent)\">打开实际文件 ↗</a>　<a href=\"\(path.lastPathComponent).json\">看输入记录 ↗</a></section>"
     if pass {items+=block}else{items=block+items}
   }
   if s.capture != nil {
     let opt=WKSnapshotConfiguration()
     opt.snapshotWidth=NSNumber(value:1170/Double(win.backingScaleFactor))
     let image=try await w.takeSnapshot(configuration:opt)
     try NSBitmapImageRep(data:image.tiffRepresentation!)!.representation(using:.png,properties:[:])!.write(to:path.appendingPathExtension("png"))
   }
   if !ok{fail+=1}
   let status = !ok ? "需核对" : (s.download != nil || !checks.isEmpty ? "核过" : "已操作")
   if s.download != nil || !checks.isEmpty {checked+=1}
   other+="<li><a href=\"\(path.lastPathComponent).json\">\(path.lastPathComponent) · \(esc(s.name ?? s.click ?? "填入材料"))</a><small>\(status)</small></li>"
   row["pass"]=ok;row["action"]=jobs[n]
   print(n,ok ? "OK" : "CHECK",s.name ?? s.click ?? "")
   try JSONSerialization.data(withJSONObject:row,options:[.prettyPrinted,.sortedKeys]).write(to:path.appendingPathExtension("json"))
 }
 let missing=seen.subtracting(actions).sorted().joined(separator:", ")
 let page="""
 <!DOCTYPE html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src 'self' file:"><title>下载验收记录</title>
 <style>*{box-sizing:border-box}body{font:17px/1.55 system-ui,sans-serif;background:#fff;color:#242328;max-width:540px;margin:0 auto;padding:18px}header{letter-spacing:.06em;font-size:14px}h1{font-size:26px;line-height:1.2;margin:12px 0 5px}h2{font-size:20px;margin:0}b{font-variant-numeric:tabular-nums}section{border-top:2px solid #333;margin-top:15px;padding:14px 0 6px}p{margin:5px 0 10px}img{width:100%;height:auto;border:1px solid #aaa;display:block}a{color:#265371;font-size:15px;text-underline-offset:3px}.warn{color:#a32916;font-weight:bold}.ok{color:#136048;font-weight:bold}li{list-style:none;display:flex;justify-content:space-between;gap:9px;margin:8px 0}ul{padding:0}small{font-size:14px;color:#646263}summary{cursor:pointer}</style>
 <header>本地验收记录　 /　 WebKit</header><h1>\(plan.count) 步操作，\(fail) 处待核对</h1><small>其中 \(checked) 步设了检查条件。请再看成品。</small>\(items)
 <details><summary>逐步记录和未覆盖项</summary><ul>\(other)</ul>有 ID 但没按 ID 操作过的控件　\(esc(missing.isEmpty ? "未发现" : missing))。没有 ID 的控件需另核。仅核明示条件，未判断全部路径。</details></html>
 """
 try page.write(to:u[2].appendingPathComponent("report.html"),atomically:true,encoding:.utf8)
 print("steps",plan.count,"review",fail)
 if fail>0{exit(1)}
}
Task{@MainActor in do{try await run();exit(0)}catch{print("INCOMPLETE",error);exit(2)}}
app.run()
