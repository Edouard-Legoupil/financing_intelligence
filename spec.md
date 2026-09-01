# UNHCR Refugee Financing Intelligence Platform


## 1. Executive Summary
UNHCR currently monitors funding information across multiple fragmented sources including donor websites, ReliefWeb, media reporting, GDELT, UN agencies and other external publications. Information is often duplicated, published in multiple languages and lacks a unified structure, resulting in delayed awareness and significant manual effort.

The objective of the Refugee Financing Intelligence Platform is to establish an AI-powered intelligence capability able to:
 * Continuously monitor funding-relevant sources
 * Extract structured funding information
 * Validate and deduplicate announcements
 * Maintain a financing knowledge repository
 * Generate actionable intelligence products
 * Support donor engagement and resource mobilization
 * Improve situational awareness and financing analysis

Funding tracking is only the initial use case. The long-term objective is a reusable intelligence platform supporting multiple future DER and UNHCR analytical use cases.

## 2. Business Objectives

### Objective 1
Improve donor intelligence.
__Questions answered__:
 * What donors are funding?
 * Which donor priorities are emerging?
 * Which sectors are receiving attention?
 * Which crises are receiving increased support?

### Objective 2
Improve funding opportunity awareness.
__Questions answered__:
 * What new funding announcements occurred?
 * Which appeals are emerging?
 * Which countries are attracting donor interest?

### Objective 3
Provide executive situational awareness.
__Questions answered__:
 * How donor engagement evolves
 * Which crises are gaining visibility
 * Which crises are losing visibility
 * Where funding gaps may emerge

### Objective 4
Create reusable financing intelligence infrastructure.
__Future use cases__:
 * Donor tracking
 * Donor profiling
 * Strategic planning
 * Emergency preparedness
 * Early warning
 * Funding risk monitoring


## 3. MVP Scope
Target Delivery: MVP

Primary Sources:
 * Donor websites
 * ReliefWeb
 * GDELT
 * Selected UN agencies

MVP Deliverables: Source Monitoring
Automated retrieval of:
 * HTML pages
 * RSS feeds
 * PDFs
 * Press releases
 * News articles

Information Extraction
Extract:
 * Announcement date
 * Donor
 * Recipient
 * Beneficiary country
 * Crisis / refugee situation
 * Funding amount
 * Currency
 * Funding status
 * Funding modality
 * Sector
 * Source URL
 * Evidence snippet
 * Quality Layer
 * Confidence scoring

Human review

Deduplication
Repository
Searchable database
Evidence traceability
Products
Alerts
Dashboard
Weekly digest

## 4. Non-Goals (Phase 1)

Not included in MVP:
 * Prediction models
 * Donor forecasting
 * Full graph analytics
 * Multimodal extraction
 * Social media monitoring
 * Advanced recommendation systems

Phase 1 focuses primarily on ingestion, extraction, validation and intelligence delivery.

## 5. High-Level Architecture

```
Sources
    │
    ▼

Azure Functions
Source Connectors
Crawler Services

    │
    ▼

Fabric / Lakehouse

    │
    ▼

MCP Server

    │
    ▼

Agent Orchestrator

    │
    ├── Extraction Agent
    ├── Classification Agent
    ├── Deduplication Agent
    ├── Validation Agent
    └── Alert Agent

    │
    ▼

PostgreSQL Knowledge Repository

    │
    ▼

REST API (FastAPI)

    │
    ▼

React Frontend

    │
    ▼

Power BI
```

Architecture follows the platform model presented in the deck rather than a standalone extraction tool.

## 6. Technology Stack

### Backend 

FastAPI
Responsibilities:
 * REST API
 * Authentication
 * Agent orchestration
 * Search endpoints
 * Admin endpoints
 * Webhook endpoints

### Frontend
React
Requirements:
 * Serve static assets from FastAPI
 * Single deployment unit
 * Responsive UI
Libraries:
 * React
 * Vite
 * Typescript
 * TanStack Query
 * Material UI

### Database
Microsoft Fabric One Lake

Purpose:
 * Metadata
 * Extracted records
 * Audit trails
 * Knowledge graph entities

### AI Layer
Azure OpenAI
 * Models: GPT-4.1
 * Future Agent Framework
Capabilities:
 * Extraction
 * Classification
 * Reasoning
 * Validation

### Storage
Azure Blob Storage
Stores:
 * PDFs
 * HTML snapshots
 * Original documents
 * Screenshots
 * Evidence files

### Analytics
Microsoft Fabric
Components:
 * Data Factory
 * Event Streams
 * Lakehouse
 * OneLake
Purpose:
 * Ingestion
 * Historical archive
 * Large-scale analytics

### Reporting
Power BI
Products:
 * Executive dashboard
 * Donor dashboard
 * Country dashboard
 * Trend monitoring


## 7. Deployment Model
Hosting
Azure Function App
Runtime:
```
Python 3.12
FastAPI ASGI
Linux Consumption/Premium Plan
```
Pattern:
```
Azure Function App

├── FastAPI Application
├── API Routes
├── React Static File Hosting
├── Agent Runtime
└── MCP Endpoints
```

## 8. MCP Architecture

Purpose: Provide standardized access to data sources and platform capabilities.
MCP Tools
 * Search Funding Announcements
 * Search Donors
 * Retrieve Evidence
 * Generate Digest


## 9. Agent Architecture

### Extraction Agent
Responsibilities:
 * Parse retrieved content
 * Identify funding announcements
 * Extract structured fields

### Classification Agent
Responsibilities:
 * Classify sector
 * Identify crisis
 * Identify geography
 * Normalize entities

### Deduplication Agent
Responsibilities:
 * Identify duplicate announcements
 * Merge records

Methods:
 * Semantic similarity
 * Entity matching
 * Date matching
 * Source relationships

### Validation Agent
Responsibilities:
 * Assess extraction quality
 * Compute confidence
 * Request human review
 * Alert Agent

Responsibilities:
 * Detect new announcements
 * Generate notifications
 * Trigger digests

## 10. Knowledge Graph Model
Central concept: Funding Event

Core Entities
 * FundingEvent
 
```
id
announcement_date
effective_date
amount
currency
amount_usd
status
modality
confidence_score
source_confidence
```

 * Donor

```
id
name
donor_type
region
```

 * Recipient

```
id
name
recipient_type
```

 * Crisis
```
id
name
country
region
emergency_level
```

 * Geography
```
id
type
parent_id
```

 * Hierarchy:
```
Region
 └─ Country
      └─ Subnational
```

 * Sector
```
id
name
```

Examples: Protection, Shelter, Education, Health, Livelihoods, Cash,  Climate Resilience, 

 * Evidence
```
id
url
paragraph
language
confidence
blob_path
```

Every extracted fact must remain traceable to source evidence.

 * MediaSignal
```
id
media_volume
visibility_index
languages
reach
```
Using GDELT-derived indicators.

 * DonorEngagementSignal
```
id
announcement_count
total_value
frequency
sector_diversity
country_diversity
```

 * FundingGapSignal
```
id
gap_risk
funding_trend
visibility_ratio
early_warning_score
```

## 11. Database Tables

```
sources
documents
funding_events
donors
recipients
crises
geographies
sectors
evidence
media_signals
engagement_signals
gap_signals
reviews
users
alerts
digests
```

## 12. REST API

 * Funding
 * Donors
 * Crises
 * Evidence
 * Alerts
 * Digests


## 13. Frontend Modules

### Dashboard

Widgets:
 * Funding announcements
 * Donor activity
 * Crisis activity
 * Trends

### Search
Capabilities:
 * Full text
 * Faceted filtering
 * Source filtering

### Funding Explorer
View:
 * Announcement
 * Evidence
 * Related entities

### Donor Intelligence
View:
 * Donor profile
 * Funding history
 * Sector focus
 * Crisis focus

### Alerts
Manage:
 * Country alerts
 * Donor alerts
 * Crisis alerts


## 14. Reporting Products


 ### Weekly Donor Intelligence Brief​

 DER, Resource Mobilization Teams​

Content: New funding announcements, Donor priorities, Emerging funding trends, Suggested engagement actions​

### Country Funding Alert​

 Representatives, Country Operations​

Example: New announcement identified: Germany commits EUR 25M to Sudan response -Confidence: High - Sources: BMZ + ReliefWeb​
​

### Regional Bureau Financing Digest​

Regional Directors, Bureau Teams​

Content: Top donor activity, Funding evolution by operation, New opportunities, Emerging funding gaps​
​

### Executive Financing Dashboard​

AHC, DHC, DER Director​

KPIs: Funding announcements by donor, Funding announcements by crisis, Donor activity trend, New pledges vs commitments, Geographic distribution​
​

### Refugee Financing Early Warning Report​

 Senior Management, ​

Signals: Declining donor attention, Reduced media visibility, Decreasing funding announcements, Emerging underfunded crises -- Output: Financing risk assessment, Priority engagement recommendations​