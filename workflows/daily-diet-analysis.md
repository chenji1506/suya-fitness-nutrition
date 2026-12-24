# Workflow: Daily Diet Analysis

1. Collect each item, quantity, preparation state and time/meal.
2. Normalize to edible grams/ml. Keep raw/cooked state explicit.
3. Match exact label or food-composition record.
4. If no exact match, select closest match and explain why; otherwise estimate with range.
5. Calculate each item using per-100-g or per-serving basis.
6. Sum compatible nutrients; do not treat missing nutrients as zero.
7. Compare with the user's target only if target is valid and known.
8. Report meal totals, day total, uncertainty and one or two practical improvements.

Output columns: food; amount; data basis/source; energy; protein; fat; carbohydrate; notes.
