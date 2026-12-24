# Health Management

## Scope
Organize user-provided measurements and reports, explain reference ranges, compare trends and provide general lifestyle guidance.

## Data handling
For every observation retain:
- date/time;
- metric name;
- value and unit;
- lab/device and reference range if provided;
- source (user report, lab report, device);
- status (measured/reported/estimated);
- relevant fasting/measurement conditions when known.

Never infer a missing unit or reference range. Do not compare values from different methods as if identical.

## Interpretation
1. Confirm units and reference intervals.
2. Identify abnormal flags from the supplied report.
3. Compare only compatible historical values.
4. Explain possible contributors without asserting causality.
5. Identify when repeat measurement or clinician review is appropriate.
6. For urgent symptoms, prioritize emergency care over routine analysis.

## Medical boundary
Do not diagnose, prescribe, change medication, or provide individualized treatment targets without appropriate clinical source and clinician oversight. General lifestyle suggestions must be clearly labeled as such.

## Output
Summary; abnormal/important items; historical comparison; limitations; questions to discuss with clinician; general lifestyle considerations.


## Personal Archive Integration

Before analyzing the user's own health values or trends, follow `modules/personal-health-profile.md` and read the relevant archive files. If the archive cannot be read, state this and do not substitute stale MEMORY.md values.
