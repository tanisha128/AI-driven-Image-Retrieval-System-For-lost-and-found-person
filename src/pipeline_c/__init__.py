"""Pipeline C: Post-match intelligence layer.

Takes raw ANN candidates from Pipeline B and produces:
- Composite score + label (STRONG/POSSIBLE/NO)
- Identity resolution (group by person_id)
- Case linking persistence (case_matches)
- Alerts + frontend-friendly output
"""
