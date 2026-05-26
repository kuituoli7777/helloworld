import json
import threading
from urllib.request import urlopen

from sales_agent.utils.files import write_json
from sales_agent.web.server import create_server, list_tasks


def test_list_tasks_reads_outputs(tmp_path):
    product_dir = tmp_path / "demo-product"
    product_dir.mkdir()
    write_json(product_dir / "manifest.json", {"product_name": "Demo Product", "status": "success", "ended_at": "now"})
    write_json(product_dir / "research.json", {"product_name": "Demo Product"})

    tasks = list_tasks(tmp_path)

    assert len(tasks) == 1
    assert tasks[0]["slug"] == "demo-product"
    assert tasks[0]["product_name"] == "Demo Product"
    assert "research.json" in tasks[0]["artifacts"]


def test_web_server_tasks_api_can_start_and_return_tasks(tmp_path):
    product_dir = tmp_path / "demo-product"
    product_dir.mkdir()
    write_json(product_dir / "manifest.json", {"product_name": "Demo Product", "status": "success", "ended_at": "now"})

    server = create_server(host="127.0.0.1", port=0, outputs_root=tmp_path)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with urlopen(f"http://127.0.0.1:{server.server_port}/api/tasks", timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    assert response.status == 200
    assert payload[0]["product_name"] == "Demo Product"
