# MP-CashFlow-D0-Arbitrage-Reconciler (MERCADOPAGO)

Automates the reconciliation of net settlement variances by calculating the exact cost-of-capital impact between D+0 and D+30 liberation tiers, flagging discrepancies between MP API reported fees and bank statement deposits.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/mercadopago/mp-cashflow-d0-arbitrage-reconciler
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/mercadopago/mp-cashflow-d0-arbitrage-reconciler/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/mercadopago/mp-cashflow-d0-arbitrage-reconciler`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/mp-cashflow-d0-arbitrage-reconciler/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
