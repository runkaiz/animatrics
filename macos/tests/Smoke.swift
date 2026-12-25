import Foundation
import SceneKit

@main
struct Smoke {
    // Sample the sides of the default 170 cm rig below the jaw in Blender space.
    static func neckWidth(_ frame: Frame, at height: Float) -> Float {
        let positions = frame.vertices.contents().assumingMemoryBound(to: Float.self)
        var left = Float.infinity
        var right = -Float.infinity
        for i in stride(from: 0, to: frame.header.count * 3, by: 3) {
            guard abs(positions[i + 2] - height) < 0.003,
                  (0.010...0.070).contains(positions[i + 1]) else { continue }
            left = min(left, positions[i])
            right = max(right, positions[i])
        }
        precondition(right > left, "Missing neck cross section")
        return right - left
    }

    static func main() async throws {
        let engine = Engine()
        do {
            let bundle = URL(fileURLWithPath: CommandLine.arguments[1])
            let catalog = try await engine.start(bundle: bundle)
            var file = catalog.initial
            let groups = Set(ControlSidebar.sections.flatMap { $0.1 })
            for (key, field) in catalog.fields {
                precondition(groups.contains(ControlSidebar.group(for: key, field: field)), key)
            }
            precondition(ControlSidebar.group(for: "neck", field: catalog.fields["neck"]!) == "Neck and shoulders")
            let report = try await engine.measure(file)
            precondition(report.ok)
            var linked = file
            linked.controls["build"] = 0.5
            let applied = try await engine.apply(linked)
            precondition(applied.controls["build"] == 0 && applied.controls["waist"] != file.controls["waist"])
            let first = try await engine.preview(file)
            let mesh = first.geometry()
            precondition(mesh.sources(for: .vertex).first?.vectorCount == first.header.count)
            precondition(abs(first.header.height - 1.7) < 0.001)
            var edited = file
            edited.controls["neck"] = 0.35
            let neck = try await engine.preview(edited)
            precondition(neck.surface === first.surface)
            precondition(memcmp(first.vertices.contents(), neck.vertices.contents(), first.header.count * 12) != 0)
            edited.appearance.skin = "#b37f60"
            let painted = try await engine.preview(edited)
            precondition(painted.surface !== neck.surface)
            edited.controls["show_genitals"] = 1
            var previous = painted
            for index in 0...3 {
                edited.controls["male_anatomy"] = Double(index)
                let variant = try await engine.preview(edited)
                precondition(variant.surface !== previous.surface)
                previous = variant
                for nipples in [0.0, 1.0] {
                    var shape = edited
                    shape.controls["show_nipples"] = nipples
                    var previousWidths: [Float] = []
                    for thickness in [-1.0, 0.0, 1.0] {
                        shape.controls["neck"] = thickness
                        let preview = try await engine.preview(shape)
                        let widths = [Float(1.405), 1.418].map { neckWidth(preview, at: $0) }
                        for (old, new) in zip(previousWidths, widths) {
                            precondition(new > old + 0.010, "Insufficient middle or upper neck response")
                        }
                        previousWidths = widths
                        let measurements = try await engine.measure(shape)
                        precondition(measurements.ok, "Neck adjustment opened the head seam")
                    }
                }
            }
            file.controls["height"] = 165
            file.visibility["ears"] = false
            file.controls.merge(catalog.expressions["Smile"]!) { _, new in new }
            let second = try await engine.preview(file)
            precondition(second.header.count < first.header.count && abs(second.header.height - 1.65) < 0.001)
            for format in ["json", "glb", "blend"] {
                let url = bundle.deletingLastPathComponent().appendingPathComponent("test." + format)
                try await engine.export(file, format: format, lod: 0, to: url)
                let data = try Data(contentsOf: url)
                precondition(!data.isEmpty)
                if format == "json" {
                    let restored = try await engine.validate(data)
                    precondition(restored == file)
                }
                if format == "glb" { precondition(data.prefix(4) == Data("glTF".utf8)) }
                print("Verified \(format) · \(data.count) bytes")
            }
            print("Verified \(catalog.fields.count) controls in catalog and live mesh updates")
        } catch {
            await engine.stop()
            FileHandle.standardError.write(Data((error.localizedDescription + "\n").utf8))
            exit(1)
        }
        await engine.stop()
    }
}
