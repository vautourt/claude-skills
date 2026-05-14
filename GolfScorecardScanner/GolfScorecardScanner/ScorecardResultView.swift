import SwiftUI

struct ScorecardResultView: View {
    let scorecard: ScorecardData
    @ObservedObject var viewModel: ScorecardViewModel
    @State private var showSubmit = false
    @State private var selectedPlayerIndex = 0
    @Environment(\.dismiss) private var dismiss

    private var currentPlayer: PlayerScore? {
        guard !scorecard.players.isEmpty else { return nil }
        return scorecard.players[min(selectedPlayerIndex, scorecard.players.count - 1)]
    }

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 20) {
                    courseHeader
                    Divider()
                    if scorecard.players.count > 1 { playerPicker }
                    if let player = currentPlayer {
                        playerSection(player)
                    } else {
                        Text("No score data found on this card.")
                            .foregroundStyle(.secondary)
                    }
                }
                .padding()
            }
            .navigationTitle("Scorecard")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Done") { dismiss() }
                }
                ToolbarItem(placement: .bottomBar) {
                    if currentPlayer != nil {
                        Button {
                            showSubmit = true
                        } label: {
                            Label("Submit Score", systemImage: "square.and.arrow.up")
                        }
                        .buttonStyle(.borderedProminent)
                        .tint(.green)
                    }
                }
            }
        }
        .sheet(isPresented: $showSubmit) {
            if let player = currentPlayer {
                SubmitScoreView(player: player, viewModel: viewModel)
            }
        }
    }

    private var courseHeader: some View {
        VStack(alignment: .leading, spacing: 6) {
            if let name = scorecard.courseName {
                Text(name).font(.title2.bold())
            }
            if let date = scorecard.date {
                Text(date).font(.subheadline).foregroundStyle(.secondary)
            }
            if let info = scorecard.courseInfo {
                HStack(spacing: 16) {
                    if let rating = info.rating {
                        Label(String(format: "%.1f Rating", rating), systemImage: "star.fill")
                    }
                    if let slope = info.slope {
                        Label("\(slope) Slope", systemImage: "chart.line.uptrend.xyaxis")
                    }
                }
                .font(.caption)
                .foregroundStyle(.secondary)
            }
        }
    }

    private var playerPicker: some View {
        Picker("Player", selection: $selectedPlayerIndex) {
            ForEach(Array(scorecard.players.enumerated()), id: \.offset) { idx, player in
                Text(player.playerName ?? "Player \(idx + 1)").tag(idx)
            }
        }
        .pickerStyle(.segmented)
    }

    private func playerSection(_ player: PlayerScore) -> some View {
        VStack(alignment: .leading, spacing: 16) {
            if let name = player.playerName {
                Text(name).font(.headline)
            }

            ScoreTableView(player: player)

            HStack(spacing: 12) {
                ScoreSummaryTile(label: "Front 9", value: player.frontNine)
                ScoreSummaryTile(label: "Back 9", value: player.backNine)
                ScoreSummaryTile(label: "Total", value: player.total, highlight: true)
            }

            if player.parTotal > 0 {
                let diff = player.scoreToPar
                Text(scoreLabel(diff))
                    .font(.title3.bold())
                    .foregroundStyle(diff <= 0 ? .green : .red)
                    .frame(maxWidth: .infinity, alignment: .center)
            }
        }
    }

    private func scoreLabel(_ diff: Int) -> String {
        switch diff {
        case 0: return "Even par"
        case ..<0: return "\(abs(diff)) under par"
        default: return "\(diff) over par"
        }
    }
}

// MARK: - Score Table

struct ScoreTableView: View {
    let player: PlayerScore

    var front: [HoleScore] { player.holes.filter { $0.holeNumber <= 9 }.sorted { $0.holeNumber < $1.holeNumber } }
    var back: [HoleScore] { player.holes.filter { $0.holeNumber >= 10 }.sorted { $0.holeNumber < $1.holeNumber } }

    var body: some View {
        VStack(spacing: 0) {
            if !front.isEmpty { HoleGroupView(title: "Front Nine (1–9)", holes: front) }
            if !back.isEmpty { HoleGroupView(title: "Back Nine (10–18)", holes: back) }
        }
        .clipShape(RoundedRectangle(cornerRadius: 12))
        .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color(.systemGray4)))
    }
}

struct HoleGroupView: View {
    let title: String
    let holes: [HoleScore]

    var body: some View {
        VStack(spacing: 0) {
            Text(title)
                .font(.caption.weight(.semibold))
                .foregroundStyle(.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal, 10)
                .padding(.vertical, 5)
                .background(Color(.systemGray6))

            ScrollView(.horizontal, showsIndicators: false) {
                HStack(spacing: 0) {
                    // Label column
                    VStack(spacing: 0) {
                        HeaderCell(text: "Hole")
                        HeaderCell(text: "Par")
                        HeaderCell(text: "Score")
                    }
                    .frame(width: 54)

                    ForEach(holes) { hole in
                        Divider()
                        VStack(spacing: 0) {
                            DataCell(text: "\(hole.holeNumber)")
                            DataCell(text: hole.par.map(String.init) ?? "–")
                            ScoreDataCell(score: hole.score, par: hole.par)
                        }
                        .frame(width: 38)
                    }
                }
            }
            Divider()
        }
    }
}

struct HeaderCell: View {
    let text: String
    var body: some View {
        Text(text)
            .font(.caption.weight(.semibold))
            .foregroundStyle(.secondary)
            .frame(height: 30)
            .frame(maxWidth: .infinity)
            .background(Color(.systemGray6))
    }
}

struct DataCell: View {
    let text: String
    var body: some View {
        Text(text)
            .font(.caption)
            .frame(height: 30)
            .frame(maxWidth: .infinity)
    }
}

struct ScoreDataCell: View {
    let score: Int?
    let par: Int?

    private var bg: Color {
        guard let s = score, let p = par else { return .clear }
        switch s - p {
        case ...(-2): return .yellow.opacity(0.4)   // Eagle+
        case -1: return .red.opacity(0.25)            // Birdie
        case 0: return .clear                         // Par
        case 1: return .blue.opacity(0.2)             // Bogey
        default: return .blue.opacity(0.4)            // Double+
        }
    }

    var body: some View {
        Text(score.map(String.init) ?? "–")
            .font(.caption.weight(.medium))
            .frame(height: 30)
            .frame(maxWidth: .infinity)
            .background(bg)
    }
}

// MARK: - Summary tiles

struct ScoreSummaryTile: View {
    let label: String
    let value: Int
    var highlight = false

    var body: some View {
        VStack(spacing: 4) {
            Text(label).font(.caption).foregroundStyle(.secondary)
            Text("\(value)")
                .font(highlight ? .title2.bold() : .title3.weight(.semibold))
        }
        .frame(maxWidth: .infinity)
        .padding(.vertical, 12)
        .background(highlight ? Color.green.opacity(0.12) : Color(.systemGray6))
        .clipShape(RoundedRectangle(cornerRadius: 10))
    }
}
