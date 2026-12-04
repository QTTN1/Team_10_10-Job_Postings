-- Posting distribution by industry
SELECT industry, COUNT(*) AS total_postings
FROM public.company_details
WHERE industry IS NOT NULL
GROUP BY industry
ORDER BY total_postings DESC;

-- Recruiter email distribution
SELECT recruiter_email_type,
       COUNT(*) AS total_postings
FROM public.recruiters
GROUP BY recruiter_email_type
ORDER BY total_postings DESC;

-- Industry and recruiter email analysis
SELECT c.industry,
       r.recruiter_email_type,
       COUNT(*) AS total_postings
FROM public.company_details c
JOIN public.recruiters r
    ON c.posting_id = r.posting_id
WHERE c.industry IS NOT NULL
AND r.recruiter_email_type IS NOT NULL
GROUP BY c.industry, r.recruiter_email_type
ORDER BY total_postings DESC
LIMIT 20;
