## Farm Vaidya Voice Agent – V4 (Latest - January 9, 2026)

### Overview
Farm Vaidya V4 is a website-based conversational voice agent designed exclusively to answer Farm Vaidya–related business queries. It is **not** intended for general agriculture advisory or farmer problem-solving.

### Tech Stack

**Pipecat Version:** 0.0.98  
**Python Version:** 3.12.3 
**Language Support:** English → English only

#### Speech-to-Text (STT)
- **Supported Providers:**
  - **Sarvam** (✅ Recommended & Currently Used)
  - **Deepgram** (Not yet experimented)
  - **Soniox** (⚠️ Not supported currently – not giving transcripts correctly as per language switch)
    - *Issue:* English transcripts are being returned in Hindi and other languages

#### Text-to-Speech (TTS)
- **Primary:** Murf.ai – Aarav Voice ID
- **Options:** Murf, elevenlabs, cartesia, sarvam, azure
- **Note:** Sarvam TTS has response speed issues and is not recommended
- **elevenlabs, cartesia, azure :**  (Not yet experimented)

#### LLM Configuration
- **Primary LLM:** Azure OpenAI (✅ Recommended)
- **Alternative:** OpenAI (Optional if required)
- **Models:**
  - **GPT-4o:** ✅ Recommended
  - **GPT-4o mini:** ❌ Not recommended (limited capability, not efficient in handling language switching)

#### Data & Retrieval
- **Database:** Embedded directly in the System Prompt
- **LightRAG:** Not implemented

### System Prompt Rules
- Customer name and phone number are **NOT mandatory**
- Agent will request name and phone number **only after** the customer says **"Thank you"**
- Agent will **not respond** to:
  - General agriculture questions
  - Farmer advisory queries
  - Any query outside Farm Vaidya's offerings

### Intended Use
- **Deployment:** Specifically designed for website deployment
- **Functionality:** Farm Vaidya marketing & information voice agent
- **Scope:** Answers only:
  - Company details
  - Products
  - Solutions
  - Use cases
  - Pricing
  - Contact information

---

## Key Features Now Documented

### ✨ LLM Provider Flexibility
- Single environment variable switch: `LLM_PROVIDER=azure` or `openai`
- No code changes needed to switch providers
- Both providers fully supported and tested

### ✨ Azure OpenAI Integration
- Enterprise-grade security and compliance
- Private deployment in customer's Azure tenant
- SLA guarantees and dedicated capacity
- HIPAA, SOC 2, ISO compliant

### ✨ Easy Configuration
- Clear, commented env.example file
- Step-by-step setup guides
- Multiple documentation levels:
  - README.md: Overview and quick start
  - AZURE_OPENAI_GUIDE.md: Detailed Azure guide
  - Troubleshooting: Common issues and solutions

### ✨ Production Ready
- Comprehensive error handling
- Detailed troubleshooting section
- Cost optimization guidance
- Scalability considerations

## Documentation Structure

```
pipecat-quickstart-backup/
├── README.md                  # Current Updates (Specific for this Repo)
├── AZURE_OPENAI_GUIDE.md      # Azure-specific guide (new)
├── env.example                # Configuration template (updated)
├── bot.py                     # Implementation (with comments)
├── Dockerfile                 # For Cloud deployment
├── pyproject.toml             # Has all the Requirements
├── pcc-deploy.toml            # Used for deploying to pipecatcloud via CLI 
├── DOCUMENTATION.md           # Main documentation
├── uv.lock                    # the exact versions to install for reproducibility
└── resource_documents.txt     # contains all the Knowledge
```

## Testing Status

✅ Standard OpenAI: Working  
✅ Azure OpenAI: Working (404 error fixed)  
✅ Provider switching: Tested and working

## Next Steps for Users

1. **New Users**: Follow DOCUMENTATION.md quick start
2. **Azure Users**: Read AZURE_OPENAI_GUIDE.md
3. **Troubleshooting**: Check DOCUMENTATION.md → Troubleshooting section
4. **Configuration**: Copy env.example to .env and customize

---

**Last Updated**: January 9, 2026  
**Status**: ✅ Complete and Production Ready


## 🚀 Quick Start (Local)

### 1. Clone the Repository

```bash
git clone https://github.com/farmvaidya-ai/pipecat_agent_v4.git
cd pipecat-agent_v4
```

### 2. Install Dependencies

Using **uv** (Recommended - Fast):
```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync
```

Using **pip** (Alternative):
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .
```

### 3. Configure Environment Variables

```bash
# Copy example environment file
cp env.example .env

# Edit .env with your API keys
nano .env  # or use your preferred editor
```

### 4. Run the Bot

```bash
# Using uv
uv run bot.py

# Using python directly
python bot.py
```

You should see:
```
🚀 Starting Pipecat bot...
⏳ Loading models and imports (20 seconds, first run only)
✅ All components loaded successfully!
✅ Loaded knowledge base: 180000 characters
🌐 Bot running at http://localhost:7860
```

---
## Build & Push Docker Image

```bash
# Login to Docker Hub
docker login

# Build image (replace with your username) & Push to Docker Hub
docker buildx build --platform linux/arm64 -t YOUR_DOCKERHUB_USERNAME/pipecat-agent_v4:0.1 . --push
```
---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         User's Browser                           │
│  (WebRTC Client - Microphone → Speaker)                         │
└────────────────┬───────────────────────────────────────────────┘
                 │
                 │ WebRTC Audio Stream
                 │
┌────────────────▼───────────────────────────────────────────────┐
│                    Pipecat Pipeline                             │
│                                                                  │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐     │
│  │   Silero VAD │───▶│  STT Service │───▶│ LLM Context  │     │
│  │  (Voice Det) │    │   (Sarvam/   │    │  Aggregator  │     │
│  └──────────────┘    │   Soniox)    │    └──────┬───────┘     │
│                      └──────────────┘            │              │
│                                                   │              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────▼───────┐     │
│  │Transport Out │◀───│  TTS Service │◀───│ LLM Service  │     │
│  │  (Speaker)   │    │   (Azure/    │    │ (OpenAI/Azure│     │
│  └──────────────┘    │    Murf)     │    │  + Knowledge)│     │
│                      └──────────────┘    └──────────────┘     │
└──────────────────────────────────────────────────────────────┘
```
---
## Murf TTS integration steps:

Using uv
```
uv add pipecat-murf-tts
```
Check if the following import is present: 
```
from pipecat_murf_tts import MurfTTSService
```
---


