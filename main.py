"""Quiet Compass: cash unless strength is clear, then rent it briefly.

Entry for the make.fun "Hourly SOL/USDC Paper Trading Challenge
(Dec 21)" bounty (bars-replay/v1, forward 72 hourly bars).

The idea is deliberately boring. Crypto hourly bars mostly chop, and
buy-and-hold on this universe usually bleeds, so the default position
is cash. Every second hour each of the seven symbols is scored by its
three-hour log gain minus twice the standard deviation of its last
day of hourly log returns. Only symbols scoring above 0.008 earn a
seat, at most four seats, each sized at 24% of equity (just under
the 25% house cap). A symbol that stops clearing the bar is sold at
the next rotation, and any position down 6% from cost is cut at once,
rotation or not.

The gate is strict on purpose: on the published dev window a loose
gate churned through fees in a falling market, while the strict gate
sat out most of the decline and only rented the few real climbs.
Rolling 72-hour windows cut from the same dev recording told the same
story, which matters more than the single dev score because the
final is three future UTC days nobody has seen. The one concession
to the guardrails is a late fallback: if the strict gate kept the
bot idle so long that the eight-trade floor is at risk, one smaller
seat rotates through the strongest half-day trend. Long only,
deterministic, Python standard library only.
"""

import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

MOMENTUM_HOURS = 3     # lookback for the gain leg of the score
VOL_HOURS = 24         # lookback for the volatility penalty
VOL_PENALTY = 2.0      # how hard volatility is punished
SCORE_BAR = 0.008      # minimum score to earn or keep a seat
MAX_SEATS = 4          # most positions held at once
SEAT_SHARE = 24        # percent of equity per seat (cap is 25)
ROTATION = 2           # hours between re-ranking passes
STOP_FRACTION = 0.06   # sell anything this far below its cost
FALLBACK_HOUR = 36     # scored hour from which the trade floor may act
FALLBACK_SHARE = 18    # percent of equity for a fallback seat
BUY_SLIPPAGE_BPS = 300   # refuse to chase a buy far above the last close
SELL_SLIPPAGE_BPS = 500  # exits get a wider allowance; getting out matters more

history = {}
opened_at = {}
orders_sent = 0


def compass_score(closes):
    """Three-hour gain with a day of volatility taxed at double rate."""
    if len(closes) <= MOMENTUM_HOURS:
        return None
    latest, anchor = closes[-1], closes[-1 - MOMENTUM_HOURS]
    if not latest or not anchor:
        return None
    gain = math.log(latest / anchor)
    steps = []
    for i in range(max(1, len(closes) - VOL_HOURS), len(closes)):
        if closes[i] and closes[i - 1]:
            steps.append(math.log(closes[i] / closes[i - 1]))
    if len(steps) < 3:
        return gain
    mean = sum(steps) / len(steps)
    spread = math.sqrt(sum((s - mean) ** 2 for s in steps) / len(steps))
    return gain - VOL_PENALTY * spread


def on_batch(state, batch):
    global orders_sent
    scored_hour = state.seq - state.warmup_bars
    universe = [row["symbol"] for row in state.hello["symbols"]]

    for symbol in universe:
        series = history.setdefault(symbol, [])
        latest = state.close(symbol)
        series.append(latest if latest is not None else (series[-1] if series else None))
    for symbol in list(opened_at):
        if symbol not in state.positions:
            del opened_at[symbol]
    for symbol in state.positions:
        opened_at.setdefault(symbol, scored_hour)
    if state.warming_up:
        return []

    orders = []
    leaving = set()

    def sell_all(symbol):
        orders.append({
            "side": "sell",
            "symbol": symbol,
            "qty": state.positions[symbol].qty,
            "max_slippage_bps": SELL_SLIPPAGE_BPS,
        })
        leaving.add(symbol)

    # The stop-loss check runs every hour, ahead of any rotation logic.
    for symbol, holding in state.positions.items():
        if holding.cost > 0 and state.value(symbol, holding.qty) < holding.cost * (1 - STOP_FRACTION):
            sell_all(symbol)

    buys = []
    if scored_hour % ROTATION == 0:
        ranked = []
        for symbol in universe:
            value = compass_score(history[symbol])
            if value is not None:
                ranked.append((value, symbol))
        ranked.sort(reverse=True)
        keep = [symbol for value, symbol in ranked[:MAX_SEATS] if value > SCORE_BAR]
        for symbol in state.positions:
            if symbol not in keep and symbol not in leaving:
                sell_all(symbol)
        for symbol in keep:
            held_value = 0
            if symbol in state.positions and symbol not in leaving:
                held_value = state.value(symbol, state.positions[symbol].qty)
            shortfall = state.equity * SEAT_SHARE // 100 - held_value
            room = state.weight_room(symbol)
            if shortfall > state.equity // 50 and room > 0:
                buys.append((symbol, min(shortfall, room)))

    # Guardrail insurance: a dead market must not leave the trade
    # count under the floor, so late in the window one modest seat
    # follows the strongest twelve-hour trend instead.
    if not buys and not orders and orders_sent < 10 and scored_hour >= FALLBACK_HOUR and scored_hour % 6 == 0:
        stale = [s for s in state.positions if scored_hour - opened_at.get(s, scored_hour) >= 12]
        if stale:
            sell_all(stale[0])
        elif len(state.positions) < MAX_SEATS:
            trends = []
            for symbol in universe:
                series = history[symbol]
                if symbol in state.positions or len(series) <= 12:
                    continue
                if series[-1] and series[-13]:
                    trends.append((series[-1] / series[-13] - 1, symbol))
            if trends:
                trends.sort(reverse=True)
                pick = trends[0][1]
                size = min(state.equity * FALLBACK_SHARE // 100, state.weight_room(pick))
                if size > 0:
                    buys.append((pick, size))

    # Never promise more cash than is actually on hand.
    wanted = sum(size for _, size in buys)
    if wanted > state.cash > 0:
        buys = [(symbol, size * state.cash // wanted) for symbol, size in buys]
    minimum = int(state.hello["fees"]["min_notional_quote_units"])
    for symbol, size in buys:
        if size >= minimum:
            orders.append({
                "side": "buy",
                "symbol": symbol,
                "notional_quote_units": size,
                "max_slippage_bps": BUY_SLIPPAGE_BPS,
            })
    orders_sent += len(orders)
    return orders


if __name__ == "__main__":
    makefun_bars.run(on_batch)
