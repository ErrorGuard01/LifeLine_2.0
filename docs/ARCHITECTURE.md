# Life Line: Smart Disaster Response & Resource Allocation System
## System Architecture & Mathematical Foundations

### 1. Introduction & Overview
Life Line is a unified, multi-stakeholder, AI-assisted, offline-first emergency management platform designed to turn raw citizen disaster reports into verified, prioritised, and actionable dispatch missions.

```mermaid
flowchart TD
    CR["Citizen Report<br/>(Text, Photo, GPS, Audio)"] --> NLP["NLP Disaster Classifier"]
    CR --> WHISPER["Whisper Speech-to-Text"]
    CR --> YOLO["YOLO Image Validation"]
    
    NLP --> GATE["Duplicate Detection &<br/>Multimodal Verification Gate"]
    WHISPER --> GATE
    YOLO --> GATE
    
    GATE --> PRIO["5-Level Priority Classification<br/>(Levels 1 to 5)"]
    PRIO --> DISPATCH["Geospatial Dispatch Engine<br/>O(n log n + E log V)"]
    
    DISPATCH --> RESCUER["Rescue Team Mission Board"]
    DISPATCH --> HOSP["Capacity-Aware Hospital Alert"]
    DISPATCH --> VOL["Volunteer Task Coordinator"]
```

---

### 2. Mathematical Formulations & Key Algorithms

#### 2.1 Multimodal Duplicate Detection (Equation 3.1)
When an emergency report arrives, it is evaluated against active incidents in the geographic neighborhood (radius $D_{\max} = 5.0\text{ km}$):

$$S = \alpha T + \beta I + \gamma G$$

Where:
- $T \in [0, 1]$ is the Text Similarity computed via token cosine / TF-IDF overlap:
  $$T = \frac{\mathbf{u} \cdot \mathbf{v}}{\|\mathbf{u}\| \|\mathbf{v}\|}$$
- $I \in [0, 1]$ is the Visual Image Similarity computed via perceptual structural hash Hamming distance:
  $$I = 1 - \frac{\text{HammingDist}(H_1, H_2)}{N_{\text{bits}}}$$
- $G \in [0, 1]$ is the Geographic Similarity derived from the Haversine distance $d$:
  $$G = \max\left(0, 1 - \frac{d(lat_1, lon_1, lat_2, lon_2)}{D_{\max}}\right)$$
- Default weights: $\alpha = 0.35$, $\beta = 0.25$, $\gamma = 0.40$.
- Threshold: If $S \ge 0.65$, the report is merged into the existing incident and victim counts/media are aggregated. If $S < 0.65$, a new incident is registered.

#### 2.2 Multimodal Confidence Fusion & Verification Gate
Reports are gated by multimodal confidence fusion:
$$\text{Confidence}_{\text{fused}} = \frac{\sum w_m C_m}{\sum w_m} + \text{Bonus}_{\text{synergy}} + \text{Bonus}_{\text{agreement}}$$
- Only reports with $\text{Confidence}_{\text{fused}} \ge 0.60$ proceed directly to priority classification.
- Low-confidence reports are queued for Incident Commander manual review, ensuring genuine reports in minority dialects are never permanently dropped (Ethical Human-in-the-Loop, Section 6.4).

#### 2.3 Five-Level Priority Classification
Priority levels range from Level 1 (Least risky) to Level 5 (Critical/Catastrophic):
- **Level 5**: Structural collapse, active fire trapping victims, severe flash flood, $\ge 10$ casualties. Immediate tactical air/ground dispatch.
- **Level 4**: Severe destruction, active hazard, casualties reported, trapped victims.
- **Level 3**: Significant damage, active emergency, road partially blocked.
- **Level 2**: Moderate localized emergency, no immediate trapped casualties.
- **Level 1**: Advisory / low-risk monitoring.

#### 2.4 Geospatial Dispatch Complexity
Routing uses Dijkstra / A* with hazard penalty weights avoiding active disaster perimeters:
$$\mathcal{O}(n \log n + E \log V)$$
Where:
- $n$ is candidate rescue units sorted by distance and specialty
- $V$ is the road network intersection nodes
- $E$ is the road segment edges

---

### 3. Database Schema
- **Users**: Citizens, Rescuers, Hospital Admins, Volunteers, Incident Commanders
- **Reports**: Raw citizen submissions (text, audio, photo, GPS, victim count, channel, verification status)
- **Incidents**: Verified incidents aggregating merged reports, priority level, severity score, hazard radius
- **Hospitals**: Total beds, available beds, ICU capacity, trauma level, active incoming transfers
- **RescueTeams**: Team type, location, equipment, status (`available`, `en_route`, `on_scene`)
- **DispatchMissions**: Assigned incident, rescue unit, target hospital, safe route GeoJSON, ETA
- **VolunteerTasks**: Coordinated community aid tasks ensuring zero duplicate effort
