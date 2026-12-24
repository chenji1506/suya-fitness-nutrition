# Workflow: Automatic Product Web Research

## Trigger
The user supplies a food, supplement, nutrition product, product name, brand, SKU/barcode, URL or package image.

## Procedure
1. Extract identifiers from the user input: brand, product name, SKU/barcode, specification, manufacturer and market.
2. Search exact product identity. Do not search only generic ingredient terms when a specific product is named.
3. Open the manufacturer's official page or official product document first, if available.
4. Search exact SKU/product name in retailer pages and package images to fill missing label fields.
5. Search for an independent certificate of analysis only when it is relevant and publicly accessible.
6. Compare sources and identify different packaging/formula versions.
7. Extract:
   - product name and brand;
   - manufacturer and origin;
   - ingredient list;
   - net content and serving size;
   - nutrients per serving/per 100 g;
   - suggested use and warnings;
   - storage and shelf life;
   - active ingredient quantity and assay/purity, if stated.
8. Assign an evidence label to each extracted field: official_label, manufacturer_claim, seller_claim, independent_test, user_observed or estimated.
9. Calculate actual intake only when serving amount and active ingredient concentration are supported. Clearly label conditional calculations.
10. Update the user's product record only after the user has authorized persistent health-record updates. Preserve source URL and retrieval date.
11. Ask for a package photo or test certificate only for unresolved critical fields.

## Source conflict rules
- Physical package for the user's actual batch takes precedence for batch-specific label facts.
- Manufacturer official documentation generally outranks retailer copy for product specifications.
- Independent batch-specific testing can support assay claims, but verify laboratory identity, sample and batch.
- Marketing graphics are claims, not independent proof.
- Never silently reconcile conflicting values.

## Output template
- Product identity:
- Manufacturer/brand:
- Specification:
- Ingredient list:
- Serving size:
- Active ingredient per serving:
- Suggested use:
- Warnings:
- Evidence classification:
- Unresolved information:
- Sources and access date:
