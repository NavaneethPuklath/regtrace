-- Within 10 business days (20 for a new account), either decide the claim or give provisional credit.
-- Up to $50 may be withheld from the credit when the transfer looks unauthorized.
WITH claims AS (
    SELECT *, add_bd(received, CASE new_account WHEN 1 THEN 20 ELSE 10 END) AS due,
           amount - CASE unauthorized WHEN 1 THEN 5000 ELSE 0 END AS minimum_credit
    FROM eft_claims
)
SELECT claim_id AS item, due, COALESCE(MIN(determined, credit_date), determined, credit_date) AS actual,
       CASE WHEN determined <= due THEN 0
            WHEN credit_date <= due AND credit_amount >= minimum_credit THEN 0
            WHEN as_of <= due THEN NULL ELSE 1 END AS exception,
       CASE WHEN credit_date IS NULL THEN 'No provisional credit and no decision in time'
            WHEN credit_date > due THEN 'Provisional credit was late'
            ELSE printf('Provisional credit of $%.2f is below the required $%.2f', credit_amount / 100.0, minimum_credit / 100.0)
       END AS detail
FROM claims CROSS JOIN settings
