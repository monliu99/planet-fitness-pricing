**Project idea: Planet Fitness pricing**

**Setting:** Planet Fitness is the largest US gym chain, with about 21.5 million members and 2,930 clubs. It has changed prices several times in ways we can treat as natural experiments (Source: [quartr](https://quartr.com/events/planet-fitness-inc-plnt-q2-2026_3YkHzaJ1))

- Fall 2023: tested a $15 and a $12.99 Classic Card in about 100 stores each, plus the New York market at $14.99 (Source: [equibles](https://equibles.com/stocks/plnt/documents/f018c248-7398-44ef-8904-7fd356526cee))
- June 2024: raised the Classic Card from $10 to $15 for new members, effective June 28 (Source: [athletechnews](https://athletechnews.com/planet-fitness-reports-strong-q2-charts-next-chapter-under-new-ceo))
- 2026: ran a limited-time $10/month Classic Card promotion through Sept. 10, and management said results varied by region (Source: allmindearningswhispers)
- Black Card prices also differ by club ($24.99 in New Haven vs. $29.99 in Stratford).

**Data:**

1. Club-level prices scraped from Planet Fitness's club pages, with past prices from Wayback Machine snapshots
2. Monthly foot traffic for each club from Advan via Dewey (Yale has access), for Planet Fitness and nearby competitors like Crunch
3. National member counts from Planet Fitness's 10-Ks, plus revenue per club broken out by thirds from its franchise disclosure document
4. Life Time's quarterly reports (858,747 memberships, 13 visits per member per month) to convert visits into members earningswhispersroic
5. Census data on local income and population

**Question:** How sensitive is demand for budget gyms to price, and does that depend on local competition and income? For example, did Planet Fitness's foot traffic fall relative to nearby competitors after the 2024 increase, and where was the drop biggest? To answer this, we will estimate a nested logit demand model of local gym choice, with budget and premium gyms as separate segments. This lets us measure price sensitivity and see where Planet Fitness's lost customers go.

**Sources:**

- PF Q2 2026: https://quartr.com/events/planet-fitness-inc-plnt-q2-2026_3YkHzaJ1
- 2023 price tests: https://equibles.com/stocks/plnt/documents/f018c248-7398-44ef-8904-7fd356526cee
- 2024 increase: https://athletechnews.com/planet-fitness-reports-strong-q2-charts-next-chapter-under-new-ceo
- 2026 promo: https://www.earningswhispers.com/transcript/PLNT/Q32026
- Yale Dewey access: https://guides.library.yale.edu/Dewey
- Life Time Q3 2026: https://www.earningswhispers.com/epsdetails/LTH/202609
