"""Client for the REST API of a prior-authorization (PA) system.

It handles what every real integration needs:
  authentication  bearer token, read from a Databricks secret, never written in code
  paging          follows next_page until the last page
  retries         429 (too many requests) and 5xx are temporary: wait and try again
  no retry        401 or 404 will not fix themselves: stop with a clear message
"""
import time

import requests


class ApiError(Exception):
    pass


class PriorAuthClient:
    def __init__(self, base_url, token, max_attempts=5, backoff_seconds=1.0, timeout=30):
        self.base_url, self.max_attempts, self.backoff, self.timeout = base_url.rstrip("/"), max_attempts, backoff_seconds, timeout
        self.session = requests.Session()
        self.session.headers["Authorization"] = f"Bearer {token}"
        self.calls, self.retries = 0, 0

    def _get(self, path, params):
        for attempt in range(1, self.max_attempts + 1):
            self.calls += 1
            problem, wait = None, self.backoff * 2 ** (attempt - 1)      # 1, 2, 4, 8 ... seconds
            try:
                response = self.session.get(self.base_url + path, params=params, timeout=self.timeout)
                if response.status_code == 200:
                    return response.json()
                problem = f"HTTP {response.status_code}"
                if response.status_code != 429 and response.status_code < 500:
                    raise ApiError(f"{problem} for {path}: {response.text[:200]}")
                wait = max(wait, float(response.headers.get("Retry-After", 0)))
            except (requests.ConnectionError, requests.Timeout) as error:
                problem = type(error).__name__
            if attempt < self.max_attempts:
                self.retries += 1
                time.sleep(wait)
        raise ApiError(f"{path} failed after {self.max_attempts} attempts. Last problem: {problem}")

    def prior_authorizations(self, updated_since=None, page_size=10):
        """All records changed at or after updated_since, over all pages."""
        page, records = 1, []
        while page:
            params = {"page": page, "page_size": page_size}
            if updated_since:
                params["updated_since"] = updated_since
            body = self._get("/v1/prior-authorizations", params)
            records += body["items"]
            page = body.get("next_page")
        if len(records) != body["total"]:
            raise ApiError(f"API reported {body['total']} records but delivered {len(records)}")
        return records
