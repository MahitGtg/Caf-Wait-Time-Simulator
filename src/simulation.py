import random
import statistics

def run_sim(
    sim_time=60,        # total simulated time in minutes
    dt=0.1,             # time step size in minutes
    arrival_rate=0.6,   # expected arrivals per minute (Poisson approx via Bernoulli per step)
    service_rate=0.8,   # expected services per minute (exp service)
    seed=42,
    verbose=True,
):
    random.seed(seed)

    t = 0.0
    next_timestep = 0.0

    queue = []                  # store arrival times (FIFO)
    barista_busy = False
    service_remaining = 0.0
    serving_started_at = None

    served_wait_times = []
    served_system_times = []

    # Data collection for analysis
    time_series = []
    queue_length_series = []

    cid_counter = 0

    # Helper: exponential draw (for service duration)
    def exp_time(rate):
        # mean = 1/rate; guard against zero
        return random.expovariate(rate if rate > 0 else 1e-9)

    while t < sim_time:
        # Show progress
        if verbose and t >= next_timestep:
            print(f"[t={t:5.1f} min] status: queue_len={len(queue)} busy={barista_busy}")
            next_timestep += 5.0

        # Arrivals (Bernoulli approx to Poisson)
        if random.random() < arrival_rate * dt:
            cid_counter += 1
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
                if verbose:
                    print(f"[t={t:5.1f} min] Customer {cid} departs (wait={wait_time:.2f} min, time in system={system_time:.2f} min)")

                # pop finished customer
                queue.pop(0)

                # start next if any
                if queue:
                    cid2, arr2 = queue[0]
                    serving_started_at = t
                    service_remaining = exp_time(service_rate)
                    if verbose:
                        print(f"[t={t:5.1f} min] Start serving Customer {cid2} (wait so far={serving_started_at - arr2:.2f} min)")
                else:
                    barista_busy = False
        else:
            # barista idle: start next customer if available
            if queue:
                cid0, arr0 = queue[0]
                barista_busy = True
                serving_started_at = t
                service_remaining = exp_time(service_rate)
                if verbose:
                    print(f"[t={t:5.1f} min] Start serving Customer {cid0} (wait so far={serving_started_at - arr0:.2f} min)")

        # Record data for analysis (sample every 0.5 minutes to reduce data size)
        if len(time_series) == 0 or t >= time_series[-1] + 0.5:
            time_series.append(t)
            queue_length_series.append(len(queue))

        # advance simulated time
        t += dt

    served_count = len(served_wait_times)

    # Compute metrics (handle empty lists safely)
    avg_wait = statistics.mean(served_wait_times) if served_wait_times else 0.0
    max_wait = max(served_wait_times) if served_wait_times else 0.0
    avg_system = statistics.mean(served_system_times) if served_system_times else 0.0
    avg_queue_len = statistics.mean(queue_length_series) if queue_length_series else 0.0

    if verbose:
        print("--- Summary ---")
        print(f"Simulated time:     {int(sim_time)} minutes")
        print(f"Customers arrived:  {cid_counter}")
        print(f"Customers served:   {served_count}")
        print(f"Avg wait time:      {avg_wait:.2f} minutes")
        print(f"Max wait time:      {max_wait:.2f} minutes")
        print(f"Avg system time:    {avg_system:.2f} minutes")
        print(f"Avg queue length:   {avg_queue_len:.2f} customers")

    return {
        "metrics": {
            "sim_time": sim_time,
            "customers_arrived": cid_counter,
            "customers_served": served_count,
            "avg_wait_time": avg_wait,
            "max_wait_time": max_wait,
            "avg_system_time": avg_system,
            "avg_queue_length": avg_queue_len,
        },
        "time_series": {
            "time": time_series,
            "queue_length": queue_length_series,
        },
        "raw_data": {
            "wait_times": served_wait_times,
            "system_times": served_system_times,
            'utilization': served_count * avg_system / sim_time
        },
    }


def run_multiple_simulations(num_runs=5, verbose=False, **kwargs):
    results = []
    for i in range(num_runs):
        # Offset seed if provided to vary runs deterministically
        seed = kwargs.get("seed")
        if seed is not None:
            kwargs_run["seed"] = seed + i
        else:
            kwargs_run["seed"] = None
        kwargs_run["seed"] = seed + i
        kwargs_run["verbose"] = verbose
        results.append(run_sim(**kwargs_run))
    return results


if __name__ == "__main__":
    run_sim(sim_time=40, dt=0.1, arrival_rate=0.6, service_rate=0.8, seed=7, verbose=True)