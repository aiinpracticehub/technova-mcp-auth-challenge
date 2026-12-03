# Business requirements

TechNova is an online retailer. Its Customer Support team uses an AI-powered Order Assistant to check the status of customer orders and to handle cancellation requests.

At TechNova, only Customer Support employees have access to customer orders. Their permissions depend on their job responsibilities.

## Summary of the rules

| Employee | Check order status | Cancel an order |
|---|---|---|
| Customer Support Supervisor | Yes | Yes |
| Customer Support Associate | Yes | No |
| All other employees | No | No |

Two additional business rules apply:

- Customer Support works in two regions, East and West. An employee can work only with orders from their own region. A request for an order from the other region is refused, even when the order number is real.
- Only orders with a status of Placed or Processing can be cancelled.

A refused request must not change any order data.

These rules have to hold when employees work through the AI assistant too. The assistant must not become a way around the access controls TechNova already has.

`CONTRACT.md` defines exactly how the system must respond in each case.
