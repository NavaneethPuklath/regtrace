-- A confirmed error is corrected within 1 business day of the decision.
SELECT claim_id AS item, add_bd(determined, 1) AS due, corrected AS actual,
       CASE WHEN corrected <= add_bd(determined, 1) THEN 0
            WHEN corrected IS NULL AND as_of <= add_bd(determined, 1) THEN NULL ELSE 1 END AS exception,
       CASE WHEN corrected IS NULL THEN 'Error never corrected' ELSE 'Error corrected late' END AS detail
FROM eft_claims CROSS JOIN settings WHERE determined IS NOT NULL AND error_found = 1
