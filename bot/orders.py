import logging
import time

from .client import BinanceClient

logger = logging.getLogger("trading_bot.orders")


def _fmt_qty(value: float) -> str:
    """Format quantity: strip trailing zeros but keep at least 3 decimal places."""
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _fmt_price(value: float) -> str:
    """Format price with up to 2 decimal places."""
    return f"{value:.2f}"


def place_market_order(
    client: BinanceClient, symbol: str, side: str, quantity: float
) -> dict:
    logger.info("Placing MARKET order: %s %s %s", side, _fmt_qty(quantity), symbol)
    return client.place_order(
        symbol=symbol,
        side=side,
        type="MARKET",
        quantity=_fmt_qty(quantity),
    )


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
) -> dict:
    logger.info(
        "Placing LIMIT order: %s %s %s @ %s",
        side, _fmt_qty(quantity), symbol, _fmt_price(price),
    )
    return client.place_order(
        symbol=symbol,
        side=side,
        type="LIMIT",
        quantity=_fmt_qty(quantity),
        price=_fmt_price(price),
        timeInForce="GTC",
    )


def place_twap_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    total_quantity: float,
    slices: int,
    interval_seconds: float,
) -> list[dict]:
    """TWAP: splits total_quantity into `slices` equal MARKET orders,
    placed every `interval_seconds` seconds."""
    slice_qty = total_quantity / slices
    logger.info(
        "Starting TWAP: %s %s %s | %d slices x %s every %ss",
        side, _fmt_qty(total_quantity), symbol, slices, _fmt_qty(slice_qty), interval_seconds,
    )
    results = []
    for i in range(1, slices + 1):
        logger.info("TWAP slice %d/%d: placing MARKET %s %s %s", i, slices, side, _fmt_qty(slice_qty), symbol)
        response = client.place_order(
            symbol=symbol,
            side=side,
            type="MARKET",
            quantity=_fmt_qty(slice_qty),
        )
        results.append(response)
        logger.info(
            "TWAP slice %d/%d done: orderId=%s status=%s executedQty=%s",
            i, slices, response.get("orderId"), response.get("status"), response.get("executedQty"),
        )
        if i < slices:
            time.sleep(interval_seconds)
    logger.info("TWAP complete: %d slices placed for %s %s %s", slices, side, _fmt_qty(total_quantity), symbol)
    return results
