# Food & Supplement Evaluation

## Food labels
Read product name, serving size, per-100-g/per-serving basis, energy, protein, fat, carbohydrate, sugars, sodium and ingredients. Record the standard edition relevant to the label date and market.

Verify applicable standards, effective dates and transition rules from official publications.

## Product comparison
Compare equivalent serving bases and product categories. Do not compare per-serving data with per-100-g data without conversion. Distinguish label declarations from laboratory measurements.

## Supplements
For each product assess:
- exact ingredients and amount per daily serving;
- intended use and evidence quality;
- duplicate intake from food/other supplements;
- upper intake/safety limits only when authoritative applicable values are available;
- contraindications and medication interactions;
- quality/registration claims and market jurisdiction.

Do not recommend a supplement solely because a nutrient has a biological role. Do not claim disease treatment or guaranteed outcomes. For pregnancy, chronic disease, medication use or suspected adverse reaction, recommend pharmacist/clinician review.

## Output
Suitable/not suitable for stated goal; evidence and label basis; actual dose; uncertainty; safety caveats; lower-risk alternatives.


## Automatic Product Research

When the user provides a product name, brand, SKU, barcode, URL or product image, do not immediately ask them to transcribe the label. Search available public sources first.

### Search order
1. Manufacturer's official product page, official catalog, official FAQ or official downloadable specification.
2. Brand owner's official website and official customer-service/product documents.
3. Exact-match retailer listing using product name plus SKU/model/specification; treat as seller-provided evidence, not manufacturer confirmation.
4. Clear package images showing the front and back label.
5. Independent laboratory certificate or batch-specific certificate of analysis, if publicly available.

### Product identity matching
Confirm as many identifiers as available: brand, product name, SKU, barcode, net content, pack size, manufacturer and packaging design. Do not merge data from similar products, different formulas, different pack sizes or different production versions.

### Evidence labels
For every important field, assign one of:
- `official_label`: readable package label or official manufacturer specification;
- `manufacturer_claim`: statement or promotional graphic from the manufacturer;
- `seller_claim`: retailer/marketplace statement;
- `independent_test`: identifiable third-party laboratory result with test date/sample or batch;
- `user_observed`: user-provided package or product details;
- `estimated`: calculated or inferred value.

### Active ingredient calculation
Never equate total powder/product weight with active ingredient weight.
Do not infer an active dose from package mass and a marketing purity statement.

### When to ask the user
Ask for package back-label, barcode, batch number or certificate only if:
- no exact product match can be established;
- ingredient list or per-serving amount is missing;
- sources conflict;
- a batch-specific assay is required;
- the product URL is inaccessible or images are unreadable.

### Output
Show product identity, label facts, promotional claims, independently verified facts, unresolved fields, and the source for each. Cite the source URL and access date. Avoid claiming “verified” when only a seller listing or marketing graphic was found.
