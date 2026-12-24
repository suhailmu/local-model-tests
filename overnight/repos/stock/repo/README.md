# stock
`Store` keeps quantities. `Service` has the business rules. `cli.run(service, line)` takes one command and returns one line of text. Every error is a `StockError`, and the CLI shows it as `error: <message>`.

Commands: `add <sku> <qty>`, `take <sku> <qty>`, `show <sku>`.

## Reservations (to do)
- `Service.reserve(sku, qty, minutes)` returns a new reservation ID ("R1", "R2", ...). It holds the quantity for that number of minutes from `clock()` (which returns minutes as a number). At exactly the end time, the reservation is over.
- `Service.available(sku)` is the quantity in stock minus the quantity in reservations that are not over. `take` and `reserve` can use only what is available. If there is not enough, raise `StockError("not enough stock")` and change nothing. No ID is used up in that case.
- `Service.confirm(rid)` removes the quantity from the stock and ends the reservation. `Service.cancel(rid)` ends it. For an ID that is unknown, over, confirmed or canceled, both raise `StockError("no such reservation")`.
- Quantity and minutes must be integers above 0, or raise `StockError("bad quantity")` or `StockError("bad minutes")`.
- New commands: `reserve <sku> <qty> <minutes>` returns the ID, `confirm <id>` returns `ok`, `cancel <id>` returns `ok`. `show <sku>` keeps its current text when nothing is reserved; if something is reserved, it adds the available quantity: `widget: 10 (7 available)`.
