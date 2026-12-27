# AI judgment

## Where AI helped
- AI assistants, including Claude, helped plan the phases and wrote a large part of the Python, SQL, dashboard and report code.

## How the output was checked
- The SQL answers are compared with a separate pandas calculation, and the run stops on any mismatch.
- Rows and money are reconciled from the raw file to the clean tables.
- The dashboard and report use pandas; the report stops if it disagrees with the SQL results.

## Where AI was wrong
- The first version of Ask the data sorted some city rankings in the wrong direction.
- It also read "most loss" as "most profit", so it would have named the best city as the worst. The word was removed, and such questions are now refused.
- The first forecast table compared every city with one network-wide break-even, although each city earns a different amount per order. Break-even is now worked out per city.

## Where AI was not used
- The Ask the data page runs no language model: it is fixed rules, so it cannot make up numbers.
