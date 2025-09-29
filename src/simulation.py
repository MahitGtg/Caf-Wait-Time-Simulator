import random
import statistics

# TODO: Need to update service wait-time calculation so that it is more realistic. Though there is 0 wait time, orders still take time to process but this is not reflected yet
# TODO: Add time units,  convert to minutes

def run_sim(
    sim_time=60,        # total simulated time units
    dt=0.1,             # time step size
    arrival_rate=0.6,   # expected arrivals per time unit (Poisson approx via Bernoulli per step)
    service_rate=0.8,   # expected services per time unit (exp service)
    seed=42,
    verbose=True,
):
    random.seed(seed)

    t = 0.0
    next_heartbeat = 0.0

    queue = []                  # store arrival times (FIFO)
    barista_busy = False
    service_remaining = 0.0
    serving_started_at = None

    served_wait_times = []
    served_system_times = []

    cid_counter = 0

    # Helper: exponential draw (for service duration)
    def exp_time(rate):
        # mean = 1/rate; guard against zero
        return random.expovariate(rate if rate > 0 else 1e-9)

    while t < sim_time:
        # Show progress
        if verbose and t >= next_heartbeat:
            print(f"[t={t:5.1f}] status: queue_len={len(queue)} busy={barista_busy}")
            next_heartbeat += 5.0

        # Arrivals (Bernoulli approx to Poisson)
        if random.random() < arrival_rate * dt:
            cid_counter += 1
            arrival_time = t
            queue.append((cid_counter, arrival_time))
            if verbose:
                print(f"[t={t:5.1f}] Customer {cid_counter} arrives (queue_len={len(queue)})")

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
                    print(f"[t={t:5.1f}] Customer {cid} departs (wait={wait_time:.2f}, system={system_time:.2f})")

                # pop finished customer
                queue.pop(0)

                # start next if any
                if queue:
                    cid2, arr2 = queue[0]
                    serving_started_at = t
                    service_remaining = exp_time(service_rate)
                    if verbose:
                        print(f"[t={t:5.1f}] Start serving Customer {cid2} (wait so far={serving_started_at - arr2:.2f})")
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
                    print(f"[t={t:5.1f}] Start serving Customer {cid0} (wait so far={serving_started_at - arr0:.2f})")

        # advance simulated time
        t += dt

    print("--- Summary ---")
    print(f"Simulated time:     {sim_time}")
    print(f"Customers arrived:  {cid_counter}")
    served_count = len(served_wait_times)
    print(f"Customers served:   {served_count}")
    if served_wait_times:
        print(f"Avg wait time:      {statistics.mean(served_wait_times):.2f}")
        print(f"Max wait time:      {max(served_wait_times):.2f}")
        print(f"Avg system time:    {statistics.mean(served_system_times):.2f}")

if __name__ == "__main__":
    run_sim(sim_time=40, dt=0.1, arrival_rate=0.6, service_rate=0.8, seed=7, verbose=True)
