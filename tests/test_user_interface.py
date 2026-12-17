import pytest

from user_interface import (
    create_ingredient,
    create_recipe,
    filter_recipe_list,
    format_number,
    format_recipe_details,
    load_app_settings,
    save_app_settings,
    parse_nonnegative_float,
    parse_positive_int,
)


@pytest.fixture
def sample_ingredient():
    return {
        "name": "Макароны",
        "amount": 300,
        "unit": "г",
        "calories": 350,
        "protein": 12,
        "fat": 1.5,
        "carbs": 70,
    }


@pytest.fixture
def sample_recipe(sample_ingredient):
    return {
        "name": "Паста",
        "servings": 3,
        "ingredients": [sample_ingredient],
    }


def test_parse_positive_int_accepts_positive_value():
    assert parse_positive_int(" 4 ") == 4


def test_parse_positive_int_rejects_zero_and_text():
    with pytest.raises(ValueError):
        parse_positive_int("0")
    with pytest.raises(ValueError):
        parse_positive_int("три")


def test_parse_nonnegative_float_accepts_comma():
    assert parse_nonnegative_float("12,5") == 12.5


def test_parse_nonnegative_float_rejects_negative_and_text():
    with pytest.raises(ValueError):
        parse_nonnegative_float("-1")
    with pytest.raises(ValueError):
        parse_nonnegative_float("abc")


def test_create_ingredient_returns_dictionary():
    ingredient = create_ingredient("Сыр", "100", "г", "300", "20", "25", "1")
    assert ingredient["name"] == "Сыр"
    assert ingredient["amount"] == 100
    assert ingredient["calories"] == 300


def test_create_ingredient_rejects_empty_name_and_wrong_unit():
    with pytest.raises(ValueError):
        create_ingredient("", "100", "г", "300", "20", "25", "1")
    with pytest.raises(ValueError):
        create_ingredient("Сыр", "100", "кг", "300", "20", "25", "1")


