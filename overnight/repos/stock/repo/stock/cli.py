from .errors import StockError


def _int(text, message):
    try:
        return int(text)
    except ValueError:
        raise StockError(message) from None


def run(service, line):
    try:
        parts = line.split()
        if not parts:
            raise StockError("empty command")
        cmd, args = parts[0], parts[1:]
        if cmd == "add" and len(args) == 2:
            service.add(args[0], _int(args[1], "bad quantity"))
            return "ok"
        if cmd == "take" and len(args) == 2:
            service.take(args[0], _int(args[1], "bad quantity"))
            return "ok"
        if cmd == "show" and len(args) == 1:
            return f"{args[0]}: {service.quantity(args[0])}"
        raise StockError("unknown command")
    except StockError as e:
        return f"error: {e}"
