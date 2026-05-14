import SwiftUI
import PhotosUI

@MainActor
class ScorecardViewModel: ObservableObject {
    @Published var selectedImage: UIImage?
    @Published var scorecard: ScorecardData?
    @Published var isAnalyzing = false
    @Published var isSubmitting = false
    @Published var submitSuccess = false
    @Published var error: String?

    @AppStorage("claudeApiKey") var apiKey: String = ""

    private let submission = ScoreSubmissionService()

    var hasApiKey: Bool { !apiKey.trimmingCharacters(in: .whitespaces).isEmpty }

    func analyzeImage(_ image: UIImage) async {
        guard hasApiKey else {
            error = "Please add your Claude API key in Settings before scanning."
            return
        }
        selectedImage = image
        isAnalyzing = true
        error = nil
        scorecard = nil
        defer { isAnalyzing = false }

        do {
            let service = ClaudeVisionService(apiKey: apiKey)
            scorecard = try await service.analyzeScorecard(image)
        } catch {
            self.error = error.localizedDescription
        }
    }

    func submitToWebhook(urlString: String, player: PlayerScore) async {
        guard let url = URL(string: urlString), let scorecard else {
            error = "Invalid URL"
            return
        }
        isSubmitting = true
        submitSuccess = false
        error = nil
        defer { isSubmitting = false }

        do {
            try await submission.submitToWebhook(url: url, scorecard: scorecard, player: player)
            submitSuccess = true
        } catch {
            self.error = error.localizedDescription
        }
    }

    func submitToGHIN(player: PlayerScore, ghinNumber: String, ghinToken: String) async {
        isSubmitting = true
        submitSuccess = false
        error = nil
        defer { isSubmitting = false }

        do {
            try await submission.submitToGHIN(player: player, ghinNumber: ghinNumber, ghinToken: ghinToken)
            submitSuccess = true
        } catch {
            self.error = error.localizedDescription
        }
    }

    func reset() {
        selectedImage = nil
        scorecard = nil
        error = nil
        submitSuccess = false
    }
}
