VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "TWAP"}


class ValidationError(Exception):
    pass


def validate_symbol(symbol: str) -> str:
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValidationError("Symbol cannot be empty.")
    if not symbol.isalnum():
        raise ValidationError(
            f"Invalid symbol '{symbol}'. Use alphanumeric characters only (e.g., BTCUSDT)."
        )
    return symbol


def validate_side(side: str) -> str:
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValidationError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    return side


def validate_order_type(order_type: str) -> str:
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValidationError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    return order_type


def validate_quantity(value: str) -> float:
    try:
        qty = float(value)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid quantity '{value}'. Must be a positive number.")
    if qty <= 0:
        raise ValidationError(f"Quantity must be positive, got {qty}.")
    return qty


def validate_price(value: str, label: str = "price") -> float:
    try:
        price = float(value)
    except (ValueError, TypeError):
        raise ValidationError(f"Invalid {label} '{value}'. Must be a positive number.")
    if price <= 0:
        raise ValidationError(f"{label.capitalize()} must be positive, got {price}.")
    return price
