# Row filter. The orders service asks OPA to turn "include" into a SQL condition.
# METADATA
# scope: package
# compile:
#   unknowns: [input.orders]
package orders

# A user sees every order that belongs to their employer.
include if input.orders.employer_id == data.user_employers[input.user.sub]
