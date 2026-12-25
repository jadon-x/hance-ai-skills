import Foundation
import Vision
import ImageIO
for key in CommandLine.arguments.dropFirst() {
 let u=URL(fileURLWithPath:key)
 let src=CGImageSourceCreateWithURL(u as CFURL,nil)!
 let im=CGImageSourceCreateImageAtIndex(src,0,nil)!
 let req=VNRecognizeTextRequest()
 req.recognitionLanguages=["en-US"]
 req.usesLanguageCorrection=false
 req.recognitionLevel = .accurate
 req.minimumTextHeight=0.008
 try VNImageRequestHandler(cgImage:im).perform([req])
 let rr=(req.results ?? []).compactMap{$0.topCandidates(1).first}.map{[$0.string,String($0.confidence)]}
 let j=try JSONSerialization.data(withJSONObject:["name":u.lastPathComponent,"width":im.width,"height":im.height,"read":rr])
 print(String(decoding:j,as:UTF8.self))
}
