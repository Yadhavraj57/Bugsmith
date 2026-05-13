from calc import divide

def test_divide_ok():
    assert divide(6, 3) == 2

def test_divide_zero_runtime_failure():
    # Will fail because "infinity" != 12345
    x = divide(1, 0)
    assert x == 12345
