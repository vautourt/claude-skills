import Foundation

class ScoreSubmissionService {

    // Submit to a custom webhook URL (POST JSON)
    func submitToWebhook(url: URL, scorecard: ScorecardData, player: PlayerScore) async throws {
        struct Payload: Encodable {
            let courseName: String?
            let date: String?
            let playerName: String?
            let total: Int
            let frontNine: Int
            let backNine: Int
            let scoreToPar: Int
            let holes: [HoleScore]
            let courseRating: Double?
            let courseSlope: Int?
        }

        let payload = Payload(
            courseName: scorecard.courseName,
            date: scorecard.date,
            playerName: player.playerName,
            total: player.total,
            frontNine: player.frontNine,
            backNine: player.backNine,
            scoreToPar: player.scoreToPar,
            holes: player.holes,
            courseRating: scorecard.courseInfo?.rating,
            courseSlope: scorecard.courseInfo?.slope
        )

        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.httpBody = try JSONEncoder().encode(payload)

        let (_, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode) else {
            throw SubmissionError.webhookFailed
        }
    }

    // GHIN submission — requires GHIN credentials; this sends to their public score posting endpoint
    func submitToGHIN(player: PlayerScore, ghinNumber: String, ghinToken: String) async throws {
        let url = URL(string: "https://api2.ghin.com/api/v1/scores.json")!
        var request = URLRequest(url: url)
        request.httpMethod = "POST"
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue("Bearer \(ghinToken)", forHTTPHeaderField: "Authorization")

        let body: [String: Any] = [
            "score": [
                "ghin_number": ghinNumber,
                "played_at": ISO8601DateFormatter().string(from: Date()),
                "adjusted_gross_score": player.total,
                "number_of_holes": player.holes.count
            ]
        ]
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await URLSession.shared.data(for: request)
        guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode) else {
            let msg = String(data: data, encoding: .utf8) ?? ""
            throw SubmissionError.ghinError(msg)
        }
    }
}

enum SubmissionError: LocalizedError {
    case webhookFailed
    case ghinError(String)

    var errorDescription: String? {
        switch self {
        case .webhookFailed: return "Webhook submission failed — check the URL and try again"
        case .ghinError(let msg): return "GHIN error: \(msg.isEmpty ? "submission failed" : msg)"
        }
    }
}
