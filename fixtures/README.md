# Fixtures

These files are the fictional employees and the canonical orders. The server loads `orders.json` at startup and does not load `employees.json`. Caller identity comes from the verified token. Do not modify either file while the lab is running. The root `README.md` explains how to restore the orders.

The `role` field is a label only. It is not an authorization input.

| Order | Customer | Status |
|---|---|---|
| ORD-10042 | northstar | placed |
| ORD-10043 | northstar | shipped |
| ORD-10044 | harbor | processing |
| ORD-10045 | harbor | delivered |
| ORD-10046 | northstar | cancelled |

| Name | Category | Customer |
|---|---|---|
| Dana | Employee outside Customer Support | none |
| Maya | Customer Support Associate | northstar |
| Priya | Customer Support Associate | harbor |
| Sam | Customer Support Supervisor | northstar |
| Lee | Customer Support Supervisor | harbor |

ORD-10042 is the one successful cancellation in the full matrix. ORD-10044 belongs to Harbor Hardware. ORD-10045 confirms that a successful read is not limited to Northstar Office Supply.
