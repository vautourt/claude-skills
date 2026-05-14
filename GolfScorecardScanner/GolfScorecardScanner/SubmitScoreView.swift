import SwiftUI

struct SubmitScoreView: View {
    let player: PlayerScore
    @ObservedObject var viewModel: ScorecardViewModel
    @Environment(\.dismiss) private var dismiss

    @State private var method = 0
    @State private var webhookURL = ""
    @State private var ghinNumber = ""
    @State private var ghinToken = ""

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    Picker("Method", selection: $method) {
                        Text("Webhook").tag(0)
                        Text("GHIN").tag(1)
                    }
                    .pickerStyle(.segmented)
                } header: { Text("Submit to") }

                if method == 0 {
                    Section {
                        TextField("https://example.com/scores", text: $webhookURL)
                            .keyboardType(.URL)
                            .autocorrectionDisabled()
                            .textInputAutocapitalization(.never)
                    } header: { Text("Webhook URL") } footer: {
                        Text("Score data is POSTed as JSON. Use any service that accepts webhooks — Zapier, Make, your own API, etc.")
                    }
                } else {
                    Section {
                        TextField("GHIN Number", text: $ghinNumber).keyboardType(.numberPad)
                        SecureField("GHIN Token / Password", text: $ghinToken)
                            .autocorrectionDisabled()
                            .textInputAutocapitalization(.never)
                    } header: { Text("GHIN Credentials") } footer: {
                        Text("GHIN is the Golf Handicap Information Network. Credentials are not stored.")
                    }
                }

                Section {
                    ScoreSummaryRow(label: "Total", value: "\(player.total)")
                    ScoreSummaryRow(label: "Front 9", value: "\(player.frontNine)")
                    ScoreSummaryRow(label: "Back 9", value: "\(player.backNine)")
                    if player.parTotal > 0 {
                        let diff = player.scoreToPar
                        ScoreSummaryRow(
                            label: "To par",
                            value: diff == 0 ? "E" : (diff > 0 ? "+\(diff)" : "\(diff)"),
                            valueColor: diff <= 0 ? .green : .red
                        )
                    }
                } header: { Text("Score Summary") }

                Section {
                    Button {
                        Task {
                            if method == 0 {
                                await viewModel.submitToWebhook(urlString: webhookURL, player: player)
                            } else {
                                await viewModel.submitToGHIN(player: player, ghinNumber: ghinNumber, ghinToken: ghinToken)
                            }
                            if viewModel.submitSuccess { dismiss() }
                        }
                    } label: {
                        if viewModel.isSubmitting {
                            HStack { Spacer(); ProgressView(); Text("Submitting…"); Spacer() }
                        } else {
                            Text("Submit Score").frame(maxWidth: .infinity, alignment: .center).fontWeight(.semibold)
                        }
                    }
                    .disabled(viewModel.isSubmitting || cannotSubmit)
                }

                if let err = viewModel.error {
                    Section { Text(err).foregroundStyle(.red).font(.caption) }
                }
                if viewModel.submitSuccess {
                    Section { Label("Score submitted!", systemImage: "checkmark.circle.fill").foregroundStyle(.green) }
                }
            }
            .navigationTitle("Submit Score")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .topBarLeading) { Button("Cancel") { dismiss() } }
            }
        }
    }

    private var cannotSubmit: Bool {
        method == 0 ? webhookURL.isEmpty : (ghinNumber.isEmpty || ghinToken.isEmpty)
    }
}

struct ScoreSummaryRow: View {
    let label: String
    let value: String
    var valueColor: Color = .primary

    var body: some View {
        HStack {
            Text(label)
            Spacer()
            Text(value).fontWeight(.semibold).foregroundStyle(valueColor)
        }
    }
}
