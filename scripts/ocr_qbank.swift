// Local macOS Vision OCR. Usage: ocr_qbank manifest.json cache-directory
import Foundation
import Vision
import AppKit

struct Line: Codable {
    let text: String
    let confidence: Float
    let x: Double
    let y: Double
    let width: Double
    let height: Double
}
struct Page: Codable {
    let source: String
    let lines: [Line]
}
let args = CommandLine.arguments
guard args.count >= 3 else { fatalError("Usage: ocr_qbank manifest.json cache-directory [start] [stride]") }
let files = try JSONDecoder().decode([String].self, from: Data(contentsOf: URL(fileURLWithPath: args[1])))
try FileManager.default.createDirectory(atPath: args[2], withIntermediateDirectories: true)
let start = args.count > 3 ? Int(args[3])! : 0
let step = args.count > 4 ? Int(args[4])! : 1
var completed = 0
for index in stride(from: start, to: files.count, by: step) {
    let file = files[index]
    let target = URL(fileURLWithPath: args[2]).appendingPathComponent(String(index) + ".json")
    if FileManager.default.fileExists(atPath: target.path) { continue }
    do {
        try autoreleasepool {
            let request = VNRecognizeTextRequest()
            request.recognitionLevel = .accurate
            request.usesLanguageCorrection = false
            request.recognitionLanguages = ["en-US"]
            let handler = VNImageRequestHandler(url: URL(fileURLWithPath: file))
            try handler.perform([request])
            let lines = (request.results ?? []).compactMap { observation -> Line? in
                guard let candidate = observation.topCandidates(1).first else { return nil }
                let b = observation.boundingBox
                return Line(text: candidate.string, confidence: candidate.confidence,
                    x: Double(b.minX) * 1280, y: (1 - Double(b.maxY)) * 720,
                    width: Double(b.width) * 1280, height: Double(b.height) * 720)
            }
            let page = Page(source: file, lines: lines)
            try JSONEncoder().encode(page).write(to: target, options: .atomic)
        }
    } catch {
        fputs("OCR failed: \(file): \(error)\n", stderr)
        exit(1)
    }
    completed += 1
    if completed % 50 == 0 || index + step >= files.count {
        print("OCR worker \(start): \(completed) pages; index \(index + 1)/\(files.count)")
        fflush(stdout)
    }
}
