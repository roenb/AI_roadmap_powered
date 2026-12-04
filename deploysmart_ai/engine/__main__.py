"""python -m engine [--host 0.0.0.0] [--port 8090]"""
import argparse

import uvicorn


def main() -> None:
    p = argparse.ArgumentParser(description="DeploySmart AI readiness engine")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8090)
    a = p.parse_args()
    from .config import get_settings
    s = get_settings()
    print(f"DeploySmart readiness engine on http://{a.host}:{a.port}  (admin: /admin, token in {s.data_dir / 'admin_token.txt'})")
    print(f"model route: {s.route} | LAN {s.lan_base_url} ({s.lan_model}) | cloud {s.cloud_provider}:{s.cloud_model}")
    uvicorn.run("engine.app:app", host=a.host, port=a.port, log_level="info")


if __name__ == "__main__":
    main()
