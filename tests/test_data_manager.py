import json

import pytest

from data_manager import (
    add_recipe,
    delete_recipe,
    edit_recipe,
    find_recipe_index,
    get_recipe_names,
    load_recipes,
    save_recipes,
    validate_ingredient,
    validate_recipe,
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


def test_validate_ingredient_returns_copy(sample_ingredient):
    result = validate_ingredient(sample_ingredient)
    assert result["name"] == "Макароны"
    assert result["amount"] == 300.0
    assert result is not sample_ingredient


def test_validate_ingredient_rejects_negative_amount(sample_ingredient):
    sample_ingredient["amount"] = -1
    with pytest.raises(ValueError):
        validate_ingredient(sample_ingredient)


def test_validate_recipe_accepts_correct_data(sample_recipe):
    result = validate_recipe(sample_recipe)
    assert result["name"] == "Паста"
    assert result["servings"] == 3
    assert len(result["ingredients"]) == 1


def test_validate_recipe_rejects_empty_ingredients(sample_recipe):
    sample_recipe["ingredients"] = []
    with pytest.raises(ValueError):
        validate_recipe(sample_recipe)


def test_find_recipe_index_ignores_case(sample_recipe):
    assert find_recipe_index([sample_recipe], "пАСтА") == 0


def test_find_recipe_index_returns_none_for_missing_name(sample_recipe):
    assert find_recipe_index([sample_recipe], "Суп") is None


def test_add_recipe_adds_valid_recipe(sample_recipe):
    recipes = []
    add_recipe(recipes, sample_recipe)
    assert len(recipes) == 1
    assert recipes[0]["name"] == "Паста"


def test_add_recipe_rejects_duplicate_name(sample_recipe):
    recipes = [sample_recipe]
    with pytest.raises(ValueError):
        add_recipe(recipes, sample_recipe)


def test_edit_recipe_changes_existing_recipe(sample_recipe):
    recipes = [sample_recipe.copy()]
    changed = {
        "name": "Паста с сыром",
        "servings": 2,
        "ingredients": [sample_recipe["ingredients"][0]],
    }
    edit_recipe(recipes, "Паста", changed)
    assert recipes[0]["name"] == "Паста с сыром"


def test_edit_recipe_rejects_missing_recipe(sample_recipe):
    with pytest.raises(ValueError):
        edit_recipe([], "Паста", sample_recipe)


def test_delete_recipe_returns_removed_recipe(sample_recipe):
    recipes = [sample_recipe]
    removed = delete_recipe(recipes, "Паста")
    assert removed["name"] == "Паста"
    assert recipes == []


def test_delete_recipe_rejects_missing_recipe():
    with pytest.raises(ValueError):
        delete_recipe([], "Нет такого блюда")


def test_get_recipe_names_returns_names(sample_recipe):
    assert get_recipe_names([sample_recipe]) == ["Паста"]

