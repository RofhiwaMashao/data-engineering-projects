import requests
import os
from helpers import logger

def getDatafromAPI(url, method='GET', headers=None, params=None, auth=None, payload=None):

    try:
        response = requests.request(
            method=method,
            url=url,
            headers=headers,
            params=params,
            auth=auth,
            json=payload,
            timeout=30
        )

        response.raise_for_status()

        try:
            response_data = response.json()

        except ValueError:
            response_data = response.text

    except requests.exceptions.RequestException as e:
        logger.error(f"API request failed: {e}")
        return None, getattr(e.response, 'status_code', None)

    else:
        return response_data, response.status_code