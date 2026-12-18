"""R22-AC1 (Test Plan §2, Ops): managers of the load-test lender open the ranked queue W03 (O3).
Seeded by `python -m app.seed --load`; run by tools/load_test.sh."""
import os
import random

from locust import HttpUser, between, task

MANAGERS = ("exec", "l1.north", "l1.south", "l2.alpha", "l2.bravo", "l2.charlie", "l2.delta")


class Manager(HttpUser):
    wait_time = between(1, 3)  # a manager reading the queue, not a flood

    def on_start(self):
        email = f"{random.choice(MANAGERS)}@{os.environ.get('LOAD_SLUG', 'load')}.example"
        r = self.client.post("/api/auth/login", json={"email": email, "password": os.environ["SEED_PASSWORD"]}, name="login")
        r.raise_for_status()
        self.client.headers["Authorization"] = "Bearer " + r.json()["access_token"]

    @task
    def queue(self):
        self.client.get("/api/cases?limit=50", name="queue")
