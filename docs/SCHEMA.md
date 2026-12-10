# Database schema / ER diagram
```mermaid
erDiagram
  User ||--o| UserProfile : has
  User ||--o{ Address : owns
  User ||--|| Cart : has
  User ||--|| Wishlist : has
  User ||--o{ Order : places
  User ||--o{ Notification : receives
  Category ||--o{ SubCategory : has
  Category ||--o{ Product : groups
  Brand ||--o{ Product : makes
  Product ||--o{ ProductVariant : has
  Product ||--o{ ProductImage : has
  ProductVariant ||--|| Inventory : tracks
  Cart ||--o{ CartItem : contains
  CartItem }o--|| ProductVariant : refs
  Wishlist ||--o{ WishlistItem : contains
  Order ||--|{ OrderItem : contains
  Order ||--o{ Payment : paid_by
  Order ||--o{ OrderEvent : timeline
  Order ||--o| Shipment : ships
  Order ||--o{ ReturnRequest : returns
  ReturnRequest ||--o| Refund : refunded_by
  Coupon ||--o{ CouponUsage : used
  Order ||--o| CouponUsage : applies
  Product ||--o{ Review : reviewed
  Review ||--o{ ReviewImage : has
  Review ||--o{ ReviewVote : voted
```
Constraints: unique (cart,variant), (wishlist,product), (product,user) review, unique SKU, `CHECK available_stock >= 0`. Indexes on Product(is_active,category), Order.status/payment_status/created_at, variant size/color. Migrations in each app's `migrations/`.
