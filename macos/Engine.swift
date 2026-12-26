import Foundation
import SceneKit
import Metal

typealias Controls = [String: Double]

struct CharacterFile: Codable, Equatable {
    struct Appearance: Codable, Equatable {
        var skin, iris, brows, ink, blush, finish: String
        var blushAmount, outline: Double
    }
    let version: Int
    var controls: Controls
    var appearance: Appearance
    var visibility: [String: Bool]
}

struct Catalog: Decodable {
    struct Field: Decodable {
        let label, group: String
        let min, max, step: Double
    }
    let fields: [String: Field]
    let initial: CharacterFile
    let faceParts: [String: [String: Controls]]
    let expressions, faces: [String: Controls]
}

struct EngineError: LocalizedError, Decodable {
    let error: String
    var errorDescription: String? { error }
}

struct Report: Decodable {
    let ok: Bool
    let errors: [String]
    let measurements: [String: Double]
}

struct Frame {
    struct Header: Decodable {
        let count, revision: Int
        let height, head: Double
    }

    final class Surface {
        let revision: Int
        let colors: SCNGeometrySource
        let faces: SCNGeometryElement

        init(header: Header, directory: URL) throws {
            let rgba = try Data(contentsOf: directory.appendingPathComponent("colors"))
            let indices = try Data(contentsOf: directory.appendingPathComponent("indices"))
            guard rgba.count == header.count * 16, !indices.isEmpty, indices.count.isMultiple(of: 12) else {
                throw EngineError(error: "Incomplete character surface.")
            }
            revision = header.revision
            colors = SCNGeometrySource(data: rgba, semantic: .color, vectorCount: header.count,
                usesFloatComponents: true, componentsPerVector: 4, bytesPerComponent: 4,
                dataOffset: 0, dataStride: 16)
            faces = SCNGeometryElement(data: indices, primitiveType: .triangles,
                                       primitiveCount: indices.count / 12, bytesPerIndex: 4)
        }
    }

    let header: Header
    let surface: Surface
    let vertices: MTLBuffer

    func geometry() -> SCNGeometry {
        func source(_ semantic: SCNGeometrySource.Semantic, offset: Int) -> SCNGeometrySource {
            SCNGeometrySource(buffer: vertices, vertexFormat: .float3, semantic: semantic,
                              vertexCount: header.count, dataOffset: offset, dataStride: 12)
        }
        let mesh = SCNGeometry(sources: [source(.vertex, offset: 0),
                                         source(.normal, offset: header.count * 12), surface.colors],
                               elements: [surface.faces])
        // SceneKit cannot infer bounds from Metal buffers. The rig is in meters, Z up.
        mesh.boundingBox = (SCNVector3(-2, -2, -0.5), SCNVector3(2, 2, 3))
        let material = SCNMaterial()
        material.lightingModel = .lambert
        material.isDoubleSided = true
        mesh.materials = [material]
        return mesh
    }
}

// Serialize requests so a preview never overwrites an export or another frame.
actor Engine {
    private let device = MTLCreateSystemDefaultDevice()
    private var surface: Frame.Surface?
    private let process = Process()
    private let input = Pipe()
    private let output = Pipe()
    private let work = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)

    func start(bundle: URL = Bundle.main.bundleURL) throws -> Catalog {
        try FileManager.default.createDirectory(at: work, withIntermediateDirectories: false,
                                                attributes: [.posixPermissions: 0o700])
        let contents = bundle.appendingPathComponent("Contents")
        let script = contents.appendingPathComponent("Resources/native/worker.py")
        process.executableURL = contents.appendingPathComponent("Helpers/Blender.app/Contents/MacOS/Blender")
        process.currentDirectoryURL = work
        process.environment = ["PATH": "/usr/bin:/bin", "HOME": work.path, "TMPDIR": work.path,
                               "BLENDER_USER_RESOURCES": work.path, "PYTHONDONTWRITEBYTECODE": "1"]
        process.arguments = ["-b", "--factory-startup", "-Y", "--offline-mode",
                             "--python-exit-code", "1", "-P", script.path, "--", work.path]
        process.standardInput = input
        process.standardOutput = output
        process.terminationHandler = { [work] _ in try? FileManager.default.removeItem(at: work) }
        try process.run()
        return try request("start")
    }

    func stop() {
        try? input.fileHandleForWriting.close()
        if process.isRunning { process.terminate() }
        if process.processIdentifier > 0 { process.waitUntilExit() }
        try? FileManager.default.removeItem(at: work)
    }

    private func request<T: Decodable>(_ action: String, document: Data? = nil, lod: Int = 0) throws -> T {
        guard process.isRunning else { throw EngineError(error: "Reopen Animatrics to restart Blender.") }
        var packet: [String: Any] = ["action": action, "lod": lod]
        if let document { packet["document"] = try JSONSerialization.jsonObject(with: document) }
        try input.fileHandleForWriting.write(contentsOf: JSONSerialization.data(withJSONObject: packet) + [10])
        var log = Data()
        let marker = Data("\nANIMATRICS_READY\n".utf8)
        while log.range(of: marker) == nil {
            let chunk = output.fileHandleForReading.availableData
            guard !chunk.isEmpty else {
                throw EngineError(error: "Blender stopped. " + String(decoding: log.suffix(500), as: UTF8.self))
            }
            log.append(chunk)
        }
        let reply = try Data(contentsOf: work.appendingPathComponent("reply.json"))
        let decoder = JSONDecoder()
        if let failure = try? decoder.decode(EngineError.self, from: reply) { throw failure }
        return try decoder.decode(T.self, from: reply)
    }

    func validate(_ data: Data) throws -> CharacterFile {
        try request("validate", document: data)
    }

    func measure(_ file: CharacterFile) throws -> Report {
        try request("measure", document: JSONEncoder().encode(file))
    }

    func apply(_ file: CharacterFile) throws -> CharacterFile {
        try request("apply", document: JSONEncoder().encode(file))
    }

    func preview(_ file: CharacterFile) throws -> Frame {
        try Task.checkCancellation()
        let header: Frame.Header = try request("preview", document: JSONEncoder().encode(file))
        if surface?.revision != header.revision {
            surface = try Frame.Surface(header: header, directory: work)
        }
        let size = header.count * 24
        guard let surface, size > 0,
              let vertices = device?.makeBuffer(length: size, options: .storageModeShared) else {
            throw EngineError(error: "Unable to allocate the Metal preview buffer.")
        }
        // Read directly into shared GPU memory. Each submitted frame owns its buffer.
        let mesh = try FileHandle(forReadingFrom: work.appendingPathComponent("mesh"))
        defer { try? mesh.close() }
        var offset = 0
        while offset < size {
            let n = read(mesh.fileDescriptor, vertices.contents() + offset, size - offset)
            guard n > 0 else { throw EngineError(error: "Incomplete character mesh.") }
            offset += n
        }
        return Frame(header: header, surface: surface, vertices: vertices)
    }

    func export(_ file: CharacterFile, format: String, lod: Int, to url: URL) throws {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
        let data = try encoder.encode(file)
        if format == "json" {
            try data.write(to: url, options: .atomic)
        } else {
            let _: [String: String] = try request(format, document: data, lod: lod)
            try Data(contentsOf: work.appendingPathComponent("character." + format)).write(to: url, options: .atomic)
        }
    }
}
