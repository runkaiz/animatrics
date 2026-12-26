import SwiftUI

struct ControlSidebar: View {
    @Binding var selection: String
    static let face = ["Face shape", "Skull", "Eyes and brows", "Nose and mouth", "Ears"]
    static let sections = [
        ("Character", ["Linked", "Proportions", "Skeleton", "Pose"]),
        ("Body", ["Body shape", "Neck and shoulders", "Arms", "Torso and seat", "Breasts", "Legs", "Anatomy"]),
        ("Face", face + ["Expression"]),
        ("Appearance", ["Materials"])
    ]

    static func title(_ group: String) -> String {
        group == "Linked" ? "Linked adjustments" : group
    }

    var body: some View {
        List(selection: $selection) {
            ForEach(Self.sections, id: \.0) { section in
                Section(section.0) {
                    ForEach(section.1, id: \.self) { item in
                        Text(Self.title(item)).tag(item)
                    }
                }
            }
        }
        .listStyle(.sidebar)
        .navigationTitle("Animatrics")
        .accessibilityLabel("Control groups")
    }
}

struct Inspector: View {
    let catalog: Catalog
    @Binding var file: CharacterFile
    @Binding var group: String
    @Binding var angle: Angle
    let apply: () -> Void

    private var keys: [String] {
        catalog.fields.compactMap { key, field in
            field.group == group ? key : nil
        }.sorted {
            catalog.fields[$0]!.label < catalog.fields[$1]!.label
        }
    }

    var body: some View {
        VStack(spacing: 0) {
            Text(ControlSidebar.title(group)).font(.title2.bold())
                .frame(maxWidth: .infinity, alignment: .leading).padding()
            ScrollView {
                VStack(alignment: .leading, spacing: 18) {
                    if ControlSidebar.face.contains(group) {
                        VStack(alignment: .leading, spacing: 8) {
                            Text("Face presets").font(.headline)
                            HStack {
                                ForEach(catalog.faces.keys.sorted(), id: \.self) { name in
                                    Button(name) { applyFace(name) }
                                        .help("Apply the " + name + " face and keep the expression")
                                }
                            }
                        }
                    }
                    if group == "Face shape" {
                        ForEach(["Structure", "Cheeks", "Eye shape", "Brows", "Lashes"], id: \.self) { part in
                            if let choices = catalog.faceParts[part] {
                                VStack(alignment: .leading) {
                                    Text(part).font(.headline)
                                    HStack {
                                        ForEach(choices.keys.sorted(), id: \.self) { name in
                                            Button(name) {
                                                file.controls.merge(choices[name]!) { _, value in value }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    if group == "Materials" {
                        Materials(palette: $file.appearance)
                    } else if group == "Anatomy" {
                        Anatomy(controls: $file.controls)
                    } else {
                        if group == "Linked" {
                            Button("Apply to Individual Sliders", action: apply)
                                .disabled(keys.allSatisfy { file.controls[$0] == 0 })
                        }
                        if group == "Expression" {
                            Picker("Expression", selection: expression) {
                                Text("Custom").tag("Custom")
                                ForEach(catalog.expressions.keys.sorted(), id: \.self) { Text($0) }
                            }
                        }
                        if group == "Ears" {
                            Toggle("Show ears", isOn: Binding(get: { file.visibility["ears"] ?? true }, set: { file.visibility["ears"] = $0 }))
                        }
                        ForEach(keys, id: \.self) { key in
                            let field = catalog.fields[key]!
                            let value = binding(for: key)
                            if field.step == 1 && field.min == 0 && field.max == 1 {
                                Toggle(field.label, isOn: Binding(get: { value.wrappedValue == 1 },
                                    set: { value.wrappedValue = $0 ? 1 : 0 }))
                            } else {
                                VStack(alignment: .leading) {
                                    HStack {
                                        Text(field.label)
                                        Spacer()
                                        Text(value.wrappedValue, format: .number.precision(.fractionLength(0...2)))
                                            .monospacedDigit().foregroundStyle(.secondary)
                                    }
                                    Slider(value: Binding(get: { value.wrappedValue }, set: { proposed in
                                        // Keep rig precision without drawing hundreds of tick marks.
                                        let steps = ((proposed - field.min) / field.step).rounded()
                                        let snapped = min(field.max, max(field.min, field.min + steps * field.step))
                                        let rounded = (snapped * 100).rounded() / 100
                                        if rounded != value.wrappedValue { value.wrappedValue = rounded }
                                    }), in: field.min...field.max) {
                                        Text(field.label)
                                    }.labelsHidden()
                                }
                            }
                        }
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding([.horizontal, .bottom])
            }.id(group)
            Divider()
            HStack {
                Button("Reset Group") {
                    for key in keys { file.controls[key] = catalog.initial.controls[key] }
                    if group == "Face shape" { file.controls["link_face"] = 0 }
                    if group == "Materials" { file.appearance = catalog.initial.appearance }
                    if group == "Ears" { file.visibility = catalog.initial.visibility }
                }
                Spacer()
                Button("Reset All") { file = catalog.initial }
            }.padding()
        }
    }

    private func binding(for key: String) -> Binding<Double> {
        Binding(get: {
            let follows = key == "face_frame" && file.controls["link_face"] == 1
            return file.controls[follows ? "masculinity" : key] ?? 0
        }, set: { updated in
            if key == "face_frame" { file.controls["link_face"] = 0 }
            if key == "link_face" && updated == 0 {
                file.controls["face_frame"] = file.controls["masculinity"]
            }
            file.controls[key] = updated
        })
    }

    private func applyFace(_ name: String) {
        guard let preset = catalog.faces[name] else { return }
        file.controls.merge(preset) { _, value in value }
        angle = .head
    }

    private var expression: Binding<String> {
        Binding(get: {
            catalog.expressions.first { _, preset in
                keys.allSatisfy { file.controls[$0] == (preset[$0] ?? 0) }
            }?.key ?? "Custom"
        }, set: { name in
            guard let preset = catalog.expressions[name] else { return }
            for key in keys { file.controls[key] = preset[key] ?? 0 }
            angle = .head
        })
    }
}

private struct Anatomy: View {
    @Binding var controls: Controls

    private func visible(_ key: String) -> Binding<Bool> {
        Binding(get: { controls[key] == 1 }, set: { controls[key] = $0 ? 1 : 0 })
    }

    var body: some View {
        Toggle("Show genital detail", isOn: visible("show_genitals"))
        Picker("External anatomy", selection: Binding(
            get: { controls["male_anatomy"] ?? 0 },
            set: { controls["male_anatomy"] = $0 }
        )) {
            Text("Vulva").tag(0.0)
            Text("Penis").tag(1.0)
            Text("Penis II").tag(2.0)
            Text("None").tag(3.0)
        }
        .pickerStyle(.radioGroup)
        .disabled(controls["show_genitals"] != 1)
        if controls["show_genitals"] != 1 {
            Text("The smooth surface is active. Turn on genital detail to use the selected anatomy.")
                .font(.callout).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
        }
        Toggle("Show nipple detail", isOn: visible("show_nipples"))
    }
}

struct Materials: View {
    @Binding var palette: CharacterFile.Appearance

    var body: some View {
        Picker("Finish", selection: $palette.finish) {
            Text("Color").tag("cel")
            Text("Clay").tag("clay")
        }
        color("Skin", $palette.skin)
        color("Iris", $palette.iris)
        color("Brows", $palette.brows)
        color("Ink", $palette.ink)
        color("Blush", $palette.blush)
        Slider(value: $palette.blushAmount) { Text("Blush") }
    }

    private func color(_ label: String, _ hex: Binding<String>) -> some View {
        ColorPicker(label, selection: Binding(get: {
            let n = Int(hex.wrappedValue.dropFirst(), radix: 16) ?? 0
            return Color(red: Double(n >> 16) / 255, green: Double((n >> 8) & 255) / 255,
                         blue: Double(n & 255) / 255)
        }, set: { value in
            guard let c = NSColor(value).usingColorSpace(.sRGB) else { return }
            hex.wrappedValue = String(format: "#%02x%02x%02x", Int(c.redComponent * 255),
                                     Int(c.greenComponent * 255), Int(c.blueComponent * 255))
        }), supportsOpacity: false)
    }
}
