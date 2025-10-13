import random
import statistics


def exp_time(rate):
    """Generate exponential random variable for service duration.
    
    Args:
        rate: The rate parameter (lambda) for the exponential distribution.
              Mean service time = 1/rate
    
    Returns:
        Random service time drawn from exponential distribution
    """
    return random.expovariate(rate if rate > 0 else 1e-9)


def try_start_service(queue, baristas, now_t, service_rate, verbose=False):
    """Assign waiting customers to any idle baristas.
    
    Args:
        queue: List of (customer_id, arrival_time) tuples waiting for service
        baristas: List of barista state dictionaries
        now_t: Current simulation time
        service_rate: Rate parameter for exponential service time distribution
        verbose: Whether to print service start messages
    
    Returns:
        Boolean indicating whether any service was started
    """
    started_any = False
    for b in baristas:
        if not queue:
            break
        if not b["busy"]:
            cid, arr_t = queue.pop(0)
            b["busy"] = True
            b["cid"] = cid
            b["arrival_time"] = arr_t
            b["serving_started_at"] = now_t
            b["service_remaining"] = exp_time(service_rate)
            started_any = True
            if verbose:
                wait_so_far = now_t - arr_t
                print(f"[t={now_t:5.1f} min] Start serving Customer {cid} "
                      f"(wait so far={wait_so_far:.2f} min)")
    return started_any


def complete_service(barista, depart_time, verbose=False):
    """Complete service for a customer and record metrics.
    
    Args:
        barista: Barista state dictionary with customer info
        depart_time: Current simulation time when service completes
        verbose: Whether to print departure messages
    
    Returns:
        Tuple of (wait_time, system_time) for the completed service
    """
    cid = barista["cid"]
    arr_t = barista["arrival_time"]
    wait_time = barista["serving_started_at"] - arr_t
    system_time = depart_time - arr_t
    
    if verbose:
        print(f"[t={depart_time:5.1f} min] Customer {cid} departs "
              f"(wait={wait_time:.2f} min, time in system={system_time:.2f} min)")
    
    # Mark barista idle
    barista["busy"] = False
    barista["cid"] = None
    barista["arrival_time"] = None
    barista["serving_started_at"] = None
    barista["service_remaining"] = 0.0
    
    return wait_time, system_time


def calculate_metrics(served_wait_times, served_system_times, served_count,
                     area_system, area_queue, sim_time, baristas, num_baristas):
    """Calculate all simulation metrics including Little's Law validation.
    
    Args:
        served_wait_times: List of wait times for served customers
        served_system_times: List of system times for served customers
        served_count: Total number of customers served
        area_system: Integral of system size over time
        area_queue: Integral of queue length over time
        sim_time: Total simulation time
        baristas: List of barista state dictionaries
        num_baristas: Number of baristas
    
    Returns:
        Dictionary containing all computed metrics
    """
    # Compute basic metrics (handle empty lists safely)
    avg_wait = statistics.mean(served_wait_times) if served_wait_times else 0.0
    max_wait = max(served_wait_times) if served_wait_times else 0.0
    avg_system = statistics.mean(served_system_times) if served_system_times else 0.0

    # Time-averaged L and Lq from integrals (authoritative for Little's Law)
    L = area_system / sim_time
    Lq = area_queue / sim_time

    # Effective throughput lambda (served per unit time over the window)
    lambda_eff = served_count / sim_time if sim_time > 0 else 0.0

    # W and Wq from distributions
    W = avg_system
    Wq = avg_wait

    # Little's Law percentage errors (small eps to avoid divide-by-zero)
    eps = 1e-9
    LL_system_pct_error = abs(L - lambda_eff * W) / (abs(L) + eps) * 100.0 if L > 0 else 0.0
    LL_queue_pct_error = abs(Lq - lambda_eff * Wq) / (abs(Lq) + eps) * 100.0 if Lq > 0 else 0.0

    # Utilization calculations
    util_per_server = [b["busy_time"] / sim_time if sim_time > 0 else 0.0 for b in baristas]
    utilisation = sum(util_per_server) / num_baristas if num_baristas > 0 else 0.0

    return {
        "avg_wait": avg_wait,
        "max_wait": max_wait,
        "avg_system": avg_system,
        "L": L,
        "Lq": Lq,
        "lambda_eff": lambda_eff,
        "W": W,
        "Wq": Wq,
        "LL_system_pct_error": LL_system_pct_error,
        "LL_queue_pct_error": LL_queue_pct_error,
        "util_per_server": util_per_server,
        "utilisation": utilisation,
    }

def create_barista():
    """Create a new barista with initial idle state.
    
    Returns:
        Dictionary representing a barista's state
    """
    return {
        "busy": False,
        "service_remaining": 0.0,
        "cid": None,
        "arrival_time": None,
        "serving_started_at": None,
        "busy_time": 0.0,  # for utilisation per server
    }


def run_sim(
    sim_time=60,        # total simulated time in minutes
    dt=0.1,             # time step size in minutes
    arrival_rate=0.6,   # expected arrivals per minute (Poisson approx via Bernoulli per step)
    service_rate=0.8,   # expected services per minute (exp service)
    seed=42,
    verbose=True,
    num_baristas=1
):
    
    """
    Time-stepped discrete cafe simulation.
    Current features:
    - Poisson approximated (Bernoulli) arrivals per time step (dt)
    - Exponential serial service times with option to parallelise with Amdahl's law
    - One barista
    - Validation of Little's law

    Return dict with metrics, time series and raw distributions
    """


    random.seed(seed)

    t = 0.0
    next_timestep = 0.0

    queue = []                  # cafe arrival times (FIFO)
    baristas = [create_barista() for _ in range(num_baristas)]


    served_wait_times = []
    served_system_times = []
    arrivals = 0
    served_count = 0

    # Integrals for Little's law

    area_system = 0.0 # (queue_len + busy) dt
    area_queue  = 0.0 # queue_len dt
    busy_time   = 0.0 # 1{server_busy} dt

    # Data collection for analysis
    time_series = []
    queue_length_series = []

    cid_counter = 0

    while t < sim_time:
        # Show progress
        if verbose and t >= next_timestep:
            n_busy = sum(1 for b in baristas if b["busy"])
            print(f"[t={t:5.1f} min] status: queue_len={len(queue)} busy_servers={n_busy}/{num_baristas}")
            next_timestep += 5.0

        # Arrivals (Bernoulli approx to Poisson)
        if random.random() < arrival_rate * dt:
            cid_counter += 1
            arrivals += 1
            arrival_time = t
            queue.append((cid_counter, arrival_time))
            if verbose:
                print(f"[t={t:5.1f} min] Customer {cid_counter} arrives (queue_len={len(queue)})")
            try_start_service(queue, baristas, t, service_rate, verbose)  # assign new arrivals if any idle servers

                # Service progress: advance all busy baristas
        for b in baristas:
            if b["busy"]:
                b["service_remaining"] -= dt
                if b["service_remaining"] <= 0:
                    # Complete service for this barista
                    wait_time, system_time = complete_service(b, t, verbose)
                    served_wait_times.append(wait_time)
                    served_system_times.append(system_time)
                    served_count += 1

        # If any barista is idle and there are customers waiting, start service
        try_start_service(queue, baristas, t, service_rate, verbose)

                    
        # Record data for analysis (sample every 0.5 minutes to reduce data size)
        if len(time_series) == 0 or t >= time_series[-1] + 0.5:
            time_series.append(t)
            queue_length_series.append(len(queue))
        
        # integrals for Little's Law and utilisation
        n_queue = len(queue)
        n_busy = sum(1 for b in baristas if b["busy"])
        n_system = n_queue + n_busy
        area_queue += n_queue * dt
        area_system += n_system * dt
        # per-server busy time
        for b in baristas:
            if b["busy"]:
                b["busy_time"] += dt


        # advance simulated time
        t += dt

    # Calculate all metrics
    metrics = calculate_metrics(
        served_wait_times, served_system_times, served_count,
        area_system, area_queue, sim_time, baristas, num_baristas
    )
    
    if verbose:
        print("--- Summary ---")
        print(f"Simulated time:       {int(sim_time)} minutes")
        print(f"Customers arrived:    {arrivals}")
        print(f"Customers served:     {served_count}")
        print(f"Avg wait time Wq:     {metrics['avg_wait']:.2f} minutes")
        print(f"Max wait time:        {metrics['max_wait']:.2f} minutes")
        print(f"Avg system time W:    {metrics['avg_system']:.2f} minutes")
        print(f"Avg queue length Lq:  {metrics['Lq']:.2f} customers   (integral)")
        print(f"Avg system size L:    {metrics['L']:.2f} customers   (integral)")
        print(f"Throughput lambda:         {metrics['lambda_eff']:.3f} cust/min")
        print(f"Utilisation rho≈lambda/mu*:   {metrics['utilisation']:.2f} (time busy)")
        print(f"Little's Law errors:  system={metrics['LL_system_pct_error']:.2f}%  queue={metrics['LL_queue_pct_error']:.2f}%")

    return {
        "metrics": {
            "sim_time": sim_time,
            "customers_arrived": arrivals,
            "customers_served": served_count,
            "avg_wait_time": metrics["avg_wait"],           # Wq
            "max_wait_time": metrics["max_wait"],
            "avg_system_time": metrics["avg_system"],       # W
            "avg_queue_length": metrics["Lq"],              # from integral (authoritative)
            "avg_system_size": metrics["L"],                # from integral
            "throughput": metrics["lambda_eff"],            # lambda
            "utilization": metrics["utilisation"],          # fraction of time busy
            "LL_system_pct_error": metrics["LL_system_pct_error"],
            "LL_queue_pct_error": metrics["LL_queue_pct_error"],
            "num_baristas": num_baristas,
            "utilization_per_server": metrics["util_per_server"],
            "utilization_combined": metrics["utilisation"],
        },
        "time_series": {
            "time": time_series,
            "queue_length": queue_length_series,
        },
        "raw_data": {
            "wait_times": served_wait_times,
            "system_times": served_system_times,
        },
    }


def run_multiple_simulations(num_runs=5, verbose=False, **kwargs):
    results = []
    base_seed = kwargs.get("seed", 0) or 0
    for i in range(num_runs):
        kwargs_run = dict(kwargs)
        kwargs_run["seed"] = base_seed + i + 1
        kwargs_run["verbose"] = verbose
        results.append(run_sim(**kwargs_run))
    return results



if __name__ == "__main__":
    run_sim(
        sim_time=40,
        dt=0.1,
        arrival_rate=0.6,
        service_rate=0.8,
        seed=7,
        verbose=True,
    )