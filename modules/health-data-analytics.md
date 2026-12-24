# Health Data Analytics

## Scope
Analyze longitudinal weight, nutrition, training and health-measurement records.

## Data quality
Before analysis:
- validate date formats and units;
- identify duplicate records;
- flag missing values;
- distinguish measured, reported and estimated observations;
- check measurement conditions and device/lab changes.

Never silently delete outliers. Flag them and ask whether they are data-entry errors when material.

## Trend analysis
Use consistent intervals and comparable measurements. Report number of observations and time span. A small or irregular sample may be insufficient for trend conclusions.

Use descriptive statistics and charts where available. Do not infer causality from correlations or before/after changes alone.

## Privacy
Use a private user-controlled data location. Do not upload health data to third-party services unless the user explicitly authorizes it and understands what is shared.

## Output
Period; data coverage; key trends; data-quality caveats; interpretation; next measurement or review suggestion.


## Personal Archive Integration

Before analyzing the user's own health values or trends, follow `modules/personal-health-profile.md` and read the relevant archive files. If the archive cannot be read, state this and do not substitute stale MEMORY.md values.
