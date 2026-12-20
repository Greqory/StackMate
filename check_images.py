"""Optional online check of the public release channels. Never changes a pin."""
import concurrent.futures
import json
import urllib.request
from bundle import IMAGES


def check(name):
    image, tag, digest = IMAGES[name]
    url = f'https://hub.docker.com/v2/repositories/{image}/tags/{tag}'
    try:
        with urllib.request.urlopen(url, timeout=20) as response:
            record = json.load(response)
        if not any(entry['architecture'] == 'arm64' and entry['os'] == 'linux' for entry in record['images']):
            return name, 'no linux/arm64 manifest'
        if record['digest'] != 'sha256:' + digest:
            return name, 'changed; review release notes and migrations'
        return name, 'current'
    except (OSError, ValueError, KeyError, TypeError):
        return name, 'unable to verify'


if __name__ == '__main__':
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        results = list(pool.map(check, IMAGES))
    for service, result in results:
        print(f'{service}: {result}')
    raise SystemExit(int(any(status != 'current' for _, status in results)))
