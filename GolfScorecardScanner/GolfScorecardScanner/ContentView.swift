import SwiftUI
import PhotosUI

struct ContentView: View {
    @StateObject private var viewModel = ScorecardViewModel()
    @State private var showCamera = false
    @State private var showResult = false
    @State private var showSettings = false
    @State private var selectedItem: PhotosPickerItem?

    var body: some View {
        NavigationStack {
            VStack(spacing: 28) {
                Spacer()

                // Icon + headline
                VStack(spacing: 12) {
                    Image(systemName: "flag.circle.fill")
                        .font(.system(size: 72))
                        .foregroundStyle(.green)

                    Text("Golf Scorecard\nScanner")
                        .font(.largeTitle.bold())
                        .multilineTextAlignment(.center)

                    Text("Photograph any scorecard to instantly calculate totals and track your game")
                        .font(.subheadline)
                        .foregroundStyle(.secondary)
                        .multilineTextAlignment(.center)
                        .padding(.horizontal, 24)
                }

                // Image preview
                if let image = viewModel.selectedImage {
                    Image(uiImage: image)
                        .resizable()
                        .scaledToFit()
                        .frame(maxHeight: 220)
                        .clipShape(RoundedRectangle(cornerRadius: 14))
                        .shadow(radius: 6)
                        .padding(.horizontal)
                }

                Spacer()

                // Action buttons
                VStack(spacing: 12) {
                    if !viewModel.hasApiKey {
                        Label("Add API key in Settings to scan", systemImage: "key.fill")
                            .font(.caption)
                            .foregroundStyle(.orange)
                    }

                    Button {
                        showCamera = true
                    } label: {
                        Label("Take Photo", systemImage: "camera.fill")
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 4)
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.green)
                    .disabled(!viewModel.hasApiKey)

                    PhotosPicker(selection: $selectedItem, matching: .images) {
                        Label("Choose from Library", systemImage: "photo.on.rectangle.angled")
                            .frame(maxWidth: .infinity)
                            .padding(.vertical, 4)
                    }
                    .buttonStyle(.bordered)
                    .tint(.green)
                    .disabled(!viewModel.hasApiKey)

                    if viewModel.selectedImage != nil, !viewModel.isAnalyzing {
                        Button {
                            Task {
                                if let img = viewModel.selectedImage {
                                    await viewModel.analyzeImage(img)
                                    if viewModel.scorecard != nil { showResult = true }
                                }
                            }
                        } label: {
                            Label("Analyze Scorecard", systemImage: "sparkles")
                                .frame(maxWidth: .infinity)
                                .padding(.vertical, 4)
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(.blue)
                    }
                }
                .padding(.horizontal)

                if viewModel.isAnalyzing {
                    VStack(spacing: 8) {
                        ProgressView()
                        Text("Reading scorecard with Claude AI…")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                }

                if let err = viewModel.error {
                    Text(err)
                        .font(.caption)
                        .foregroundStyle(.red)
                        .multilineTextAlignment(.center)
                        .padding(.horizontal)
                }

                Spacer()
            }
            .navigationTitle("Scorecard Scanner")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button { showSettings = true } label: {
                        Image(systemName: "gearshape")
                    }
                }
                if viewModel.scorecard != nil {
                    ToolbarItem(placement: .topBarLeading) {
                        Button("New Scan") { viewModel.reset() }
                    }
                }
            }
        }
        .sheet(isPresented: $showCamera) {
            CameraView { image in
                viewModel.selectedImage = image
                showCamera = false
            }
        }
        .sheet(isPresented: $showResult) {
            if let scorecard = viewModel.scorecard {
                ScorecardResultView(scorecard: scorecard, viewModel: viewModel)
            }
        }
        .sheet(isPresented: $showSettings) {
            SettingsView()
        }
        .onChange(of: selectedItem) { _, newItem in
            Task {
                guard let data = try? await newItem?.loadTransferable(type: Data.self),
                      let image = UIImage(data: data) else { return }
                viewModel.selectedImage = image
            }
        }
    }
}
