from validators import (
    get_non_empty_input,
    get_non_negative_int,
    get_valid_date,
    get_optional_int,
    get_optional_date
)
def test_non_empty_input(monkeypatch):
    answers = iter(["", "   ", "Gloves"])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: next(answers)
    )

    assert get_non_empty_input("Name: ") == "Gloves"
    
def test_non_negative_int(monkeypatch):
    answers = iter(["abc", "-20", "150"])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: next(answers)
    )

    assert get_non_negative_int("Quantity: ") == 150
    
def test_valid_date(monkeypatch):
    answers = iter([
        "abc",
        "2028-15-01",
        "2028-06-01"
    ])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: next(answers)
    )

    assert get_valid_date("Date: ") == "2028-06-01"
    
def test_optional_int(monkeypatch):
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: ""
    )

    assert get_optional_int("Quantity: ", 200) == 200


def test_optional_date(monkeypatch):
    monkeypatch.setattr(
        "builtins.input",
        lambda prompt: ""
    )

    assert get_optional_date(
        "Date: ", "2028-06-01"
    ) == "2028-06-01"