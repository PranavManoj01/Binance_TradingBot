#!/usr/bin/env python3
"""
Binance Futures Testnet Trading Bot — CLI entry point.

Usage examples:
  python cli.py --symbol BTCUSDT --side BUY  --type MARKET --quantity 0.001
  python cli.py --symbol BTCUSDT --side SELL --type LIMIT  --quantity 0.001 --price 50000
  python cli.py --symbol BTCUSDT --side BUY  --type TWAP --quantity 0.004 --slices 2 --interval 3
"""

import argparse
import os
import sys

from dotenv import load_dotenv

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


# ---------------------------------------------------------------------------
# Pretty-print helpers
# ---------------------------------------------------------------------------

def _print_separator():
    print("-" * 42)


def print_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None = None,
    stop_price: float | None = None,
    **extra,
) -> None:
    print()
    _print_separator()
    print("  ORDER REQUEST SUMMARY")
    _print_separator()
    print(f"  Symbol     : {symbol}")
    print(f"  Side       : {side}")
    print(f"  Type       : {order_type}")
    print(f"  Quantity   : {quantity}")
    if price is not None:
        print(f"  Price      : {price}")
    if stop_price is not None:
        print(f"  Stop Price : {stop_price}")
    for k, v in extra.items():
        print(f"  {k.capitalize():<10} : {v}")
    _print_separator()
    print()


def print_order_response(response: dict) -> None:
    avg_price = response.get("avgPrice") or response.get("price") or "N/A"
    _print_separator()
    print("  ORDER RESPONSE")
    _print_separator()
    print(f"  Order ID     : {response.get('orderId', 'N/A')}")
    print(f"  Status       : {response.get('status', 'N/A')}")
    print(f"  Symbol       : {response.get('symbol', 'N/A')}")
    print(f"  Side         : {response.get('side', 'N/A')}")
    print(f"  Type         : {response.get('type', 'N/A')}")
    print(f"  Executed Qty : {response.get('executedQty', 'N/A')}")
    print(f"  Avg Price    : {avg_price}")
    _print_separator()
    print()


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument("--symbol", required=True, metavar="SYMBOL",
                        help="Trading pair, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, metavar="SIDE",
                        help="BUY or SELL")
    parser.add_argument("--type", dest="order_type", required=True, metavar="TYPE",
                        help="MARKET, LIMIT, or TWAP (splits order into time-weighted slices)")
    parser.add_argument("--quantity", required=True, metavar="QTY",
                        help="Order quantity")
    parser.add_argument("--price", metavar="PRICE",
                        help="Limit price — required for LIMIT and STOP orders")
    parser.add_argument("--stop-price", dest="stop_price", metavar="STOP_PRICE",
                        help="Stop trigger price (unused in current order types)")
    parser.add_argument("--slices", type=int, default=3, metavar="N",
                        help="Number of slices for TWAP orders (default: 3)")
    parser.add_argument("--interval", type=float, default=5.0, metavar="SECS",
                        help="Seconds between TWAP slices (default: 5)")
    return parser


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    load_dotenv()
    logger = setup_logging()

    api_key = os.getenv("BINANCE_API_KEY")
    secret_key = os.getenv("BINANCE_SECRET_KEY")

    if not api_key or not secret_key:
        print("ERROR: BINANCE_API_KEY and BINANCE_SECRET_KEY must be set in .env")
        sys.exit(1)

    parser = build_parser()
    args = parser.parse_args()

    # --- Validate inputs ---
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)

        price: float | None = None
        stop_price: float | None = None

        if order_type == "LIMIT":
            if not args.price:
                raise ValidationError("--price is required for LIMIT orders.")
            price = validate_price(args.price, label="price")

        if order_type == "TWAP":
            if args.slices < 1:
                raise ValidationError("--slices must be at least 1.")
            if args.interval < 0:
                raise ValidationError("--interval must be non-negative.")

    except ValidationError as exc:
        print(f"Validation Error: {exc}")
        logger.error("Validation failed: %s", exc)
        sys.exit(1)

    # --- Show request summary ---
    extra = {}
    if order_type == "TWAP":
        extra = {"slices": args.slices, "interval_s": args.interval}
    print_request_summary(symbol, side, order_type, quantity, price, stop_price, **extra)
    logger.info(
        "Order request: symbol=%s side=%s type=%s qty=%s price=%s extra=%s",
        symbol, side, order_type, quantity, price, extra or None,
    )

    # --- Place order ---
    client = BinanceClient(api_key, secret_key)

    try:
        if order_type == "MARKET":
            response = place_market_order(client, symbol, side, quantity)
            print_order_response(response)
            print("SUCCESS: Order placed successfully on Binance Futures Testnet.")
            logger.info(
                "Order placed: orderId=%s status=%s executedQty=%s",
                response.get("orderId"), response.get("status"), response.get("executedQty"),
            )
        elif order_type == "LIMIT":
            response = place_limit_order(client, symbol, side, quantity, price)
            print_order_response(response)
            print("SUCCESS: Order placed successfully on Binance Futures Testnet.")
            logger.info(
                "Order placed: orderId=%s status=%s executedQty=%s",
                response.get("orderId"), response.get("status"), response.get("executedQty"),
            )
        else:  # TWAP
            print(f"TWAP: placing {args.slices} slices every {args.interval}s...\n")
            responses = place_twap_order(
                client, symbol, side, quantity, args.slices, args.interval
            )
            for i, resp in enumerate(responses, 1):
                print(f"  Slice {i}/{args.slices}:")
                print_order_response(resp)
            print(f"SUCCESS: TWAP complete — {len(responses)} slices placed on Binance Futures Testnet.")
            logger.info("TWAP finished: %d slices placed", len(responses))

    except BinanceAPIError as exc:
        print(f"FAILURE: API Error (code {exc.code}): {exc.message}")
        logger.error("API error: code=%s message=%s", exc.code, exc.message)
        sys.exit(1)
    except Exception as exc:
        print(f"FAILURE: Unexpected error — {exc}")
        logger.exception("Unexpected error placing order: %s", exc)
        sys.exit(1)


if __name__ == "__main__":
    main()
