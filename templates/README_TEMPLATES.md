# Template Files for KPI Workflow

This folder contains template files to help you set up your Google data sources.

## 1. Google Sheets Setup

### Step 1: Create the Spreadsheet
1. Go to [Google Sheets](https://sheets.google.com)
2. Create a new spreadsheet named **"Conversational AI KPIs"**
3. Create two sheets/tabs:
   - **Weekly KPIs** - Overall metrics
   - **Flow Metrics** - Flow-level breakdown

### Step 2: Copy Template Data
Copy the content from `google_sheets_template.csv` into the **Flow Metrics** sheet.

### Step 3: Get Spreadsheet ID
The spreadsheet ID is in the URL:
```
https://docs.google.com/spreadsheets/d/[SPREADSHEET_ID]/edit
```
Example: `1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms`

### Step 4: Share with Service Account
Share the spreadsheet with your service account email (from credentials.json):
```
your-service-account@your-project.iam.gserviceaccount.com
```
Give it **Viewer** or **Editor** access.

---

## 2. Google Docs Setup

### Step 1: Create the Document
1. Go to [Google Docs](https://docs.google.com)
2. Create a new document named **"Weekly KPI Insights"**

### Step 2: Use This Template Format
```
Weekly Conversational AI KPI Report
Week: January 26 - February 1, 2026

OVERALL METRICS
---------------
Total Conversations: 17,370
CSAT: 4.35
Containment: 78.5%
Deflection: 68.2%
Escalation: 12.8%

KEY INSIGHTS
------------
- FAQ General continues to be our highest performing flow
- Support Escalation needs attention with declining CSAT
- Password Reset containment dropped 5% this week

FLOW-LEVEL SUMMARY
------------------
| Flow | Volume | CSAT | Containment |
| FAQ General | 4,500 | 4.7 | 92% |
| Password Reset | 3,200 | 3.8 | 62% |
| Account Balance | 2,500 | 4.5 | 85% |
```

### Step 3: Get Document ID
The document ID is in the URL:
```
https://docs.google.com/document/d/[DOCUMENT_ID]/edit
```

### Step 4: Share with Service Account

---

## 3. Google Slides Setup

### Step 1: Create the Presentation
1. Go to [Google Slides](https://slides.google.com)
2. Create a new presentation named **"Weekly KPI Dashboard"**

### Step 2: Create These Slides

**Slide 1: Title**
```
Weekly Conversational AI KPIs
Week of January 26, 2026
```

**Slide 2: Overall Metrics**
Create a table:
| Metric | Value | WoW Change |
|--------|-------|------------|
| CSAT | 4.35 | +0.15 |
| Containment | 78.5% | -2.3% |
| Deflection | 68.2% | +1.5% |
| Escalation | 12.8% | -0.8% |

**Slide 3: Flow Breakdown**
Create a table with flow-level metrics (same format as Google Sheets)

### Step 3: Get Presentation ID
```
https://docs.google.com/presentation/d/[PRESENTATION_ID]/edit
```

### Step 4: Share with Service Account

---

## 4. Gmail Setup

### Email Format Expected
The system looks for emails with:
- Subject containing: "Weekly KPI Report"
- Attachments: `.xlsx` or `.csv` files

### Sample Email
```
Subject: Weekly KPI Report - Jan 26, 2026

Hi Team,

Please find attached the weekly KPI metrics for our conversational AI.

Highlights:
- Overall CSAT: 4.35/5
- Containment: 78.5%
- Key concern: Support Escalation flow

Best,
Analytics Team

[Attachment: weekly_kpis.xlsx]
```

### Gmail Label
Create a Gmail label called **"KPI-Reports"** and apply it to relevant emails.

---

## 5. Dashboard Output Sheet

Create a separate spreadsheet for the **output dashboard**:

1. Create new spreadsheet: **"KPI Executive Dashboard"**
2. Create these sheets/tabs:
   - Overall Metrics
   - Flow-Level KPIs
   - Weekly Trends
   - Alerts Log
3. Get the spreadsheet ID
4. Share with service account (needs **Editor** access for writing)

---

## Quick Reference: All IDs You Need

After setup, you'll have these IDs:

| Source | ID Location |
|--------|-------------|
| Input Sheets | `spreadsheet_ids` in config.yaml |
| Google Docs | `document_ids` in config.yaml |
| Google Slides | `presentation_ids` in config.yaml |
| Dashboard | `output_spreadsheet_id` in config.yaml |

---

## Service Account Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project or select existing
3. Enable APIs:
   - Google Sheets API
   - Google Docs API
   - Google Slides API
   - Gmail API
   - Google Drive API
4. Create Service Account (IAM & Admin > Service Accounts)
5. Generate JSON key → save as `config/credentials.json`
6. Share all Google files with the service account email
