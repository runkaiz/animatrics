import SwiftUI
import SceneKit
import UniformTypeIdentifiers

@MainActor
final class AppDelegate: NSObject, NSApplicationDelegate {
    let engine = Engine()

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }

    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        Task {
            await engine.stop()
            sender.reply(toApplicationShouldTerminate: true)
        }
        return .terminateLater
    }
}

@main
struct Animatrics: App {
    @NSApplicationDelegateAdaptor(AppDelegate.self) var delegate

    var body: some Scene {
        Window("Animatrics", id: "studio") {
            Studio(engine: delegate.engine)
                .frame(minWidth: 980, minHeight: 600)
        }
        .defaultSize(width: 1240, height: 780)
    }
}

struct Studio: View {
    let engine: Engine
    @State private var catalog: Catalog?
    @State private var document: CharacterFile?
    @State private var rendering = false
    @State private var geometry: SCNGeometry?
    @State private var header: Frame.Header?
    @State private var angle = Angle.front
    @State private var reset = 0
    @State private var group = "Linked"
    @State private var lod = 0
    @State private var wireframe = false
    @State private var report: Report?
    @State private var busy = false
    @State private var failure: String?
    @State private var status = "Opening character…"

    var body: some View {
        NavigationSplitView {
            ControlSidebar(selection: $group)
                .navigationSplitViewColumnWidth(min: 185, ideal: 215, max: 270)
        } detail: {
            editor
        }
        .navigationSplitViewStyle(.balanced)
    }

    private var editor: some View {
        HStack(spacing: 0) {
            VStack(spacing: 0) {
                if let geometry, let header {
                    Viewport(geometry: geometry, height: header.height, head: header.head,
                             angle: angle, reset: reset, wireframe: wireframe)
                    Divider()
                    HStack {
                        Text(String(format: "%.1f cm    ·    %.2f heads", header.height * 100,
                                    header.height / header.head)).monospacedDigit()
                        Spacer()
                        Text(status).lineLimit(1)
                    }.font(.callout).foregroundStyle(.secondary).padding(12)
                } else if failure == nil {
                    ProgressView(status).frame(maxWidth: .infinity, maxHeight: .infinity)
                } else {
                    ContentUnavailableView("Character unavailable", systemImage: "exclamationmark.triangle")
                }
            }.frame(maxWidth: .infinity, maxHeight: .infinity)
            Divider()
            if let catalog, let file = Binding($document) {
                Inspector(catalog: catalog, file: file, group: $group, angle: $angle, apply: applyLinks)
                    .frame(width: 325).disabled(busy)
            }
        }
        .toolbar {
            ToolbarItemGroup {
                Button("Open Settings", systemImage: "folder", action: openSettings)
                    .keyboardShortcut("o")
                Button("Save Settings", systemImage: "square.and.arrow.down") { save("json") }
                    .keyboardShortcut("s")
                Picker("View", selection: $angle) {
                    ForEach(Angle.allCases, id: \.self) { Text($0.rawValue) }
                }.pickerStyle(.segmented).labelsHidden().fixedSize()
                Button("Recenter", systemImage: "scope") { reset += 1 }
                Menu("Inspect", systemImage: "ruler") {
                    Toggle("Wireframe", isOn: $wireframe)
                    Button("Check Measurements…") { measure() }
                }
                Menu("Export", systemImage: "square.and.arrow.up") {
                    Button("Export GLB…") { save("glb") }
                    Picker("Body detail", selection: $lod) {
                        Text("Full").tag(0)
                        Text("Medium").tag(1)
                        Text("Low").tag(2)
                    }
                    Button("Save Blender Copy…") { save("blend") }
                }
            }
        }
        .disabled(busy || document == nil)
        .sheet(isPresented: Binding(get: { report != nil }, set: { _ in report = nil })) {
            if let report {
                VStack(alignment: .leading, spacing: 14) {
                    Text(report.ok ? "Model checks passed" : report.errors.joined(separator: ", "))
                        .font(.headline)
                    ForEach(report.measurements.keys.sorted(), id: \.self) { key in
                        LabeledContent(key) {
                            Text(report.measurements[key]!, format: .number.precision(.fractionLength(0...4)))
                                .monospacedDigit()
                        }
                    }
                    Button("Done") { self.report = nil }.keyboardShortcut(.defaultAction)
                }.frame(width: 300).padding(24)
            }
        }
        .alert("Animatrics", isPresented: Binding(get: { failure != nil }, set: { _ in failure = nil })) {
            Button("OK") {}
        } message: { Text(failure ?? "") }
        .task {
            do {
                let result = try await engine.start()
                catalog = result
                document = result.initial
            } catch { failure = error.localizedDescription }
        }
        .onChange(of: document) { _, _ in refresh() }
    }

    // Present completed frames even during drags, then sample the newest edit.
    private func refresh() {
        guard !rendering else { return }
        rendering = true
        Task { @MainActor in
            defer { rendering = false }
            while let requested = document {
                do {
                    let frame = try await engine.preview(requested)
                    geometry = frame.geometry()
                    header = frame.header
                    status = "Drag to orbit · Right-drag to pan · Scroll to zoom"
                } catch {
                    if requested == document { failure = error.localizedDescription }
                }
                if requested == document { break }
            }
        }
    }

    private func measure() {
        guard let document else { return }
        busy = true
        Task {
            defer { busy = false }
            do { report = try await engine.measure(document) }
            catch { failure = error.localizedDescription }
        }
    }

    private func applyLinks() {
        guard let document else { return }
        busy = true
        Task {
            defer { busy = false }
            do { self.document = try await engine.apply(document) }
            catch { failure = error.localizedDescription }
        }
    }

    private func openSettings() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.json]
        guard panel.runModal() == .OK, let url = panel.url else { return }
        busy = true
        Task {
            defer { busy = false }
            do {
                document = try await engine.validate(Data(contentsOf: url))
            } catch { failure = error.localizedDescription }
        }
    }

    private func save(_ format: String) {
        guard let document else { return }
        let panel = NSSavePanel()
        panel.nameFieldStringValue = "Animatrics." + format
        if let type = UTType(filenameExtension: format) { panel.allowedContentTypes = [type] }
        guard panel.runModal() == .OK, let url = panel.url else { return }
        busy = true
        status = "Saving…"
        Task {
            defer { busy = false }
            do {
                try await engine.export(document, format: format, lod: lod, to: url)
                status = "Saved " + url.lastPathComponent
            } catch {
                status = "Save failed"
                failure = error.localizedDescription
            }
        }
    }
}
