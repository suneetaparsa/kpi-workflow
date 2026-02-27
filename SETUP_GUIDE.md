# KPI Workflow Setup Guide

## Quick Setup (4 Steps)

### Step 1: Create Google Cloud Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable these APIs:
   - Google Sheets API
   - Google Docs API
   - Google Slides API
   - Gmail API (if using email source)
4. Go to **APIs & Services** → **Credentials**
5. Click **Create Credentials** → **OAuth client ID**
6. Select **Desktop app**
7. Download the JSON file
8. Save it as `config/credentials.json`

### Step 2: Create Your Data Sources in Google

#### Option A: Google Sheets (Recommended - Start Here)

1. Open Google Sheets and create a new spreadsheet
2. Copy data from `templates/google_sheets_template.csv` OR set up your columns:

| Column Name | Description | Example |
|------------|-------------|---------|
| week_start_date | Start of week | 2024-01-08 |
| flow_name | Name of the chatbot flow | Order Status |
| total_conversations | Number of conversations | 1250 |
| csat_score | CSAT score (0-100) | 4.2 (or 84) |
| containment_rate | % contained | 0.85 (or 85) |
| escalation_rate | % escalated | 0.12 (or 12) |
| deflection_rate | % deflected | 0.78 (or 78) |

3. Get your Spreadsheet ID from the URL:
   ```
   https://docs.google.com/spreadsheets/d/[THIS_IS_YOUR_ID]/edit
   ```

#### Option B: Google Docs (Optional)

1. Create a Google Doc
2. Use the format in `templates/google_docs_template.txt`
3. Get your Document ID from the URL:
   ```
   https://docs.google.com/document/d/[THIS_IS_YOUR_ID]/edit
   ```

#### Option C: Google Slides (Optional)

1. Create a Google Slides presentation
2. Use the content structure in `templates/google_slides_content.txt`
3. Get your Presentation ID from the URL:
   ```
   https://docs.google.com/presentation/d/[THIS_IS_YOUR_ID]/edit
   ```

### Step 3: Create Dashboard Output Sheet

1. Create a NEW empty Google Spreadsheet
2. This is where the system will write results
3. Get its Spreadsheet ID from the URL
4. Make sure your Google account has **Editor** access

### Step 4: Configure config.yaml

1. Copy the example config:
   ```bash
   cp config/config.example.yaml config/config.yaml
   ```

2. Edit `config/config.yaml` with your IDs:
   ```yaml
   data_sources:
     google_sheets:
       enabled: true
       spreadsheet_ids:
         - "YOUR_ACTUAL_SPREADSHEET_ID"  # ← Paste your ID here
       sheet_names:
         - "Sheet1"  # ← Or whatever your tab is named
   
   dashboard:
     output_spreadsheet_id: "YOUR_OUTPUT_SPREADSHEET_ID"  # ← Dashboard sheet ID
   ```

---

## Environment Variables (.env file)

Create a `.env` file in the project root:

```bash
# Required if using AI analysis
OPENAI_API_KEY=sk-your-openai-key-here

# Required if using Slack notifications
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/xxx/yyy/zzz

# Optional: Google credentials path (defaults to config/credentials.json)
GOOGLE_CREDENTIALS_PATH=config/credentials.json
```

---

## Finding Your Google IDs

### Visual Guide

```
Google Sheets URL:
https://docs.google.com/spreadsheets/d/1AbC2dEfGhIjKlMnOpQrStUvWxYz1234567890/edit#gid=0
                                        └──────────────────────────────────────┘
                                                     THIS IS YOUR ID

Google Docs URL:
https://docs.google.com/document/d/1AbC2dEfGhIjKlMnOpQrStUvWxYz1234567890/edit
                                   └──────────────────────────────────────┘
                                                THIS IS YOUR ID

Google Slides URL:
https://docs.google.com/presentation/d/1AbC2dEfGhIjKlMnOpQrStUvWxYz1234567890/edit
                                       └──────────────────────────────────────┘
                                                   THIS IS YOUR ID
```

---

## Minimal Config (Start Simple)

If you just want to get started with Google Sheets only:

```yaml
# config/config.yaml - Minimal version

data_sources:
  google_sheets:
    enabled: true
    spreadsheet_ids:
      - "YOUR_SPREADSHEET_ID"
    sheet_names:
      - "Sheet1"
  
  gmail:
    enabled: false
  
  google_docs:
    enabled: false
  
  google_slides:
    enabled: false

dashboard:
  output_spreadsheet_id: "YOUR_OUTPUT_SPREADSHEET_ID"
  sheets:
    overall_metrics: "Overall Metrics"
    flow_level_kpis: "Flow-Level KPIs"
    weekly_trends: "Weekly Trends"
    alerts_log: "Alerts Log"

ai_analysis:
  enabled: false  # Turn off initially to avoid needing OpenAI key

scheduler:
  enabled: false  # Run manually first

logging:
  level: "INFO"
  format: "json"
  file: "logs/kpi_workflow.log"

notifications:
  slack:
    enabled: false
  email:
    enabled: false
```

---

## Test Your Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Check your configuration
python check_setup.py

# 3. Run with demo data (no Google auth needed)
python demo.py

# 4. Run with real data
python main.py
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "credentials.json not found" | Download from Google Cloud Console → Credentials |
| "Access denied" | Ensure APIs are enabled in Cloud Console |
| "Invalid spreadsheet ID" | Copy only the ID portion from URL, not the full URL |
| "Sheet not found" | Check the exact sheet/tab name (case-sensitive) |
| "token.json error" | Delete `config/token.json` and re-authenticate |

---

## Need Help?

1. Run `python check_setup.py` to diagnose issues
2. Check `logs/kpi_workflow.log` for detailed errors
3. Ensure your Google Sheet has the required columns (see Step 2)
