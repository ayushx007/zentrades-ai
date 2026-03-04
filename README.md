# Clara AI - Onboarding Automation Pipeline

> **Zero-cost** automation pipeline that converts demo and onboarding call transcripts into structured Retell AI agent configurations.

## Overview

This project automates Clara AI's agent onboarding workflow:

1. **Pipeline A** (Demo → v1): Takes a demo call transcript and generates a preliminary Retell agent configuration
2. **Pipeline B** (Onboarding → v2): Takes an onboarding call transcript and updates the agent with confirmed operational details

```
Demo Transcript ──► Pipeline A ──► Account Memo (v1) + Agent Spec (v1)
                                          │
Onboarding Transcript ──► Pipeline B ──► Account Memo (v2) + Agent Spec (v2) + Changelog
```

## Architecture & Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    Clara AI Pipeline                        │
├──────────┬──────────────────────────────────────────────────┤
│          │                                                  │
│  Ingest  │  Transcript (.txt) loaded from data/transcripts/ │
│          │                                                  │
├──────────┼──────────────────────────────────────────────────┤
│          │                                                  │
│ Extract  │  Rule-based extraction (extractor.py)            │
│          │  - Regex + keyword matching                      │
│          │  - Service detection, hours, routing, team info  │
│          │  - Zero LLM cost                                 │
│          │                                                  │
├──────────┼──────────────────────────────────────────────────┤
│          │                                                  │
│ Generate │  Agent spec generation (agent_spec_generator.py) │
│          │  - System prompt with business/after-hours flows │
│          │  - Transfer protocols, fallback logic            │
│          │  - Key variables, tool placeholders              │
│          │                                                  │
├──────────┼──────────────────────────────────────────────────┤
│          │                                                  │
│ Version  │  Versioning & diff (version_manager.py)          │
│          │  - v1 → v2 patch application                     │
│          │  - Structured diff (changes.json)                │
│          │  - Human-readable changelog (changelog.md)       │
│          │                                                  │
├──────────┼──────────────────────────────────────────────────┤
│          │                                                  │
│  Store   │  Outputs saved to outputs/accounts/<id>/v1|v2/   │
│          │  Task tracker items (JSON)                       │
│          │                                                  │
└──────────┴──────────────────────────────────────────────────┘
```

## Project Structure

```
zentrades-project/
├── data/
│   ├── transcripts/
│   │   ├── demo/                    # Demo call transcripts (.txt)
│   │   └── onboarding/             # Onboarding call transcripts (.txt)
│   └── manifest.json               # Batch processing manifest
├── scripts/
│   ├── __init__.py
│   ├── extractor.py                # Rule-based transcript extraction engine
│   ├── agent_spec_generator.py     # Retell agent spec + prompt generator
│   ├── version_manager.py          # Versioning, diffing, changelog generation
│   ├── transcriber.py              # Whisper-based audio transcription
│   └── pipeline.py                 # Main pipeline orchestrator (CLI)
├── workflows/
│   └── clara_pipeline_workflow.json # n8n workflow export
├── outputs/
│   └── accounts/
│       └── <account_id>/
│           ├── v1/
│           │   ├── account_memo.json
│           │   ├── agent_spec.json
│           │   ├── source_transcript.txt
│           │   ├── task.json
│           │   └── metadata.json
│           ├── v2/                  # (after onboarding)
│           │   ├── account_memo.json
│           │   ├── agent_spec.json
│           │   ├── source_transcript.txt
│           │   ├── task.json
│           │   └── metadata.json
│           ├── changelog.md
│           └── changes.json
├── changelog/
│   └── <account_id>_changelog.md
├── logs/                           # Pipeline execution logs
├── templates/                      # (reserved for prompt templates)
├── requirements.txt                # Dependencies for Whisper transcription
└── README.md
```

## How to Run Locally

### Prerequisites

- **Python 3.8+** (core pipeline uses only stdlib — no packages needed)
- **OpenAI Whisper** (optional, only needed if transcribing raw audio — see `requirements.txt`)
- **n8n** (optional, for workflow orchestration via Docker)

### Quick Start

```bash
# Clone the repository
git clone <repo-url>
cd zentrades-project

# 1. Place transcript files in data/transcripts/demo/ and data/transcripts/onboarding/
#    Files should be plain text (.txt)
#    If you only have audio, transcribe first:
#    pip install -r requirements.txt
#    python -m scripts.transcriber audio_file.m4a -o output.txt -m base

# 2. Run Pipeline A on a demo transcript
python scripts/pipeline.py demo data/transcripts/demo/bens_electric_solutions.txt

# 3. Note the account_id from the output (e.g., ACC_BEN_S_ELECTRIC_SOLUTIONS)

# 4. Run Pipeline B on the onboarding transcript
python scripts/pipeline.py onboarding data/transcripts/onboarding/bens_electric_onboarding.txt ACC_BEN_S_ELECTRIC_SOLUTIONS

# 5. Run batch mode (processes all files in data/transcripts/)
python scripts/pipeline.py batch

# 6. Or run batch with manifest
python scripts/pipeline.py batch --manifest data/manifest.json
```

### How to Plug in Dataset Files

1. Save demo call transcripts as `.txt` files in `data/transcripts/demo/`
2. Save onboarding call transcripts as `.txt` files in `data/transcripts/onboarding/`
3. Name files consistently (e.g., `bens_electric_solutions.txt` for both demo and onboarding)
4. Optionally update `data/manifest.json` with file entries for batch processing

### Where Outputs Are Stored

All outputs are stored in `outputs/accounts/<account_id>/`:

| File | Description |
|------|-------------|
| `v1/account_memo.json` | Structured data extracted from demo call |
| `v1/agent_spec.json` | Retell agent configuration (v1 - preliminary) |
| `v2/account_memo.json` | Updated data after onboarding |
| `v2/agent_spec.json` | Retell agent configuration (v2 - confirmed) |
| `changelog.md` | Human-readable list of changes v1 → v2 |
| `changes.json` | Machine-readable diff |
| `*/task.json` | Task tracker item (Asana substitute) |
| `*/metadata.json` | Version metadata |

## n8n Setup (Workflow Orchestration)

### Running n8n Locally via Docker

```bash
# Start n8n
docker run -it --rm \
  -p 5678:5678 \
  -v ~/.n8n:/home/node/.n8n \
  -v $(pwd):/data/project \
  -e PROJECT_DIR=/data/project \
  -e TRANSCRIPT_DIR=/data/project/data/transcripts \
  n8nio/n8n

# Or use docker-compose:
# docker-compose up -d
```

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PROJECT_DIR` | Project root directory | Current directory |
| `TRANSCRIPT_DIR` | Transcript files directory | `data/transcripts` |

### Import Workflow

1. Open n8n at `http://localhost:5678`
2. Go to **Workflows** → **Import from File**
3. Select `workflows/clara_pipeline_workflow.json`
4. Configure environment variables in n8n Settings
5. Activate the workflow

### Running Batch via n8n

The workflow automatically scans for new transcript files and routes them to the appropriate pipeline. You can also trigger it manually from the n8n UI.

## Retell Setup

### Create Account

1. Go to [retellai.com](https://retellai.com) and create a free account
2. Navigate to **Settings** → **API Keys** to get your API key (if available on free tier)

### Manual Agent Configuration (Free Tier)

If Retell's free tier doesn't support programmatic agent creation:

1. Run the pipeline to generate `agent_spec.json`
2. Open Retell Dashboard → **Create New Agent**
3. Copy the `system_prompt` from the generated spec into the agent's **System Prompt** field
4. Configure the following from the spec:
   - **Agent Name**: `agent_name` field
   - **Voice**: Set to match `voice_style`
   - **Transfer Settings**: Configure based on `call_transfer_protocol`
   - **Variables**: Enter values from `key_variables`
5. Save and test the agent

## LLM Usage

**This pipeline uses ZERO paid LLM calls.** All extraction is done via:

- Regex pattern matching for structured data (phone numbers, emails, addresses)
- Keyword dictionaries for service detection
- Rule-based inference for business hours, routing, and flow generation
- Template-based prompt generation

No API keys are needed. No external AI services are called.

## Known Limitations

1. **Extraction accuracy**: Rule-based extraction may miss nuanced or unusual phrasing. A production system would benefit from an LLM-assisted extraction layer.
2. **Whisper transcription**: Whisper (base model) may mis-transcribe numbers (e.g., "ninety" vs "ninety-eight"). Manual review of pricing data is recommended.
3. **Jobber integration**: Currently not live — the pipeline generates a task tracker JSON as a substitute for Asana/Jobber integration.
4. **Retell API**: Agent specs are generated as JSON files; actual Retell API integration would require a paid tier.
5. **Single speaker detection**: The extractor doesn't distinguish between speakers in the transcript — it relies on content patterns rather than speaker labels.

## What I Would Improve with Production Access

- **LLM-assisted extraction**: Use a local LLM (e.g., Llama, Mistral) for more nuanced data extraction
- **Whisper upgrades**: The built-in transcriber (`scripts/transcriber.py`) currently uses the base model — upgrading to `medium` or `large-v3` would improve accuracy on numbers and proper nouns
- **Live Retell API**: Programmatically create/update agents via Retell's API
- **Asana/Jira integration**: Create real task items with webhooks
- **CRM sync**: Direct Jobber/ServiceTitan integration for job creation
- **Conflict resolution UI**: Interactive dashboard for resolving v1 → v2 conflicts
- **Confidence scoring**: Flag low-confidence extractions for human review
- **Multi-language support**: Handle calls in French, Spanish, etc.

## Evaluation Checklist

- [x] Runs end-to-end on transcript files — Pipeline A and B fully automated
- [x] Clean architecture — Modular: extractor, generator, versioner, orchestrator
- [x] No hallucination — Only extracts explicitly stated information; unknowns flagged
- [x] Versioning — v1 (demo) → v2 (onboarding) with structured diff and changelog
- [x] Prompt discipline — Business hours flow + after-hours flow + transfer/fallback protocols
- [x] Zero cost — No paid APIs, no LLM calls, pure Python stdlib
- [x] Idempotent — Running twice produces same outputs without corruption
- [x] Batch capable — Processes multiple accounts via CLI or n8n
- [x] Logged — Full pipeline logs in `logs/` directory
- [x] Reproducible — Clone, add transcripts, run `python scripts/pipeline.py`
