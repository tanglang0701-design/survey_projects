def csv_safe(value: str) -> str:
    if value and value[0] in "=+-@\t\r":
        return "'" + value
    return value
