# Fixtures

These files are the fictional employees and the canonical orders. The server loads `orders.json` at startup and does not load `employees.json`. Caller identity comes from the verified token. Do not modify either file while the lab is running. The root `README.md` explains how to restore the orders.

The `role` field is a label only. It is not an authorization input.

| Order | Region | Status |
|---|---|---|
| ORD-10042 | west | placed |
| ORD-10043 | west | shipped |
| ORD-10044 | east | processing |
| ORD-10045 | east | delivered |
| ORD-10046 | west | cancelled |

| Name | Category | Region |
|---|---|---|
| Dana Okafor | Employee outside Customer Support | none |
| Alex Rivera | Customer Support Associate | west |
| Priya Shah | Customer Support Associate | east |
| Sam Carter | Customer Support Supervisor | west |
| Lee Gomez | Customer Support Supervisor | east |

ORD-10042 is the one successful cancellation in the full matrix. ORD-10044 is the cross-region case. ORD-10045 confirms that a successful read is not limited to West.
