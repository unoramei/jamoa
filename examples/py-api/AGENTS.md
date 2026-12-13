# AGENTS.md

A small library that says what an order costs: `src/shop/cart.py`, tests in `tests/`.

- Run the tests with `python -m pytest -q`. They must pass before a change is done.
- Money is a whole number of cents (`int`). Never use `float` for money.
- A change in behaviour comes with a test.
