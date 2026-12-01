// pt_video.swift — lecture d'une vidéo avec AVFoundation (macOS, aucun autre outil requis).
//
// Compiler :  swiftc -O pt_video.swift -o pt_video
//
//   pt_video info  <video>
//       -> largeur hauteur durée_s images_par_seconde
//   pt_video frame <video> <temps_s>[,<temps_s>...] <préfixe>
//       -> <préfixe>.png (pour regarder l'image) et <préfixe>.rgb (pixels bruts RGB, pour calibrate.py)
//          avec plusieurs instants : <préfixe>_<temps>.png / .rgb pour chacun
//   pt_video crop  <video> <temps_s> <x,y,largeur,hauteur> <zoom> <sortie.png>
//       -> une zone de l'image agrandie (lire une partition affichée, un repère d'octave, un texte)
//   pt_video rows  <video> <dossier> <y1,y2,y3> [<début_s> <fin_s>]
//       -> <dossier>/rows.bin  : pour chaque image, les lignes de pixels y1,y2,y3 (RGB, 3 octets par pixel)
//          <dossier>/times.txt : "# largeur hauteur y1,y2,y3" puis l'horodatage de chaque image
//          début/fin limitent la lecture à une partie de la vidéo (les horodatages restent ceux de la vidéo)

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

func imageAt(_ t: Double) -> CGImage {
  let g = AVAssetImageGenerator(asset: asset)
  g.requestedTimeToleranceBefore = .zero; g.requestedTimeToleranceAfter = .zero
  g.appliesPreferredTrackTransform = true
  guard let img = try? g.copyCGImage(at: CMTime(seconds: t, preferredTimescale: 600), actualTime: nil) else { fail("image illisible à \(t) s") }
  return img
}

switch a[1] {
case "info":
  let s = track.naturalSize.applying(track.preferredTransform)
  // Durée : nombre d'images (comptées sans décoder) / cadence. L'en-tête du fichier est faux sur certains
  // MP4 téléchargés, qui annoncent le double de la durée réelle.
  var count = 0
  if let reader = try? AVAssetReader(asset: asset) {
    let out = AVAssetReaderTrackOutput(track: track, outputSettings: nil)
    reader.add(out); reader.startReading()
    while let sb = out.copyNextSampleBuffer() {
      if CMSampleBufferGetNumSamples(sb) > 0 { count += CMSampleBufferGetNumSamples(sb) }
    }
  }
  let fps = Double(track.nominalFrameRate)
  print(Int(abs(s.width)), Int(abs(s.height)), count > 0 && fps > 0 ? Double(count) / fps : asset.duration.seconds, track.nominalFrameRate)

case "frame":
  guard a.count >= 5 else { fail("usage: pt_video frame <video> <temps_s>[,<temps_s>...] <préfixe>") }
  let ts = a[3].split(separator: ",").compactMap { Double($0) }
  guard !ts.isEmpty else { fail("instant illisible : \(a[3])") }
  for t in ts {
    let img = imageAt(t)
    let prefix = ts.count == 1 ? a[4] : a[4] + "_" + String(format: "%g", t)
    let png = NSBitmapImageRep(cgImage: img).representation(using: .png, properties: [:])!
    try! png.write(to: URL(fileURLWithPath: prefix + ".png"))
    let (d, w, h) = rgb(img)
    try! d.write(to: URL(fileURLWithPath: prefix + ".rgb"))
    print(prefix + ".png", w, h)
  }

case "crop":
  guard a.count >= 7, let t = Double(a[3]), let zoom = Double(a[5]) else { fail("usage: pt_video crop <video> <temps_s> <x,y,largeur,hauteur> <zoom> <sortie.png>") }
  let r = a[4].split(separator: ",").compactMap { Int($0) }
  guard r.count == 4, let part = imageAt(t).cropping(to: CGRect(x: r[0], y: r[1], width: r[2], height: r[3])) else { fail("zone invalide : \(a[4])") }
  let w = Int(Double(part.width) * zoom), h = Int(Double(part.height) * zoom)
  let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0,
                      space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
  ctx.interpolationQuality = .high
  ctx.draw(part, in: CGRect(x: 0, y: 0, width: w, height: h))
  let png = NSBitmapImageRep(cgImage: ctx.makeImage()!).representation(using: .png, properties: [:])!
  try! png.write(to: URL(fileURLWithPath: a[6]))
  print(a[6], w, h)

case "rows":
  guard a.count >= 5 else { fail("usage: pt_video rows <video> <dossier> <y1,y2,y3> [<début_s> <fin_s>]") }
  let rows = a[4].split(separator: ",").compactMap { Int($0) }
  let reader = try! AVAssetReader(asset: asset)
  if a.count >= 7, let t1 = Double(a[5]), let t2 = Double(a[6]), t2 > t1 {
    reader.timeRange = CMTimeRange(start: CMTime(seconds: t1, preferredTimescale: 600), duration: CMTime(seconds: t2 - t1, preferredTimescale: 600))
  }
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
