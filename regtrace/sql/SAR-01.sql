-- SARs are filed within 30 calendar days of detection, or 60 if no suspect was known on that date.
WITH cases AS (
    SELECT *, date(detected_date, CASE suspect_known WHEN 1 THEN '+30 days' ELSE '+60 days' END) AS due
    FROM sar_cases WHERE decision = 'file'
)
SELECT case_id AS item, due, filed_date AS actual,
       CASE WHEN filed_date <= due THEN 0 WHEN filed_date IS NULL AND as_of <= due THEN NULL ELSE 1 END AS exception,
       CASE WHEN filed_date IS NULL THEN 'Not filed' ELSE 'Filed late' END
         || CASE suspect_known WHEN 1 THEN ', suspect known at detection' ELSE ', no suspect at detection' END AS detail
FROM cases CROSS JOIN settings
