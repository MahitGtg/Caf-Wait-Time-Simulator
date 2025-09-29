# Café Wait Time Simulator

This project models customer wait times in a cafe using computational modelling techniques.  
We aim to capture the dynamics of customer arrivals, queueing, and service by baristas, and to explore how system parameters (e.g., number of servers, arrival rates, service speeds, customer patience) affect performance.

## 🎯 Goals

- Build a flexible, modular simulation in Python
- Analyse cafe wait times under different scenarios
- Explore extensions of the model (e.g., multiple order types, impatient customers, varying skill levels)
- Present results using interactive Jupyter Notebooks

## 🛠️ Project Structure

```
project-root/
|
+-- src/ # Main code (simulation classes, logic)
+-- utils/ # Helper functions (e.g., distributions, metrics)
+-- data/ # Input data or example configs
+-- notebooks/ # Jupyter notebooks for analysis and visualisation
+-- requirements.txt
+-- README.md
```

## 🚀 Get started

1. Clone the repository:

```bash
   git clone https://github.com/MahitGtg/computational-modeling-project.git
   cd computational-modeling-project.git
```

2. Create and activate a new virtual environment, then install dependencies

From root, run:

```bash
python3 -m venv venv
source venv/bin/activate   # (Linux/Mac)
venv\Scripts\activate      # (Windows)
pip install -r requirements.txt
```

3. Run a simulation

```bash
python src/simulation.py
```

4. Open notebook

```bash
jupyter notebook
```
