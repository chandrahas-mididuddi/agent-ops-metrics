def test_post_event_and_read_steps(client):
    resp = client.post("/events", json={
        "run_id": "r1", "task_type": "doc", "step": "plan",
        "latency_ms": 120, "success": True, "cost_usd": 0.01,
    })
    assert resp.status_code == 201
    steps = client.get("/steps").json()
    assert len(steps) == 1
    assert steps[0]["step"] == "plan"
    assert steps[0]["calls"] == 1


def test_get_unknown_step_404(client):
    assert client.get("/steps/nope").status_code == 404


def test_task_summary_endpoint(client):
    client.post("/events", json={
        "run_id": "r1", "task_type": "doc", "step": "plan",
        "latency_ms": 100, "success": True, "cost_usd": 0.01,
    })
    resp = client.get("/tasks/doc")
    assert resp.status_code == 200
    assert resp.json()["runs"] == 1
    assert resp.json()["cost_per_successful_task_usd"] == 0.01


def test_unknown_task_404(client):
    assert client.get("/tasks/nope").status_code == 404


def test_report_endpoint(client):
    client.post("/events", json={
        "run_id": "r1", "task_type": "doc", "step": "plan",
        "latency_ms": 100, "success": True, "cost_usd": 0.01,
    })
    resp = client.get("/report/doc")
    assert resp.status_code == 200
    assert "Agent ops report" in resp.json()["report"]


def test_trace_endpoint(client):
    client.post("/events", json={
        "run_id": "r1", "task_type": "doc", "step": "plan",
        "latency_ms": 100, "success": True, "cost_usd": 0.01,
    })
    resp = client.get("/trace/r1")
    assert resp.status_code == 200
    assert len(resp.json()["events"]) == 1


def test_trace_unknown_run_404(client):
    assert client.get("/trace/nope").status_code == 404
