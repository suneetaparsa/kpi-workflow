# Weekly Conversational AI KPI Tracker

A comprehensive Python-based system for tracking and analyzing conversational AI KPIs from multiple data sources.

## Features

- **Multi-Source Data Ingestion**: Collect KPIs from Google Sheets, Gmail attachments, Google Docs, and Google Slides
- **Unified Data Normalization**: Transform data from different sources into a standardized format
- **KPI Calculations**: 
  - Week-over-Week (WoW) changes
  - Flow-level and overall metrics
  - CSAT, Containment, Escalation, Deflection tracking
- **AI-Powered Analysis**: OpenAI integration for generating insights and summaries
- **Smart Alerting**: Threshold-based alerts for:
  - CSAT dips > 3% (flow-level and overall)
  - Containment rate drops
  - Deflection rate changes
- **Dashboard Output**: Formatted data for executive dashboards
- **Slack Notifications**: Route alerts by severity (Critical/Warning)

## Project Structure

```
kpi-workflow/
├── config/
│   ├── config.yaml           # Main configuration
│   ├── thresholds.yaml       # Alert thresholds
│   └── credentials.json      # Google API credentials (not committed)
├── src/
│   ├── connectors/           # Data source connectors
│   │   ├── base.py
│   │   ├── gsheets.py
│   │   ├── gmail.py
│   │   ├── gdocs.py
│   │   └── gslides.py
│   ├── processors/           # Data processing
│   │   ├── normalizer.py
│   │   ├── kpi_calculator.py
│   │   └── aggregator.py
│   ├── analytics/            # AI analysis
│   │   ├── ai_analyzer.py
│   │   └── summarizer.py
│   ├── alerting/             # Alert system
│   │   ├── alert_engine.py
│   │   ├── rules.py
│   │   └── slack_notifier.py
│   ├── dashboard/            # Dashboard output
│   │   ├── formatter.py
│   │   └── sheet_updater.py
│   ├── models/               # Data models
│   │   └── kpi_models.py
│   └── utils/                # Utilities
│       ├── logger.py
│       └── helpers.py
├── main.py                   # Main orchestrator
├── scheduler.py              # Weekly trigger
└── requirements.txt
```

## Installation

```bash
cd kpi-workflow
pip install -r requirements.txt
```

## Configuration

1. Set up Google API credentials and save to `config/credentials.json`
2. Configure `config/config.yaml` with your data sources
3. Adjust thresholds in `config/thresholds.yaml`
4. Set environment variables for API keys

## Usage

```bash
# Run manually
python main.py

# Run with scheduler
python scheduler.py
```

## Environment Variables

```bash
OPENAI_API_KEY=your_openai_key
SLACK_WEBHOOK_URL=your_slack_webhook
GOOGLE_CREDENTIALS_PATH=config/credentials.json
```
