-- Claims not decided in the first period are decided within 45 calendar days,
-- or 90 for point-of-sale debit, foreign and new-account transfers.
WITH claims AS (
    SELECT *, date(received, CASE WHEN pos + foreign_txn + new_account > 0 THEN '+90 days' ELSE '+45 days' END) AS due
    FROM eft_claims
    WHERE determined IS NULL OR determined > add_bd(received, CASE new_account WHEN 1 THEN 20 ELSE 10 END)
)
SELECT claim_id AS item, due, determined AS actual,
       CASE WHEN determined <= due THEN 0 WHEN determined IS NULL AND as_of <= due THEN NULL ELSE 1 END AS exception,
       CASE WHEN determined IS NULL THEN 'Investigation still open' ELSE 'Investigation finished late' END AS detail
FROM claims CROSS JOIN settings
