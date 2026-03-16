# Quick Start Guide - ENA REST MCP

Get your ENA REST MCP server up and running in 5 minutes!

## 📍 Project Location
```
/Users/sumithraraju/Projects/ENA-MCP
```

## 🚀 Quick Setup

### Step 1: Navigate to Project
```bash
cd /Users/sumithraraju/Projects/ENA-MCP
```

### Step 2: Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment
```bash
cp .env.example .env
# Edit .env with your settings (optional for public ENA access)
```

### Step 5: Run Tests
```bash
pytest tests/ -v
```

### Step 6: Start Development
```bash
python src/mcp_server/main.py --debug
```

---

## 📚 Project Structure Overview

```
ENA-MCP/
├── src/
│   ├── mcp_server/      → MCP Server implementation (NEXT TO BUILD)
│   ├── ena_api/         → ENA API clients (READY TO USE)
│   └── utils/           → Utilities (READY TO USE)
├── tests/               → Test suite
├── docs/                → Documentation
│   ├── API.md           → API Reference
│   └── ARCHITECTURE.md  → System Design
├── README.md            → Full documentation
└── requirements.txt     → Dependencies
```

---

## 💡 Quick Examples

### Example 1: Search for Samples
```python
from src.ena_api.client import ENAClient
from src.ena_api.sample import SampleAPI

client = ENAClient()
sample_api = SampleAPI(client)

results = sample_api.search(query="Mpox", limit=50)
print(f"Found {len(results.get('hits', []))} samples")
```

### Example 2: Search for Studies
```python
from src.ena_api.client import ENAClient
from src.ena_api.study import StudyAPI

client = ENAClient()
study_api = StudyAPI(client)

results = study_api.search(query="COVID-19", limit=100)
for study in results.get('hits', []):
    print(f"Study: {study['acc']} - {study['study_title']}")
```

### Example 3: Search Runs by Platform
```python
from src.ena_api.client import ENAClient
from src.ena_api.run import RunAPI

client = ENAClient()
run_api = RunAPI(client)

results = run_api.search_by_platform(platform="ILLUMINA", limit=100)
print(f"Found {len(results.get('hits', []))} Illumina runs")
```

---

## 🔍 Validation Examples

### Validate Accession Numbers
```python
from src.utils.validators import validate_accession

# Validate sample accession
is_valid, acc_type = validate_accession("SAMN12345678")
print(f"Valid: {is_valid}, Type: {acc_type}")  # True, sample

# Validate study accession
is_valid, acc_type = validate_accession("PRJNA12345678")
print(f"Valid: {is_valid}, Type: {acc_type}")  # True, study
```

### Validate Search Queries
```python
from src.utils.validators import validate_query

is_valid, error = validate_query("Mpox")
if is_valid:
    print("Query is valid!")
else:
    print(f"Invalid query: {error}")
```

---

## 📊 Project Status

| Component | Status | Notes |
|-----------|--------|-------|
| Project Structure | ✅ Complete | Ready for development |
| ENA API Clients | ✅ Complete | SampleAPI, StudyAPI, RunAPI |
| Utilities | ✅ Complete | Formatters, Validators, Logger |
| MCP Server | 🔄 In Progress | Skeleton ready, needs implementation |
| Documentation | ✅ Complete | API.md, ARCHITECTURE.md |
| Tests | 🔄 In Progress | Base structure ready |
| Git Repository | ✅ Complete | 2 commits, main branch |

---

## 🎯 What to Do Next

### For Development:
1. Review the architecture in `docs/ARCHITECTURE.md`
2. Check the API reference in `docs/API.md`
3. Implement MCP tools in `src/mcp_server/main.py`
4. Add more test cases in `tests/`
5. Build out the tool implementations

### For Testing:
```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test file
pytest tests/test_ena_client.py -v
```

### For Code Quality:
```bash
# Format code with black
black src/

# Check style with flake8
flake8 src/

# Type checking
mypy src/
```

---

## 🔐 Authentication (Optional)

If you need to access authenticated Webin services:

1. Edit `.env`:
```
ENA_WEBIN_USERNAME=your_username
ENA_WEBIN_PASSWORD=your_password
```

2. Use authentication in code:
```python
from src.ena_api.client import ENAClient

client = ENAClient(
    username="your_username",
    password="your_password"
)
```

---

## 📖 Documentation Files

| File | Purpose |
|------|---------|
| `README.md` | Complete project overview |
| `PROJECT_SETUP_SUMMARY.md` | Detailed setup summary |
| `QUICKSTART.md` | This file - quick reference |
| `docs/API.md` | API reference guide |
| `docs/ARCHITECTURE.md` | System design documentation |
| `requirements.txt` | Python dependencies |
| `.env.example` | Environment configuration template |

---

## 🐛 Troubleshooting

### Virtual Environment Issues
```bash
# If venv not working, try:
python3 -m venv venv --upgrade-deps

# Or use conda:
conda create -n ena-mcp python=3.10
conda activate ena-mcp
```

### Dependency Issues
```bash
# Update pip, setuptools, wheel
pip install --upgrade pip setuptools wheel

# Reinstall dependencies
pip install --force-reinstall -r requirements.txt
```

### Import Errors
```bash
# Make sure you're in the project root
cd /Users/sumithraraju/Projects/ENA-MCP

# Add to PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:/Users/sumithraraju/Projects/ENA-MCP"
```

---

## 🔗 Useful Commands

```bash
# Project navigation
cd /Users/sumithraraju/Projects/ENA-MCP

# Activate virtual environment
source venv/bin/activate

# Install/update dependencies
pip install -r requirements.txt

# Run tests
pytest tests/ -v

# Start server (when implemented)
python src/mcp_server/main.py

# Check git status
git status

# View commit history
git log --oneline

# Format code
black src/

# Type check
mypy src/
```

---

## 📞 Need Help?

1. **Check Documentation**: `docs/ARCHITECTURE.md` and `docs/API.md`
2. **Review Examples**: Look at `tests/test_ena_client.py` for usage patterns
3. **Check README**: `README.md` has comprehensive information
4. **Review API Reference**: `docs/API.md` documents all tools

---

## ✅ Checklist for Getting Started

- [x] Clone/navigate to project directory
- [ ] Create virtual environment
- [ ] Install dependencies
- [ ] Copy and configure .env file
- [ ] Run tests to verify setup
- [ ] Review documentation
- [ ] Start implementing features
- [ ] Write tests for new features
- [ ] Make git commits regularly

---

## 🎉 You're Ready!

Your ENA REST MCP project is now set up and ready for development. Follow the steps above to get started, and refer to the documentation for detailed information about each component.

**Happy Coding!** 🚀

---

**Last Updated**: March 16, 2026
**Project**: ENA REST MCP - Google Summer of Code 2026
