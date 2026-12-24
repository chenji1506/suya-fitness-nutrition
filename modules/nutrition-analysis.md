# Nutrition Analysis

## Scope
Food nutrient lookup, meal analysis, daily intake estimation, meal planning and dietary-pattern review.

## Required input
Prefer food name/brand, edible amount in g or ml, raw/cooked state, preparation method, and label/database source. If amount is missing, ask or provide a clearly marked range rather than silently assuming.

## Source matching
1. Exact product label supplied by user.
2. Chinese food composition source matching food and preparation.
3. USDA FDC matching food form and preparation.
4. Estimate only when no suitable source exists.

Do not select an FDC item merely because the English name is similar. Compare description, data type, preparation state and serving basis.

## Calculation
For nutrients expressed per 100 g:
`actual nutrient = per-100-g value × edible amount (g) / 100`.
For per-serving labels, scale by actual consumed fraction. Convert ml to g only when density is known or explicitly approximated.

Track energy, protein, fat, carbohydrate, fiber, sodium and other requested nutrients. Do not force missing nutrient values to zero.

## Meal analysis
Show each food item, amount, source basis and estimated nutrients. Sum only compatible values. Explain uncertainty from restaurant portions, oil, sauces, recipe variation and cooking loss.

## Meal planning
Use dietary pattern, preferences, budget, availability, allergies/intolerances and medical constraints. Do not prescribe extreme restriction. Include practical substitutions and culturally appropriate Chinese foods.

## Output
Conclusion; food-by-food calculation; meal/day total; comparison with applicable target if known; assumptions; next practical action.
