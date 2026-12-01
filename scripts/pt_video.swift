// pt_video.swift — lecture d'une vidéo avec AVFoundation (macOS, aucun autre outil requis).
//
// Compiler :  swiftc -O pt_video.swift -o pt_video
//
//   pt_video info  <video>
//       -> largeur hauteur durée_s images_par_seconde
//   pt_video frame <video> <temps_s> <préfixe>
//       -> <préfixe>.png (pour regarder l'image) et <préfixe>.rgb (pixels bruts RGB, pour calibrate.py)
//   pt_video rows  <video> <dossier> <y1,y2,y3>
//       -> <dossier>/rows.bin  : pour chaque image, les lignes de pixels y1,y2,y3 (RGB, 3 octets par pixel)
//          <dossier>/times.txt : "# largeur hauteur y1,y2,y3" puis l'horodatage de chaque image

import AVFoundation
import AppKit

let a = CommandLine.arguments
func fail(_ m: String) -> Never { FileHandle.standardError.write((m + "\n").data(using: .utf8)!); exit(1) }
guard a.count >= 3 else { fail("usage: pt_video info|frame|rows <video> ...") }
let asset = AVURLAsset(url: URL(fileURLWithPath: a[2]))
guard let track = asset.tracks(withMediaType: .video).first else { fail("aucune piste vidéo dans \(a[2])") }

func rgb(_ img: CGImage) -> (Data, Int, Int) {
  let w = img.width, h = img.height
  var buf = [UInt8](repeating: 0, count: w * h * 4)
  let ctx = CGContext(data: &buf, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                      space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
  ctx.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h))
  var d = Data(capacity: w * h * 3)
  for i in 0..<(w * h) { d.append(buf[i * 4]); d.append(buf[i * 4 + 1]); d.append(buf[i * 4 + 2]) }
  return (d, w, h)
}

switch a[1] {
case "info":
  let s = track.naturalSize.applying(track.preferredTransform)
  print(Int(abs(s.width)), Int(abs(s.height)), asset.duration.seconds, track.nominalFrameRate)

case "frame":
  guard a.count >= 5, let t = Double(a[3]) else { fail("usage: pt_video frame <video> <temps_s> <préfixe>") }
  let g = AVAssetImageGenerator(asset: asset)
  g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
  g.appliesPreferredTrackTransform = true
  guard let img = try? g.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) else { fail("image illisible à \(t) s") }
  let png = NSBitmapImageRep(cgImage: img).representation(using: .png, properties: [:])!
  try! png.write(to: URL(fileURLWithPath: a[4] + ".png"))
  let (d, w, h) = rgb(img)
  try! d.write(to: URL(fileURLWithPath: a[4] + ".rgb"))
  print(w, h)

case "rows":
  guard a.count >= 5 else { fail("usage: pt_video rows <video> <dossier> <y1,y2,y3>") }
  let rows = a[4].split(separator: ",").compactMap { Int($0) }
  let reader = try! AVAssetReader(asset: asset)
  let out = AVAssetReaderTrackOutput(track: track, outputSettings: [kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32BGRA])
  reader.add(out); reader.startReading()
  let binPath = a[3] + "/rows.bin"
  FileManager.default.createFile(atPath: binPath, contents: nil)
  guard let fh = FileHandle(forWritingAtPath: binPath) else { fail("impossible d'écrire \(binPath)") }
  var times = "", n = 0
  while let sb = out.copyNextSampleBuffer() {
    guard let pb = CMSampleBufferGetImageBuffer(sb) else { continue }
    CVPixelBufferLockBaseAddress(pb, .readOnly)
    let w = CVPixelBufferGetWidth(pb), h = CVPixelBufferGetHeight(pb), bpr = CVPixelBufferGetBytesPerRow(pb)
    let base = CVPixelBufferGetBaseAddress(pb)!.assumingMemoryBound(to: UInt8.self)
    if n == 0 {
      if let bad = rows.first(where: { $0 < 0 || $0 >= h }) { fail("ligne \(bad) hors de l'image (hauteur \(h))") }
      times += "# \(w) \(h) \(a[4])\n"
    }
    var d = Data(capacity: rows.count * w * 3)
    for y in rows { for x in 0..<w { let p = base + y * bpr + x * 4; d.append(p[2]); d.append(p[1]); d.append(p[0]) } }
    fh.write(d)
    CVPixelBufferUnlockBaseAddress(pb, .readOnly)
    times += "\(CMSampleBufferGetPresentationTimeStamp(sb).seconds)\n"; n += 1
  }
  try! times.write(toFile: a[3] + "/times.txt", atomically: true, encoding: .utf8)
  print(n, "images")

default:
  fail("commande inconnue : \(a[1])")
}
