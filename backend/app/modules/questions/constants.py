"""The 12 fixed Level 2 questions, same wording for every bill (README + test/csv/level2.csv)."""

FIXED_QUESTIONS: list[tuple[str, str]] = [
    ("Q1", "Is this a net-metered (solar) connection or a standard connection? How did you tell?"),
    ("Q2", "Which month in the last 12 months had the highest units consumed?"),
    ("Q3", "How much fuel adjustment am I being charged (shown as FPA or FCA on the bill), and for which month?"),
    ("Q4", "If I don't pay on time, what late payment surcharges will be added?"),
    ("Q5", "Am I consuming more units than in the same month last year?"),
    ("Q6", "What are my average monthly units consumed, and how does this month compare?"),
    ("Q7", "How many more units do I consume in summer (June-August) than in winter (December-February)?"),
    ("Q8", "Looking at the payments for the 12 months shown on the bill, have I been paying every bill?"),
    ("Q9", "Have my units consumed gone up or down over the last 3 months?"),
    ("Q10", "Based on the 12 months trend, how many units should I expect to consume next month?"),
    ("Q11", "If I wanted to spread my electricity cost evenly across the year, how much should I set aside each month?"),
    ("Q12", "If I consume the same units as last month, what would my bill be roughly?"),
]
