# Financial Analyst LangGraph

An AI-powered financial data analysis platform that uses LangGraph multi-agent systems to clean, visualize, and analyze financial transaction data through natural language queries.

## Features

- **Smart CSV Cleaning**: AI automatically analyzes and transforms your financial data into a clean, standardized format
- **Natural Language Queries**: Ask questions about your finances in plain English
- **Automatic Visualizations**: Generate charts and graphs based on your queries
- **Markdown Reports**: Get detailed financial summaries and insights
- **Conversational Interface**: Chat with your financial data
- **Database-Backed File Management**: Clean file naming with SQLite database tracking
- **File Relationships**: Automatic tracking of original, cleaned, and report files
- **Easy File Management**: Delete transaction files with one click

## Tech Stack

- **Frontend**: Next.js 16 + React 19 + TypeScript + Tailwind CSS
- **Backend**: FastAPI + Python 3.11 + SQLAlchemy + SQLite
- **AI**: LangGraph + LangChain with OpenRouter LLMs
- **Data Processing**: Pandas + Matplotlib

## Prerequisites

- **Python 3.11+**
- **Node.js 18+** and npm
- **OpenRouter API Key** (get one at [openrouter.ai](https://openrouter.ai))
- **LangSmith API Key** (optional, for tracing - get one at [smith.langchain.com](https://smith.langchain.com))

## Installation

### Quick Setup (Recommended)

Run the automated setup script:

```bash
./setup.sh
```

This will:

- Create Python virtual environments for backend and ML
- Install all dependencies
- Initialize the SQLite database
- Install frontend npm packages

### Manual Setup

#### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd "Financial Analyst LangGraph"
```

#### 2. Set Up the Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
python scripts/init_database.py  # Initialize database
```

#### 3. Set Up the ML Module

```bash
cd ../machine_learning
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the `machine_learning` directory:

```env
API_KEY=sk-or-v1-your-openrouter-api-key
CHAT_MODEL=openai/gpt-oss-20b:free
CODER_MODEL=kwaipilot/kat-coder-pro:free
LLM_URL=https://openrouter.ai/api/v1

# Optional: For tracing with LangSmith
LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_API_KEY=your-langsmith-api-key
LANGSMITH_PROJECT=your-project-name
```

### 4. Set Up the Frontend

```bash
cd ../frontend
npm install
```

## Running the Application

### Option 1: Using the Startup Scripts (Recommended)

From the project root directory:

```bash
# Terminal 1 - Start the backend
./run_backend.sh

# Terminal 2 - Start the frontend
./run_frontend.sh
```

### Option 2: Manual Start

**Start the Backend:**

```bash
cd backend
source venv/bin/activate  # On Windows: venv\Scripts\activate
python main.py
```

**Start the Frontend:**

```bash
cd frontend
npm run dev
```

The application will be available at:

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Usage

### 1. Upload Your Financial Data

1. Navigate to http://localhost:3000
2. Upload a CSV file with your financial transactions
3. Click "Clean Data" to let the AI standardize your data

**Expected CSV Format**: Any CSV with transaction data. The AI will automatically detect and map columns to the standard format (Date, Description, Category, Amount).

### 2. Chat with Your Data

1. After cleaning, click the "Chat" button next to your file
2. Ask questions like:
   - "Show me my spending by category"
   - "Create a chart of my monthly expenses"
   - "What were my biggest expenses last month?"
   - "Summarize my spending patterns"

### 3. View Results

The AI will automatically:

- Generate charts (when appropriate)
- Create markdown reports with tables and insights
- Provide conversational answers to your questions

## How It Works

The application uses a multi-agent LangGraph system:

1. **Unified Agent**: Classifies your query and routes to the appropriate specialist
2. **Cleaning Agent**: Analyzes and transforms your CSV data with self-healing retry logic
3. **Chart Agent**: Generates matplotlib visualizations based on your query
4. **Summary Agent**: Creates detailed markdown reports with financial insights
5. **Chat Agent**: Provides conversational answers to your questions

All agents use LLMs to understand your data and generate Python code that's executed safely to produce results.

## Database & File Management

### Clean File Naming

The application uses a database-backed file management system with clean, unique IDs:

**Before (Old System):**

```
20251223_155402_20251223_155358_transactions_cleaned.csv  ❌ Double timestamp
```

**After (New System):**

```
hyGzQnwfpG.csv                    ✅ Original file
hyGzQnwfpG_cleaned.csv            ✅ Cleaned file
hyGzQnwfpG_cleaned_report.txt     ✅ Cleaning report
```

### Database Schema

The SQLite database tracks:

- **files**: File metadata (ID, original filename, path, size, row/column counts, status)
- **file_relationships**: Links between original, cleaned, and report files
- **file_metadata**: Extensible key-value metadata storage

### Migration Tool

If you have existing files with timestamp-based naming:

```bash
cd backend
source venv/bin/activate

# Preview changes (dry run)
python scripts/migrate_existing_files.py

# Execute migration
python scripts/migrate_existing_files.py --execute
```

This creates backups and generates a migration map for rollback if needed.

## Project Structure

```
Financial Analyst LangGraph/
├── frontend/              # Next.js web interface
├── backend/               # FastAPI REST API
├── machine_learning/      # LangGraph AI agents
├── run_backend.sh         # Backend startup script
└── run_frontend.sh        # Frontend startup script
```

## Troubleshooting

**Backend won't start:**

- Make sure Python 3.11+ is installed
- Verify virtual environment is activated
- Check that all dependencies are installed: `pip install -r requirements.txt`

**Frontend won't start:**

- Ensure Node.js 18+ is installed
- Delete `node_modules` and run `npm install` again
- Clear the `.next` cache: `rm -rf .next`

**AI responses are slow:**

- Free OpenRouter models may have rate limits
- Consider upgrading to faster paid models in the `.env` file

**CSV cleaning fails:**

- Ensure your CSV has transaction-like data (dates, descriptions, amounts)
- Check the backend logs for detailed error messages
- The AI will retry up to 3 times to fix issues automatically

## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
