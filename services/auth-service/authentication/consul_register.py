import requests
import socket
import logging
from decouple import config

logger = logging.getLogger(__name__)


def register_with_consul():
    consul_url = config('CONSUL_URL', default='http://consul:8500')
    service_name = 'auth-service'
    service_port = 8001

    # Get container hostname as ID
    service_id = f"{service_name}-{socket.gethostname()}"

    payload = {
        "ID": service_id,
        "Name": service_name,
        "Address": socket.gethostbyname(socket.gethostname()),
        "Port": service_port,
        "Tags": ["auth", "jwt", "django"],
        "Check": {
            "HTTP": f"http://{socket.gethostbyname(socket.gethostname())}:{service_port}/auth/health/",
            "Interval": "30s",
            "Timeout": "5s",
            "DeregisterCriticalServiceAfter": "1m",
        }
    }

    try:
        resp = requests.put(
            f"{consul_url}/v1/agent/service/register",
            json=payload,
            timeout=5
        )
        if resp.status_code == 200:
            logger.info(f"Registered {service_id} with Consul")
        else:
            logger.warning(f"Consul registration failed: {resp.status_code} {resp.text}")
    except requests.exceptions.RequestException as e:
        logger.warning(f"Could not reach Consul: {e}")