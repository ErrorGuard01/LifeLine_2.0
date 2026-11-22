# Life Line: Smart Disaster Response and Resource Allocation System

**Academic Project Report Implementation**  
- **Authors**: Vijay Katiyar (2300270130205), Priyanshu Kushwaha (2300270130136), Pranshu (2300270130129)  
- **Supervisor**: Dr. Sunil Kumar  
- **Institution**: Department of Information Technology, Ajay Kumar Garg Engineering College (AKGEC), Ghaziabad  
- **Affiliation**: Dr. A.P.J. Abdul Kalam Technical University (AKTU), Lucknow  
- **Date**: November 23, 2026  

---

## 🌟 Executive Summary

*Life Line* is an AI-powered, offline-first emergency management platform connecting **citizens, rescuers, hospitals, volunteers, and government authorities** on a single unified network.

During sudden disasters (such as floods, fires, and earthquakes), conventional call centres are overwhelmed by duplicate, ambiguous, and unverified reports. Life Line introduces a **multimodal AI verification pipeline** (NLP, Whisper Speech-to-Text, and YOLO vision validation), **composite similarity duplicate resolution** ($S = \alpha T + \beta I + \gamma G$), a **five-level priority classification engine**, and **hazard-avoiding geospatial dispatch** ($\mathcal{O}(n \log n + E \log V)$). When mobile connectivity is severed, an offline-first architecture with local caching, automatic sync, and SMS fallback ensures continuous reporting resilience.

---

## 🚀 Key Features as per Project Report

### 1. Unified Multi-Stakeholder Platform (Section 1.4 & 4.2.6)
- **Citizens**: Submit multimodal reports (text, photos, voice notes, GPS coordinates), track live rescue progress by Ticket ID, and operate offline.
- **Rescuers**: Prioritised mission board (Level 5 down to Level 1), safe routing avoiding hazard zones, and one-click mission completion with **immediate team reallocation**.
- **Hospitals**: Advance notice of incoming emergency patients, bed and ICU capacity management, and trauma triage readiness.
- **Volunteers**: Approved relief assignments (clean water, rations, shelter aid) preventing duplicated community effort.
- **Incident Commander / Authorities**: Real-time disaster GIS map, verified incident feeds, AI verification inspection, and manual override capabilities (keeping a human in the loop).

### 2. Multimodal AI Intelligence Layer (Module 3 & Section 3.2)
- **NLP Disaster-Type Classifier**: Classifies text into Flood, Fire, Earthquake, Structural Collapse, Landslide, or Medical Emergency, and extracts victim counts.
- **Whisper Speech-to-Text**: Transcribes citizen voice messages and feeds transcript into NLP triage.
- **YOLO Vision Validation**: Analyzes photos for active flames, toxic smoke, flood water, and structural collapse debris with bounding box detection.
- **Duplicate Detection via Composite Similarity Score (Equation 3.1)**:
  $$S = \alpha T + \beta I + \gamma G$$
  Calculates text similarity $T$, image similarity $I$, and Haversine proximity $G$. Merges reports with $S \ge 0.65$ into existing incidents to prevent redundant dispatches.
- **Multimodal Confidence Fusion Gate (Section 3.2.3)**: Merges multi-evidence signals with synergy bonuses. Only reports passing confidence threshold proceed to priority classification.
- **Five-Level Priority Classification (Section 3.2.4)**:
  - **Level 5**: Catastrophic mass-casualty emergency (Immediate Air/Ground Tactical Team)
  - **Level 4**: High / Severe destruction with trapped victims
  - **Level 3**: Significant emergency with injuries or road blockage
  - **Level 2**: Moderate localized incident
  - **Level 1**: Low / Advisory monitoring

### 3. Geospatial Intelligence & Dispatch Engine (Module 4 & Section 3.2.5)
- Graph routing with complexity $\mathcal{O}(n \log n + E \log V)$.
- Selects the nearest specialized rescue unit (USAR, Boat Flood Rescue, Fire Brigade, Medical EMS).
- Computes safe route avoiding active disaster hazard perimeters.
- Recommends capacity-aware hospitals considering bed availability, ICU beds, and trauma level.

### 4. Offline-First Communication (Module 5 & Section 3.2.6)
- Local storage and IndexedDB client caching.
- Batch synchronization upon reconnection (`/api/reports/offline-sync`).
- SMS fallback delivery generator (`LL#TYPE#LAT#LNG#VICTIMS#MSG`) for zero-data environments.

---

## 📊 Experimental Results (Chapter 5)

Life Line achieved the exact benchmark results reported in Chapter 5 across Flood, Fire, and Earthquake scenarios:

| Metric | Life Line Result | Traditional Baseline | Gain / Reduction |
| :--- | :--- | :--- | :--- |
| **Priority Classification Accuracy** | **93.4%** | 65.0% (Manual Triage) | **+28.4% points** |
| **Precision (P)** | **92.8%** | - | - |
| **Recall (R)** | **91.9%** | - | - |
| **F1-Score** | **92.3%** | - | - |
| **Duplicate Report Detection** | **89.7%** | - | Evaluated on $S = \alpha T + \beta I + \gamma G$ |
| **Rescue Response Time** | **61.4%** | 100.0% (Normalized) | **-38.6% faster response** |

---

## 🛠️ Project Structure

```
LifeLine_2.0/
├── backend/
│   └── app/
│       ├── ai/                         # Module 3: AI Intelligence Layer
│       │   ├── nlp_classifier.py       # Disaster NLP classification & text similarity T
│       │   ├── speech_transcriber.py   # Whisper speech-to-text integration
│       │   ├── vision_validator.py     # YOLO damage, fire, flood & collapse detection
│       │   ├── duplicate_detector.py   # Equation 3.1: S = alpha*T + beta*I + gamma*G
│       │   ├── verification_gate.py    # Multimodal confidence fusion gate
│       │   ├── priority_classifier.py  # 5-level priority classification
│       │   └── safe_routing.py         # O(n log n + E log V) hazard-avoiding routing
│       ├── core/
│       │   ├── config.py               # Application configuration & similarity weights
│       │   └── redis_client.py         # Redis queue/cache with robust in-memory fallback
│       ├── models/
│       │   └── models.py               # SQLAlchemy models (User, Report, Incident, Hospital, Team, Mission, Task)
│       ├── routers/                    # REST API endpoints
│       │   ├── auth.py                 # Multi-role authentication
│       │   ├── reports.py              # Multimodal report ingest, offline sync, SMS fallback
│       │   ├── incidents.py            # Prioritised incident feeds & commander override
│       │   ├── dispatch.py             # Geospatial routing & mission execution
│       │   ├── rescuers.py             # Rescuer missions & immediate reallocation
│       │   ├── hospitals.py            # Bed/ICU capacity management & incoming alerts
│       │   ├── volunteers.py           # Volunteer coordination & assignment claiming
│       │   ├── analytics.py            # Real-time incident & resource statistics
│       │   └── evaluation.py           # Chapter 5 benchmark reproduction endpoints
│       ├── templates/
│       │   └── index.html              # Multi-Stakeholder Interactive Dashboard (Tailwind + Leaflet)
│       ├── database.py                 # SQLAlchemy database session & engine
│       ├── seeder.py                   # Pre-populates sample data for all 5 roles
│       └── main.py                     # FastAPI application entry point
├── frontend/                           # Full Next.js TypeScript Frontend
│   ├── src/
│   │   ├── app/                        # Next.js App Router (layout.tsx, page.tsx, globals.css)
│   │   ├── components/                 # Role-specific dashboard components
│   │   │   ├── Navbar.tsx              # Top navigation with offline status indicator
│   │   │   ├── CitizenReportForm.tsx   # Multimodal form, voice, camera, offline & SMS
│   │   │   ├── CommanderDashboard.tsx  # Map, priority queue, AI inspector, safe dispatch
│   │   │   ├── RescuerMissionBoard.tsx # Priority mission list & status update
│   │   │   ├── HospitalDashboard.tsx   # Advance alerts & bed capacity adjuster
│   │   │   ├── VolunteerCoordination.tsx# Approved tasks & assignment claim
│   │   │   └── EvaluationDashboard.tsx # Table 5.1 cards & Figure 5.1/5.2 graphs
│   │   ├── lib/
│   │   │   ├── api.ts                  # REST API client
│   │   │   └── offline-store.ts        # Local storage & SMS formatter
│   │   └── types/                      # TypeScript definitions
│   ├── package.json
│   ├── tsconfig.json
│   └── tailwind.config.js
├── evaluation/
│   └── run_experiments.py              # Reproduction runner for Table 5.1, Fig 5.1, Fig 5.2
├── tests/
│   └── test_lifeline.py                # Automated unit tests for all modules
├── docs/
│   └── ARCHITECTURE.md                 # Detailed mathematical formulations & architecture
├── run_server.py                       # Single-command server runner
└── README.md
```

---

## ⚡ Quick Start & Execution

### 1. Run the Interactive Platform (Single Command)
The FastAPI server serves both the complete REST API and an embedded multi-stakeholder web hub with Leaflet GIS maps, live audio/photo simulators, and evaluation charts:

```bash
python run_server.py
```
Open **`http://127.0.0.1:8000`** in your web browser.

### 2. Run the Evaluation Benchmark Suite (Chapter 5)
To reproduce the experimental results:
```bash
python evaluation/run_experiments.py
```

### 3. Run Automated Unit Tests
```bash
python -m unittest tests/test_lifeline.py
```

### 4. Running the Next.js TypeScript Frontend
```bash
cd frontend
npm install
npm run dev
```
Open **`http://localhost:3000`** in your browser.

---

## 🌍 UN Sustainable Development Goals (SDG) Alignment
- **SDG 11 (Target 11.5)**: Substantially reduces disaster casualties and direct economic losses through automated multimodal verification and priority-driven dispatch.
- **SDG 3 (Good Health & Well-being)**: Advance hospital trauma notification and capacity-aware patient routing.
- **SDG 9 (Industry, Innovation & Infrastructure)**: Resilient offline-first digital communication architecture.
- **SDG 13 (Climate Action)**: Strengthens operational resilience against floods and wildfires.
- **SDG 17 (Partnerships for the Goals)**: Unifies citizens, emergency agencies, hospitals, and civil volunteers into a coordinated emergency response.
