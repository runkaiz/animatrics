import AppKit
import SceneKit

@main
struct CameraTest {
    @MainActor static func main() {
        _ = NSApplication.shared
        let view = CharacterView(frame: NSRect(x: 0, y: 0, width: 600, height: 500), options: nil)
        view.scene = SCNScene()
        let node = SCNNode()
        let camera = SCNCamera()
        camera.usesOrthographicProjection = true
        node.camera = camera
        view.scene!.rootNode.addChildNode(node)
        view.pointOfView = node

        func mouse(_ type: NSEvent.EventType, _ x: CGFloat, _ y: CGFloat) -> NSEvent {
            NSEvent.mouseEvent(with: type, location: NSPoint(x: x, y: y), modifierFlags: [],
                timestamp: 0, windowNumber: 0, context: nil, eventNumber: 0, clickCount: 1, pressure: 1)!
        }
        func scroll(_ delta: Int32) {
            let event = CGEvent(scrollWheelEvent2Source: nil, units: .line, wheelCount: 1,
                                wheel1: delta, wheel2: 0, wheel3: 0)!
            event.flags = []
            view.scrollWheel(with: NSEvent(cgEvent: event)!)
        }

        for angle in Angle.allCases {
            view.frameCharacter(angle: angle, height: 1.7, head: 0.3)
            let initial = node.simdPosition
            let scale = camera.orthographicScale
            view.rightMouseDown(with: mouse(.rightMouseDown, 100, 100))
            view.rightMouseDragged(with: mouse(.rightMouseDragged, 160, 125))
            view.rightMouseUp(with: mouse(.rightMouseUp, 160, 125))
            let motion = node.simdPosition - initial
            let units = Float(scale * 2 / 500)
            precondition(abs(simd_dot(motion, node.simdWorldRight) / units + 60) < 0.01)
            precondition(abs(simd_dot(motion, node.simdWorldUp) / units + 25) < 0.01)
            scroll(1)
            precondition(camera.orthographicScale < scale)
            scroll(-1)
            precondition(abs(camera.orthographicScale - scale) < 0.0001)
            let front = node.simdWorldFront
            view.mouseDown(with: mouse(.leftMouseDown, 0, 0))
            view.mouseDragged(with: mouse(.leftMouseDragged, 80, 60))
            view.mouseUp(with: mouse(.leftMouseUp, 80, 60))
            precondition(simd_distance(front, node.simdWorldFront) > 0.1)
            view.frameCharacter(angle: angle, height: 1.7, head: 0.3)
            precondition(simd_distance(node.simdPosition, initial) < 0.0001)
        }
        print("Verified pan, plain scroll zoom, orbit and recenter in all views")
    }
}
