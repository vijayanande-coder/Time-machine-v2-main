# 🌍 TIME MACHINE
### AI-Powered Environmental Decision Intelligence

<p align="center">

**Understand yesterday. Analyze today. Shape tomorrow.**

An intelligent environmental decision-support platform that evaluates the consequences of present-day development decisions through historical insights, scientific simulations, multi-agent AI analysis, and future environmental scenarios (2030–2060).

</p>

<p align="center">

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Application-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-1C3C3C?style=for-the-badge)
![AI](https://img.shields.io/badge/AI-Environmental_Intelligence-228B22?style=for-the-badge)
![Database](https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

</p>

---

## 🌱 About the Project

**TIME MACHINE** is an AI-powered environmental decision intelligence platform designed to help users understand how today's infrastructure and development decisions can influence the environment, society, and natural resources over time.

From dam construction and highway development to urban expansion, deforestation, and renewable energy projects, every major decision can have long-term environmental consequences.

TIME MACHINE brings together:

- 🤖 Multi-agent AI intelligence using LangGraph.
- 🌎 Real-world environmental and climate data.
- 🔬 Scientific environmental screening models.
- 📊 Interactive environmental analytics.
- 🔮 Future scenario simulation (2030–2060).
- ♻️ Sustainable alternative evaluation.
- 📄 Automated environmental assessment reports.

The platform follows a simple philosophy:

**PAST → PRESENT → FUTURE**

Understand historical conditions, evaluate present decisions, and explore possible environmental futures.

---

## ✨ Key Features

### 1. 🏡 Environmental Command Centre

A centralized dashboard providing an overview of environmental assessments and project intelligence.

- Assessment statistics from SQLite.
- Scenario and report tracking.
- Data connector status.
- Past–Present–Future timeline.
- Recent assessment history.
- One-click access to previous assessments.

### 2. 📝 Intelligent Decision Input System

Evaluate different types of development and infrastructure decisions.

Supported decision categories:

| Category | Example |
|---|---|
| Water Infrastructure | Dam construction |
| Transportation | Highway development |
| Urban Development | Urban expansion |
| Forestry | Deforestation and afforestation |
| Renewable Energy | Solar and wind projects |
| Industrial Development | Industrial expansion |
| Natural Resources | Mining activities |
| River Management | River diversion |
| Agriculture | Agricultural expansion |
| Infrastructure | Other development projects |

Additional capabilities:

- Dynamic project input forms.
- Location and geographical information.
- State and district selection.
- Coordinate autofill.
- Example project presets.
- Smart description helper.
- Interactive project location map.
- Input validation.

### 3. 🤖 Five-Agent AI Intelligence System

TIME MACHINE uses a coordinated five-agent LangGraph workflow to analyze environmental decisions.

| AI Agent | Responsibility |
|---|---|
| 🔍 Research Agent | Retrieves environmental information, datasets and relevant documents. |
| 🌿 Environmental Impact Agent | Evaluates environmental consequences using scientific screening models. |
| 🔮 Future Scenario Agent | Explores possible environmental trajectories from 2030 to 2060. |
| ♻️ Solution Agent | Identifies sustainable alternatives and mitigation strategies. |
| 🛡️ Verification Agent | Checks calculations, consistency, assumptions, uncertainty and data quality. |

**Workflow:** Research → Impact Analysis → Future Scenarios → Alternative Solutions → Verification.

Agent execution status and available runtime telemetry are presented through the application interface.

### 4. 🌎 Environmental Impact Analysis

Analyze environmental impacts across five major domains.

**Water Analysis**
- Water balance.
- Water availability.
- Water demand.
- Reservoir and downstream flow indicators.
- Potential water stress.

**Land-Use Analysis**
- Land-use changes.
- Agricultural land impacts.
- Urban expansion.
- Land degradation indicators.

**Climate Analysis**
- Temperature trends.
- Rainfall and precipitation patterns.
- Climate variability.
- Historical climate indicators.

**Forestry & Environment**
- Forest-related impacts.
- Vegetation changes.
- Environmental risks.
- Restoration opportunities.

**Transportation**
- Infrastructure-related environmental indicators.
- Transport impacts.
- Estimated emissions where supported by the model.

Each analysis includes relevant numerical indicators, interactive charts, explanations, assumptions and uncertainty information.

### 5. 🔮 Future Scenario Explorer (2030–2060)

Explore how different decisions may influence environmental conditions over time.

Compare three scenarios:

- **Business as Usual**
- **Proposed Development**
- **Sustainable Alternative**

Explore modeled outcomes for:

| Year | Scenario Analysis |
|---|---|
| 2030 | Near-term environmental changes |
| 2040 | Medium-term environmental trends |
| 2050 | Long-term environmental impacts |
| 2060 | Extended environmental scenarios |

Features:
- Interactive year selection.
- Scenario assumption sliders.
- Rainfall shift adjustments.
- Demand growth adjustments.
- Ecological flow reserve adjustments.
- Comparative line and bar charts.
- Environmental change indicators.

All future outputs are conditional model simulations, not guaranteed predictions.

### 6. ♻️ Alternative Solutions & Decision Intelligence

Compare the proposed development decision against sustainable alternatives.

Evaluate:

- Environmental impact.
- Water requirements.
- Land requirements.
- Social implications.
- Long-term sustainability.
- Implementation feasibility.

Visualize comparisons using:

- Alternative comparison matrices.
- Weighted scoring.
- Radar charts.
- Comparative bar charts.
- Trade-off analysis.

Includes an optional conceptual **Jayakwadi 3D Twin** for dam and river-related exploration.

### 7. 🧠 AI Environmental Assistant

An interactive environmental question-answering system.

Ask questions such as:

- What happens if a dam is constructed in this region?
- How can urban expansion affect water resources?
- What are the environmental consequences of deforestation?
- Which development alternative is more sustainable?
- What could change between 2030 and 2060?

The assistant uses available assessment information, simulation results, retrieved documents and Gemini AI when configured.

**Offline support:** A deterministic, rule-based explanation engine is available when Gemini API is not configured.

### 8. 📚 Environmental Knowledge Base (RAG)

A document-based environmental knowledge and retrieval system powered by ChromaDB.

Supported ingestion formats:

- PDF
- CSV
- JSON
- Webpages

Features:
- Document ingestion.
- Text retrieval.
- Context-aware environmental information.
- Relevant source references.
- Knowledge-based AI explanations.

### 9. 📄 Reports & Assessment History

Generate and manage environmental assessment reports.

Report contents include:

- Executive summary.
- Project information.
- Environmental findings.
- Water and land-use analysis.
- Climate and forestry insights.
- Future scenario comparisons.
- Sustainable recommendations.
- Verification findings.
- Assumptions and limitations.

Export options:
- PDF environmental assessment reports.
- CSV data exports.

Previous assessments are stored in SQLite and can be searched, reopened, deleted and exported.

---

## 🏗️ System Architecture

TIME MACHINE follows a modular architecture combining frontend components, AI agents, scientific simulations, data connectors and persistent storage.

```text
                  TIME MACHINE
          Environmental Intelligence Platform
                          |
             Streamlit User Interface
                          |
              User Decision / Input
                          |
                LangGraph Workflow
                          |
       ┌──────────────────┴──────────────────┐
       |                                     |
   Research Agent                      Data Retrieval
       |                                     |
   Impact Agent                  NASA POWER / World Bank
       |                         India / Maharashtra Sources
   Scenario Agent                           |
       |                                  ChromaDB
   Solution Agent                           |
       |                                     |
   Verification Agent                       |
       |                                     |
       └──────────────┬──────────────────────┘
                      |
             Scientific Simulation
                      |
           Environmental Assessment
                      |
       ┌──────────────┴──────────────┐
       |                             |
  Future Scenarios              Alternatives
       |                             |
       └──────────────┬──────────────┘
                      |
              Reports & History
                      |
                  SQLite
```

### Technology Stack

| Layer | Technologies |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| UI Components | Custom CSS, Streamlit Components |
| AI Orchestration | LangGraph |
| AI Integration | Google Gemini |
| Data Validation | Pydantic |
| Data Processing | Pandas, NumPy |
| Data Visualization | Plotly |
| Geographical Visualization | Folium, PyDeck |
| Vector Database | ChromaDB |
| Relational Database | SQLite |
| Scientific Modeling | Custom Python Simulation Engines |
| Reporting | PDF and CSV Generation |

---

## 📡 Environmental Data Sources

TIME MACHINE integrates environmental and development information from public data sources.

| Data Source | Purpose |
|---|---|
| NASA POWER | Climate and meteorological data |
| World Bank Open Data | Environmental and development indicators |
| India-WRIS | Indian water-resource information |
| Maharashtra WRD / GSDA | Maharashtra water-resource information |
| IMD | Meteorological information |
| Bhuvan | Geographical and land-related information |
| ChromaDB Knowledge Base | Retrieved environmental documents |

**Data transparency:** The platform distinguishes retrieved observations, climatological averages, user inputs, estimated values and modeled scenario outputs.

Some operational government data services require registration, approved access or manually uploaded documents.

---

## 📁 Project Structure

```text
TIME-MACHINE/
│
├── agents/
│   ├── ai_guide.py
│   ├── impact_agent.py
│   ├── research_agent.py
│   ├── scenario_agent.py
│   ├── schemas.py
│   ├── solution_agent.py
│   └── verification_agent.py
│
├── backend/
│   ├── agents/
│   ├── data_sources/
│   ├── data/
│   ├── reports/
│   ├── simulation/
│   ├── tools/
│   ├── assistant.py
│   ├── graph.py
│   ├── llm.py
│   └── state.py
│
├── components/
│   ├── immersive_ui.py
│   └── ui.py
│
├── database/
│   └── db.py
│
├── data/
│   ├── uploads/
│   ├── academy_content.py
│   ├── loaders.py
│   ├── retrieval.py
│   └── sources.py
│
├── frontend/
│   ├── pages/
│   ├── components.py
│   └── styles.py
│
├── reports/
│   └── generate_report.py
│
├── simulation/
│   ├── environmental_model.py
│   ├── jayakwadi_model.py
│   ├── land_use_model.py
│   ├── transport_model.py
│   └── water_model.py
│
├── tests/
│   └── test_time_machine.py
│
├── visualizations/
│   ├── charts.py
│   ├── earth_portal.py
│   ├── engine_adapter.py
│   ├── jayakwadi_twin.py
│   ├── maps.py
│   └── world_explorer.py
│
├── workflow/
│   └── graph.py
│
├── app.py
├── config.py
├── requirements.txt
├── requirement.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## ⚙️ Installation & Setup

### Prerequisites

Make sure you have installed:

- Python 3.x
- Git
- pip
- A code editor such as Visual Studio Code

### Step 1: Clone the Repository

```bash
git clone https://github.com/vijayanande-coder/Time-machine-v2-main.git
```

### Step 2: Open the Project Directory

```bash
cd Time-machine-v2-main
```

### Step 3: Create a Virtual Environment

```bash
python -m venv .venv
```

### Step 4: Activate the Environment

**Windows PowerShell:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Windows Command Prompt:**

```cmd
.venv\Scripts\activate.bat
```

**macOS / Linux:**

```bash
source .venv/bin/activate
```

### Step 5: Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 6: Configure Environment Variables

Create a `.env` file from the example:

**Windows:**

```cmd
copy .env.example .env
```

**macOS / Linux:**

```bash
cp .env.example .env
```

### Step 7: Run the Application

```bash
python -m streamlit run app.py
```

The application will start locally. Open the URL displayed in your terminal, usually:

```text
http://localhost:8501
```

---

## 🔑 API Configuration

TIME MACHINE supports optional Google Gemini integration.

Open your `.env` file and configure:

```env
GOOGLE_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
TAVILY_API_KEY=your_tavily_api_key_here
```

### Operating Modes

**AI-Powered Mode**

When valid Gemini credentials are configured, the platform can use Gemini for AI-generated environmental explanations.

**Offline Deterministic Engine**

When Gemini credentials are missing or unavailable, the application uses its deterministic analysis and rule-based explanation capabilities.

The platform does not falsely represent offline responses as LLM-generated answers.

---

## 🧪 Running Verification Tests

Execute the project verification tests using:

```powershell
.\.venv\Scripts\python.exe tests\test_time_machine.py
```

These tests help verify core project functionality.

---

## 🔒 Security & Data Integrity

- Environment credentials are stored outside the source code.
- `.env` is excluded from version control.
- Local database and cache directories are excluded from version control.
- Assessment history is persisted through SQLite.
- Environmental data sources and model outputs are distinguished.
- AI-generated explanations are separated from deterministic calculations.

Never commit private API keys or sensitive credentials to GitHub.

---

## ⚠️ Scientific Scope & Limitations

TIME MACHINE is designed as an environmental decision-support, educational and screening-level analysis platform.

Please consider the following:

1. Scientific models provide screening-level estimates and do not replace calibrated hydrological or engineering models.
2. Outputs do not replace statutory Environmental Impact Assessments (EIA), field surveys or professional engineering studies.
3. Future scenarios from 2030–2060 are conditional model outputs based on stated assumptions, not guaranteed predictions.
4. Data availability and geographical resolution vary across external sources.
5. Some government datasets require registration or manual document uploads.
6. Financial cost estimates are intentionally not fabricated; detailed costs require project-specific BOQs and feasibility studies.

**The purpose of TIME MACHINE is to support informed environmental exploration and sustainable decision-making, not to replace professional scientific or regulatory assessments.**

---

## 🎯 Project Vision

Our vision is to make environmental consequences easier to understand before major development decisions are implemented.

By combining AI intelligence, real-world environmental information, scientific simulations and future scenario exploration, TIME MACHINE aims to encourage more responsible and sustainable development.

**Because every decision made today shapes the environment of tomorrow.**

---

<p align="center">

### 🌍 TIME MACHINE

**Explore the Past. Understand the Present. Shape the Future.**

*Built with Python, AI, Environmental Science and a vision for sustainability.*

</p>
