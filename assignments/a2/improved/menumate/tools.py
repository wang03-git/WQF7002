from __future__ import annotations

import re
from typing import Any

RECIPES = {
    "lentil_soup": {"name":"Lentil Soup", "ingredients":{"red lentils":200,"onion":1,"carrot":2,"water_ml":900}, "servings":4, "tags":["lentil","soup","vegetarian"]},
    "tomato_pasta": {"name":"Tomato Pasta", "ingredients":{"pasta_g":300,"tomatoes":4,"onion":1,"olive_oil_ml":15}, "servings":3, "tags":["pasta","tomato","vegetarian"]},
    "chickpea_curry": {"name":"Chickpea Curry", "ingredients":{"chickpeas_g":400,"tomatoes":2,"onion":1,"coconut_milk_ml":200}, "servings":4, "tags":["chickpea","curry","vegetarian"]},
    "vegetable_fried_rice": {"name":"Vegetable Fried Rice", "ingredients":{"cooked_rice_g":600,"carrot":1,"peas_g":100,"egg":2}, "servings":3, "tags":["rice","vegetable","quick"]},
}
SEARCH_ALIASES = {
    "tomato": ("tomato", "tomatoes", "番茄", "西红柿", "蕃茄"),
    "pasta": ("pasta", "意面", "意大利面", "通心粉"),
    "lentil": ("lentil", "扁豆", "小扁豆", "红扁豆"),
    "soup": ("soup", "汤", "汤品"),
    "chickpea": ("chickpea", "鹰嘴豆", "鸡豆"),
    "curry": ("curry", "咖喱", "咖哩"),
    "rice": ("rice", "米饭", "大米", "炒饭"),
    "vegetable": ("vegetable", "蔬菜", "青菜"),
    "carrot": ("carrot", "胡萝卜", "红萝卜"),
    "egg": ("egg", "鸡蛋"),
}
TOOLS = [
 {"type":"function","function":{"name":"search_recipes","description":"Search only the local recipe dataset by English keywords or supported Chinese ingredient and dish aliases. Use this for recipe suggestions and availability questions.","parameters":{"type":"object","properties":{"query":{"type":"string","minLength":1,"maxLength":80}},"required":["query"],"additionalProperties":False}}},
 {"type":"function","function":{"name":"scale_recipe","description":"Scale a known recipe's ingredient quantities to a requested serving count. Use only an exact recipe_id from the dataset.","parameters":{"type":"object","properties":{"recipe_id":{"type":"string","enum":list(RECIPES)},"servings":{"type":"integer","minimum":1,"maximum":12}},"required":["recipe_id","servings"],"additionalProperties":False}}},
 {"type":"function","function":{"name":"build_shopping_list","description":"Build one consolidated shopping list for one or more known recipes, scaled to the same requested serving count. Use exact recipe IDs from the local dataset.","parameters":{"type":"object","properties":{"recipe_ids":{"type":"array","items":{"type":"string","enum":list(RECIPES)},"minItems":1,"maxItems":4,"uniqueItems":True},"servings":{"type":"integer","minimum":1,"maximum":12}},"required":["recipe_ids","servings"],"additionalProperties":False}}},
]
def normalize_search_terms(query: str) -> set[str]:
    """Map common English and Chinese recipe words to the dataset's English tags."""
    text = query.casefold()
    terms = set(re.findall(r"[a-z]+", text))
    for canonical, aliases in SEARCH_ALIASES.items():
        if any(alias.casefold() in text for alias in aliases):
            terms.add(canonical)
    return terms

def search_recipes(query: str) -> dict[str, Any]:
    if not isinstance(query,str) or not query.strip() or len(query)>80: raise ValueError("query must be 1-80 characters")
    terms=normalize_search_terms(query)
    found=[]
    for key,recipe in RECIPES.items():
        searchable=" ".join([recipe["name"], *recipe["tags"], *recipe["ingredients"].keys()]).replace("_", " ")
        hay=normalize_search_terms(searchable)
        if terms.intersection(hay) or any(term in recipe["name"].lower() for term in terms):
            found.append({"recipe_id":key,**recipe})
    return {"matches":found,"count":len(found),"source":"local recipe dataset"}

def scale_recipe(recipe_id: str, servings: int) -> dict[str, Any]:
    if not isinstance(recipe_id,str) or recipe_id not in RECIPES: raise ValueError("recipe_id is not in the allowlist")
    if isinstance(servings,bool) or not isinstance(servings,int) or not 1<=servings<=12: raise ValueError("servings must be an integer from 1 to 12")
    recipe=RECIPES[recipe_id]; factor=servings/recipe["servings"]
    amounts={k:round(v*factor,2) if isinstance(v,(int,float)) else v for k,v in recipe["ingredients"].items()}
    return {"recipe_id":recipe_id,"name":recipe["name"],"original_servings":recipe["servings"],"requested_servings":servings,"scaled_ingredients":amounts,"source":"local recipe dataset; quantities scaled proportionally"}

def build_shopping_list(recipe_ids: list[str], servings: int) -> dict[str, Any]:
    """Aggregate verified recipe ingredients after scaling each recipe to servings."""
    if not isinstance(recipe_ids, list) or not 1 <= len(recipe_ids) <= len(RECIPES):
        raise ValueError("recipe_ids must contain 1-4 known recipe IDs")
    if any(not isinstance(rid, str) or rid not in RECIPES for rid in recipe_ids):
        raise ValueError("every recipe_id must be in the allowlist")
    if len(set(recipe_ids)) != len(recipe_ids):
        raise ValueError("recipe_ids must not contain duplicates")
    if isinstance(servings, bool) or not isinstance(servings, int) or not 1 <= servings <= 12:
        raise ValueError("servings must be an integer from 1 to 12")
    totals: dict[str, float] = {}
    for recipe_id in recipe_ids:
        recipe = RECIPES[recipe_id]
        factor = servings / recipe["servings"]
        for ingredient, amount in recipe["ingredients"].items():
            totals[ingredient] = totals.get(ingredient, 0) + amount * factor
    totals = {key: round(value, 2) for key, value in totals.items()}
    return {"recipe_ids": recipe_ids, "recipe_names": [RECIPES[rid]["name"] for rid in recipe_ids],
            "requested_servings_each": servings, "shopping_list": totals,
            "source": "local recipe dataset; each recipe scaled proportionally"}

ALLOWLIST={"search_recipes":search_recipes,"scale_recipe":scale_recipe,"build_shopping_list":build_shopping_list}

def execute_tool(name: str, args: Any) -> dict[str,Any]:
    if name not in ALLOWLIST: raise ValueError("Rejected function: not on allowlist")
    if not isinstance(args,dict): raise ValueError("Arguments must be a JSON object")
    if name=="search_recipes":
        if set(args)!={"query"}: raise ValueError("Expected only query")
        return ALLOWLIST[name](args["query"])
    if name=="scale_recipe":
        if set(args)!={"recipe_id","servings"}: raise ValueError("Expected recipe_id and servings only")
        return ALLOWLIST[name](args["recipe_id"],args["servings"])
    if set(args)!={"recipe_ids","servings"}: raise ValueError("Expected recipe_ids and servings only")
    return ALLOWLIST[name](args["recipe_ids"],args["servings"])


def require_all(result, terms):
    """Intersect actual ingredient keys, never dish names or loose tags."""
    def canonical(word):
        name = word.casefold().replace("_", " ").removesuffix(" ml").removesuffix(" g")
        for key, aliases in SEARCH_ALIASES.items():
            if name in aliases or name == key + "s":
                return key
        return name

    def contains(recipe, term):
        needle = canonical(term)
        for ingredient in recipe["ingredients"]:
            key = canonical(ingredient)
            if needle == key or any(needle == canonical(part) for part in key.split()):
                return True
        return False

    matches = [r for r in result["matches"] if all(contains(r, term) for term in terms)]
    return dict(result, matches=matches, count=len(matches), required_ingredients=terms,
                candidate_count=result["count"])
