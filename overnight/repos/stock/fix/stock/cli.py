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
        if cmd in ("add", "take") and len(args) == 2:
            getattr(service, cmd)(args[0], _int(args[1], "bad quantity"))
            return "ok"
        if cmd == "reserve" and len(args) == 3:
            return service.reserve(args[0], _int(args[1], "bad quantity"), _int(args[2], "bad minutes"))
        if cmd in ("confirm", "cancel") and len(args) == 1:
            getattr(service, cmd)(args[0])
            return "ok"
        if cmd == "show" and len(args) == 1:
            q, a = service.quantity(args[0]), service.available(args[0])
            return f"{args[0]}: {q}" + (f" ({a} available)" if a != q else "")
        raise StockError("unknown command")
    except StockError as e:
        return f"error: {e}"
