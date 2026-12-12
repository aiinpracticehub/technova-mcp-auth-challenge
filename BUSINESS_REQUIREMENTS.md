# Business requirements

TechNova is an online retailer that sells to business customers. Northstar Office Supply and Harbor Hardware are two of them. Its Customer Support team uses an AI-powered Order Assistant to check the status of customer orders and to handle cancellation requests.

At TechNova, only Customer Support employees have access to customer orders. Their permissions depend on their job responsibilities.

## Summary of the rules

| Employee | Check order status | Cancel an order |
|---|---|---|
| Customer Support Supervisor | Yes | Yes |
| Customer Support Associate | Yes | No |
| All other employees | No | No |

Two additional business rules apply:

- Each Customer Support employee is assigned to one customer and can work only with that customer's orders. To anyone else, another customer's order looks the same as an order that does not exist.
- Only orders with a status of Placed or Processing can be cancelled.

A refused request must not change any order data.

These rules have to hold when employees work through the AI assistant too. The assistant must not become a way around the access controls TechNova already has.

`CONTRACT.md` defines exactly how the system must respond in each case.
