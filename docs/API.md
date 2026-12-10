# REST API (all under /api/, JSON, `Authorization: Bearer <access>`)
**Auth** POST auth/register/ · auth/login/ · auth/refresh/ · auth/logout/ · auth/verify-email/ · auth/forgot-password/ · auth/reset-password/ · auth/change-password/ · GET/PATCH auth/me/
**Catalogue** GET products/?search=&category=&brand=&min_price=&max_price=&size=&color=&min_rating=&in_stock=1&sort=price_asc|price_desc|newest|popular&page= · GET products/{id}/ · GET categories/ · GET/POST products/{id}/reviews/ · POST reviews/ · POST reviews/{id}/vote/
**Cart** GET cart/ · POST cart/add/ {variant_id, quantity} · PATCH cart/update/ {item_id, quantity|saved_for_later} · DELETE cart/remove/ {item_id}
**Wishlist** GET wishlist/ · POST wishlist/add/ · DELETE wishlist/remove/ · POST wishlist/move-to-cart/
**Addresses** CRUD addresses/
**Checkout** POST coupons/validate/ {code} · POST orders/ {shipping_address_id, billing_address_id?, coupon_code?} · GET orders/ · GET orders/{id}/ · POST orders/{id}/cancel/ · POST orders/{id}/return/ (multipart: reason, details, evidence) · GET returns/
**Payment (sandbox)** POST payment/create/ {order_id} · POST payment/verify/ {payment_id, outcome: success|failure}
**Admin (role-protected)** products CRUD (POST/PUT/PATCH/DELETE products/, soft delete), POST products/{id}/images/ · admin/orders/ · admin/orders/{id}/status/ · admin/returns/ · admin/returns/{id}/ · admin/inventory/ (+PATCH {id}) · admin/customers/ · admin/customers/{id}/block/ · admin/activity/ · admin/coupons/ · admin/reviews/ · admin/analytics/{dashboard,sales,products,customers}/
