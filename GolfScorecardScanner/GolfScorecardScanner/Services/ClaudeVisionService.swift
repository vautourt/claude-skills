import Foundation
import UIKit

class ClaudeVisionService {
    private let apiKey: String
    private let endpoint = "https://api.anthropic.com/v1/messages"

    init(apiKey: String) {
        self.apiKey = apiKey
    }

    func analyzeScorecard(_ image: UIImage) async throws -> ScorecardData {
        guard let imageData = image.jpegData(compressionQuality: 0.8) else {
            throw ClaudeError.imageConversionFailed
        }
        let base64Image = imageData.base64EncodedString()

        let prompt = """
        Analyze this golf scorecard image and extract all score data.
        Return ONLY a valid JSON object with this exact structure (no other text):
        {
          "courseName": "string or null",
          "date": "string or null",
          "players": [
            {
              "playerName": "string or null",
              "holes": [
                { "holeNumber": 1, "par": 4, "score": 5, "handicap": 10 }
              ]
            }
          ],
          "courseInfo": { "rating": 72.1, "slope": 130 }
        }
        Rules:
        - Include all holes visible (1-18 or 1-9 for 9-hole course)
        - Use null for unreadable values
        - holeNumber must be the actual hole number (1-18)
        - Include all players visible on the card
        """

        let body: [String: Any] = [
            "model": "claude-sonnet-4-6",
            "max_tokens": 2048,
            "messages": [[
                "role": "user",
                "content": [
                    [
                        "type": "image",
                        "source": [
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": base64Image
                        ]
                    ],
                    ["type": "text", "text": prompt]
                ]
            ]]
        ]

        var request = URLRequest(url: URL(string: endpoint)!)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue(apiKey, forHTTPHeaderField: "x-api-key")
        request.setValue("2023-06-01", forHTTPHeaderField: "anthropic-version")
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await URLSession.shared.data(for: request)

        guard let http = response as? HTTPURLResponse else { throw ClaudeError.apiError("No HTTP response") }
        guard http.statusCode == 200 else {
            let msg = String(data: data, encoding: .utf8) ?? "Unknown error"
            throw ClaudeError.apiError("HTTP \(http.statusCode): \(msg)")
        }

        let apiResponse = try JSONDecoder().decode(ClaudeAPIResponse.self, from: data)
        guard let text = apiResponse.content.first?.text else { throw ClaudeError.noContent }

        // Strip markdown code fences if present
        let jsonText = text
            .trimmingCharacters(in: .whitespacesAndNewlines)
            .replacingOccurrences(of: "```json", with: "")
            .replacingOccurrences(of: "```", with: "")
            .trimmingCharacters(in: .whitespacesAndNewlines)

        guard let jsonData = jsonText.data(using: .utf8) else { throw ClaudeError.invalidJSON }
        return try JSONDecoder().decode(ScorecardData.self, from: jsonData)
    }
}

// MARK: - Response types

private struct ClaudeAPIResponse: Codable {
    let content: [ContentBlock]
    struct ContentBlock: Codable {
        let type: String
        let text: String?
    }
}

// MARK: - Errors

enum ClaudeError: LocalizedError {
    case imageConversionFailed
    case apiError(String)
    case noContent
    case invalidJSON

    var errorDescription: String? {
        switch self {
        case .imageConversionFailed: return "Could not process image"
        case .apiError(let msg): return "API error: \(msg)"
        case .noContent: return "No response from Claude"
        case .invalidJSON: return "Could not parse scorecard — try a clearer photo"
        }
    }
}
