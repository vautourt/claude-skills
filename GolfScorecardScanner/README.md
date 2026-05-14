# Golf Scorecard Scanner

An iPhone app that photographs a golf scorecard, uses Claude AI (vision) to read it, calculates totals, and optionally submits the score to GHIN or any custom webhook.

## Features

- **Scan any scorecard** — camera or photo library, any layout or format
- **Claude AI vision** — sends the image to `claude-sonnet-4-6` which extracts hole numbers, pars, scores, handicaps, course name, rating, and slope
- **Automatic totals** — front nine, back nine, total, and score-to-par
- **Multi-player** — reads all players on the card with a tab switcher
- **Color-coded scoring** — eagle (gold), birdie (red), bogey (light blue), double+ (blue)
- **Score submission** — post to GHIN or any JSON webhook (Zapier, Make, custom API, etc.)
- **Secure key storage** — API key stored in device UserDefaults, never transmitted anywhere except Anthropic

## Requirements

- Xcode 15+
- iOS 16.0+ deployment target
- A [Claude API key](https://console.anthropic.com)

## Setup

1. Open `GolfScorecardScanner.xcodeproj` in Xcode
2. Select your development team under **Signing & Capabilities**
3. Build and run on a physical iPhone (camera requires a real device)
4. Tap the gear icon ⚙ in the app and enter your Claude API key

## How it works

```
Photo → Claude vision API → JSON scorecard → SwiftUI display → optional submission
```

`ClaudeVisionService` encodes the photo as base64 JPEG and sends it to the Anthropic Messages API with a structured prompt. Claude returns a JSON object with this shape:

```json
{
  "courseName": "Pebble Beach Golf Links",
  "date": "May 14 2026",
  "players": [
    {
      "playerName": "Alice",
      "holes": [
        { "holeNumber": 1, "par": 4, "score": 5, "handicap": 8 },
        ...
      ]
    }
  ],
  "courseInfo": { "rating": 75.5, "slope": 145 }
}
```

## Project structure

```
GolfScorecardScanner/
├── GolfScorecardScanner.xcodeproj/
└── GolfScorecardScanner/
    ├── GolfScorecardScannerApp.swift   Entry point
    ├── ContentView.swift               Landing screen, photo capture
    ├── CameraView.swift                UIImagePickerController wrapper
    ├── ScorecardResultView.swift       Score table and summary
    ├── SubmitScoreView.swift           GHIN / webhook submission form
    ├── SettingsView.swift              API key management
    ├── ScorecardViewModel.swift        State and business logic
    ├── Models/
    │   └── ScorecardData.swift         Scorecard, PlayerScore, HoleScore structs
    ├── Services/
    │   ├── ClaudeVisionService.swift   Anthropic API image analysis
    │   └── ScoreSubmissionService.swift GHIN + webhook submission
    └── Assets.xcassets/
```

## Score submission options

### Custom webhook
POST JSON to any URL. Works with Zapier, Make (Integromat), n8n, your own backend, etc.

Payload shape:
```json
{
  "courseName": "...",
  "date": "...",
  "playerName": "...",
  "total": 82,
  "frontNine": 41,
  "backNine": 41,
  "scoreToPar": 10,
  "holes": [...],
  "courseRating": 72.1,
  "courseSlope": 130
}
```

### GHIN
Enter your GHIN number and authentication token. The app posts to `api2.ghin.com`. Note: GHIN uses OAuth; you'll need a valid Bearer token from their login flow. The GHIN API endpoint is a placeholder for GHIN v2 integration — consult [GHIN's developer docs](https://www.ghin.com) for your region's credentials.

## Scorecard color key

| Color | Meaning |
|-------|---------|
| Gold | Eagle or better (2+ under par) |
| Red | Birdie (1 under par) |
| White | Par |
| Light blue | Bogey (1 over par) |
| Blue | Double bogey or worse |
