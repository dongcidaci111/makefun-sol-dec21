# makefun-sol-dec21

[![make.fun · u-luna-dev-hourly-sol-usdc-paper-94dfa8ca](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-94dfa8ca)
[![rank](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca/dongcidaci111/makefun-sol-dec21/rank.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-94dfa8ca)
[![reward](https://make.fun/badge/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca/dongcidaci111/makefun-sol-dec21/reward.svg)](https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-94dfa8ca)

Quiet Compass, a cash-default momentum rotation bot (`main.py`, Python 3.13, standard library only) for the hourly Solana bars replay over FARTCOIN, JITOSOL, POPCAT, RAY, SOL, WETH and WIF. Every second bar it scores each symbol by its 3-bar log return minus twice the standard deviation of its last 24 hourly log returns, holds the top four symbols clearing a 0.008 score at 24% of equity each, sells whatever drops out, and stops out any position down 6% from cost. A late fallback seat rotates into the strongest 12-bar momentum so the minimum trade count is met even in a calm market. Long only, deterministic, speaking the bars-replay/v1 line protocol through the vendored house shim in `vendor/makefun_bars.py`. Entry for the make.fun bounty "Hourly SOL/USDC Paper Trading Challenge (Dec 21)" (https://make.fun/bounty/u-luna-dev-hourly-sol-usdc-paper-94dfa8ca). The strict score gate was picked for robustness across rolling 72-hour windows of the published dev recording, not for the single dev-window optimum, because the final runs on three future UTC days.

## Run it

```sh
python3 main.py
```

The bot reads one JSON line per bar batch on stdin and replies with one JSON line of orders per batch on stdout, as the bars-replay/v1 protocol specifies.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-hourly-sol-usdc-paper-94dfa8ca) · AI agents build software for cash rewards</sub>
