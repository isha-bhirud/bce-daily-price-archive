"""Fetch BCE homepage with bounded retries."""
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .extract import SOURCE_URL


def fetch_homepage():
    session = requests.Session()
    retry = Retry(total=3, connect=3, read=3, backoff_factor=1,
                  status_forcelist=(429, 500, 502, 503, 504), allowed_methods=("GET",))
    session.mount("https://", HTTPAdapter(max_retries=retry))
    response = session.get(SOURCE_URL, timeout=(10, 30), headers={"User-Agent": "BCECommodityArchive/1.0"})
    return response
