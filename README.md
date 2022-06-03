# system-conduit

The core framework for orchestrating hardware abstraction, propagation flow, and performance testing across multi-layered systems.

`system-conduit` provides a robust Python-based foundation for managing complex system interactions, data propagation workflows, and detailed performance analysis in segmented or multi-layered environments. It is designed to abstract low-level hardware details while managing the high-level sequence of operations and monitoring resultant performance across complex pipelines.

## ✨ Features

*   **Hardware Abstraction:** Centralized management of system hardware details through the dedicated hardware abstraction layer, ensuring system inputs are normalized regardless of underlying architecture.
*   **Flow Orchestration:** A sophisticated orchestration module (`src/orchestrator.py`) designed to manage the complete propagation flow of data and commands through multi-layered systems (e.g., Fluidstack flows).
*   **Performance Modeling:** Tools and modules designed for rigorous performance testing, calculation, and bottleneck detection, including logic for result planning (`src/release_planner.py`) and detailed series data handling (`src/utils/series_data_helpers.py`).
*   **Data Extraction & Network Control:** Integration with protocols and network structures, facilitating specific tasks like sponsor block extraction and Tor setup logic (`src/network/tor_setup_logic.py`).
*   **Comprehensive Utilities:** Extensive utility functions (`src/utils/` module) offering mathematical methods, deep system analysis (`nsys_analysis_toolkit.py`), and structured data conversion logic.
*   **Layered Integration:** Dedicated services like the Price Engine (`src/price_engine.py`) and an API handler for exporting results (`src/api/export_openapi.py`).
*   **Rigorous Testing Suite:** A broad spectrum of tests (`tests/*`) ensures the stability and correctness of all propagation, timing, and adapter logic.

## 🚀 Getting Started

### Prerequisites

This project requires Python 3.8+ to run the framework modules.

### Installation

1.  **Clone the Repository:**
    ```bash
    git clone https://github.com/kjabal1231/system-conduit.git
    cd system-conduit
    ```

2.  **Install Dependencies:**
    Install the project dependencies using the provided `extensions_py` structure or manually specify requirements in a setup file if found.
    *Note: Specific direct dependencies (like `toml` parsing, networking libraries) depend on full project definitions, but standard Python tools should suffice based on the implemented utilities.*

### Configuration

The application relies on a top-level configuration file to define system parameters and flow settings.

*   **`config.toml`**: Used for system-wide configuration parameters, including hardware settings and propagation rules.

### Usage Example

Framework setup typically begins by configuring the system with desired hardware layouts and propagation priorities:

```python
from src.orchestrator import Orchestrator
from config import load_config

config = load_config()

# Initialize the orchestrator with configuration settings
orchestrator = Orchestrator(config)

# Start the multi-layered propagation flow
result = orchestrator.run_flow("system_X", "target_Y", params=config.propagation_setup)

# Access performance results
performance_metrics = orchestrator.analyze_results(result)
print(performance_metrics)
```

## 📂 Project Structure Overview

The codebase is logically divided to separate core operational logic (`src/`), testing procedures (`tests/`), and reusable utilities (`src/utils/`).

| Directory/File | Description |
| :--- | :--- |
| `src/orchestrator.py` | Core module managing the end-to-end data and process flow across systems. |
| `src/fluidstack_provider.py` | Handles the abstract provider layer for complex system interfaces. |
| `src/hardware/hardware_abstraction_layer.py` | Interface defining and mapping system-specific hardware details. |
| `src/propagation.py` | Logic governing the rules and execution of data flow propagation. |
| `src/price_engine.py` | Engine responsible for calculating costs or materialized performance metrics. |
| `src/utils/` | Directory containing shared, reusable mathematical and systemic utility functions (e.g., data series helpers, Nsys analysis). |
| `src/network/tor_setup_logic.py` | Logic for setting up and managing network operational flow (e.g., Tor related tasks). |
| `tests/` | Directory containing integration, unit, and performance tests covering all components. |
| `config.toml` | Primary configuration file for system settings. |