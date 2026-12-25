import SwiftUI
import SceneKit

enum Angle: String, CaseIterable {
    case front = "Front", side = "Side", back = "Back", head = "Head", profile = "Profile"
}

final class CharacterView: SCNView {
    private(set) var manuallyFramed = false
    private var target = SIMD3<Float>.zero
    private var yaw: Float = 0
    private var pitch: Float = 0
    private var dragStart: NSPoint?

    func frameCharacter(angle: Angle, height: Double, head: Double) {
        manuallyFramed = false
        let close = angle == .head || angle == .profile
        target = SIMD3(0, Float(close ? height - head * 0.55 : height / 2), 0)
        pitch = 0
        yaw = angle == .side || angle == .profile ? .pi / 2 : angle == .back ? .pi : 0
        pointOfView?.camera?.orthographicScale = close ? head * 0.82 : height * 0.58
        updateCamera()
    }

    private func updateCamera() {
        guard let camera = pointOfView else { return }
        camera.simdEulerAngles = SIMD3(pitch, yaw, 0)
        camera.simdPosition = target - camera.simdWorldFront * 4
    }

    override func mouseDown(with event: NSEvent) {
        dragStart = event.locationInWindow
    }

    override func mouseDragged(with event: NSEvent) {
        guard let previous = dragStart else { return }
        let point = event.locationInWindow
        dragStart = point
        manuallyFramed = true
        yaw -= Float(point.x - previous.x) * 0.008
        pitch = min(1.56, max(-1.56, pitch + Float(point.y - previous.y) * 0.008))
        updateCamera()
    }

    override func mouseUp(with event: NSEvent) { dragStart = nil }

    override func rightMouseDown(with event: NSEvent) {
        dragStart = event.locationInWindow
    }

    override func rightMouseDragged(with event: NSEvent) {
        guard let previous = dragStart, let camera = pointOfView?.camera else { return }
        let point = event.locationInWindow
        dragStart = point
        translate(x: previous.x - point.x, y: previous.y - point.y, scale: camera.orthographicScale)
    }

    override func rightMouseUp(with event: NSEvent) { dragStart = nil }

    private func translate(x: CGFloat, y: CGFloat, scale: Double) {
        guard let camera = pointOfView, bounds.height > 0 else { return }
        manuallyFramed = true
        let units = Float(2 * scale / bounds.height)
        target += (camera.simdWorldRight * Float(x) + camera.simdWorldUp * Float(y)) * units
        updateCamera()
    }

    private func zoom(by factor: Double, at point: NSPoint) {
        guard let camera = pointOfView?.camera else { return }
        let old = camera.orthographicScale
        let new = min(4, max(0.025, old * factor))
        camera.orthographicScale = new
        let cursor = convert(point, from: nil)
        translate(x: cursor.x - bounds.midX, y: cursor.y - bounds.midY, scale: old - new)
    }

    override func scrollWheel(with event: NSEvent) {
        let speed = event.hasPreciseScrollingDeltas ? 0.006 : 0.12
        zoom(by: exp(-event.scrollingDeltaY * speed), at: event.locationInWindow)
    }

    override func magnify(with event: NSEvent) {
        zoom(by: exp(-event.magnification), at: event.locationInWindow)
    }
}

struct Viewport: NSViewRepresentable {
    let geometry: SCNGeometry
    let height: Double
    let head: Double
    let angle: Angle
    let reset: Int
    var wireframe = false

    final class Coordinator {
        let model = SCNNode()
        let camera = SCNNode()
        var angle: Angle?
        var reset = -1
        var height = 0.0
        var head = 0.0
    }

    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeNSView(context: Context) -> CharacterView {
        let view = CharacterView(frame: .zero, options: [SCNView.Option.preferredRenderingAPI.rawValue: SCNRenderingAPI.metal.rawValue])
        let scene = SCNScene()
        let rig = context.coordinator
        rig.model.eulerAngles.x = -.pi / 2
        scene.rootNode.addChildNode(rig.model)
        rig.camera.camera = SCNCamera()
        rig.camera.camera?.usesOrthographicProjection = true
        rig.camera.camera?.zNear = 0.01
        scene.rootNode.addChildNode(rig.camera)
        for (kind, power, position) in [
            (SCNLight.LightType.ambient, 480.0, SCNVector3Zero),
            (.directional, 850, SCNVector3(-3, 5, 4)),
            (.directional, 550, SCNVector3(2, 3, -3))
        ] {
            let node = SCNNode()
            node.light = SCNLight()
            node.light?.type = kind
            node.light?.intensity = power
            node.position = position
            if kind == .directional { node.look(at: SCNVector3Zero) }
            scene.rootNode.addChildNode(node)
        }
        view.scene = scene
        view.pointOfView = rig.camera
        view.backgroundColor = .windowBackgroundColor
        view.antialiasingMode = .multisampling4X
        return view
    }

    func updateNSView(_ view: CharacterView, context: Context) {
        let rig = context.coordinator
        geometry.firstMaterial?.fillMode = wireframe ? .lines : .fill
        if rig.model.geometry !== geometry { rig.model.geometry = geometry }
        let close = angle == .head || angle == .profile
        let resized = abs(height - rig.height) > 0.001 || (close && abs(head - rig.head) > 0.001)
        guard rig.angle != angle || rig.reset != reset || (resized && !view.manuallyFramed) else { return }
        rig.angle = angle
        rig.reset = reset
        rig.height = height
        rig.head = head
        view.frameCharacter(angle: angle, height: height, head: head)
    }
}
