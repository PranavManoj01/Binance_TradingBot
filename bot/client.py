import hashlib
import hmac
import logging
import time
from urllib.parse import urlencode

import requests

logger = logging.getLogger("trading_bot.client")

BASE_URL = "https://testnet.binancefuture.com"


class BinanceAPIError(Exception):
    def __init__(self, message: str, code: int = -1):
        super().__init__(message)
        self.message = message
        self.code = code


class BinanceClient:
    def __init__(self, api_key: str, secret_key: str):
        self.api_key = api_key
        self.secret_key = secret_key
        self.session = requests.Session()
        self.session.headers.update({"X-MBX-APIKEY": self.api_key})

    def _sign(self, params: dict) -> dict:
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        signature = hmac.new(
            self.secret_key.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _post(self, endpoint: str, params: dict) -> dict:
        signed = self._sign(params)
        url = f"{BASE_URL}{endpoint}"

        # Log request without signature to keep logs clean
        loggable = {k: v for k, v in signed.items() if k not in ("signature", "timestamp")}
        logger.info("REQUEST  POST %s | %s", url, loggable)

        try:
            # Binance Futures signed endpoints expect params in the query string,
            # even for POST requests.
            response = self.session.post(url, params=signed, timeout=10)
        except requests.ConnectionError as exc:
            logger.error("Network connection error: %s", exc)
            raise
        except requests.Timeout:
            logger.error("Request timed out for POST %s", url)
            raise

        try:
            data = response.json()
        except ValueError:
            logger.error("Non-JSON response (%s): %s", response.status_code, response.text)
            raise BinanceAPIError(f"Unexpected response: {response.text}", response.status_code)

        if response.status_code != 200:
            logger.error(
                "RESPONSE %s | code=%s msg=%s",
                response.status_code,
                data.get("code"),
                data.get("msg"),
            )
            raise BinanceAPIError(data.get("msg", "Unknown API error"), data.get("code", -1))

        logger.info("RESPONSE 200 | %s", data)
        return data

    def place_order(self, **params) -> dict:
        return self._post("/fapi/v1/order", params)
