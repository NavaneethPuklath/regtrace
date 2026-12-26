-- CTRs are filed within 15 calendar days of the transaction.
SELECT ctr_id AS item, date(business_date, '+15 days') AS due, filed_date AS actual,
       filed_date > date(business_date, '+15 days') AS exception,
       'Filed ' || CAST(julianday(filed_date) - julianday(business_date) AS INTEGER) || ' days after the transaction' AS detail
FROM ctr
