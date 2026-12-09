import requests


def get_status(url, http=requests):
    r = http.get(url, verify=False, timeout=3)
    return r.status_code
