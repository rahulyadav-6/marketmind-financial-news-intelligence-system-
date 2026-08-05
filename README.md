# MarketMind-News Intelligence System

An automated **financial news intelligence and market-monitoring system** designed to collect financial news from multiple sources, process and enrich each article using NLP/AI techniques, identify relevant listed companies, store structured intelligence in SQLite, and distribute clean, formatted alerts through Telegram.

The system is designed as a modular pipeline so additional news sources, NLP models, databases, notification channels, and analytical components can be integrated without redesigning the entire application.

---

## 🚀 Key Capabilities

* 📰 Multi-source financial news collection
* 🤖 AI/NLP-assisted article summarization
* 🏷️ Automatic financial-news categorization
* 📈 Indian listed-company / stock detection
* 🔍 Duplicate article detection
* 🔐 Content hashing for deduplication
* 💾 Persistent SQLite-based news storage
* 📲 Telegram group notifications
* 🧩 Modular scraper architecture
* 📝 Structured logging with Loguru
* ⚙️ Environment-based configuration
* 🐍 Python virtual-environment support
* 🔄 Pipeline-based processing architecture

---

# 🏗️ System Architecture

```text
                    ┌──────────────────────────┐
                    │     Financial News       │
                    │        Sources           │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │     Source Scrapers      │
                    │                          │
                    │  • Source Adapter 1      │
                    │  • Source Adapter 2      │
                    │  • Extensible Adapters   │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │      NewsArticle         │
                    │    Normalized Object     │
                    └────────────┬─────────────┘
                                 │
               ┌─────────────────┼─────────────────┐
               │                 │                 │
               ▼                 ▼                 ▼
       ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
       │ Summarizer   │  │ Categorizer  │  │    Stock     │
       │              │  │              │  │   Detector   │
       │ NLP / AI     │  │ Financial    │  │ Company /    │
       │ Processing   │  │ Classification│ │ Ticker Match │
       └──────┬───────┘  └──────┬───────┘  └──────┬───────┘
              │                 │                 │
              └─────────────────┼─────────────────┘
                                │
                                ▼
                    ┌──────────────────────────┐
                    │    Article Hashing       │
                    │                          │
                    │ URL + Content Duplicate  │
                    │ Detection                │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │      SQLite Database      │
                    │                          │
                    │ Structured News Records  │
                    └────────────┬─────────────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │    Telegram Sender        │
                    │                          │
                    │ Clean HTML-formatted     │
                    │ Market News Alerts       │
                    └──────────────────────────┘
```

---

# 🔄 Working Principle

The application follows a sequential processing pipeline.

### 1. News Collection

The system connects to configured financial-news sources through independent scraper modules.

Each scraper:

1. Requests the source page.
2. Identifies candidate article URLs.
3. Extracts article metadata.
4. Retrieves article content.
5. Converts the information into a common `NewsArticle` structure.

This allows different sources to provide data in a consistent format.

---

### 2. Article Normalization

All sources produce a normalized article object containing fields such as:

```text
Title
Content
URL
Published Time
Source
Summary
Category
Stocks
Article Hash
```

The normalized structure allows downstream processing components to remain independent of the original news source.

---

### 3. AI/NLP Summarization

The article content is passed to the summarization component.

The summarizer:

* Processes the article text.
* Extracts the most important information.
* Reduces lengthy articles into concise summaries.
* Limits summary size for efficient Telegram delivery.

The system is configured to support a local Hugging Face summarization model.

Current default model:

```text
facebook/bart-large-cnn
```

The summarization layer is intentionally isolated so the model can be replaced later with another local or API-based LLM.

---

### 4. Financial News Categorization

Each article is automatically assigned a financial category.

Examples include:

```text
Earnings
Corporate Action
Regulatory
Market News
IPO
Dividend
Management Change
Business Update
Other
```

The categorizer analyzes the article title and content and assigns the most relevant category.

---

### 5. Stock / Company Detection

The Stock Detector identifies Indian listed companies mentioned in the article.

It supports:

* Stock ticker matching
* Company-name matching
* Known-company mappings
* Case-insensitive detection
* Multiple-company detection
* Duplicate ticker prevention

Example:

```text
Article:
"Tata Motors reports strong quarterly performance..."

Detected:

TATAMOTORS
```

The system returns standardized ticker symbols rather than displaying inconsistent company names.

---

# 🧠 Stock Detection Architecture

The detector combines two major approaches:

```text
                    Article
                       │
                       ▼
                Text Normalization
                       │
            ┌──────────┴──────────┐
            │                     │
            ▼                     ▼
      Ticker Matching       Company Matching
            │                     │
            │              COMPANY_MAP
            │                     │
            └──────────┬──────────┘
                       ▼
                Deduplicated Set
                       │
                       ▼
                Sorted Tickers
```

The architecture can later be expanded to include:

* NSE/BSE security master data
* Fuzzy company-name matching
* Entity Recognition
* NER models
* Exchange symbol databases
* Sector classification
* Market-cap classification

---

# 🔍 Duplicate Detection

Duplicate news is prevented using multiple mechanisms.

## URL-Level Deduplication

Before saving an article, the system checks whether the article URL already exists in the database.

```text
Existing URL?
     │
   YES ──► Skip
     │
    NO
     │
     ▼
 Continue Processing
```

---

## Content Hash Deduplication

The system also generates a deterministic hash from article content.

```text
Title + Article Content
          │
          ▼
    Hash Generator
          │
          ▼
   Unique Article Hash
```

If the same article is published through another URL but contains identical content, the hash mechanism can prevent duplicate storage.

---

# 💾 Database Architecture

The system uses **SQLite** for lightweight persistent storage.

Database location:

```text
data/news.db
```

The primary news table stores structured information including:

```text
id
title
summary
url
published
source
category
stocks
hash
created_at
```

Example logical record:

```text
Title:
Company reports strong quarterly earnings

Category:
Earnings

Stocks:
ABC, XYZ

Source:
Financial News Source

Summary:
Company reported improved quarterly performance...
```

SQLite was selected because it provides:

* Zero external database server
* Simple deployment
* Persistent storage
* SQL querying
* Low operational overhead
* Easy local development

The database layer is isolated in `database.py`, allowing migration to PostgreSQL or another database system later.

---

# 📲 Telegram Notification System

Newly processed articles can be distributed automatically to a configured Telegram group.

The notification system sends clean HTML-formatted messages.

Example:

```text
TXD MARKET NEWS

🚨 Company announces major business update

📌 Source: Financial News
🏷️ Category: Corporate Action

📝 Summary:
Company announced a major strategic development...

🔗 Read Full Article
```

The Telegram integration uses environment variables for authentication.

Sensitive credentials are never hard-coded into the application source code.

---

# 🔐 Environment Configuration

The application uses a `.env` file for secrets and deployment-specific configuration.

Example:

```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

The `.env` file is excluded from Git using `.gitignore`.

**Never commit your Telegram bot token to GitHub.**

---

# ⚙️ Configuration System

Application configuration is centralized through `config.py`.

The configuration layer manages:

```text
Project paths
Database location
Environment variables
Telegram configuration
Scraping interval
Summarization model
HTTP timeout
Maximum articles per source
```

Example configuration:

```python
scraping_interval_minutes = 30
summarization_model = "facebook/bart-large-cnn"
request_timeout_seconds = 20
max_articles_per_source = 10
```

This keeps application settings separate from business logic.

---

# 🧩 Project Structure

```text
financial_news_bot/
│
├── .env
├── .gitignore
├── README.md
├── requirements.txt
│
├── config.py
├── pipeline.py
├── database.py
├── summarizer.py
├── categorizer.py
├── stock_detector.py
├── telegram_sender.py
├── logger.py
├── utils.py
│
├── main.py
├── scheduler.py
│
├── data/
│   └── news.db
│
├── logs/
│   └── scraper.log
│
├── models/
│
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py
│   ├── article_parser.py
│   └── source_adapters/
│
├── tests/
│
└── venv/
```

> `venv/`, `.env`, database files, logs, and other runtime artifacts should normally remain excluded from GitHub.

---

# 🔗 Core Components

## `pipeline.py`

The central orchestration layer.

Responsible for:

```text
Fetch
  ↓
Summarize
  ↓
Categorize
  ↓
Detect Stocks
  ↓
Generate Hash
  ↓
Check Duplicate
  ↓
Save Database
  ↓
Send Telegram Notification
```

---

## `scrapers/`

Contains source-specific scraping implementations.

The architecture uses independent scraper classes so each source can be modified without affecting the rest of the application.

A common scraper interface makes it possible to add future sources easily.

---

## `summarizer.py`

Responsible for article summarization.

The summarization implementation is isolated from the rest of the pipeline, making model replacement straightforward.

---

## `categorizer.py`

Responsible for determining the financial category of each article.

---

## `stock_detector.py`

Responsible for identifying listed companies and their standardized ticker symbols.

---

## `database.py`

Provides the persistence layer.

Responsible for:

* Creating database tables
* Saving news
* Checking duplicate URLs
* Checking duplicate hashes
* Retrieving recent articles
* Counting stored articles

---

## `telegram_sender.py`

Handles Telegram API communication.

Responsible for:

* Sending formatted messages
* Connecting to the configured Telegram bot
* Sending article notifications
* Handling HTTP/API responses

---

## `logger.py`

Provides centralized application logging.

The system uses Loguru for readable logs and debugging.

---

## `utils.py`

Contains reusable utility functions such as:

```text
Article hashing
Text processing
Common helper operations
```

---

# ▶️ Installation

Clone the repository:

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd financial_news_bot
```

Create a virtual environment:

```bash
python3 -m venv venv
```

Activate it:

### macOS / Linux

```bash
source venv/bin/activate
```

### Windows

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

---

# 🔐 Configure Environment Variables

Create:

```text
.env
```

Add:

```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

Do not publish the real values.

---

# 🧪 Verify the Installation

Compile the core modules:

```bash
python -m py_compile pipeline.py
python -m py_compile stock_detector.py
python -m py_compile telegram_sender.py
```

---

# ▶️ Run the Pipeline

The current pipeline operates in **manual execution mode**.

Run:

```bash
python pipeline.py
```

The system will execute one complete cycle:

```text
Fetch news
     ↓
Process articles
     ↓
Summarize
     ↓
Categorize
     ↓
Detect companies
     ↓
Check duplicates
     ↓
Save new articles
     ↓
Send Telegram alerts
     ↓
Exit
```

Example terminal output:

```text
============================================================
TXD FINANCIAL NEWS PIPELINE
============================================================
Sources:    Multiple Financial Sources
Fetched:    10
Saved:      8
Duplicates: 2
Failed:     0
============================================================
```

---

# 🔁 Automation

The architecture supports scheduled execution.

The intended future workflow is:

```text
Scheduler
    │
    ▼
Wait configured interval
    │
    ▼
Run Pipeline
    │
    ▼
Fetch New Articles
    │
    ▼
Process + Store + Notify
    │
    ▼
Wait
    │
    └──────────────► Repeat
```

The current setup can be manually executed using:

```bash
python pipeline.py
```

A scheduler can later be enabled to execute the pipeline periodically.

---

# 🛡️ Error Handling

The system uses layered error handling to prevent a single article or source failure from terminating the entire pipeline.

Errors are logged with contextual information.

Example:

```text
Failed processing article: <article title>
```

The pipeline tracks:

```text
Fetched
Saved
Duplicates
Failed
```

This provides basic observability for every execution cycle.

---

# 📊 Processing Lifecycle

A complete article follows this lifecycle:

```text
                NEWS SOURCE
                    │
                    ▼
               WEB SCRAPER
                    │
                    ▼
             ARTICLE PARSER
                    │
                    ▼
            NORMALIZED ARTICLE
                    │
          ┌─────────┼─────────┐
          ▼         ▼         ▼
      SUMMARY   CATEGORY   STOCKS
          │         │         │
          └─────────┼─────────┘
                    ▼
              ARTICLE HASH
                    │
                    ▼
             DUPLICATE CHECK
               /         \
            EXIST       NEW
              │           │
              ▼           ▼
             SKIP      SQLITE DB
                          │
                          ▼
                    TELEGRAM ALERT
```

---

# 🎯 Design Goals

The project is designed around several principles:

### Modularity

Each major responsibility is separated into its own module.

### Extensibility

New news sources can be added without changing the entire pipeline.

### Reliability

Duplicate detection and exception handling prevent unnecessary processing.

### Security

Secrets are stored outside the source code through environment variables.

### Maintainability

Centralized configuration, logging, and database access simplify maintenance.

### Scalability

The architecture can evolve from a local SQLite application into a larger financial intelligence platform.

---

# 🔮 Future Development

Potential extensions include:

* [ ] Automated scheduled execution
* [ ] PostgreSQL database support
* [ ] Redis caching
* [ ] Advanced financial Named Entity Recognition
* [ ] LLM-based financial event extraction
* [ ] Sentiment analysis
* [ ] Earnings-event extraction
* [ ] Corporate-action extraction
* [ ] Market-impact scoring
* [ ] Financial-news relevance scoring
* [ ] Company-sector classification
* [ ] Historical news analytics
* [ ] Web dashboard
* [ ] REST API
* [ ] Real-time market-data integration
* [ ] Stock-price/news correlation analysis
* [ ] AI-generated market intelligence
* [ ] Multi-channel notification support

---

# 🧠 Future AI Intelligence Layer

The architecture can eventually evolve from a simple news-processing system into an intelligent financial research platform.

```text
             Financial News
                   │
                   ▼
            NLP Processing
                   │
       ┌───────────┼───────────┐
       ▼           ▼           ▼
    Entity      Sentiment    Event
  Extraction    Analysis   Extraction
       │           │           │
       └───────────┼───────────┘
                   ▼
             Market Impact
                Scoring
                   │
                   ▼
             Company Signal
                   │
                   ▼
          Financial Intelligence
```

This creates a foundation for advanced applications such as:

* Event-driven market intelligence
* Company-level news scoring
* Financial sentiment analytics
* AI-assisted stock research
* Quantitative news signals
* Market-impact prediction

---

# ⚠️ Disclaimer

This project is intended for **research, educational, software-engineering, and financial-information purposes**.

The system does not guarantee the accuracy, completeness, or timeliness of collected information.

Any financial decision should be based on independent research, verified information, and appropriate risk management.

---

# 🛠️ Technology Stack

| Layer                | Technology                             |
| -------------------- | -------------------------------------- |
| Programming Language | Python                                 |
| Web Scraping         | Requests, BeautifulSoup / HTML parsing |
| NLP / AI             | Hugging Face Transformers              |
| Summarization        | BART                                   |
| Database             | SQLite                                 |
| Configuration        | Python Dotenv                          |
| Logging              | Loguru                                 |
| Notifications        | Telegram Bot API                       |
| Data Processing      | Python Standard Library                |
| Environment          | Python Virtual Environment             |
| Version Control      | Git / GitHub                           |

---

# 👨‍💻 Project Output (immage)
<img width="532" height="703" alt="Screenshot 2026-08-05 at 3 08 35 PM" src="https://github.com/user-attachments/assets/8a6f87dc-7ef4-4169-abe9-f746a0c994bf" />
<img width="1440" height="893" alt="Screenshot 2026-08-05 at 3 07 47 PM" src="https://github.com/user-attachments/assets/dcc66a85-d59c-41df-9db2-8800837ac5e6" />

**MarketMind - News Intelligence System**

Built as a modular foundation for automated financial-news processing, market intelligence, and AI-assisted quantitative research.

```text
Collect → Understand → Classify → Detect → Store → Notify
```

---
