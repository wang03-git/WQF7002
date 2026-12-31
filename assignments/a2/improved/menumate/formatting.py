from __future__ import annotations

import re
from typing import Any

RECIPE_NAMES_ZH = {
    "Lentil Soup": "扁豆汤",
    "Tomato Pasta": "番茄意大利面",
    "Chickpea Curry": "鹰嘴豆咖喱",
    "Vegetable Fried Rice": "蔬菜炒饭",
}
INGREDIENT_NAMES_ZH = {
    "red lentils": "红扁豆", "onion": "洋葱", "carrot": "胡萝卜",
    "water": "水", "pasta": "意大利面", "tomatoes": "西红柿",
    "olive oil": "橄榄油", "chickpeas": "鹰嘴豆", "coconut milk": "椰浆",
    "cooked rice": "熟米饭", "peas": "豌豆", "egg": "鸡蛋",
}
INGREDIENT_UNITS = {
    "red lentils": ("g", "克"), "onion": ("item", "个"),
    "carrot": ("item", "个"), "tomatoes": ("item", "个"),
    "egg": ("item", "个"),
}

def format_ingredients(ingredients: dict[str,Any], chinese: bool) -> str:
    """Render exact allowlisted amounts without asking the model to rewrite facts."""
    parts=[]
    for raw_name, amount in ingredients.items():
        if raw_name.endswith("_g"):
            name=raw_name[:-2].replace("_", " "); unit="克" if chinese else "g"
        elif raw_name.endswith("_ml"):
            name=raw_name[:-3].replace("_", " "); unit="毫升" if chinese else "ml"
        else:
            name=raw_name.replace("_", " ")
            english_unit,chinese_unit=INGREDIENT_UNITS.get(name,("item","个"))
            unit=chinese_unit if chinese else ("item" if amount==1 else "items") if english_unit=="item" else english_unit
        label=INGREDIENT_NAMES_ZH.get(name,name) if chinese else name
        if isinstance(amount,(int,float)) and float(amount).is_integer():
            shown=str(int(amount))
        else:
            shown=f"{amount:g}" if isinstance(amount,(int,float)) else str(amount)
        parts.append(f"{label} {shown} {unit}")
    separator="；" if chinese else "; "
    return separator.join(parts)

def format_tool_results(user_text: str, traces: list[dict[str,Any]]) -> str:
    """Build the user-facing answer from validated local tool results."""
    chinese=bool(re.search(r"[\u3400-\u9fff]",user_text))
    sections=[]
    for trace in traces:
        if trace.get("status")!="ok":
            error=trace.get("result",{}).get("error","invalid tool call")
            sections.append(f"工具调用被拒绝：{error}" if chinese else f"The tool call was rejected: {error}")
            continue
        result=trace.get("result",{})
        if trace.get("name")=="search_recipes":
            matches=result.get("matches",[])
            if not matches and result.get("required_ingredients"):
                terms = ", ".join(result["required_ingredients"])
                sections.append(f"没有找到同时含有这些食材的食谱：{terms}。" if chinese else
                                f"No verified match for all of these ingredients in one dish: {terms}.")
                continue
            if not matches:
                query = trace["arguments"]["query"].strip()
                sections.append(
                    f"在本地食谱中搜索“{query}”没有找到匹配项。请尝试其他食材或名称。"
                    if chinese else
                    f'I searched the local recipe dataset for “{query}” and found no matches. '
                    "I can't verify a recipe for that search. Try another ingredient or spelling."
                )
                continue
            heading=(f"在本地食谱数据中找到 {len(matches)} 道匹配食谱：" if chinese else f"Found {len(matches)} matching recipe(s) in the local dataset:")
            lines=[heading]
            for recipe in matches:
                name=RECIPE_NAMES_ZH.get(recipe["name"],recipe["name"]) if chinese else recipe["name"]
                servings=recipe["servings"]
                ingredients=format_ingredients(recipe["ingredients"],chinese)
                lines.append(f"- {name}（{servings} 人份）：{ingredients}" if chinese else f"- {name} ({servings} servings): {ingredients}")
            sections.append("\n".join(lines))
        elif trace.get("name")=="scale_recipe":
            name=RECIPE_NAMES_ZH.get(result["name"],result["name"]) if chinese else result["name"]
            servings=result["requested_servings"]
            ingredients=format_ingredients(result["scaled_ingredients"],chinese)
            sections.append(f"{name}已按 {servings} 人份缩放：{ingredients}。" if chinese else f"{name} scaled to {servings} servings: {ingredients}.")
        elif trace.get("name")=="build_shopping_list":
            names=[RECIPE_NAMES_ZH.get(n,n) for n in result["recipe_names"]] if chinese else result["recipe_names"]
            ingredients=format_ingredients(result["shopping_list"],chinese)
            if chinese:
                sections.append(f"购物清单（{'、'.join(names)}；每道菜按 {result['requested_servings_each']} 人份）：\n{ingredients}。")
            else:
                sections.append(f"Combined shopping list ({', '.join(names)}; each scaled to {result['requested_servings_each']} servings):\n{ingredients}.")
    return "\n\n".join(sections) if sections else ("本地数据没有可验证的结果。" if chinese else "I could not verify a result from the local dataset.")
