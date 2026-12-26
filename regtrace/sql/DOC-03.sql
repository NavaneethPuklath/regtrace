-- The board receives an information security report at least once a year.
SELECT 'Information security report to the board' AS item, date(MAX(presented), '+1 year') AS due, MAX(presented) AS actual,
       COALESCE(date(MAX(presented), '+1 year') < as_of, 1) AS exception,
       'Last report is missing or more than a year old' AS detail
FROM settings LEFT JOIN board_reports ON topic = 'information_security' AND presented <= as_of
