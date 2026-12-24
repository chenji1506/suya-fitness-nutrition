# Data Sources

## USDA FoodData Central
- API guide: https://fdc.nal.usda.gov/api-guide/
- API base: https://api.nal.usda.gov/fdc/v1/
- API key: https://fdc.nal.usda.gov/api-key-signup/
- Search endpoint: POST/GET `/foods/search`
- Details endpoint: GET `/food/{fdcId}`
- Keep `USDA_API_KEY` in environment; never print or log it.
- FDC data is public domain (CC0) according to USDA API guide; cite USDA FoodData Central in outputs when used.
- Respect rate limits and inspect rate-limit response headers.
- FDC contains US food datasets; match food form and preparation carefully.

## wger
- API base: https://wger.de/api/v2/
- API documentation: https://wger.readthedocs.io/en/latest/api/api.html
- Public exercise endpoints can be queried without authentication. User-owned routines require authentication.
- Use API schema/docs to confirm endpoint parameters; pagination must be handled.
- Treat exercise descriptions as third-party user-contributed/reference content, not medical advice.

## Chinese data
Prefer product labels supplied by user, official Chinese food composition resources and government/professional publications. Verify data source, version and matching food state. Avoid scraping sources that prohibit it.

## Source record format
For every retrieved value preserve:
- source name;
- record ID or URL;
- retrieval date;
- food/exercise description;
- data type/version;
- serving basis and unit.
