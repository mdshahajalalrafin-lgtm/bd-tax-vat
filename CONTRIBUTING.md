# Contributing

Corrections from accountants and tax practitioners are as welcome as code.

- **Wrong rate?** Open an issue with the section or SRO, its date and a link to the official text.
- **New payment type?** Add it to `src/bdtaxvat/rates_2026_27.json` with its source, add the expected result to `EXPECTED` in `tests/test_calculator.py`, and add a row to the README table.

Run the tests:

```
pip install -e .
python -m unittest discover -s tests
```

Never include client names, TINs, BINs, chalan numbers or real invoices.
