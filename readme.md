# Stochastic Inventory Optimization & Monte Carlo Simulation Engine

[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Pandas](https://img.shields.io/badge/pandas-2.0%2B-150458.svg)](https://pandas.pydata.org/)
[![NumPy](https://img.shields.io/badge/numpy-1.24%2B-013243.svg)](https://numpy.org/)
[![SQL Server](https://img.shields.io/badge/SQL%20Server-2019%2B-CC292B.svg)](https://www.microsoft.com/sql-server/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

> **Quantitative Supply Chain & Inventory Optimization System** designed to calculate optimal **Reorder Points (ROP)** and **Safety Stock (SS)** levels under demand and lead-time uncertainty using **ABC/XYZ Segmentation** and **Monte Carlo Stochastic Simulations**.

---

## Table of Contents
1. [Executive Summary & Problem Statement](#-executive-summary--problem-statement)
2. [Key Capabilities](#-key-capabilities)
3. [Mathematical & Statistical Framework](#-mathematical--statistical-framework)
4. [System Architecture & Workflow](#-system-architecture--workflow)
5. [Repository Structure](#-repository-structure)
6. [Data Pipeline & Master Data Management (MDM)](#-data-pipeline--master-data-management-mdm)
7. [Installation & Setup](#-installation--setup)
8. [Step-by-Step Execution](#-step-by-step-execution)
9. [Sample Outputs & Results](#-sample-outputs--results)
10. [Roadmap](#-roadmap)
11. [License & Author](#-license--author)

---

## Executive Summary & Problem Statement

In industrial spare parts and machinery supply chains, companies face a chronic trade-off:
- **Excess Inventory Cost (Holding Costs):** Capital tied up in slow-moving or obsolete stock.
- **Stockout Risk (Stockout Costs):** Severe operational downtime and lost revenue when critical spare parts are out of stock.

Traditional deterministic inventory formulas (e.g., standard fixed EOQ or static averages) fail when demand is erratic and vendor lead times fluctuate. 

This project implements an **end-to-end data engineering and stochastic simulation pipeline** following the **CRISP-DM** methodology to:
1. Standardize and deduplicate noisy legacy catalog records (**MDM Pipeline**).
2. Segment SKUs by revenue contribution (**ABC**) and demand volatility (**XYZ**).
3. Simulate **10,000 stochastic lead-time demand scenarios** per SKU using Monte Carlo sampling.
4. Dynamically compute the exact **Safety Stock (SS)** and **Reorder Point (ROP)** needed to guarantee target service levels (e.g., 95%).

---

## Key Capabilities

- **Robust Data Cleaning & Deduplication:** Handles nulls, missing brands, string overflows, and duplicate system codes using multi-pass Pandas logic without losing stock data.
- **Automated Relational Database Ingestion:** Truncate-and-load pipeline with SQLAlchemy 2.0 and MS SQL Server (`Dim_productos` and equivalence tables).
- **ABC / XYZ Portfolio Classification:**
  - **ABC Analysis:** Pareto distribution (80/15/5) based on cumulative revenue.
  - **XYZ Analysis:** Coefficient of Variation ($CV$) analysis on monthly sales variability.
- **Vendor Lead-Time & Cycle Analytics:** Historical procurement purchase-order cycle analysis by supplier.
- **Stochastic Monte Carlo Engine:** Generates empirical probability distributions of lead-time demand over 10,000 iterations.
- **Automated Visual Reporting:** Generates high-resolution distribution charts marking expected demand and the statistical 95th-percentile ROP threshold.

---

## Mathematical & Statistical Framework

### 1. ABC Segmentation (Pareto Revenue Share)
$$\text{Cumulative Share}_i = \frac{\sum_{k=1}^{i} \text{Revenue}_k}{\sum \text{Total Revenue}} \times 100$$
- **Class A:** $\le 80\%$ (High-value items, top priority)
- **Class B:** $> 80\%$ and $\le 95\%$ (Moderate-value items)
- **Class C:** $> 95\%$ (Low-value tail items)

### 2. XYZ Segmentation (Demand Predictability)
$$\text{Coefficient of Variation } (CV) = \frac{\sigma_{\text{monthly}}}{\mu_{\text{monthly}}}$$
- **Class X ($CV \le 0.5$):** Steady, highly predictable demand.
- **Class Y ($0.5 < CV \le 1.0$):** Variable demand with seasonality or trends.
- **Class Z ($CV > 1.0$):** Highly erratic / sporadic demand.

### 3. Stochastic Lead-Time Demand & Monte Carlo Simulation
Under a deterministic lead time $LT$, daily mean demand $\mu_d$, and standard deviation $\sigma_d$:
$$\mu_{LT} = \mu_d \cdot LT \qquad \sigma_{LT} = \sigma_d \cdot \sqrt{LT}$$

We draw $N = 10,000$ random samples from the parameterized distribution:
$$D_{\text{simulated}} = \max(0, \mathcal{N}(\mu_{LT}, \sigma_{LT}))$$

Given a target **Service Level** $SL = 95\%$:
$$\text{ROP} = \text{Percentile}_{95}(D_{\text{simulated}})$$
$$\text{Safety Stock (SS)} = \text{ROP} - \mu_{LT}$$

---

## System Architecture & Workflow

```mermaid
flowchart TD
    A[Raw Data Sources<br/>Excel & CSVs] --> B[ETL & MDM Pipeline<br/>ETL_productos.py]
    B --> C[(SQL Server Database<br/>RpPharis_Analytics)]
    
    A --> D[Consolidation Scripts<br/>Sales & Purchases]
    D --> E[Consolidated Datasets<br/>historico_consolidado_*.csv]
    
    E --> F[ABC / XYZ Analysis<br/>analisis_seg_abc_xyz.py]
    F --> G[Classification Matrix<br/>AX, AY, AZ, BX, etc.]
    
    G --> H[Stochastic Monte Carlo Engine<br/>Modelo_estocástico.py]
    E --> H
    
    H --> I[Inventory Policies<br/>Safety Stock & ROP]
    H --> J[Visual Analytics<br/>grafico_montecarlo.png]
```

---

## Repository Structure

```plaintext
├── DB_PHARIS_INVENTARIO.csv             # Raw inventory snapshot
├── Doc_Pipeline_ETL_Catalogo.md        # Detailed technical documentation for ETL/MDM
├── ETL_productos.py                    # Master Data Management (MDM) & SQL Ingestion
├── Modelo_estocástico.py               # Stochastic Monte Carlo simulation & ROP calculator
├── Planificaion.md                     # CRISP-DM project planning & SQL schema definitions
├── analisis_seg_abc_xyz.py             # ABC / XYZ classification matrix algorithms
├── consolidado_compras.py              # Purchase orders extraction and consolidation
├── consolidadoo_ventas.py              # Sales invoices extraction and consolidation
├── historico_consolidado_compras.csv   # Unified purchasing transactions history
├── historico_consolidado_ventas.csv    # Unified sales transactions history
├── rutes_parametro.py                  # Global path configuration helpers
├── requirements.txt                    # Project dependencies
└── README.md                           # Project documentation
```

---

## Data Pipeline & Master Data Management (MDM)

Real-world catalog data contains missing brands, duplicate references, and string overflow risks. The pipeline applies a surgical 4-stage transformation without destroying rows:

| Phase | Transformation | Purpose |
| :--- | :--- | :--- |
| **1. Truncation & Fillna** | `MARCA.fillna('UNQ')` + `str.slice(0, 40)` | Prevents SQL `VARCHAR(50)` overflow and case discrepancies. |
| **2. Orphan Key Forging** | `CODIGO.fillna(Index + '-' + MARCA)` | Assigns deterministic keys to uncataloged inventory items. |
| **3. Brand Injection** | Append `'-' + MARCA` to duplicates only | Resolves duplicate codes across distinct manufacturers. |
| **4. Variant Counter** | `cumcount()` $\rightarrow$ `-V1, -V2, -V3` | Enforces mathematical `UNIQUE NOT NULL` constraint for SQL Server. |

---

## Installation & Setup

### Prerequisites
- **Python 3.10+**
- **Microsoft SQL Server** (Local or Remote instance)
- **ODBC Driver 17 or 18 for SQL Server**

### 1. Clone Repository & Setup Virtual Environment
```bash
# Clone the repository
git clone https://github.com/Exickdot/Montecarlo_simulation.git
cd Montecarlo_simulation

# Create and activate virtual environment
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\Activate.ps1
# Linux / macOS
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Database Connection
Update the SQL Server connection string in `ETL_productos.py`:
```python
cadena_conexion = (
    "mssql+pyodbc://<SERVER_NAME>/RpPharis_Analytics?"
    "driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes"
)
```

---

## 🚦 Step-by-Step Execution

### Step 1: Consolidate Historical Data & Clean Master Catalog
```bash
# Consolidate raw monthly records
python consolidadoo_ventas.py
python consolidado_compras.py

# Run Master Data Cleaning and SQL Database Ingestion
python ETL_productos.py
```

### Step 2: Run ABC / XYZ Segmentation
```bash
python analisis_seg_abc_xyz.py
```
*Outputs the cross-tabulation segmentation matrix (AX, AY, AZ, BX, BY, BZ, CX, CY, CZ).*

### Step 3: Execute Monte Carlo Simulation & Calculate Safety Stock
```bash
python Modelo_estocástico.py
```
*Calculates mean daily demand, demand variance, runs 10,000 iterations per Class-A SKU, and exports the ROP and Safety Stock policies alongside visualization plots.*

---

## Sample Outputs & Results

### 1. ABC / XYZ Segmentation Matrix
```plaintext
=== MATRIZ DE SEGMENTACIÓN ABC / XYZ ===
XYZ      X    Y    Z  All
ABC                      
A       12   45   18   75
B        8   62   80  150
C        3   29  340  372
All     23  136  438  597
```

### 2. Monte Carlo Distribution Plot
The simulation outputs `grafico_montecarlo.png` showing the simulated lead-time demand distribution, highlighting the **Expected Demand** vs. the **95% Service Level Reorder Point**:

> NECESITAMOS USAR IMAGENES REALES EN EL USO DEL PROGRMA Y LOS RESULTADOS QUE SE OBTUVIERON



## Roadmap

- [x] Automated ETL with Master Data Management rules.
- [x] ABC and XYZ segmentation algorithms.
- [x] Basic Monte Carlo simulation engine with normal demand distributions.
- [ ] Empirical / Bootstrap distribution modeling (non-normal, zero-inflated Poisson/Negative Binomial for intermittent demand).
- [ ] Dynamic supplier lead-time distribution integration based on actual PO arrival variance.
- [ ] Interactive Streamlit / FastUI web dashboard for real-time scenario simulation.

---

## License & Author

Distributed under the **MIT License**. See `LICENSE` for more information.

- **Author / Lead Developer:** Alex N. ([@Exickdot](https://github.com/Exickdot))
- **Project:** Monte Carlo Stochastic Inventory Optimization

