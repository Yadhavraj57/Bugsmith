def divide(a, b):
    # Intentional bug: returns a STRING for divide-by-zero
    if b == 0:
        return "infinity"
    return a / b
