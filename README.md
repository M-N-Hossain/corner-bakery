# Corner Bakery: daily invoices

A script the bakery owner runs every evening. It reads the day's order files,
creates an invoice for each valid order, writes them to `invoices.json`, and
prints a short report. Bad orders are skipped and listed with a reason, so one
broken file never stops the run.

## How to run

Requires Python 3.14 and [uv](https://docs.astral.sh/uv/).

```powershell
uv sync
uv run main.py
```

Run the tests and the linter:

```powershell
uv run pytest
uv run ruff check
```

## Input

**`products.json`**: the price list. Prices exclude VAT and are written as text.

```json
{
  "BREAD-RYE": {"name": "Rye bread", "price": "32.50"},
  "COFFEE": {"name": "Coffee", "price": "29.95"}
}
```

**`orders/`**: one `.json` file per order. Files are processed in file-name order.

```json
{
  "order_id": 1001,
  "email": "ana@example.com",
  "placed_at": "2026-12-19T08:15:00+01:00",
  "items": [
    {"sku": "BREAD-RYE", "qty": 2},
    {"sku": "COFFEE", "qty": 1}
  ],
  "discount_percent": 10
}
```

| Field | Required | Rule |
|---|---|---|
| `order_id` | yes | whole number above 0, unique within the run |
| `email` | yes | text containing `@` |
| `placed_at` | yes | ISO date-time with a time zone offset |
| `items` | yes | list with at least one entry |
| `items[].sku` | yes | must exist in `products.json` |
| `items[].qty` | yes | whole number above 0 |
| `discount_percent` | no (default 0) | whole number from 0 to 100 |

An order that breaks any rule is rejected as a whole. One bad item rejects the
entire order.

## Output

**`invoices.json`**: one invoice per valid order. All amounts are text
(`"106.81"`), never floating-point numbers. The file is rebuilt on every run.

**The printed report**:

```
Corner Bakery report

Processed: 2   Rejected: 3   Failed: 0

Rejected (fix the file and rerun):
  1003.json  invalid JSON
  1004.json  item 1: unknown SKU CAKE
  1005.json  duplicate order_id 1001

Revenue per day (incl. VAT):
  2026-12-19      106.81
  2026-12-20      104.94

Unique customers: 2

Top products by quantity:
  1. CROISSANT  3
  2. BREAD-RYE  2
  3. COFFEE     2
```

- **Rejected**: bad data in a file. The owner fixes the file and reruns.
- **Failed**: an error in the program itself. Contact the developer. The script
  exits with code 1 so a scheduler can raise an alert.

## How the money is calculated

1. Line total = qty x unit price, rounded to 0.01
2. Subtotal = sum of line totals
3. Discount = subtotal x discount %, rounded to 0.01
4. VAT = 25% of (subtotal - discount), rounded to 0.01
5. Total = subtotal - discount + VAT

Every amount shown is rounded with ROUND_HALF_UP, so the invoice adds up on
paper. All maths uses `Decimal`, never `float`.

Revenue per day includes VAT and is grouped by the **Copenhagen** calendar date
of `placed_at`.

## Project structure

| File | Responsibility |
|---|---|
| `models.py` | Data shapes (dataclasses). No logic |
| `input_reader.py` | Reads `products.json` and lists order files |
| `parsing.py` | Checks one order and turns it into an `Order`, or raises `OrderError` |
| `invoicing.py` | Money maths: `Order` to `Invoice` |
| `report.py` | Builds the report text |
| `main.py` | Runs the pipeline, writes `invoices.json`, prints the report |

Only `input_reader.py` and `main.py` touch files. Everything else is pure
(data in, data out), so it is easy to test.

## Known limitations

### 1. Customers can be invoiced twice

The script has no memory between runs. The duplicate check only works within
one run. If yesterday's order files are still in `orders/` tonight, those
customers are invoiced again.

**Today the owner must empty or move the `orders/` folder after each run.**

Ways to fix it, from simplest to most robust:

| Option | How | Drawback |
|---|---|---|
| Move processed files | After the run, move each invoiced file to `orders/processed/` | If the script crashes between writing invoices and moving files, the next run invoices them again |
| Ledger file | Keep `invoiced_ids.json` with every `order_id` ever invoiced. Reject any id already in it | Two runs at the same time can both read the old ledger. The file can be deleted or edited by mistake |
| Database | Store invoices in a database (e.g. PostgreSQL) with a unique constraint on `order_id`. Insert the invoice and mark it as done in one transaction | Needs a database server. The most work to set up, but the database itself guarantees an order is never invoiced twice |

The database option is the standard solution for production systems.

### 2. Previous invoices are overwritten

`invoices.json` is replaced on every run, so yesterday's file is lost.
Fix: write a dated file such as `invoices-2026-12-20.json`, or store invoices in
the database from option 3 above.

### 3. A broken price list stops the run

If `products.json` is missing or invalid, the script stops with an error and
creates no invoices. This is deliberate: without correct prices, no invoice can
be correct.

### 4. Email check is minimal

Only checks that the email contains `@`. It does not check that the address
exists.

## Open questions for the owner

Current behaviour is the safe default. Each is a one-line change once answered.

1. **Decimal discounts**: can a discount be `10.5%`? Currently rejected.
2. **Empty orders**: can an order have no items? Currently rejected as
   "order has no items".

## Windows note

Windows has no built-in time zone database, so the project depends on `tzdata`
(official IANA time zone data) for `ZoneInfo("Europe/Copenhagen")`.