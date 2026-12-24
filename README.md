# TIME MACHINE — AI-Powered Environmental Decision Intelligence

Understand the environmental consequences of today's decisions. Explore **yesterday**, measure **today**, and simulate **tomorrow (2030–2060)**.

TIME MACHINE is a professional environmental decision-support platform combining live public datasets, Retrieval-Augmented Generation (ChromaDB), deterministic scientific screening models, and a 5-agent LangGraph workflow inside an editorial off-white and deep forest green Streamlit interface.

## Key Features
- **Overview Dashboard**: Real SQLite metrics (*Assessments*, *Scenarios*, *Reports*, *Data Connectors*), `PAST → PRESENT → FUTURE` visual timeline, operating mode status, and recent assessment history with one-click reopen.
- **New Decision Input System**: Dynamic forms for **12 decision categories** (*Dam construction*, *Highway development*, *Urban expansion*, *Deforestation*, *Afforestation*, *Solar energy projects*, *Wind energy projects*, *Industrial development*, *Mining activities*, *River diversion*, *Agricultural expansion*, *Other infrastructure projects*), State/District coordinate autofill, Example presets, Smart Description Helper, validation, and interactive Folium site map.
- **5-Agent LangGraph Workflow (`workflow/graph.py`, `agents/`)**:
  1. *Research Agent* — NASA POWER climatology, World Bank Open Data, India/Maharashtra portal checks, and ChromaDB RAG retrieval.
  2. *Environmental Impact Agent* — Executes category scientific models and generates structured 5-domain impact assessments.
  3. *Future Scenario Agent* — Models 2030, 2040, 2050, and 2060 trajectories under explicit assumptions.
  4. *Solution Agent* — Compares *Original Proposed*, *Alternative 1*, *Alternative 2*, and *Sustainable Alternative* with transparent weighted criteria (no invented costs).
  5. *Verification Agent* — Audits calculation bounds, cross-agent consistency, missing data, uncertainty, and data quality score.
  *(All agent cards show genuine runtime telemetry and execution statuses — zero simulated fake progress.)*
- **Environmental Analysis Dashboard**: Five dedicated tabs (*Water*, *Land-Use*, *Climate*, *Forestry & Environment*, *Transportation*) with KPIs, Plotly charts, plain-language explanations, assumptions, source/period, data classification tags, and uncertainty notes.
- **Future Scenario Explorer (2030–2060)**: Interactive horizon selector, live assumption sliders (rainfall shift, demand growth, eco-flow reserve), delta metrics, and comparative line/bar charts clearly labelled as modelled scenarios.
- **Alternative Solutions Matrix**: Radar and weighted score bar charts, transparent criteria weights, trade-off table, and optional Jayakwadi 3D conceptual twin for dam/river projects.
- **AI Environmental Insights & RAG**: Context-aware Q&A backed by Gemini AI (when configured) or honest **Offline Deterministic Rule-Based Engine**, plus PDF/CSV/JSON/Webpage ingestion into ChromaDB.
- **Reports & History**: Styled 16-section **PDF report with embedded vector charts** (zero external binary dependencies), multi-table CSV export, searchable & filterable SQLite archive, reopen, delete, and export log.

## Setup & Run (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
copy .env.example .env
python -m streamlit run app.py
```

*(In Command Prompt, use `.venv\Scripts\activate.bat` instead of `Activate.ps1`.)*

## Configure Gemini API (Optional)
Edit `.env` and add your Google Gemini API key:
```env
GOOGLE_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
TAVILY_API_KEY=your_tavily_api_key_here
```
- When `GOOGLE_API_KEY` is blank or invalid, the app automatically runs in **Offline Deterministic Engine** mode and never claims to use an LLM.
- Live climate/indicator APIs (NASA POWER, World Bank) work without API keys whenever internet access is available, and cache responses locally under `data/cache/`.
- IMD operational district APIs require IP-whitelisted registration; India-WRIS and Maharashtra WRD/GSDA portals require manual CSV/PDF export uploaded via the **AI Insights & RAG** tab.

## Run Verification Tests
```powershell
.\.venv\Scripts\python.exe tests\test_time_machine.py
```

## Notes & Limitations
- Scientific models are transparent **screening-level** models designed for decision exploration and education — they do not replace calibrated hydrological models (e.g. HEC-RAS, SWAT), statutory EIAs, or field ecological/engineering surveys.
- Financial cost estimates are intentionally omitted (`Requires site BOQ & feasibility study`) rather than fabricated.
- Future 2030–2060 outputs are conditional modelled scenarios under explicit assumptions, not guaranteed predictions.
