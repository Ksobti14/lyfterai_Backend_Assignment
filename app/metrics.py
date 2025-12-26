http_requests_total = {}
webhook_requests_total = {}

def inc_http(path: str, status: int):
    key = (path, status)
    http_requests_total[key] = http_requests_total.get(key, 0) + 1

def inc_webhook(result: str):
    webhook_requests_total[result] = webhook_requests_total.get(result, 0) + 1

def render_metrics():
    lines = []
    for (path, status), val in http_requests_total.items():
        lines.append(
            f'http_requests_total{{path="{path}",status="{status}"}} {val}'
        )
    for result, val in webhook_requests_total.items():
        lines.append(
            f'webhook_requests_total{{result="{result}"}} {val}'
        )
    return "\n".join(lines)
