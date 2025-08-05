# Instagram Outreach Automation Bot

A Python-based Instagram outreach automation tool using Selenium and Gemini AI for lead processing and message automation.

## Features

- **Lead Processing**: Process unfiltered leads using Gemini AI to extract Instagram usernames
- **Automated Messaging**: Send personalized messages to Instagram users
- **Analytics**: Track outreach performance and engagement metrics
- **CSV Data Management**: Store leads, processed data, and analytics in CSV format
- **Expandable Architecture**: Modular design for easy feature additions

## Project Structure

```
instagram_bot/
├── src/
│   ├── core/
│   │   ├── __init__.py
│   │   ├── instagram_bot.py
│   │   ├── lead_processor.py
│   │   └── message_sender.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── csv_handler.py
│   │   ├── logger.py
│   │   └── config.py
│   ├── analytics/
│   │   ├── __init__.py
│   │   ├── tracker.py
│   │   └── reporter.py
│   └── main.py
├── data/
│   ├── raw_leads/
│   ├── processed_leads/
│   ├── analytics/
│   └── config/
├── config/
│   ├── config.example.yaml
│   └── config.yaml (create from example)
├── logs/
├── tests/
├── requirements.txt
├── .env.example
└── README.md
```

## Setup

1. **Clone the repository**
2. **Create virtual environment**: `python -m venv venv`
3. **Activate virtual environment**:
   - Windows: `.\venv\Scripts\Activate.ps1`
   - Linux/Mac: `source venv/bin/activate`
4. **Install dependencies**: `pip install -r requirements.txt`
5. **Set up configuration**: Copy `config/config.example.yaml` to `config/config.yaml` and fill in your credentials
6. **Set up environment variables**: Copy `.env.example` to `.env` and fill in your credentials
7. **Run the bot**: `python src/main.py`

## Configuration

1. **Copy the example config**: `cp config/config.example.yaml config/config.yaml`
2. **Edit config.yaml**: Fill in your Instagram usernames, proxies, and other settings
3. **Environment variables**: Create `.env` file with your API keys

## How it Works

1. **Lead Collection**: Place your unfiltered leads (e.g., scraped data or CSVs) in `data/raw_leads/`.
2. **Lead Processing**: Run the bot in "process" mode to use Gemini AI to extract valid Instagram usernames from the raw leads and save them in `data/processed_leads/`.
3. **Automated Messaging**: The bot logs into Instagram using Selenium, loads your message templates and processed leads, and sends personalized messages to each user.
4. **Tracking & Analytics**: All sent messages, responses, and engagement metrics are tracked and stored in `data/analytics/` for review.
5. **Configuration**: Bot settings, message templates, and credentials are managed in `config/config.yaml` and the `.env` file.

### Example Workflow

- Add your leads to `data/raw_leads/`
- Modify the way of filtering out usernames in the lead_processor.py file line 185ish
- Run the main script in "process" mode to extract Instagram usernames
- Configure your message and settings in `config/config.yaml`
- Run the messaging script
- Check analytics in `data/analytics/`

## Environment Variables

Create a `.env` file with the following variables:

- `INSTAGRAM_USERNAME`: Your Instagram username
- `INSTAGRAM_PASSWORD`: Your Instagram password
- `GEMINI_API_KEY`: Your Google Gemini API key

## Data Storage

- **Raw Leads**: `data/raw_leads/` - Unprocessed lead data
- **Processed Leads**: `data/processed_leads/` - Usernames extracted by Gemini AI
- **Analytics**: `data/analytics/` - Outreach performance metrics
- **Configuration**: `data/config/` - Bot settings and message templates

## Contributing

This project is designed to be expandable. Add new features by extending the core modules in `src/core/`.

## Disclaimer

This tool is for educational purposes. Please comply with Instagram's Terms of Service and use responsibly.
