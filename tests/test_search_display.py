import pytest

from search_display import (
    count_recipes,
    filter_by_servings,
    find_recipe_by_name,
    format_ingredient,
    format_recipe,
    format_recipe_list,
    search_by_ingredient,
    search_recipes,
    sort_recipes_by_name,
)


@pytest.fixture
def recipes():
    return [
        {
            "name": "Паста",
            "servings": 3,
            "ingredients": [
                {"name": "Макароны", "amount": 300, "unit": "г"},
                {"name": "Сыр", "amount": 100, "unit": "г"},
            ],
        },
        {
            "name": "Овощной суп",
            "servings": 4,
            "ingredients": [
                {"name": "Морковь", "amount": 2, "unit": "г"},
            ],
        },
    ]


def test_search_recipes_finds_part_of_name(recipes):
    assert len(search_recipes(recipes, "паст")) == 1


def test_search_recipes_returns_empty_for_no_match(recipes):
    assert search_recipes(recipes, "пицца") == []


def test_search_recipes_rejects_empty_query(recipes):
    with pytest.raises(ValueError):
        search_recipes(recipes, " ")


def test_find_recipe_by_name_ignores_case(recipes):
    assert find_recipe_by_name(recipes, "ПАСТА")["name"] == "Паста"


def test_find_recipe_by_name_returns_none(recipes):
    assert find_recipe_by_name(recipes, "Борщ") is None


def test_search_by_ingredient_finds_recipe(recipes):
    result = search_by_ingredient(recipes, "сыр")
    assert len(result) == 1
    assert result[0]["name"] == "Паста"


def test_search_by_ingredient_returns_empty(recipes):
    assert search_by_ingredient(recipes, "шоколад") == []


def test_sort_recipes_by_name_does_not_change_original(recipes):
    result = sort_recipes_by_name(recipes)
    assert result[0]["name"] == "Овощной суп"
    assert recipes[0]["name"] == "Паста"


def test_format_ingredient_formats_line():
    ingredient = {"name": "Сыр", "amount": 100, "unit": "г"}
    assert format_ingredient(ingredient) == "- Сыр: 100 г"

