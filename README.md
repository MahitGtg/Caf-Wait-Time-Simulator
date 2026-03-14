# Café Queue Simulation

A stochastic agent-based/discrete-event simulation of a café queuing system, built for CITS4403 Computational Modelling at UWA.

## Overview

Models a single-server (M/M/1-style) café queue to explore how arrival rates, service capacity, and staffing affect wait times, queue length, and utilisation. Customer arrivals follow a Bernoulli/Poisson process; service times are exponentially distributed.

## Features

- Discrete-time simulation with configurable `λ` (arrival rate), `µ` (service rate), `dt`, and simulation duration
- Bernoulli trial arrivals approximating a Poisson process
- First-come-first-served queue with per-customer tracking (arrival time, wait time, system time)
- Multi-barista support with optional Amdahl-style parallel service model
- Little's Law validation (`L ≈ λW`) via time-integral methods
- Sensitivity analysis across utilisation levels (`ρ = λ/µ`)
- Jupyter notebook with time series plots, wait time distributions, and summary statistics

## Results Summary

| λ (cust/min) | Avg Wait (min) | Avg Queue Length | ρ |
|---|---|---|---|
| 0.3 | 0.69 | 0.23 | 0.38 |
| 0.5 | 1.07 | 0.62 | 0.63 |
| 0.7 | 3.10 | 2.86 | 0.88 |
| 0.9 | 6.83 | 7.33 | 1.13 |

Adding a second barista at moderate load dropped average wait time from 1.27 min → 0.13 min, demonstrating the nonlinear capacity effect near `ρ < 1`.

## Usage
```bash
python simulation.py
```

Key parameters in `run_sim()`:
- `arrival_rate` — customers per minute (λ)
- `service_rate` — customers per minute (µ)
- `sim_time` — total simulation duration (minutes)
- `dt` — time step size
- `machines` — number of baristas
- `p_parallel` — fraction of parallelisable service work (Amdahl model)

## Authors

Alexandra Harrison & Mahit Gupta — March 2026
