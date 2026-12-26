-- NCUA is told about a reportable cyber incident within 72 hours of a reasonable belief that it happened.
SELECT incident_id AS item, datetime(believed_at, '+72 hours') AS due, notified_at AS actual,
       CASE WHEN notified_at <= datetime(believed_at, '+72 hours') THEN 0
            WHEN notified_at IS NULL AND as_of || ' 23:59:59' <= datetime(believed_at, '+72 hours') THEN NULL
            ELSE 1 END AS exception,
       CASE WHEN notified_at IS NULL THEN 'NCUA not notified' ELSE 'NCUA notified late' END AS detail
FROM incidents CROSS JOIN settings WHERE reportable = 1
