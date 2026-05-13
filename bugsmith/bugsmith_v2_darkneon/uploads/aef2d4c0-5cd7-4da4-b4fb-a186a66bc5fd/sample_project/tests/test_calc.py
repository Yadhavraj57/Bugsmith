import pytest
from calc import divide

def test_divide_basic():
    # Intentional failing assertion
    assert divide(4, 2) == 3

def test_divide_zero():
    # This will raise ZeroDivisionError (also fine to show a failure)
    with pytest.raises(ZeroDivisionError):
        divide(1, 0)
