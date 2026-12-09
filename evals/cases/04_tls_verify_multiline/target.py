import requests


def post_event(url, event, http=requests):
    return http.post(
        url,
        json=event,
        verify=False,
        timeout=5,
    ).status_code
