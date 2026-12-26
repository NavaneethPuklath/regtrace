-- Every member with more than $10,000 of cash in, or cash out, on one business day needs a CTR.
-- Cash in and cash out are never added together. Weekend and holiday deposits count on the next business day.
WITH daily AS (
    SELECT member_id, biz_date(date) AS day, direction, SUM(amount) AS cents, COUNT(*) AS txns
    FROM cash GROUP BY 1, 2, 3 HAVING SUM(amount) > 1000000
)
SELECT d.member_id || ' ' || d.day || ' ' || d.direction AS item,
       date(d.day, '+15 days') AS due,
       MIN(c.filed_date) AS actual,
       CASE WHEN c.ctr_id IS NOT NULL THEN 0
            WHEN s.as_of <= date(d.day, '+15 days') THEN NULL ELSE 1 END AS exception,
       printf('No CTR for $%.2f cash %s across %d transaction(s)', d.cents / 100.0, d.direction, d.txns) AS detail
FROM daily d CROSS JOIN settings s
LEFT JOIN ctr c ON c.member_id = d.member_id AND c.business_date = d.day AND c.direction = d.direction
GROUP BY d.member_id, d.day, d.direction
