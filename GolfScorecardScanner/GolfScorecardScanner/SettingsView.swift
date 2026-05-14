import SwiftUI

struct SettingsView: View {
    @AppStorage("claudeApiKey") private var apiKey: String = ""
    @State private var draftKey: String = ""
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    SecureField("sk-ant-...", text: $draftKey)
                        .autocorrectionDisabled()
                        .textInputAutocapitalization(.never)
                } header: {
                    Text("Claude API Key")
                } footer: {
                    Text("Get your key at console.anthropic.com. It is stored only on this device and used solely to analyze scorecard photos.")
                }

                Section {
                    Link("Get a Claude API key", destination: URL(string: "https://console.anthropic.com")!)
                }
            }
            .navigationTitle("Settings")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Save") {
                        apiKey = draftKey.trimmingCharacters(in: .whitespaces)
                        dismiss()
                    }
                    .fontWeight(.semibold)
                    .disabled(draftKey.trimmingCharacters(in: .whitespaces).isEmpty)
                }
            }
            .onAppear { draftKey = apiKey }
        }
    }
}
