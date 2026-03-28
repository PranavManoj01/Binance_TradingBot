# Binance Futures Testnet Trading Bot

A Python CLI application that places **Market**, **Limit**, and **Stop-Limit** orders on the [Binance Futures Testnet](https://testnet.binancefuture.com) (USDT-M perpetuals).

---

## Project Structure

```
Binance_TradingBot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST client (signing, HTTP)
│   ├── orders.py          # Order placement logic
│   ├── validators.py      # Input validation
│   └── logging_config.py  # File + console logging setup
├── logs/                  # Auto-created; log files land here
├── cli.py                 # CLI entry point (argparse)
├── .env                   # API credentials (not committed)
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone / download the repo

```bash
git clone <repo-url>
cd Binance_TradingBot
```

### 2. Create a virtual environment and install dependencies

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure API credentials

Create a `.env` file in the project root (already present if cloned):

```
BINANCE_API_KEY=your_testnet_api_key
BINANCE_SECRET_KEY=your_testnet_secret_key
```

> Credentials must be from **Binance Futures Testnet** — <https://testnet.binancefuture.com>

---

## Usage

Run all commands from the project root.

### Market order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
python cli.py --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### Limit order

```bash
python cli.py --symbol BTCUSDT --side BUY  --type LIMIT --quantity 0.001 --price 60000
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 90000
```

### Stop-Market order *(bonus)*

```bash
# Buy stop-market: when price drops to 75000, a market BUY fires
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET \
  --quantity 0.002 --stop-price 75000
```

### Help

```bash
python cli.py --help
```

---

## Output example

```
------------------------------------------
  ORDER REQUEST SUMMARY
------------------------------------------
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
------------------------------------------

------------------------------------------
  ORDER RESPONSE
------------------------------------------
  Order ID     : 3951409093
  Status       : FILLED
  Symbol       : BTCUSDT
  Side         : BUY
  Type         : MARKET
  Executed Qty : 0.001
  Avg Price    : 83500.00
------------------------------------------

SUCCESS: Order placed successfully on Binance Futures Testnet.
```

---

## Logs

All API requests, responses, and errors are written to `logs/trading_bot.log`.
Only warnings and above are printed to the terminal.

---

## Assumptions

- All orders use the USDT-M perpetuals market on the Binance Futures Testnet.
- Limit orders use **GTC** (Good Till Cancel) time-in-force.
- Stop-Limit orders use Binance's `STOP` futures order type (`stopPrice` = trigger, `price` = limit).
- Quantity is formatted to 3 decimal places; price to 2 decimal places (standard for BTC/USDT pairs).
- Python 3.10+ is required (uses `X | Y` union type hints).
