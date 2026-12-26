-- The member is told the result within 3 business days of the investigation ending.
SELECT claim_id AS item, add_bd(determined, 3) AS due, reported AS actual,
       CASE WHEN reported <= add_bd(determined, 3) THEN 0
            WHEN reported IS NULL AND as_of <= add_bd(determined, 3) THEN NULL ELSE 1 END AS exception,
       CASE WHEN reported IS NULL THEN 'Result never reported' ELSE 'Result reported late' END AS detail
FROM eft_claims CROSS JOIN settings WHERE determined IS NOT NULL
