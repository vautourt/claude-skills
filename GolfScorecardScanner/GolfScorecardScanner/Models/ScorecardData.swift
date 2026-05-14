import Foundation

struct ScorecardData: Codable {
    let courseName: String?
    let date: String?
    let players: [PlayerScore]
    let courseInfo: CourseInfo?
}

struct PlayerScore: Codable, Identifiable {
    var id: UUID { UUID() }
    let playerName: String?
    let holes: [HoleScore]

    var frontNine: Int { holes.filter { $0.holeNumber <= 9 }.compactMap(\.score).reduce(0, +) }
    var backNine: Int { holes.filter { $0.holeNumber >= 10 }.compactMap(\.score).reduce(0, +) }
    var total: Int { holes.compactMap(\.score).reduce(0, +) }
    var parTotal: Int { holes.compactMap(\.par).reduce(0, +) }
    var scoreToPar: Int { total - parTotal }

    enum CodingKeys: String, CodingKey {
        case playerName, holes
    }
}

struct HoleScore: Codable, Identifiable {
    var id: UUID { UUID() }
    let holeNumber: Int
    let par: Int?
    let score: Int?
    let handicap: Int?

    enum CodingKeys: String, CodingKey {
        case holeNumber, par, score, handicap
    }
}

struct CourseInfo: Codable {
    let rating: Double?
    let slope: Int?
}
