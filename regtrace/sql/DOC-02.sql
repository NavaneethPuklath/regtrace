-- Each required element has its own section with real text. This checks presence, not quality.
SELECT citation AS item, NULL AS due, words || ' words' AS actual,
       COALESCE(words, 0) < 15 AS exception,
       CASE WHEN words IS NULL THEN 'No section covers: ' ELSE 'Section has almost no text: ' END || summary AS detail
FROM doc_elements WHERE document = 'identity_theft_program'
