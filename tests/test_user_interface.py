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


