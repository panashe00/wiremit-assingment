# Assumptions

This file records the assumptions made while building the Wiremit transfers service.

- This task creates repository structure and starter documentation only, because application code is explicitly out of scope.
- Empty required directories use `.gitkeep` files so Git preserves the requested layout.
- README section text is placeholder content, because this task requests a skeleton rather than implementation details.
- Task 2: Float inputs are accepted through `Decimal(str(value))`, because the task permits conversion and this avoids importing their binary approximation into the fee calculation.
- Task 2: Boolean inputs are rejected even though `bool` is an `int` subclass, because `True` and `False` are not meaningful money amounts.
- Task 2: `calculate_total` rounds the returned amount to cents with `ROUND_HALF_UP`, because transfer amounts and totals are expressed in USD cents.
- Task 2: The fee helper does not enforce the USD 10.00–1,000.00 amount range, because the task assigns that validation to the API.
- Task 2: Finite amounts that exceed Decimal's capacity to quantize to cents raise `ValueError`, because the fee cannot be represented safely at the required precision.
