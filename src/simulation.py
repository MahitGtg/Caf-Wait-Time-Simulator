import random
import statistics

def run_sim(
    sim_time=60,        # total simulated time in minutes
    dt=0.1,             # time step size in minutes
    arrival_rate=0.6,   # expected arrivals per minute (Poisson approx via Bernoulli per step)
    service_rate=0.8,   # expected services per minute (exp service)
    seed=42,
    verbose=True,

    p_parallel=0.0,     # fraction of service in parallel (between 0 [serial] and 1 [parallel])
    machines=1,         # n group heads working in parallel. 1 will keep original behavior when p_parallel=0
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
    barista_busy = False
    service_remaining = 0.0
    serving_started_at = None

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

    # Helper: exponential draw (for service duration)
    def exp_time(rate):
        return random.expovariate(rate if rate > 0 else 1e-9)
        # mean = 1/rate; guard against zero
        # return random.expovariate(rate if rate > 0 else 1e-9)

    # Helper: draw service time with optional parallel fraction p and M machines
    def draw_service_time(mu, p, M):
        """
        Mean base rate mu (service_rate). Split into serial and parallel parts.
        T = T_serial + T_parallel,
        T_serial   ~ Exp((1-p) * mu),
        T_parallel ~ Exp(p * mu * M)

        When p=0 or M=1, identical to original single Exp(mu).
        """
        p = max(0.0, min(1.0, p))
        M = max(1, int(M))

        if p <= 0.0:
            # identical to original: single Exp(mu)
            return exp_time(mu)

        rate_serial   = max((1.0 - p) * mu, 1e-9)
        rate_parallel = max(p * mu * M, 1e-9)
        return exp_time(rate_serial) + exp_time(rate_parallel)
    
    def next_service_duration():
    # if p_parallel == 0.0, this is numerically the same as original Exp(service_rate)
        return draw_service_time(service_rate, p_parallel, machines)

    while t < sim_time:
        # Show progress
        if verbose and t >= next_timestep:
            print(f"[t={t:5.1f} min] status: queue_len={len(queue)} busy={barista_busy}")
            next_timestep += 5.0

        # Arrivals (Bernoulli approx to Poisson)
        if random.random() < arrival_rate * dt:
            cid_counter += 1
            arrivals += 1
            arrival_time = t
            queue.append((cid_counter, arrival_time))
            if verbose:
                print(f"[t={t:5.1f} min] Customer {cid_counter} arrives (queue_len={len(queue)})")

        # Service progress
        if barista_busy:
            # work on current customer
            service_remaining -= dt
            if service_remaining <= 0:
                # finish service
                cid, arrival_time = queue[0]  # current being served is at head
                depart_time = t
                wait_time = serving_started_at - arrival_time
                system_time = depart_time - arrival_time
                served_wait_times.append(wait_time)
                served_system_times.append(system_time)
                served_count += 1
                if verbose:
                    print(f"[t={t:5.1f} min] Customer {cid} departs "
                          f"(wait={wait_time:.2f} min, time in system={system_time:.2f} min)")

                # pop finished customer
                queue.pop(0)

                # start next if any
                if queue:
                    cid2, arr2 = queue[0]
                    serving_started_at = t
                    service_remaining = next_service_duration()
                    if verbose:
                        print(f"[t={t:5.1f} min] Start serving Customer {cid2} "
                              f"(wait so far={serving_started_at - arr2:.2f} min)")
                else:
                    barista_busy = False
        else:
            # barista idle: start next customer if available
            if queue:
                cid0, arr0 = queue[0]
                barista_busy = True
                serving_started_at = t
                service_remaining = next_service_duration()
                if verbose:
                    print(f"[t={t:5.1f} min] Start serving Customer {cid0} "
                          f"(wait so far={serving_started_at - arr0:.2f} min)")
                    
        # Record data for analysis (sample every 0.5 minutes to reduce data size)
        if len(time_series) == 0 or t >= time_series[-1] + 0.5:
            time_series.append(t)
            queue_length_series.append(len(queue))
        
        # integrals for Little's Law and utilisation
        n_queue = len(queue)
        n_system = n_queue + (1 if barista_busy else 0)
        area_queue += n_queue * dt
        area_system += n_system * dt
        if barista_busy:
            busy_time += dt

        # advance simulated time
        t += dt

    #served_count = len(served_wait_times)

    # Compute metrics (handle empty lists safely)
    avg_wait = statistics.mean(served_wait_times) if served_wait_times else 0.0
    max_wait = max(served_wait_times) if served_wait_times else 0.0
    avg_system = statistics.mean(served_system_times) if served_system_times else 0.0
    avg_queue_len_sampled = statistics.mean(queue_length_series) if queue_length_series else 0.0

    # Time-averaged L and Lq from integrals (authoritative for Little’s Law)
    L  = area_system / sim_time
    Lq = area_queue  / sim_time

    # Effective throughput lambda (served per unit time over the window)
    lambda_eff = served_count / sim_time if sim_time > 0 else 0.0

    # W and Wq from distributions you already collect
    W  = avg_system
    Wq = avg_wait

    # Little's Law percentage errors (small eps to avoid divide-by-zero)
    eps = 1e-9
    LL_system_pct_error = abs(L  - lambda_eff * W ) / (abs(L)  + eps) * 100.0 if L  > 0 else 0.0
    LL_queue_pct_error  = abs(Lq - lambda_eff * Wq) / (abs(Lq) + eps) * 100.0 if Lq > 0 else 0.0

    utilisation = busy_time / sim_time if sim_time > 0 else 0.0  # fraction of time busy
    
    if verbose:
        print("--- Summary ---")
        print(f"Simulated time:       {int(sim_time)} minutes")
        print(f"Customers arrived:    {arrivals}")
        print(f"Customers served:     {served_count}")
        print(f"Avg wait time Wq:     {avg_wait:.2f} minutes")
        print(f"Max wait time:        {max_wait:.2f} minutes")
        print(f"Avg system time W:    {avg_system:.2f} minutes")
        print(f"Avg queue length Lq:  {Lq:.2f} customers   (integral)")
        print(f"Avg system size L:    {L:.2f} customers   (integral)")
        print(f"Throughput lambda:         {lambda_eff:.3f} cust/min")
        print(f"Utilisation rho≈lambda/mu*:   {utilisation:.2f} (time busy)")
        print(f"Little's Law errors:  system={LL_system_pct_error:.2f}%  queue={LL_queue_pct_error:.2f}%")
        if p_parallel > 0:
            print(f"[Amdahl] p={p_parallel:.2f}, machines={machines}")

    return {
        "metrics": {
            "sim_time": sim_time,
            "customers_arrived": arrivals,
            "customers_served": served_count,
            "avg_wait_time": avg_wait,           # Wq
            "max_wait_time": max_wait,
            "avg_system_time": avg_system,       # W
            "avg_queue_length": Lq,              # from integral (authoritative)
            "avg_system_size": L,                # from integral
            "throughput": lambda_eff,            # lambda
            "utilization": utilisation,          # fraction of time busy
            "LL_system_pct_error": LL_system_pct_error,
            "LL_queue_pct_error": LL_queue_pct_error,
            # Amdahl params
            "p_parallel": p_parallel,
            "machines": machines,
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
    # example - same as before, but now Amdahl behaviour can be toggled
    run_sim(
        sim_time=40,
        dt=0.1,
        arrival_rate=0.6,
        service_rate=0.8,
        seed=7,
        verbose=True,
        p_parallel=0.0,  # try 0.3
        machines=1,      # try 2,3,4 with p_parallel>0
    )