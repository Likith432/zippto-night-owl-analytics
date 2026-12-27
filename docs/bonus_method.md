# Bonus method notes

**Night users by day.** Heavy customers are more likely to try night delivery, so a plain comparison can
mislead. I compare the same groups before launch, take the difference in their change, and compare customers
with similar pre-launch activity. None of this is randomised. The fee test is, and it shows no clear effect
on day orders.

**Forecast.** 56 nights cannot support a complex seasonal model. Five simple methods are tested by training on
28, 35 and 42 nights and forecasting the nights that follow. The lowest mean absolute error wins.

**Ask the data.** Rule-based on purpose: it reuses the dashboard's metric functions and refuses any question
with a word it does not know. It is not generative AI and cannot answer free-form or "why" questions.
