#!/usr/bin/env python3
"""
Binance Futures Testnet Trading Bot — Web UI entry point.

Run with:
  python ui.py
Then open http://localhost:5000 in your browser.
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from bot.client import BinanceAPIError, BinanceClient
from bot.logging_config import setup_logging
from bot.orders import place_limit_order, place_market_order, place_twap_order
from bot.validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_symbol,
)

load_dotenv()
logger = setup_logging()

api_key = os.getenv("BINANCE_API_KEY")
secret_key = os.getenv("BINANCE_SECRET_KEY")
if not api_key or not secret_key:
    raise RuntimeError("BINANCE_API_KEY and BINANCE_SECRET_KEY must be set in .env")

client = BinanceClient(api_key, secret_key)
app = Flask(__name__)

LOG_PATH = Path(__file__).parent / "logs" / "trading_bot.log"


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/place_order", methods=["POST"])
def place_order():
    data = request.get_json(force=True)

    try:
        symbol = validate_symbol(data.get("symbol", ""))
        side = validate_side(data.get("side", ""))
        order_type = validate_order_type(data.get("type", ""))
        quantity = validate_quantity(data.get("quantity", ""))

        price = None
        if order_type == "LIMIT":
            raw_price = data.get("price", "")
            if not raw_price:
                raise ValidationError("Price is required for LIMIT orders.")
            price = validate_price(str(raw_price), label="price")

        slices = int(data.get("slices") or 3)
        interval = float(data.get("interval") or 5.0)

        if order_type == "TWAP":
            if slices < 1:
                raise ValidationError("Slices must be at least 1.")
            if interval < 0:
                raise ValidationError("Interval must be non-negative.")

    except ValidationError as exc:
        return jsonify(ok=False, error=str(exc)), 400

    logger.info(
        "UI order request: symbol=%s side=%s type=%s qty=%s price=%s",
        symbol, side, order_type, quantity, price,
    )

    try:
        if order_type == "MARKET":
            resp = place_market_order(client, symbol, side, quantity)
            orders = [resp]
        elif order_type == "LIMIT":
            resp = place_limit_order(client, symbol, side, quantity, price)
            orders = [resp]
        else:  # TWAP
            orders = place_twap_order(client, symbol, side, quantity, slices, interval)

        logger.info("UI order success: %d order(s) placed", len(orders))
        return jsonify(ok=True, orders=orders)

    except BinanceAPIError as exc:
        logger.error("UI API error: code=%s message=%s", exc.code, exc.message)
        return jsonify(ok=False, error=exc.message, code=exc.code), 502
    except Exception as exc:
        logger.exception("UI unexpected error: %s", exc)
        return jsonify(ok=False, error=f"Unexpected error: {exc}"), 500


@app.route("/logs")
def get_logs():
    try:
        lines = LOG_PATH.read_text(encoding="utf-8").splitlines()
        last = [l for l in lines if l.strip()][-20:]
        return jsonify(lines=last)
    except FileNotFoundError:
        return jsonify(lines=["Log file not found — place your first order to create it."])


if __name__ == "__main__":
    app.run(debug=True, port=5000)
