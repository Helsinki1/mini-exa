-- BM25 over stored English lexemes. k1 = 1.2, b = 0.75.
-- Count occurrences, not distinct terms, when normalizing document length.
WITH terms AS (
    SELECT unnest(tsvector_to_array(to_tsvector('english', %(query)s))) AS term
), lengths AS (
    SELECT id, coalesce((SELECT sum(cardinality(positions))
                         FROM unnest(search_vector)), 0) AS dl
    FROM documents
), corpus AS (
    SELECT count(*)::float8 AS n, avg(dl)::float8 AS avgdl FROM lengths
), matches AS (
    SELECT d.id, cardinality(t.positions) AS tf,
           count(*) OVER (PARTITION BY t.lexeme) AS df
    FROM documents d
    CROSS JOIN LATERAL unnest(d.search_vector) t
    JOIN terms ON terms.term = t.lexeme
    -- Quote each normalized lexeme before combining them with OR for GIN.
    WHERE d.search_vector @@ (
        SELECT string_agg(array_to_tsvector(ARRAY[term])::text, ' | ')::tsquery
        FROM terms
    )
)
SELECT id, sum(
    ln(1 + (n - df + 0.5) / (df + 0.5))
    * tf * 2.2 / (tf + 1.2 * (0.25 + 0.75 * dl / avgdl))
) AS score
FROM matches JOIN lengths USING (id) CROSS JOIN corpus
GROUP BY id
ORDER BY score DESC, id
LIMIT %(limit)s;
